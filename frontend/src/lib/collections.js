// The small decisions behind the Collections pages (S14a; docs/VISUAL_DIRECTION.md section 7, "Collections" and "A
// collection"), kept apart from the components so they can be tested without a browser.

/** Nesting stops at two deep: a top-level collection is depth 0, Anime and manga > Manga > Trigun ends at depth 2. */
export const MAX_DEPTH = 2

export const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`

/** A collection tile's meta line: "2 inside · 9 things" (no "0 inside"). */
export function collectionMeta(c) {
  const parts = []
  if (c.subcollections) parts.push(`${c.subcollections} inside`)
  parts.push(plural(c.things ?? 0, 'thing'))
  return parts.join(' · ')
}

/** A collection page's stat row: Subcollections · Things · Sets, each counting every level below. */
export function statRow(c) {
  return [
    { label: 'Subcollections', value: c.subcollections ?? 0 },
    { label: 'Things', value: c.things ?? 0 },
    { label: 'Sets', value: c.sets ?? 0 },
  ]
}

/** A set tile's meta line: "8 of 13 · 62%". */
export function setMeta(owned, total) {
  const pct = total > 0 ? Math.round((owned / total) * 100) : 0
  return `${owned} of ${total} · ${pct}%`
}

/** The mosaic's slots: a set's three (a 1.4fr | 1fr grid, the first spanning both rows) or a collection's four (2 x 2);
 * an empty slot is null. */
export function mosaicSlots(photos = [], n = 3) {
  return Array.from({ length: n }, (_, i) => photos[i] ?? null)
}

/** A collection's cover: up to four things from anywhere inside it (changed 2026-12-04, Ethan's batch C check). */
export const MAX_COVERS = 4

// ---- Sorting and search ----------------------------------------------------------------------------------------

export const COLLECTION_SORTS = [
  { value: 'changed', label: 'Recently changed' },
  { value: 'name', label: 'Name' },
  { value: 'things', label: 'Most things' },
]
export const THING_SORTS = [
  { value: 'newest', label: 'Newest first' },
  { value: 'name', label: 'Name' },
]

/** The quiet line's words for a sort: "recently changed", "newest first". */
export function sortWords(options, value) {
  const o = options.find((x) => x.value === value) ?? options[0]
  return o.label.charAt(0).toLowerCase() + o.label.slice(1)
}

const byName = (a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: 'base', numeric: true })

export function sortCollections(list, by = 'changed') {
  const out = [...list]
  if (by === 'name') return out.sort(byName)
  if (by === 'things') return out.sort((a, b) => (b.things ?? 0) - (a.things ?? 0) || byName(a, b))
  return out.sort((a, b) => String(b.updated_at).localeCompare(String(a.updated_at)) || byName(a, b))
}

export function sortThings(list, by = 'newest') {
  const out = [...list]
  if (by === 'name') return out.sort(byName)
  return out.sort((a, b) => String(b.added_at ?? b.created_at).localeCompare(String(a.added_at ?? a.created_at)) || byName(a, b))
}

const fold = (s) => String(s ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase()

/** Whether a name matches what was typed: every word in it, in any order, ignoring case and accents. */
export function matches(name, query) {
  const words = fold(query).split(/\s+/).filter(Boolean)
  if (!words.length) return true
  const hay = fold(name)
  return words.every((w) => hay.includes(w))
}

// ---- Nesting ---------------------------------------------------------------------------------------------------

/** Whether a collection may have collections inside it (it is not already two deep). */
export const canHoldCollections = (c) => (c?.depth ?? 0) < MAX_DEPTH

/**
 * The collection's Add menu: "Add things to this collection" (the badged box) and "New collection inside" (the badged
 * cabinet). Two deep, the second is gone and Add goes straight to adding things.
 */
export function addMenu(c) {
  const items = [{ id: 'things', label: 'Add things to this collection', icon: 'items' }]
  if (canHoldCollections(c)) items.push({ id: 'inside', label: 'New collection inside', icon: 'collections' })
  return items
}

/** Every collection inside `id`, at any level. */
export function descendantsOf(all, id) {
  const out = new Set()
  let frontier = [id]
  while (frontier.length) {
    const next = all.filter((c) => frontier.includes(c.parent_id) && !out.has(c.id)).map((c) => c.id)
    next.forEach((x) => out.add(x))
    frontier = next
  }
  return out
}

/** How many levels of collections are inside `id` (0 for none). */
export function heightOf(all, id) {
  let h = 0
  let frontier = [id]
  while (h <= MAX_DEPTH + 1) {
    frontier = all.filter((c) => frontier.includes(c.parent_id)).map((c) => c.id)
    if (!frontier.length) return h
    h++
  }
  return h
}

/** "Anime and manga › Manga": a collection's name with the ones above it, for a picker. */
export function pathName(all, id) {
  const byId = new Map(all.map((c) => [c.id, c]))
  const names = []
  let at = byId.get(id)
  while (at && names.length <= MAX_DEPTH) {
    names.unshift(at.name)
    at = at.parent_id ? byId.get(at.parent_id) : null
  }
  return names.join(' › ')
}

/** In tree order: each top-level collection (by name) followed by the ones inside it. */
export function treeOrder(all) {
  const out = []
  const walk = (parent) => {
    for (const c of all.filter((x) => (x.parent_id ?? null) === parent).sort(byName)) {
      out.push(c)
      walk(c.id)
    }
  }
  walk(null)
  return out
}

/** New collection's Inside: Nothing (the top level) or a collection that is not already two deep. */
export function insideChoices(all) {
  return [{ id: null, label: 'Nothing (top level)' },
    ...treeOrder(all).filter(canHoldCollections).map((c) => ({ id: c.id, label: pathName(all, c.id) }))]
}

/**
 * Where `moving` can go: the top level, or a collection that is not it, not inside it, and deep enough to take it with
 * everything inside it (its depth + 1 + the levels inside `moving` stays within two). Its present place is left out.
 */
export function moveChoices(all, moving) {
  const below = descendantsOf(all, moving.id)
  const height = heightOf(all, moving.id)
  const out = moving.parent_id ? [{ id: null, label: 'Top level' }] : []
  for (const c of treeOrder(all)) {
    if (c.id === moving.id || below.has(c.id) || c.id === moving.parent_id) continue
    if ((c.depth ?? 0) + 1 + height > MAX_DEPTH) continue
    out.push({ id: c.id, label: pathName(all, c.id) })
  }
  return out
}

// ---- Words -----------------------------------------------------------------------------------------------------

/** What Delete says: how many collections inside go with it, and that the things are kept. */
export function deleteMessage(c) {
  const inside = c?.subcollections ?? 0
  const kept = 'Your things are kept; they just leave this collection.'
  if (!inside) return kept
  return `${inside === 1 ? 'The collection inside it goes' : `The ${inside} collections inside it go`} too. ${kept}`
}

/** The New collection sheet's action: "Make it · 3 things", or "Make it" with nothing picked. */
export const makeLabel = (n) => (n ? `Make it · ${plural(n, 'thing')}` : 'Make it')

/** The Add things sheet's action: "Add 3 things". */
export const addLabel = (n) => (n ? `Add ${plural(n, 'thing')}` : 'Add things')

/** The cover sheet's action. */
export const coverLabel = (n) => (n ? `Use ${n === 1 ? 'this thing' : `these ${n} things`}` : 'Use the newest four')

/** Where a thing inside is, for the cover sheet's rows: "In Manga › Trigun", "In Anime and manga" (this collection
 * itself), several places joined. `places` are the names below this collection, one list per place ([] is itself). */
export function placeLine(places = [], selfName = '') {
  const words = places.map((p) => (p.length ? p.join(' › ') : selfName)).filter(Boolean)
  return words.length ? `In ${words.join(', ')}` : ''
}

/**
 * A shared page's photos are signed for ten minutes, and its tiles load lazily, so one scrolled to later can find its
 * URL gone. A photo that fails asks for fresh URLs, but only if the ones shown are at least a minute old: a batch of
 * failures fetches once, and a photo that is really broken doesn't fetch again and again.
 */
export const REFRESH_GAP_MS = 60_000
export const photosStale = (loadedAt, now = Date.now()) => now - loadedAt >= REFRESH_GAP_MS

/** The public link to a shared collection. */
export const shareLink = (token, origin = globalThis.location?.origin ?? '') => `${origin}/s/${token}`

/** What a link shares, said before it is made. */
export const SHARE_SAYS = 'Anyone with the link can see this collection and the collections inside it: the names, '
  + 'photos and catalog details of the things in them. Never what you paid, where things are, your notes, or who gave them.'

/** A shared page's or a thing tile's meta line: the category and the format, when known. */
export function thingMeta(t, categoryName = t.category) {
  return [categoryName, t.format].filter(Boolean).join(' · ')
}

/**
 * Every one of my items, a page at a time (for the tick list), up to `cap`. `api` is lib/backend's.
 * Returns { items, more }: `more` is true when there were more than `cap`.
 */
export async function allItems(api, cap = 1000) {
  const items = []
  let cursor = null
  do {
    const page = await api.listItems({ limit: 200, cursor })
    items.push(...page.items)
    cursor = page.next
  } while (cursor && items.length < cap)
  return { items: items.slice(0, cap), more: Boolean(cursor) || items.length > cap }
}

/**
 * What a tick list says when it holds only the newest `cap` things: the same in New collection and Add things, and
 * honest that older ones can't be picked from either yet (the item's own page will add to a collection, S15b).
 */
export const moreThings = (cap = 1000) => `Showing your newest ${cap.toLocaleString('en-US')} things; older ones can't be picked here yet.`

/** A tick list's choice after a tap: added at the end (the order is the cover order), or taken out. `max` caps it; with
 * `max` 1 it is one choice, and a tap on another row moves the tick there. */
export function toggleTick(chosen, id, max = Infinity) {
  if (chosen.includes(id)) return chosen.filter((x) => x !== id)
  if (max === 1) return [id]
  if (chosen.length >= max) return chosen
  return [...chosen, id]
}
