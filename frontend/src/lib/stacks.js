/**
 * Stacks (P1): 2 to 4 photos of one item (front, back, spine, a detail) that go to the AI together and give one card.
 * Nothing is stacked for you: a photo is its own item until you stack it ("Same item" in the library, or
 * "+ Another photo of this item" after a camera shot). Only "One item" photos stack; a shelf photo goes on its own.
 *
 * These helpers work on the Add screen's upload entries ({ key, stack, status, photo, ... }); `stack` is a number
 * shared by the entries of one item. Pure functions, so they are tested without Vue.
 */
export const MAX_STACK = 4 // the database and the API hold the same cap

let seq = 0
/** A fresh stack id for a new item. */
export const newStack = () => `s${++seq}`

/** The entries grouped by stack, in the order each stack first appears; the photos keep their order. */
export function stacksOf(list) {
  const groups = new Map()
  for (const e of list) {
    if (!groups.has(e.stack)) groups.set(e.stack, [])
    groups.get(e.stack).push(e)
  }
  return [...groups.values()]
}

/**
 * Puts every photo of the chosen stacks into one stack: the id of whichever chosen stack comes first in the list (not
 * the first tapped). Returns { list, into }, or { error } when that would be more than MAX_STACK photos or fewer than
 * two were chosen. The other chosen ids are gone afterwards: anything holding one moves to `into` (followMerge).
 */
export function stackTogether(list, stackIds) {
  const chosen = new Set(stackIds)
  const photos = list.filter((e) => chosen.has(e.stack))
  if (chosen.size < 2) return { error: 'Choose two or more photos of the same item.' }
  if (photos.length > MAX_STACK) return { error: `One item takes up to ${MAX_STACK} photos.` }
  const into = list.find((e) => chosen.has(e.stack)).stack
  // The stack takes the place of its first photo; the others move up next to it.
  const out = []
  for (const e of list) {
    if (!chosen.has(e.stack)) out.push(e)
    else if (e === photos[0]) out.push(...photos.map((p) => ({ ...p, stack: into })))
  }
  return { list: out, into }
}

/** A stack id after a merge: one of the merged stacks becomes `into`; any other stays as it was. */
export const followMerge = (stackId, chosenIds, into) => (stackId && chosenIds.includes(stackId) ? into : stackId)

/**
 * The list with `entry` right after the last photo of its stack, so a stack keeps the order shot; null when that
 * stack is not in the list any more (merged away or removed), so the shot is never added as a stray item.
 */
export function placeInStack(list, entry) {
  const at = list.findLastIndex((e) => e.stack === entry.stack)
  if (at < 0) return null
  return [...list.slice(0, at + 1), entry, ...list.slice(at + 1)]
}

/** A tile's remove button: before upload, or when any photo of it failed (the failed ones and the waiting go). */
export const canRemove = (group) =>
  group.some((e) => e.status === 'error') || group.every((e) => e.status === 'waiting' || e.status === 'error')

/** Every photo of the stack back to its own item. */
export function unstack(list, stackId) {
  let first = true
  return list.map((e) => {
    if (e.stack !== stackId) return e
    if (first) { first = false; return e }
    return { ...e, stack: newStack() }
  })
}

/** How many photos are in a stack. */
export const stackSize = (list, stackId) => list.filter((e) => e.stack === stackId).length

/** True while a stack has room for the camera's "+ Another photo of this item" (it holds MAX_STACK). */
export const canAddTo = (list, stackId) => stackSize(list, stackId) < MAX_STACK

/** Photos a review card can take beyond the ones the AI read (its "Add photo" slot); the backend's MAX_EXTRA is the same. */
export const MAX_ADDED = 15   // Ethan, 2026-12-04 (was 10)
/** True while a card has room for another added photo. */
export const canAddPhoto = (added) => added.length < MAX_ADDED

const readyGroups = (list) => stacksOf(list).filter((g) => g.every((e) => e.status === 'done' && e.photo && !e.queued))

/** Stacks ready to send to the AI: every photo uploaded and not sent yet. As lists of photo ids, in order. */
export function readyStacks(list) {
  return readyGroups(list).map((g) => g.map((e) => e.photo.id))
}

// --- barcodes read off the photos (P2) ---

/** The first valid code read off a stack's photos, in order (`codes`: entry key -> {code, kind} | null | 'reading'). */
export function stackCode(group, codes = {}) {
  for (const e of group) {
    const hit = codes[e.key]
    if (hit && typeof hit === 'object' && hit.code) return hit.code
  }
  return null
}

/**
 * Which stack carries which code: stack id -> code. One code per stack, one stack per code: a code read off two
 * stacks stays with the first in the list. Empty in "Many items" mode (a shelf photo never takes one) and while a
 * scanned barcode (a scan miss) is kept, which goes with the one item instead.
 */
export function stackCodes(list, codes = {}, { mode = 'single', scanned = '' } = {}) {
  const out = new Map()
  if (mode !== 'single' || scanned) return out
  const taken = new Set()
  for (const g of stacksOf(list)) {
    const code = stackCode(g, codes)
    if (code && !taken.has(code)) {
      taken.add(code)
      out.set(g[0].stack, code)
    }
  }
  return out
}

/**
 * Stacks whose photos show a code another stack already carries (a second copy of the same disc): they send none, and
 * their tile says why. Empty where stackCodes() is.
 */
export function sameCodeStacks(list, codes = {}, opts = {}) {
  const carried = stackCodes(list, codes, opts)
  const taken = new Set(carried.values())
  const out = new Set()
  if (!carried.size) return out
  for (const g of stacksOf(list)) {
    const code = stackCode(g, codes)
    if (code && taken.has(code) && carried.get(g[0].stack) !== code) out.add(g[0].stack)
  }
  return out
}

/** Stacks with a photo still being read, where a code would be taken (single mode, no scanned barcode kept). */
export function readingStacks(list, codes = {}, { mode = 'single', scanned = '' } = {}) {
  const out = new Set()
  if (mode !== 'single' || scanned) return out
  for (const g of stacksOf(list)) if (g.some((e) => codes[e.key] === 'reading')) out.add(g[0].stack)
  return out
}

/** The codes to send with readyStacks(list), one per stack in the same order (null for none); null if there are none. */
export function readyCodes(list, codes = {}, opts = {}) {
  const carried = stackCodes(list, codes, opts)
  const out = readyGroups(list).map((g) => carried.get(g[0].stack) ?? null)
  return out.some(Boolean) ? out : null
}

/** "2 items · 5 photos" for the upload button, or the count of one. */
export function countText(list) {
  const items = stacksOf(list).length
  const photos = list.length
  const it = `${items} ${items === 1 ? 'item' : 'items'}`
  return photos === items ? `${photos} ${photos === 1 ? 'photo' : 'photos'}` : `${it} (${photos} photos)`
}

/** The waiting list's line for a stack: "3 photos · 1 item"; empty for a job of one photo. */
export function stackLabel(job) {
  const n = job.photos?.length ?? job.photo_ids?.length ?? 1
  return job.mode !== 'group' && n > 1 ? `${n} photos · 1 item` : ''
}

/**
 * The review card's photos, in order, main first: the job's photos (as the AI saw them) then the ones added on the
 * card. `mainId` moves one to the front, the way the item will be saved.
 */
export function cardPhotos(jobPhotos, added, mainId) {
  const all = [...(jobPhotos || []).map((p) => ({ ...p, added: false })), ...(added || []).map((p) => ({ ...p, added: true }))]
  const main = all.find((p) => p.id === mainId)
  return main ? [main, ...all.filter((p) => p !== main)] : all
}

/**
 * A card's added photos after a reload (Ethan's check of batch U, 2026-12-09): the device kept only their ids, so the card
 * asks for fresh signed URLs (GET /api/photos?ids=). `answer` is that reply, or null when the ask failed. A photo the reply
 * leaves out is gone (deleted, or never mine) and is dropped, so saving can't fail on it; one now on an item or in a job was
 * taken elsewhere and is dropped too. With no answer every photo stays, blank, as before.
 */
export function restoreAdded(kept, answer) {
  const ids = (kept || []).map((p) => p.id).filter(Boolean)
  if (!Array.isArray(answer)) return ids.map((id) => ({ id, url: null }))
  const byId = new Map(answer.map((p) => [p.id, p]))
  return ids.filter((id) => byId.has(id) && !byId.get(id).item_id && !byId.get(id).intake_job_id)
    .map((id) => ({ id, url: byId.get(id).url || null }))
}

/**
 * "Add photo" on a card takes several at once (Ethan's check of batch U, 2026-12-09). Of `picked` photos, how many fit
 * beside the `have` already added (`take`, up to MAX_ADDED in all) and how many were left out (`over`).
 */
export function addPlan(picked, have) {
  const take = Math.max(0, Math.min(picked, MAX_ADDED - have))
  return { take, over: Math.max(0, picked - take) }
}

/** What the card says after adding photos: the ones that didn't upload and the ones over the cap; '' when all went in. */
export function addedSays({ failed = 0, over = 0, lastError = '' } = {}) {
  const parts = []
  if (failed) parts.push(`${failed === 1 ? 'One photo' : `${failed} photos`} could not be added.${lastError ? ` ${lastError.trim().replace(/\.?$/, '.')}` : ''}`)
  if (over) parts.push(`${over === 1 ? 'One photo was' : `${over} photos were`} left out: a card holds ${MAX_ADDED}.`)
  return parts.join(' ')
}

/**
 * "Add a photo and read again" under the AI's question (Ethan's check of batch U, 2026-12-09): the AI reads the card again
 * from the job's photos and the new ones, up to MAX_STACK in all. Offered on a single card waiting for its owner, while the
 * AI has a question and there is room. `room` is how many more photos it can read.
 */
export function rereadOffer({ mode, status, question, photos = 0, saved = false } = {}) {
  const room = Math.max(0, MAX_STACK - photos)
  return { show: mode === 'single' && status === 'needs_review' && Boolean(question) && room > 0 && !saved, room }
}

/** The words beside the button, and under it once photos are picked: how many it can take, and what happens to the card. */
export function rereadHint(room) {
  return `The AI reads the card again from every photo (up to ${MAX_STACK}; ${room === 1 ? 'one more fits' : `${room} more fit`}). Changes you made on this card are replaced; photos you added stay.`
}

/**
 * What the card keeps on this device when it is sent to be read again: the photos added on it, the main one and the barcode
 * answer stay; the form (the AI's old reading and the owner's changes to it) goes, so the new card is built from the new reading.
 */
export function keepOnReread(kept) {
  const { photos, hitDeclined } = kept || {}
  return { photos: photos || { mainId: null, added: [] }, hitDeclined: !!hitDeclined }
}

/** Read again with more photos picked than fit: what is said about the ones left out; '' when all fit. */
export function rereadLeftOut(picked, room) {
  const over = Math.max(0, picked - room)
  if (!over) return ''
  return `${over === 1 ? 'One photo was' : `${over} photos were`} left out: a card is read from at most ${MAX_STACK}.`
}

/**
 * After the read-again request failed on this device: whether it went through anyway (the reply was lost after the database
 * took the photos). `job` is the job as asked for again (or null); `ids` the photos that were sent. It went if the job is back
 * with the AI and holds those photos.
 */
export function rereadWent(job, ids) {
  if (!job || !['queued', 'processing'].includes(job.status)) return false
  const have = new Set(job.photo_ids || (job.photos || []).map((p) => p.id))
  return ids.length > 0 && ids.every((id) => have.has(id))
}

/** The card's main photo after restoreAdded: kept, unless it was an added photo that was dropped (then the job's first). */
export function keptMain(mainId, addedIds, restored) {
  if (!mainId) return null
  if ((addedIds || []).includes(mainId) && !(restored || []).some((p) => p.id === mainId)) return null
  return mainId
}

/** Save and Discard wait while a photo is being added: the upload would land after the item was saved, on no item. */
export const cardLocked = ({ busy, adding }) => !!(busy || adding)

/** The photo ids added on a review card, from its kept draft (lib/intakeDrafts.js); [] if none. */
export const addedIds = (kept) => (kept?.photos?.added || []).map((p) => p.id).filter(Boolean)

/**
 * Deletes photos added on a card that was discarded or saved elsewhere, through the unattached-only route: a photo
 * another tab saved onto an item is refused (409) and kept. Best effort; resolves with the ids actually deleted.
 */
export async function dropAddedPhotos(api, ids) {
  const done = await Promise.all(ids.map((id) => api.deleteUnattachedPhoto(id).then(() => id, () => null)))
  return done.filter(Boolean)
}

/** What confirm sends for the card's photos: only what differs from the job's own order. */
export function photoChoice(jobPhotos, added, mainId) {
  const out = {}
  const first = jobPhotos?.[0]?.id
  if (mainId && mainId !== first) out.mainPhotoId = mainId
  if (added?.length) out.extraPhotoIds = added.map((p) => p.id)
  return out
}
