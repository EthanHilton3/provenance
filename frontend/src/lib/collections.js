// The small decisions behind the Collections pages (S14a; docs/VISUAL_DIRECTION.md section 7, "Collections" and "A
// collection"), kept apart from the components so they can be tested without a browser.

/** Nesting stops at two deep: a top-level collection is depth 0, Anime and manga > Manga > Trigun ends at depth 2. */
export const MAX_DEPTH = 2

export const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`

/**
 * A collection tile's meta line (changed 2026-12-09, V4): "15 things", counting every level below (no "2 inside"), and
 * " · 3 limited" once limited editions are recorded. Nothing records one yet, so the lists send no `limited`; the day they do
 * (a count above 0 on the collection), the words appear.
 */
export function collectionMeta(c) {
  const limited = Number(c?.limited) || 0
  return `${plural(c?.things ?? 0, 'thing')}${limited > 0 ? ` · ${limited} limited` : ''}`
}

/** A collection page's stat row: Collections inside · Things · Sets, each counting every level below (renamed 2026-12-09, V4). */
export function statRow(c) {
  return [
    { label: 'Collections inside', value: c.subcollections ?? 0 },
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

/**
 * What a collection's tile shows (section 6.2, changed 2026-12-04): its uploaded cover photo, filling the tile, while it
 * has one (CK3); otherwise the 2 x 2 mosaic of its chosen things or the newest four. Bind it on a `grid` Tile.
 */
export function collectionPicture(c) {
  if (c?.cover_url) return { src: c.cover_url, mosaic: null }
  return { src: null, mosaic: c?.mosaic?.length ? c.mosaic : null }
}

/**
 * What a collection page's cover band shows (section 7, "A collection", V4): its uploaded cover photo, filling the band, or its
 * cover things side by side (up to four, each whole), or, with neither, the tint. A thing with no photo is left out.
 */
export function coverBand(c) {
  if (c?.cover_url) return { kind: 'photo', url: c.cover_url }
  const things = (c?.mosaic ?? []).filter((m) => m && (m.url || m.cutout_url)).slice(0, MAX_COVERS)
  return things.length ? { kind: 'things', things } : { kind: 'tint' }
}

/** The band's height: 150 px on a phone, 220 on a laptop (section 7). */
export const COVER_BAND_HEIGHT = Object.freeze({ phone: 150, laptop: 220 })

/** The cover sheet's two ways (section 7 "A collection", board 1): Upload a photo · Choose things. */
export const COVER_WAYS = [
  { value: 'photo', label: 'Upload a photo' },
  { value: 'things', label: 'Choose things' },
]
/** The photo types the backend takes (images.py): JPEG, PNG and HEIC. */
export const COVER_ACCEPT = 'image/jpeg,image/png,image/heic,image/heif'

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

// ---- A collection's views (CK3): the Show switch, Arrange by and Order ---------------------------------------------

/** Show: By collection (its collections inside, then its own things) · Everything inside (every thing at every level). */
export const SHOWS = [
  { value: 'collection', label: 'By collection' },
  { value: 'inside', label: 'Everything inside' },
]
/** Everything inside's Arrange by: Collection and Category group the things under foldable headings; Item is one list. */
export const ARRANGES = [
  { value: 'collection', label: 'Collection' },
  { value: 'category', label: 'Category' },
  { value: 'item', label: 'Item' },
]
/** Order, for the groups and the things in each (and By collection's own things). */
export const ORDERS = [
  { value: 'az', label: 'A to Z' },
  { value: 'za', label: 'Z to A' },
  { value: 'newest', label: 'Newest' },
  { value: 'oldest', label: 'Oldest' },
]
export const DEFAULT_VIEW = Object.freeze({ show: 'collection', arrange: 'collection', order: 'newest' })

const ORDER_WORDS = { az: 'A to Z', za: 'Z to A', newest: 'newest first', oldest: 'oldest first' }

/** Where a collection's view is kept on this device: one per collection (a shared one by its link and id). */
export const viewKey = (id) => `provenance.collection-view.${id}`

/** The view kept for a collection, each choice checked; anything missing or unknown is the default. */
export function readView(key, store = globalThis.localStorage) {
  let saved = {}
  try { saved = JSON.parse(store?.getItem(key) || '{}') ?? {} } catch { saved = {} }
  const pick = (name, options) => (options.some((o) => o.value === saved?.[name]) ? saved[name] : DEFAULT_VIEW[name])
  return { show: pick('show', SHOWS), arrange: pick('arrange', ARRANGES), order: pick('order', ORDERS) }
}

export function writeView(key, view, store = globalThis.localStorage) {
  try { store?.setItem(key, JSON.stringify({ show: view.show, arrange: view.arrange, order: view.order })) } catch { /* private mode */ }
}

/** The quiet line under the list top: "Sorted by newest first", or "Arranged by collection · A to Z". */
export function viewQuiet(view) {
  const order = ORDER_WORDS[view.order] ?? ORDER_WORDS.newest
  if (view.show !== 'inside') return { lead: 'Sorted by', value: order }
  const arrange = (ARRANGES.find((a) => a.value === view.arrange) ?? ARRANGES[0]).label.toLowerCase()
  return { lead: 'Arranged by', value: `${arrange} · ${order}` }
}

/**
 * How recent a thing is, bigger the newer: when it went in (the owner's pages), or, on a shared link, which carries no
 * times (CK3 review 1), its `newest_rank` (1 the newest).
 */
export function recency(t) {
  if (typeof t.newest_rank === 'number') return -t.newest_rank
  const ms = Date.parse(t.added_at ?? t.created_at ?? '')
  return Number.isNaN(ms) ? -Infinity : ms
}

/** Things in an Order: A to Z, Z to A (by name, numbers in number order), Newest or Oldest (when it went in). */
export function orderThings(list, order = 'newest') {
  const out = [...list]
  if (order === 'az') return out.sort(byName)
  if (order === 'za') return out.sort((a, b) => byName(b, a))
  if (order === 'oldest') return out.sort((a, b) => recency(a) - recency(b) || byName(a, b))
  return out.sort((a, b) => recency(b) - recency(a) || byName(a, b))
}

/** Where a thing inside is, for its tag and its Collection group: its first place ("Manga › Trigun"), or this
 * collection's own name when it is in this collection itself. `places` come this collection first, then by name. */
export function placeName(places = [], selfName = '') {
  const first = places[0] ?? []
  return first.length ? first.join(' › ') : selfName
}

/**
 * Everything inside, arranged and ordered: a list of groups { id, name, items }. Collection groups by the thing's first
 * place, Category by its category; Item is one group (id null, no heading). A group's id is its place's path (or the
 * category's id), never its words, so a collection's own things and a collection inside it with the same name stay
 * apart (CK3 review 6). The groups follow the Order too: A to Z by name, Newest by their newest thing, Oldest by their
 * oldest.
 */
export function arrangeInside(things, { arrange = 'collection', order = 'newest', selfName = '', categoryOf = (t) => t.category } = {}) {
  if (arrange === 'item') return [{ id: null, name: '', items: orderThings(things, order) }]
  const map = new Map()
  for (const t of things) {
    const [key, name] = arrange === 'collection'
      ? [JSON.stringify(t.places?.[0] ?? []), placeName(t.places, selfName)]
      : [String(t.category_id ?? categoryOf(t) ?? ''), categoryOf(t) || 'No category']
    if (!map.has(key)) map.set(key, { name, items: [] })
    map.get(key).items.push(t)
  }
  const groups = [...map].map(([key, { name, items }]) => {
    const times = items.map(recency)
    return { id: `${arrange}:${key}`, name, items: orderThings(items, order), newest: Math.max(...times), oldest: Math.min(...times) }
  })
  const byGroup = {
    az: (a, b) => byName(a, b),
    za: (a, b) => byName(b, a),
    newest: (a, b) => b.newest - a.newest || byName(a, b),
    oldest: (a, b) => a.oldest - b.oldest || byName(a, b),
  }[order] ?? ((a, b) => byName(a, b))
  return groups.sort(byGroup).map(({ newest, oldest, ...g }) => g)
}

/**
 * Keeps only the latest of several loads that can overlap (CK3 review 4 and 5): `const ticket = loads.next()` before
 * the await, then `if (!loads.isLatest(ticket)) return` after it, so an older answer arriving last never replaces a
 * newer one or ends its loading state.
 */
export function latestOnly() {
  let n = 0
  return { next: () => ++n, isLatest: (ticket) => ticket === n }
}

/** Where a collection's groups' folds are kept: per collection and per arrangement (lib/groupings' readFolded). */
export const foldScope = (key, arrange) => `${key}.${arrange}`

/** A shared link's pages: the shared collection at /s/<token>, one inside it at /s/<token>/<id>. */
export const sharedTo = (token, id = null, rootId = null) => (id && id !== rootId ? `/s/${token}/${id}` : `/s/${token}`)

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
export const SHARE_SAYS = 'Anyone with the link can see this collection and the collections inside it: their names and '
  + 'cover photos, and the names, photos and catalog details of the things in them. Never what you paid, where things '
  + 'are, your notes, or who gave them.'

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
