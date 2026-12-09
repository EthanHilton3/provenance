// The item page's small decisions (U3; VISUAL_DIRECTION section 7, "The item page [9]"), kept apart from the views so
// they can be tested without a browser: the frame's tag, the full screen's keys and place, its zoom, and the Edit
// sheet's photos (Main and Turn, saved with the sheet) and its ask-first rule.

import { framingToSave, photoFramings, sameFraming } from './cutouts.js'
import { buildPatch } from './item.js'
import { normTurn } from './turn.js'

/**
 * More ⋯ on the item page's back row: Edit first, then Delete (a danger item, last, under a line). Edit is also its own
 * button beside More; Ethan looked for it in More too (2026-12-09, VISUAL_DIRECTION section 7 "The item page").
 */
export const ITEM_MENU = Object.freeze([
  { id: 'edit', label: 'Edit', icon: 'pencil' },
  { id: 'delete', label: 'Delete', icon: 'trash', danger: true },
])

/** The frame's tag: "Main photo · 1 of 2" on the first (main) photo, "Photo 2 of 3" on another. */
export function frameTag(index, count) {
  if (!count) return ''
  return index === 0 ? `Main photo · 1 of ${count}` : `Photo ${index + 1} of ${count}`
}

/** "2 of 5", at the top of the full screen. */
export function viewerCount(index, count) {
  return count ? `${index + 1} of ${count}` : ''
}

/** The next photo's index one step `dir` (+1 or -1) from `index`, staying inside 0 to count - 1 (no wrap). */
export function stepIndex(index, count, dir) {
  if (count <= 0) return 0
  return Math.min(count - 1, Math.max(0, index + Math.sign(dir)))
}

/** What a key does in the full screen: 'prev', 'next', 'close' or null (Tab is the focus trap's). */
export function viewerKey(key) {
  if (key === 'ArrowLeft' || key === 'Left') return 'prev'
  if (key === 'ArrowRight' || key === 'Right') return 'next'
  if (key === 'Escape' || key === 'Esc') return 'close'
  return null
}

export const SWIPE_DISTANCE = 60      // px sideways to change photo
export const CLOSE_DISTANCE = 110     // px down to close (a phone)
export const MAX_ZOOM = 4
export const DOUBLE_TAP_ZOOM = 2.5

/**
 * What a one-finger drag that ended did, unzoomed: 'next' (swiped left), 'prev' (swiped right), 'close' (pulled down) or
 * null. Mostly sideways is a swipe between photos; mostly down is a close.
 */
export function swipeAction(dx, dy) {
  if (Math.abs(dx) >= SWIPE_DISTANCE && Math.abs(dx) > Math.abs(dy)) return dx < 0 ? 'next' : 'prev'
  if (dy >= CLOSE_DISTANCE && dy > Math.abs(dx)) return 'close'
  return null
}

/** A zoom kept between 1 (the whole photo) and MAX_ZOOM. */
export function clampZoom(scale) {
  return Math.min(MAX_ZOOM, Math.max(1, Number(scale) || 1))
}

/** A double tap: zoomed in goes back to the whole photo, otherwise in to DOUBLE_TAP_ZOOM. */
export function doubleTapZoom(scale) {
  return scale > 1.01 ? 1 : DOUBLE_TAP_ZOOM
}

/** How far a zoomed photo may be moved, so its edge never comes inside the screen: the pan clamped to ±(scale-1)/2 of the box. */
export function clampPan(x, y, scale, width, height) {
  const mx = ((scale - 1) * width) / 2
  const my = ((scale - 1) * height) / 2
  return { x: Math.min(mx, Math.max(-mx, x)), y: Math.min(my, Math.max(-my, y)) }
}

// ---- Edit: the photos, with Main and Turn ---------------------------------------------------------------------------

/** The photos as Edit starts them: each with its stored turn, (V4a) its Cut out switch and (V4b) its two framings, the main one first. */
export function photoDraft(photos = []) {
  return {
    main: photos[0]?.id ?? null,
    turns: Object.fromEntries(photos.map((p) => [p.id, normTurn(p.turn)])),
    cutouts: Object.fromEntries(photos.map((p) => [p.id, Boolean(p.cutout_wanted)])),
    framings: Object.fromEntries(photos.map((p) => [p.id, photoFramings(p)])),
  }
}

/**
 * What saving the sheet changes about the photos: `main` (a photo id to make main, or null), `turns` ([{id, turn}] for
 * each photo whose turn changed), `cutouts` ([{id, wanted}] for each photo whose Cut out switch changed, V4a) and `framings`
 * ([{id, changes: { cutout_framing?, taken_framing? }}] for each photo whose framing changed in Adjust, V4b: each a
 * {zoom, x, y}, or null for the default put back). A photo deleted meanwhile is left out.
 */
export function photoChanges(photos = [], draft = null) {
  if (!draft) return { main: null, turns: [], cutouts: [], framings: [] }
  const ids = new Set(photos.map((p) => p.id))
  const main = draft.main && ids.has(draft.main) && photos[0]?.id !== draft.main ? draft.main : null
  const turns = photos
    .filter((p) => draft.turns && p.id in draft.turns && normTurn(draft.turns[p.id]) !== normTurn(p.turn))
    .map((p) => ({ id: p.id, turn: normTurn(draft.turns[p.id]) }))
  const cutouts = photos
    .filter((p) => draft.cutouts && p.id in draft.cutouts && Boolean(draft.cutouts[p.id]) !== Boolean(p.cutout_wanted))
    .map((p) => ({ id: p.id, wanted: Boolean(draft.cutouts[p.id]) }))
  const framings = []
  for (const p of photos) {
    const now = draft.framings?.[p.id]
    if (!now) continue
    const was = photoFramings(p)
    const changes = {}
    if (!sameFraming(now.cutout, was.cutout, 'cutout')) changes.cutout_framing = framingToSave(now.cutout, 'cutout')
    if (!sameFraming(now.taken, was.taken, 'taken')) changes.taken_framing = framingToSave(now.taken, 'taken')
    if (Object.keys(changes).length) framings.push({ id: p.id, changes })
  }
  return { main, turns, cutouts, framings }
}

/**
 * Saves Edit's photo changes (from photoChanges): each turn, each Cut out switch (V4a), each framing (V4b), then the main one,
 * each its own write through `api` ({turnPhoto, setPhotoCutout, setPhotoFraming, makeMainPhoto}). A photo deleted somewhere else meanwhile (404) is
 * skipped and the rest are still saved (review: one gone photo used to stop the rest, while the sheet said "The rest is
 * saved"). Any other failure stops there and is thrown. Returns `{ gone }`, how many photos were gone.
 */
export async function savePhotoChanges(changes, api) {
  let gone = 0
  const write = async (call) => {
    try { await call() } catch (e) { if (e?.status === 404) gone++; else throw e }
  }
  for (const t of changes?.turns || []) await write(() => api.turnPhoto(t.id, t.turn))
  for (const c of changes?.cutouts || []) await write(() => api.setPhotoCutout(c.id, c.wanted))
  for (const f of changes?.framings || []) await write(() => api.setPhotoFraming(f.id, f.changes))
  if (changes?.main) await write(() => api.makeMainPhoto(changes.main))
  return { gone }
}

/**
 * What Edit says about its photos after a save: `gone` photos deleted somewhere else (their change skipped), or `error`,
 * a photo write that failed (what is left stays in the sheet to save again). `itemSaved`: the item's own fields were
 * saved first, so the words say so rather than leave it looking as if nothing was saved.
 */
export function photoSaveSays({ gone = 0, error = null, itemSaved = false } = {}) {
  if (error) {
    const why = error.message ? ` ${error.message}` : ''
    return itemSaved
      ? `The details are saved, but not every photo change was.${why} Save again to try the rest.`
      : `Not every photo change was saved.${why} Save again to try the rest.`
  }
  if (gone) return gone === 1 ? 'A photo was deleted somewhere else, so its change was not saved.'
    : `${gone} photos were deleted somewhere else, so their changes were not saved.`
  return ''
}

/** Whether the photos part of Edit has anything to save. */
export function photosChanged(photos, draft) {
  const c = photoChanges(photos, draft)
  return Boolean(c.main || c.turns.length || c.cutouts.length || c.framings.length)
}

/** The photos in the order Edit shows them: the one chosen as main first, the rest as they are. */
export function draftOrder(photos = [], draft = null) {
  const main = draft?.main
  if (!main || !photos.some((p) => p.id === main)) return photos
  return [photos.find((p) => p.id === main), ...photos.filter((p) => p.id !== main)]
}

/**
 * The ask-first rule for closing Edit (a swipe down, Escape, the close button, a tap outside): ask only when something
 * would be lost, that is when the fields or the photos have changes, and never while saving (the sheet can't be closed
 * then at all). `base` is the item as Edit opened it, `draft` the form.
 */
export function asksBeforeClosing({ base, draft, photos = [], photoDraft: pd = null, saving = false }) {
  if (saving || !base || !draft) return false
  return buildPatch(base, draft) !== null || photosChanged(photos, pd)
}

// ---- The page's words and details ------------------------------------------------------------------------------------

/** The subline under the title: the category's path and, when recorded, the format ("Movies & TV › Discs · Blu-ray"). */
export function itemSubline(item, categoryName = (id) => id) {
  if (!item) return ''
  const format = item.attributes?.format
  return [item.category_id ? categoryName(item.category_id) : '', typeof format === 'string' ? format.trim() : '']
    .filter(Boolean).join(' · ')
}

/** Delete's line (04 S22 step 7): "The item and its 2 photos will be gone for good." */
export function deleteSays(photoCount) {
  if (!photoCount) return 'The item will be gone for good.'
  return `The item and its ${photoCount} ${photoCount === 1 ? 'photo' : 'photos'} will be gone for good.`
}

const LONG_VALUE = 40

/**
 * The details as cells for the two columns, in order: the category's fields (lib/fields.js attributeRows), then the
 * item's own rows (lib/item.js detailRows). Each `{kind, key, label, value, icon?, wide?, chips?}`; `kind` is 'field',
 * 'from' (the givers' chips, the whole line), 'thanks' (the "Needs a thank-you" switch, right under From, when `thanks`),
 * or 'saving' (the "You paid ... off" line in good, the whole line). Notes and long values take the whole line too.
 */
export function detailCells(fieldRows = [], rows = [], thanks = false) {
  const cells = fieldRows.map((r) => ({ kind: 'field', key: `a:${r.key}`, label: r.label, value: r.value,
    wide: String(r.value).length > LONG_VALUE }))
  for (const r of rows) {
    if (r.tone === 'good') cells.push({ kind: 'saving', key: 'saving', value: r.value })
    else if (r.id === 'from') {
      cells.push({ kind: 'from', key: 'from', label: r.label, value: r.value, chips: r.chips || [], icon: 'gift' })
      if (thanks) cells.push({ kind: 'thanks', key: 'thanks' })
    } else {
      cells.push({ kind: 'field', key: `b:${r.label}`, label: r.label, value: r.value, icon: r.icon,
        wide: r.label === 'Notes' || String(r.value).length > LONG_VALUE })
    }
  }
  return cells
}
