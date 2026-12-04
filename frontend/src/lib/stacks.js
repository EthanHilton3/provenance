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
