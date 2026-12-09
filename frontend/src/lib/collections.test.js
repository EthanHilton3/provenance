// S14a: the Collections pages' small decisions (lib/collections.js), and the shared list components built to
// docs/VISUAL_DIRECTION.md sections 6.1 and 6.2 (ListTop, Tile, TileGrid, TickList), read from their source.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  COLLECTION_SORTS, MAX_DEPTH, SHARE_SAYS, THING_SORTS, addLabel, addMenu, allItems, canHoldCollections, collectionMeta, collectionPicture,
  MAX_COVERS, coverBand, coverLabel, deleteMessage, descendantsOf, heightOf, insideChoices, makeLabel, matches, moreThings, mosaicSlots, moveChoices,
  pathName, photosStale, REFRESH_GAP_MS,
  placeLine, setMeta, shareLink, sortCollections, sortThings, sortWords, statRow, thingMeta, toggleTick, treeOrder,
} from './collections.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const template = (f) => read(f).split(/<script/)[0].replace(/<!--[\s\S]*?-->/g, '')

// Anime and manga > Manga > Trigun, Anime and manga > Movies, and Shelf.
const ALL = [
  { id: 'am', name: 'Anime and manga', parent_id: null, depth: 0 },
  { id: 'manga', name: 'Manga', parent_id: 'am', depth: 1 },
  { id: 'trigun', name: 'Trigun', parent_id: 'manga', depth: 2 },
  { id: 'movies', name: 'Movies', parent_id: 'am', depth: 1 },
  { id: 'shelf', name: 'Shelf', parent_id: null, depth: 0 },
]
const at = (id) => ALL.find((c) => c.id === id)

// ---- words ----

test('a collection tile says how many things (every level below), and the stat row counts every level', () => {
  // V4 (2026-12-09): "15 things", never "2 inside"; " · N limited" only once limited editions are recorded (none are yet).
  assert.equal(collectionMeta({ subcollections: 2, things: 9 }), '9 things')
  assert.equal(collectionMeta({ subcollections: 0, things: 1 }), '1 thing')
  assert.equal(collectionMeta({ things: 0 }), '0 things')
  assert.equal(collectionMeta({ subcollections: 2, things: 15, limited: 3 }), '15 things · 3 limited')
  assert.equal(collectionMeta({ things: 15, limited: 0 }), '15 things')
  assert.doesNotMatch(collectionMeta({ subcollections: 5, things: 15 }), /inside/)
  assert.deepEqual(statRow({ subcollections: 2, things: 9, sets: 2 }).map((s) => `${s.label} ${s.value}`),
    ['Collections inside 2', 'Things 9', 'Sets 2'])
  assert.equal(setMeta(8, 13), '8 of 13 · 62%')
  assert.equal(setMeta(0, 0), '0 of 0 · 0%')
})

test('the sheets\' actions carry the count', () => {
  assert.equal(makeLabel(0), 'Make it')
  assert.equal(makeLabel(1), 'Make it · 1 thing')
  assert.equal(makeLabel(3), 'Make it · 3 things')
  assert.equal(addLabel(2), 'Add 2 things')
  assert.equal(coverLabel(0), 'Use the newest four')
  assert.equal(coverLabel(1), 'Use this thing')
  assert.equal(coverLabel(4), 'Use these 4 things')
})

test('delete says how many collections inside go with it, and that things are kept', () => {
  assert.match(deleteMessage({ subcollections: 2 }), /^The 2 collections inside it go too\. Your things are kept/)
  assert.match(deleteMessage({ subcollections: 1 }), /^The collection inside it goes too\./)
  assert.equal(deleteMessage({ subcollections: 0 }), 'Your things are kept; they just leave this collection.')
})

test('the share link and what it shares', () => {
  assert.equal(shareLink('AbC', 'https://x.test'), 'https://x.test/s/AbC')
  assert.match(SHARE_SAYS, /Never what you paid, where things are, your notes, or who gave them/)
  assert.equal(thingMeta({ category: 'Manga', format: 'Paperback' }), 'Manga · Paperback')
  assert.equal(thingMeta({ format: null }, 'Games'), 'Games')
})

// ---- sorting and search ----

test('collections sort by recently changed (the default), name or most things', () => {
  const list = [{ name: 'b', updated_at: '2026-12-01', things: 5 }, { name: 'A', updated_at: '2026-12-03', things: 1 },
    { name: 'c', updated_at: '2026-12-02', things: 9 }]
  assert.deepEqual(sortCollections(list).map((c) => c.name), ['A', 'c', 'b'])
  assert.deepEqual(sortCollections(list, 'name').map((c) => c.name), ['A', 'b', 'c'])
  assert.deepEqual(sortCollections(list, 'things').map((c) => c.name), ['c', 'b', 'A'])
  assert.equal(sortWords(COLLECTION_SORTS, 'changed'), 'recently changed')
  assert.equal(sortWords(THING_SORTS, 'newest'), 'newest first')
  const things = [{ name: 'Vol 10', added_at: '1' }, { name: 'Vol 2', added_at: '2' }]
  assert.deepEqual(sortThings(things).map((t) => t.name), ['Vol 2', 'Vol 10'])
  assert.deepEqual(sortThings(things, 'name').map((t) => t.name), ['Vol 2', 'Vol 10'])   // numbers in order
})

test('search matches every word, in any order, ignoring case and accents', () => {
  assert.ok(matches('Pokémon Red', 'pokemon'))
  assert.ok(matches('Trigun vol 1', 'VOL trig'))
  assert.ok(!matches('Trigun vol 1', 'akira'))
  assert.ok(matches('Anything', '   '))
})

// ---- nesting ----

test('the Add menu loses "New collection inside" two deep', () => {
  assert.equal(MAX_DEPTH, 2)
  assert.deepEqual(addMenu(at('am')).map((m) => m.label), ['Add things to this collection', 'New collection inside'])
  assert.deepEqual(addMenu(at('manga')).map((m) => m.id), ['things', 'inside'])
  assert.deepEqual(addMenu(at('trigun')).map((m) => m.label), ['Add things to this collection'])
  assert.ok(!canHoldCollections(at('trigun')) && canHoldCollections(at('shelf')))
})

test('New collection\'s Inside offers nothing or a collection not already two deep, as a path', () => {
  assert.deepEqual(insideChoices(ALL).map((c) => c.label),
    ['Nothing (top level)', 'Anime and manga', 'Anime and manga › Manga', 'Anime and manga › Movies', 'Shelf'])
  assert.equal(insideChoices(ALL)[0].id, null)
  assert.equal(pathName(ALL, 'trigun'), 'Anime and manga › Manga › Trigun')
  assert.deepEqual(treeOrder(ALL).map((c) => c.id), ['am', 'manga', 'trigun', 'movies', 'shelf'])
})

test('Move never offers itself, what is inside it, or a place that would be too deep', () => {
  assert.deepEqual([...descendantsOf(ALL, 'am')].sort(), ['manga', 'movies', 'trigun'])
  assert.equal(heightOf(ALL, 'am'), 2)
  assert.equal(heightOf(ALL, 'manga'), 1)
  assert.equal(heightOf(ALL, 'shelf'), 0)
  // Anime and manga has two levels inside it: it can only stay at the top.
  assert.deepEqual(moveChoices(ALL, at('am')), [])
  // Manga (one level inside) can go to the top level or into another top-level collection, not under Movies.
  assert.deepEqual(moveChoices(ALL, at('manga')).map((c) => c.label), ['Top level', 'Shelf'])
  // Trigun can go anywhere not two deep, except where it already is.
  assert.deepEqual(moveChoices(ALL, at('trigun')).map((c) => c.label),
    ['Top level', 'Anime and manga', 'Anime and manga › Movies', 'Shelf'])
  // Shelf, at the top already, is not offered the top level.
  assert.deepEqual(moveChoices(ALL, at('shelf')).map((c) => c.label), ['Anime and manga', 'Anime and manga › Manga', 'Anime and manga › Movies'])
})

// ---- the tick list ----

test('a tick goes on the end (the cover order), a second tap takes it off, and max holds', () => {
  assert.deepEqual(toggleTick([], 'a'), ['a'])
  assert.deepEqual(toggleTick(['a'], 'b'), ['a', 'b'])
  assert.deepEqual(toggleTick(['a', 'b'], 'a'), ['b'])
  assert.deepEqual(toggleTick(['a', 'b', 'c'], 'd', 3), ['a', 'b', 'c'])
  assert.deepEqual(toggleTick(['a', 'b', 'c'], 'b', 3), ['a', 'c'])
})

test('the tick list searches, ticks with a real checkbox, shows 58 px thumbnails and locks things already in', () => {
  const t = template('components/ui/TickList.vue')
  assert.match(t, /type="search"/)
  assert.match(t, /type="checkbox"/)
  assert.match(t, /<Thumb\b/)                                  // Thumb is 58 px by default
  assert.match(t, /Already in this collection|lineFor/)
  const s = read('components/ui/TickList.vue')
  assert.match(s, /matches\(t\.name, query\.value\)/)
  assert.match(s, /toggleTick\(props\.modelValue, id, props\.max\)/)
  // The count is the sheet's action, drawn by the page.
  assert.match(read('components/NewCollectionSheet.vue'), /makeLabel\(picked\.length\)/)
  assert.match(read('views/CollectionView.vue'), /addLabel\(picked\.length\)/)
})

test('allItems reads every page up to the cap', async () => {
  const pages = [{ items: [{ id: 1 }, { id: 2 }], next: 'c1' }, { items: [{ id: 3 }], next: null }]
  const api = { listItems: async () => pages.shift() }
  assert.deepEqual(await allItems(api), { items: [{ id: 1 }, { id: 2 }, { id: 3 }], more: false })
  const many = { listItems: async () => ({ items: [{ id: 'x' }, { id: 'y' }], next: 'again' }) }
  const capped = await allItems(many, 3)
  assert.equal(capped.items.length, 3)
  assert.equal(capped.more, true)
})

// ---- the components, to the spec ----

test('the list top: title and lede or a stat row, a 44 px search and square filter button with its badge, one quiet line', () => {
  const t = template('components/ui/ListTop.vue')
  assert.match(t, /class="page-title"/)
  assert.match(t, /page-lede/)
  assert.match(t, /data-stat-row/)
  assert.match(t, /type="search"[\s\S]*?h-11 w-full rounded-\[14px\]/)
  assert.match(t, /data-filter-button[\s\S]*?h-11 w-11[^"]*rounded-\[14px\]/)
  assert.match(t, /v-if="filterCount"[^>]*bg-accent/)
  assert.match(t, /<p[^>]*text-\[13px\] text-muted[^>]*data-quiet-line/)
  assert.match(t, /font-semibold text-text">\{\{ quiet\.value \}\}/)
  assert.match(t, />Reset</)
  // A sheet under 1024 px; a panel under the button from 1024.
  assert.match(t, /<Sheet\b[^>]*open && !wide/)
  assert.match(t, /v-if="open && wide"/)
})

test('the tile: 4:5, radius 16, the overlay and its type, the tag, and every variant', () => {
  const t = template('components/ui/Tile.vue')
  const s = read('components/ui/Tile.vue')
  assert.match(t, /aspect-\[4\/5\][^"]*rounded-\[16px\]/)
  assert.match(s, /\.overlay \{ padding: 34px 12px 11px; background: linear-gradient\(to bottom, transparent, rgb\(var\(--pv-photo-scrim\) \/ 0\.78\)\)/)
  assert.match(t, /text-\[15px\] font-semibold/)
  assert.match(t, /text-\[12px\]/)
  assert.match(s, /\.photo-ink-soft \{ color: rgb\(var\(--pv-photo-ink\) \/ 0\.82\)/)
  assert.match(s, /\.photo-tag \{ background: rgb\(var\(--pv-photo-scrim\) \/ 0\.55\)/)
  assert.match(t, /photo-tag[^"]*h-6[^"]*text-\[11px\] font-semibold/)
  assert.match(s, /\.mosaic \{ grid-template-columns: 1\.4fr 1fr; grid-template-rows: 1fr 1fr; \}/)
  assert.match(t, /gap-\[3px\]/)
  assert.match(t, /i === 0 && !grid \? 'row-span-2'/)
  assert.match(t, /h-\[5px\]/)                                                   // the set's bar
  assert.match(s, /\.missing \{ border: 1\.5px dashed rgb\(var\(--faint\) \/ 0\.7\)/)
  assert.match(t, /font-display text-\[36px\][^"]*text-faint/)
  assert.match(t, /opacity-\[\.35\]/)                                           // the tint behind a loading photo
  assert.match(t, /break-words/)                                                // long names wrap, never cut
  assert.doesNotMatch(t, /truncate|line-clamp/)
  for (const v of ['missing', 'set', 'mosaic', 'photo', 'no-photo']) assert.match(s, new RegExp(`'${v}'`))
  assert.deepEqual(mosaicSlots([{ url: 'a' }]), [{ url: 'a' }, null, null])
})

test("a collection's tile is a 2 x 2 grid of four; a set's keeps three (changed 2026-12-04)", () => {
  const s = read('components/ui/Tile.vue')
  assert.match(s, /\.mosaic\.quad \{ grid-template-columns: 1fr 1fr; \}/)
  assert.match(s, /mosaicSlots\(props\.mosaic \?\? \[\], props\.grid \? 4 : 3\)/)
  assert.deepEqual(mosaicSlots([{ url: 'a' }, { url: 'b' }], 4), [{ url: 'a' }, { url: 'b' }, null, null])
  assert.equal(MAX_COVERS, 4)
  assert.match(template('views/CollectionsView.vue'), /<Tile :to="`\/collections\/\$\{c\.id\}`"[^>]*v-bind="collectionPicture\(c\)" grid \/>/)
  // A collection's page and the shared link draw their "Collections inside" through CollectionBody (CK3).
  assert.match(template('components/CollectionBody.vue'), /<Tile :to="childTo\(k\)"[^>]*v-bind="collectionPicture\(k\)" grid/)
  assert.match(template('views/CollectionView.vue'), /:child-to="\(k\) => `\/collections\/\$\{k\.id\}`"/)
  // CK3: an uploaded cover fills the tile in place of the mosaic; without one, the mosaic (or the no-photo tile).
  assert.deepEqual(collectionPicture({ cover_url: 'u', mosaic: [{ url: 'a' }] }), { src: 'u', mosaic: null })
  assert.deepEqual(collectionPicture({ cover_url: null, mosaic: [{ url: 'a' }] }), { src: null, mosaic: [{ url: 'a' }] })
  assert.deepEqual(collectionPicture({ mosaic: [] }), { src: null, mosaic: null })
  assert.doesNotMatch(template('views/SetsView.vue'), /<Tile[^>]* grid/)
})

test("the cover sheet: everything inside, each row saying where it is, up to four in the order picked (CK1)", () => {
  assert.equal(placeLine([['Manga', 'Trigun']], 'Anime and manga'), 'In Manga › Trigun')
  assert.equal(placeLine([[]], 'Anime and manga'), 'In Anime and manga')
  assert.equal(placeLine([[], ['Manga']], 'Anime and manga'), 'In Anime and manga, Manga')
  assert.equal(placeLine([], 'x'), '')
  const t = template('views/CollectionView.vue')
  assert.match(t, /<TickList v-model="coverPicks" :items="inside \?\? \[\]" :loading="insideLoading" :max="MAX_COVERS"[\s\S]*?:line="\(t\) => placeLine\(t\.places, c\?\.name\)"/)
  const s = read('views/CollectionView.vue')
  assert.match(s, /const things = \(await api\.collectionInside\(id\)\)\.things\s+if \(insideLoads\.isLatest\(ticket\) && c\.value\?\.id === id\) inside\.value = things/)
  assert.match(s, /coverPicks\.value = inside\.value\.filter\(\(t\) => t\.cover_rank\)\.sort\(\(a, b\) => a\.cover_rank - b\.cover_rank\)/)
  assert.doesNotMatch(s, /data\.value\.things\.filter\(\(t\) => t\.cover_rank\)/)
}) 

test('the tile grid: 2 columns with 10 px gaps, 5 with 16 px from 1024', () => {
  assert.match(template('components/ui/TileGrid.vue'), /grid-cols-2 gap-\[10px\][^"]*lg:grid-cols-5 lg:gap-4/)
})

test('the kit page shows every tile variant, the list top and the tick list', () => {
  const t = template('views/KitView.vue')
  for (const v of ['src="/favicon.svg"', ':mosaic="KIT_MOSAIC"', ':progress=', 'missing', '<ListTop', '<TickList']) assert.ok(t.includes(v), v)
})

// ---- the pages ----

test('U1: Collections is home, and each page\'s add button sits beside the title on a laptop, the floating + on a phone', () => {
  assert.match(template('views/CollectionsView.vue'), /<template #action>[\s\S]*?New collection/)
  assert.match(template('views/CollectionsView.vue'), /<FloatingAdd label="New collection"/)
  assert.match(template('views/CollectionView.vue'), /<template #action>[\s\S]*?Add<Icon name="chevron-down"/)
  assert.match(template('views/CollectionView.vue'), /<FloatingAdd v-if="data" label="Add to this collection"/)
  // The labelled button is for a laptop: the list top hides it under 1024 px.
  assert.match(template('components/ui/ListTop.vue'), /<div v-if="\$slots\.action" class="hidden [^"]*lg:block"/)
  const router = read('router.js')
  assert.match(router, /path: '\/', name: 'collections'/)
  assert.match(router, /path: '\/collections', redirect: '\/'/)
  assert.match(router, /path: '\/items', name: 'items'/)
  assert.match(router, /path: '\/collections\/:id'/)
  assert.match(router, /path: '\/s\/:token\/:cid\?'[^\n]*meta: \{ public: true, bare: true \}/)
})

test('a collection page: back row, stat row, search by name, More\'s five, and delete starts on Cancel', () => {
  const t = template('views/CollectionView.vue')
  const s = read('views/CollectionView.vue')
  assert.match(t, /<BackRow :name="backName" :to="backTo">/)
  assert.match(read('components/BackRow.vue'), /data-back-row/)
  assert.match(t, /:stats="statRow\(c\)"/)
  assert.match(t, /:search-label="`Search \$\{c\.name\}`"/)
  for (const m of ['Rename', 'Change the cover photos', 'Move', 'Share by link', 'Delete']) assert.match(s, new RegExp(`label: '${m}'`))
  assert.match(t, /<ConfirmSheet[^>]*:message="deleteMessage\(c\)"[^>]*danger/)
  // Things shown loose: no grouping by set and no missing pieces.
  assert.doesNotMatch(t, /missing|by set/i)
  assert.match(t, /TabIcon :name="m\.icon" badge/)
})

test('the share page: the front door\'s bar, and the same words for any link that doesn\'t work', () => {
  const t = template('views/SharedCollectionView.vue')
  assert.match(t, /<Wordmark\b/)
  assert.match(t, /<Button v-else to="\/login"[^>]*>Log in</)
  assert.match(t, /This link doesn't work any more/)
  for (const field of ['price', 'location', 'notes', 'giver', 'occasion']) assert.doesNotMatch(t, new RegExp(field))
})

// ---- review fixes (S14a, code review high) ----

test('review 2: both tick lists say when only the newest 1,000 things are shown, and promise nothing else', () => {
  assert.equal(moreThings(), "Showing your newest 1,000 things; older ones can't be picked here yet.")
  for (const f of ['components/NewCollectionSheet.vue', 'views/CollectionView.vue']) {
    assert.match(template(f), /<p v-if="(more|myThingsMore)"[^>]*data-more-things>\{\{ moreThings\(\) \}\}<\/p>/, f)
    assert.doesNotMatch(read(f), /from the collection's page/, f)
  }
  assert.match(read('views/CollectionView.vue'), /myThingsMore\.value = page\.more/)
})

test("review 5 (U1): the phone's bar keeps the 19 px wordmark at every width, and the old crowded top bar is gone", () => {
  const css = read('style.css')
  assert.doesNotMatch(css, /\.topbar|\.brand\b|data-nav|\.nav \.btn|\.fab\b/)
  const w = template('components/Wordmark.vue')
  assert.match(read('components/Wordmark.vue'), /bar: 'text-\[19px\]'/)
  assert.match(w, /<span class="font-display font-semibold/)
  assert.match(template('components/AppHeader.vue'), /<Wordmark to="\/" size="bar"/)
})

test('review 7: a shared page refetches its photos once a batch, when the ones shown are a minute old', () => {
  assert.equal(photosStale(0, REFRESH_GAP_MS - 1), false)
  assert.equal(photosStale(0, REFRESH_GAP_MS), true)
  assert.equal(photosStale(1000, 1000 + 11 * 60_000), true)           // past the ten minutes the URLs last
  const t = template('views/SharedCollectionView.vue')
  assert.equal((t.match(/@photo-error="refreshPhotos"/g) ?? []).length, 1)            // CK3: CollectionBody passes its tiles' up
  assert.equal((template('components/CollectionBody.vue').match(/@photo-error="emit\('photo-error'\)"/g) ?? []).length, 4)
  const s = read('views/SharedCollectionView.vue')
  assert.match(s, /if \(refreshing \|\| !shared\.value \|\| !photosStale\(loadedAt\)\) return/)
  assert.match(s, /finally \{\s*loadedAt = Date\.now\(\)/)                // a failed refetch still waits a minute
  const tile = read('components/ui/Tile.vue')
  assert.match(tile, /defineEmits\(\['photo-error'\]\)/)
  assert.match(tile, /@error="failed = true; emit\('photo-error'\)"/)
  assert.match(tile, /@error="broken\[i\] = true; emit\('photo-error'\)"/)
})

test("review 8: a tile's failed mosaic slots get a fresh try when its mosaic changes", () => {
  // V4a: and the slots whose cutout failed (brokenCut), the same way.
  assert.match(read('components/ui/Tile.vue'), /watch\(\(\) => props\.mosaic, \(\) => \{ for \(const b of \[broken, brokenCut\]\) for \(const k of Object\.keys\(b\)\) delete b\[k\] \}\)/)
})

test('review 9: Move never shows the last choices while the new ones load', () => {
  const s = read('views/CollectionView.vue')
  const move = s.slice(s.indexOf("} else if (id === 'move') {"), s.indexOf("} else if (id === 'share')"))
  assert.ok(move.indexOf('moveTo.value = []') < move.indexOf('await api.listCollections'))
  assert.ok(move.indexOf('moveTarget.value = null') < move.indexOf('await api.listCollections'))
  // A failed load shows the error, not "nowhere else it can go", and no empty picker.
  assert.match(template('views/CollectionView.vue'), /v-else-if="!moveTo\.length && !sheetError"/)
  assert.match(template('views/CollectionView.vue'), /<label v-else-if="moveTo\.length"/)
})

test("review 10: signed in, the shared page's bar opens Provenance instead of Log in", () => {
  const t = template('views/SharedCollectionView.vue')
  assert.match(t, /<Button v-if="auth\.user" to="\/"[^>]*>Open Provenance<\/Button>\s*<Button v-else to="\/login"/)
  assert.match(read('views/SharedCollectionView.vue'), /import \{ auth \} from '\.\.\/lib\/auth'/)
})

test('V4: the cover band shows the uploaded photo, else the cover things side by side (up to four, those with a picture), else the tint', () => {
  assert.deepEqual(coverBand({ cover_url: 'u', mosaic: [{ url: 'x' }] }), { kind: 'photo', url: 'u' })
  const mosaic = [{ item_id: 'a', url: 'a.jpg' }, { item_id: 'b', url: null }, { item_id: 'c', cutout_url: 'c.webp' }, { item_id: 'd', url: 'd' },
    { item_id: 'e', url: 'e' }, { item_id: 'f', url: 'f' }]
  const band = coverBand({ mosaic })
  assert.equal(band.kind, 'things')
  assert.deepEqual(band.things.map((t) => t.item_id), ['a', 'c', 'd', 'e'], 'a thing with no picture is left out, four at most')
  assert.deepEqual(coverBand({ mosaic: [{ item_id: 'z', url: null }] }), { kind: 'tint' })
  assert.deepEqual(coverBand({}), { kind: 'tint' })
  assert.deepEqual(coverBand(null), { kind: 'tint' })
})

test('V4: the cover band is under the back row, radius 22, 150 px on a phone and 220 on a laptop, and is the target of the collection grow', () => {
  const band = read('components', 'CoverBand.vue')
  assert.match(band, /\.band \{[^}]*height: 150px;[^}]*border-radius: 22px;/)
  assert.match(band, /@media \(min-width: 1024px\) \{ \.band \{ height: 220px; \} \}/)
  assert.match(band, /\.things \{[^}]*gap: 3px;/)
  assert.match(band, /data-grow-target="collection"/)
  assert.match(band, /object-contain/)
  const t = read('views', 'CollectionView.vue')
  assert.ok(t.indexOf('<BackRow') < t.indexOf('<CoverBand') && t.indexOf('<CoverBand') < t.indexOf('<CollectionBody'))
})
