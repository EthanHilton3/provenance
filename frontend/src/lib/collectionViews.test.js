// CK3: a collection's views (the Show switch, Arrange by and Order, kept per collection on the device), the uploaded
// cover, and the shared link laid out like a collection's page (VISUAL_DIRECTION section 7 "A collection", changed
// 2026-12-04). The decisions are tested in lib/collections.js; the pages' wiring is read from their source.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  ARRANGES, COVER_ACCEPT, COVER_WAYS, DEFAULT_VIEW, ORDERS, SHOWS, arrangeInside, foldScope, latestOnly, orderThings, placeName,
  readView, recency, sharedTo, viewKey, viewQuiet, writeView,
} from './collections.js'
import { createApi } from './api.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const template = (f) => read(f).split(/<script/)[0].replace(/<!--[\s\S]*?-->/g, '')

function memoryStore() {
  const m = new Map()
  return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), m }
}

// Anime and manga: a poster in it, Trigun Deluxe 1 in Manga › Trigun, Akira in Manga, a Hobbit in Books.
const INSIDE = [
  { id: 'p', name: 'Poster', category: 'Posters', added_at: '2026-12-01T10:00:00Z', places: [[]] },
  { id: 't1', name: 'Trigun Deluxe 1', category: 'Manga', added_at: '2026-12-03T10:00:00Z', places: [['Manga', 'Trigun']] },
  { id: 't10', name: 'Trigun Maximum Deluxe 10', category: 'Manga', added_at: '2026-12-02T10:00:00Z', places: [['Manga', 'Trigun']] },
  { id: 't2', name: 'Trigun Maximum Deluxe 2', category: 'Manga', added_at: '2026-12-04T10:00:00Z', places: [['Manga', 'Trigun'], ['Manga']] },
  { id: 'a', name: 'Akira 1', category: 'Manga', added_at: '2026-11-30T10:00:00Z', places: [['Manga']] },
  { id: 'h', name: 'The Hobbit', category: 'Books', added_at: '2026-12-05T10:00:00Z', places: [['Books']] },
]
const names = (list) => list.map((t) => t.name)

test('the Show switch, Arrange by and Order offer the spec\'s words', () => {
  assert.deepEqual(SHOWS.map((o) => o.label), ['By collection', 'Everything inside'])
  assert.deepEqual(ARRANGES.map((o) => o.label), ['Collection', 'Category', 'Item'])
  assert.deepEqual(ORDERS.map((o) => o.label), ['A to Z', 'Z to A', 'Newest', 'Oldest'])
  assert.deepEqual({ ...DEFAULT_VIEW }, { show: 'collection', arrange: 'collection', order: 'newest' })
})

test('Order: A to Z and Z to A by name (numbers in number order), Newest and Oldest by when it went in', () => {
  const trigun = INSIDE.filter((t) => t.id.startsWith('t'))
  assert.deepEqual(names(orderThings(trigun, 'az')), ['Trigun Deluxe 1', 'Trigun Maximum Deluxe 2', 'Trigun Maximum Deluxe 10'])
  assert.deepEqual(names(orderThings(trigun, 'za')), ['Trigun Maximum Deluxe 10', 'Trigun Maximum Deluxe 2', 'Trigun Deluxe 1'])
  assert.deepEqual(names(orderThings(trigun, 'newest')), ['Trigun Maximum Deluxe 2', 'Trigun Deluxe 1', 'Trigun Maximum Deluxe 10'])
  assert.deepEqual(names(orderThings(trigun, 'oldest')), ['Trigun Maximum Deluxe 10', 'Trigun Deluxe 1', 'Trigun Maximum Deluxe 2'])
  assert.deepEqual(names(orderThings(trigun, 'nonsense')), names(orderThings(trigun, 'newest')))
})

test('Arrange by Collection groups each thing once, under its first place (this collection itself by its name)', () => {
  const groups = arrangeInside(INSIDE, { arrange: 'collection', order: 'az', selfName: 'Anime and manga' })
  assert.deepEqual(groups.map((g) => g.name), ['Anime and manga', 'Books', 'Manga', 'Manga › Trigun'])
  assert.deepEqual(names(groups.find((g) => g.name === 'Manga › Trigun').items),
    ['Trigun Deluxe 1', 'Trigun Maximum Deluxe 2', 'Trigun Maximum Deluxe 10'])
  assert.equal(groups.flatMap((g) => g.items).length, INSIDE.length)           // every thing once, even in two places
  assert.deepEqual(arrangeInside(INSIDE, { arrange: 'collection', order: 'za', selfName: 'Anime and manga' }).map((g) => g.name),
    ['Manga › Trigun', 'Manga', 'Books', 'Anime and manga'])
  // Newest: the group with the newest thing first; Oldest: the group with the oldest thing first.
  assert.deepEqual(arrangeInside(INSIDE, { arrange: 'collection', order: 'newest', selfName: 'Anime and manga' }).map((g) => g.name),
    ['Books', 'Manga › Trigun', 'Anime and manga', 'Manga'])
  assert.deepEqual(arrangeInside(INSIDE, { arrange: 'collection', order: 'oldest', selfName: 'Anime and manga' }).map((g) => g.name),
    ['Manga', 'Anime and manga', 'Manga › Trigun', 'Books'])
})

test('Arrange by Category groups by the category\'s name; Item is one list with no heading', () => {
  const byCat = arrangeInside(INSIDE, { arrange: 'category', order: 'az' })
  assert.deepEqual(byCat.map((g) => [g.name, g.items.length]), [['Books', 1], ['Manga', 4], ['Posters', 1]])
  assert.equal(byCat[0].items[0].name, 'The Hobbit')                           // a book, not a children's book
  const named = arrangeInside(INSIDE, { arrange: 'category', order: 'az', categoryOf: (t) => (t.id === 'p' ? null : 'X') })
  assert.deepEqual(named.map((g) => g.name), ['No category', 'X'])
  const one = arrangeInside(INSIDE, { arrange: 'item', order: 'za' })
  assert.equal(one.length, 1)
  assert.equal(one[0].id, null)
  assert.deepEqual(names(one[0].items).slice(0, 2), ['Trigun Maximum Deluxe 10', 'Trigun Maximum Deluxe 2'])
})

test('a tile\'s tag says where the thing is, from the collection being looked at', () => {
  assert.equal(placeName([['Manga', 'Trigun'], ['Manga']], 'Anime and manga'), 'Manga › Trigun')
  assert.equal(placeName([[]], 'Anime and manga'), 'Anime and manga')
  assert.equal(placeName(undefined, 'Shelf'), 'Shelf')
})

test('the view is kept per collection on the device, each choice checked', () => {
  const store = memoryStore()
  assert.deepEqual(readView(viewKey('c1'), store), { ...DEFAULT_VIEW })
  writeView(viewKey('c1'), { show: 'inside', arrange: 'category', order: 'za', extra: 1 }, store)
  assert.deepEqual(readView(viewKey('c1'), store), { show: 'inside', arrange: 'category', order: 'za' })
  assert.deepEqual(readView(viewKey('c2'), store), { ...DEFAULT_VIEW })        // another collection keeps its own
  store.setItem(viewKey('c3'), JSON.stringify({ show: 'sideways', arrange: 'item', order: 42 }))
  assert.deepEqual(readView(viewKey('c3'), store), { show: 'collection', arrange: 'item', order: 'newest' })
  store.setItem(viewKey('c4'), 'not json')
  assert.deepEqual(readView(viewKey('c4'), store), { ...DEFAULT_VIEW })
  assert.equal(foldScope(viewKey('c1'), 'category'), 'provenance.collection-view.c1.category')
})

test('the quiet line says the order, and the arrangement in Everything inside', () => {
  assert.deepEqual(viewQuiet({ show: 'collection', arrange: 'item', order: 'newest' }), { lead: 'Sorted by', value: 'newest first' })
  assert.deepEqual(viewQuiet({ show: 'inside', arrange: 'category', order: 'az' }), { lead: 'Arranged by', value: 'category · A to Z' })
  assert.deepEqual(viewQuiet({ show: 'inside', arrange: 'collection', order: 'oldest' }), { lead: 'Arranged by', value: 'collection · oldest first' })
})

test('CollectionBody: the Show switch under the stat row, Arrange by only for Everything inside, Order, folds and tags', () => {
  const t = template('components/CollectionBody.vue')
  const s = read('components/CollectionBody.vue')
  assert.match(t, /<template #after-stats>\s*<Segmented v-model="view\.show" :options="SHOWS"/)
  assert.match(t, /<div v-if="view\.show === 'inside'" class="form-row">\s*<span[^>]*>Arrange by<\/span>\s*<Segmented v-model="view\.arrange" :options="ARRANGES"/)
  assert.match(t, /<span[^>]*>Order<\/span>\s*<Segmented v-model="view\.order" :options="ORDERS"/)
  assert.match(t, /:quiet="viewQuiet\(view\)"/)
  // By collection: Collections inside, then its own things, ordered.
  assert.ok(t.indexOf('Collections inside') < t.indexOf('>Things<'))
  assert.match(s, /orderThings\(props\.things\.filter/)
  // Everything inside: one grid (Item) with tags, or groups with 48 px foldable headings, Fold all and Open all.
  // Section 7: every tile in Everything inside is tagged with its collection, under every arrangement (review 3).
  assert.equal(t.match(/:tag="placeName\(t\.places, title\)"/g).length, 2)
  assert.doesNotMatch(t, /:tag="view\.arrange/)
  assert.match(t, /class="group-head" :aria-expanded="!folded\.has\(g\.id\)"/)
  assert.match(s, /\.group-head \{[^}]*min-height: 48px/)
  assert.match(s, /\.chev\.open \{ transform: rotate\(90deg\); \}/)
  assert.match(t, /<Thumb v-for="t in g\.items\.slice\(0, 3\)"[^>]*:size="30"/)
  assert.match(t, /data-fold-all[^>]*>Fold all<\/button>[\s\S]*data-open-all[^>]*>Open all<\/button>/)
  // Kept per collection: read when the collection changes, written when a choice does; folds per arrangement too.
  assert.match(s, /const view = reactive\(readView\(props\.storeKey\)\)/)
  assert.match(s, /watch\(\(\) => \(\{ \.\.\.view \}\), \(v\) => writeView\(props\.storeKey, v\)/)
  assert.match(s, /foldScope\(props\.storeKey, view\.arrange\)/)
  // Reset puts Arrange by and Order back; sort only, so the filter button never shows a count.
  assert.match(s, /function resetView\(\) \{\s*view\.arrange = DEFAULT_VIEW\.arrange\s*view\.order = DEFAULT_VIEW\.order/)
  assert.doesNotMatch(t, /filter-count/)
})

test('a collection\'s page uses CollectionBody, keeps its view by its id and reads Everything inside when it is shown', () => {
  const t = template('views/CollectionView.vue')
  const s = read('views/CollectionView.vue')
  assert.match(t, /<CollectionBody v-else-if="data"[^>]*:store-key="viewKey\(c\.id\)"/)
  assert.match(t, /:inside="inside" :inside-loading="insideLoading" :inside-error="insideError" @need-inside="loadInside"/)
  assert.match(t, /:thing-to="\(t\) => `\/items\/\$\{t\.id\}`"/)
  assert.match(s, /data\.value = remember\(`collection:\$\{id\}`, out\)\s+inside\.value = null/)                // fresh after any change
})

test('the cover sheet: Upload a photo · Choose things; upload, replace and remove', () => {
  assert.deepEqual(COVER_WAYS.map((w) => w.label), ['Upload a photo', 'Choose things'])
  assert.equal(COVER_ACCEPT, 'image/jpeg,image/png,image/heic,image/heif')
  const t = template('views/CollectionView.vue')
  const s = read('views/CollectionView.vue')
  assert.match(t, /<Segmented v-model="coverWay" :options="COVER_WAYS"/)
  assert.match(t, /<input class="sr-only" type="file" :accept="COVER_ACCEPT"[^>]*@change="pickCover"/)
  assert.match(t, /<Tile :name="c\.name" :meta="collectionMeta\(c\)" :src="coverPreview \|\| c\.cover_url" \/>/)
  assert.match(t, /:disabled="!coverFile" data-use-photo @click="uploadCover">Use this photo</)
  assert.match(t, /<Button v-if="c\?\.has_cover && !coverFile" variant="danger-quiet"[^>]*>Remove the photo</)
  assert.match(t, /<Message v-if="c\?\.has_cover" tone="info"[^>]*>Your uploaded photo shows while it is set\. Remove it to show these\.</)
  assert.match(s, /coverWay\.value = c\.value\.has_cover \? 'photo' : 'things'/)
  assert.match(s, /await api\.uploadCollectionCover\(c\.value\.id, coverFile\.value\)/)
  assert.match(s, /await api\.removeCollectionCover\(c\.value\.id\)/)
  assert.match(s, /URL\.revokeObjectURL\(coverPreview\.value\)/)
})

test('the API: the cover upload and removal, and a collection inside a shared link', async () => {
  const seen = []
  const fetchFn = async (url, init) => { seen.push([init.method, url]); return { ok: true, status: 204, json: async () => null } }
  const api = createApi({ fetch: fetchFn, getToken: async () => null })
  await api.removeCollectionCover('c1')
  await api.getSharedCollection('TOKEN')
  await api.getSharedCollection('TOKEN', 'kid')
  assert.deepEqual(seen, [['DELETE', '/api/collections/c1/cover-photo'], ['GET', '/api/shared/TOKEN'], ['GET', '/api/shared/TOKEN/kid']])
  assert.match(read('lib/api.js'), /uploadCollectionCover: \(id, file, onProgress\) => upload\(`\/collections\/\$\{enc\(id\)\}\/cover-photo`, file, onProgress\)/)
})

test('the shared link: laid out like a collection, collections inside open inside it, a back row to the parent', () => {
  assert.equal(sharedTo('TOK', 'kid', 'root'), '/s/TOK/kid')
  assert.equal(sharedTo('TOK', 'root', 'root'), '/s/TOK')                   // the shared collection itself
  assert.equal(sharedTo('TOK'), '/s/TOK')
  const t = template('views/SharedCollectionView.vue')
  const s = read('views/SharedCollectionView.vue')
  assert.match(t, />Shared by link · read only</)
  assert.match(t, /<CollectionBody :key="shared\.collection\.id"[^>]*:stats="statRow\(shared\.collection\)"/)
  assert.match(t, /:child-to="\(k\) => sharedTo\(token, k\.id, shared\.root_id\)"/)
  assert.match(t, /:inside="shared\.inside"/)
  assert.doesNotMatch(t, /:thing-to=/)                                       // a shared thing opens nothing
  assert.match(t, /<div v-if="parent"[^>]*data-back-row>\s*<RouterLink :to="sharedTo\(token, parent\.id, shared\.root_id\)"/)
  assert.ok(t.indexOf('data-back-row') < t.indexOf('Shared by link · read only'))
  assert.match(s, /const parent = computed\(\(\) => shared\.value\?\.path\?\.at\(-1\) \?\? null\)/)
  assert.match(s, /watch\(\(\) => \[props\.token, props\.cid\], load, \{ immediate: true \}\)/)
  assert.match(s, /api\.getSharedCollection\(props\.token, props\.cid \|\| null\)/)
  // A collection outside the link is the backend's 404: the same words as a wrong link.
  assert.match(s, /if \(e\.status === 404\) gone\.value = true/)
  for (const field of ['price', 'location', 'notes', 'giver', 'occasion']) assert.doesNotMatch(t, new RegExp(field))
})

// CK3's review ---------------------------------------------------------------------------------------------------------

test('review 1: the shared page orders Newest and Oldest by the rank it is given, never a date', () => {
  const shared = [
    { id: 'x', name: 'Akira 1', newest_rank: 3 },
    { id: 'y', name: 'Trigun 1', newest_rank: 1 },
    { id: 'z', name: 'Trigun 2', newest_rank: 2 },
  ]
  assert.deepEqual(names(orderThings(shared, 'newest')), ['Trigun 1', 'Trigun 2', 'Akira 1'])
  assert.deepEqual(names(orderThings(shared, 'oldest')), ['Akira 1', 'Trigun 2', 'Trigun 1'])
  assert.ok(recency({ newest_rank: 1 }) > recency({ newest_rank: 2 }))
  assert.equal(recency({ added_at: '2026-12-01T00:00:00Z' }), Date.parse('2026-12-01T00:00:00Z'))   // the owner's page
  assert.equal(recency({}), -Infinity)
  // Grouped too: the group holding rank 1 is newest.
  const groups = arrangeInside(shared.map((t) => ({ ...t, places: [[t.name.split(' ')[0]]] })),
    { arrange: 'collection', order: 'newest', selfName: 'Shelf' })
  assert.deepEqual(groups.map((g) => g.name), ['Trigun', 'Akira'])
})

test('review 6: a collection\'s own things and a child of the same name stay two groups', () => {
  const things = [
    { id: 'own', name: 'Poster', added_at: '2026-12-01T00:00:00Z', places: [[]] },
    { id: 'kid', name: 'Cartridge', added_at: '2026-12-02T00:00:00Z', places: [['Zelda']] },
    { id: 'deep', name: 'Guide', added_at: '2026-12-03T00:00:00Z', places: [['Zelda', 'Zelda']] },
  ]
  const groups = arrangeInside(things, { arrange: 'collection', order: 'az', selfName: 'Zelda' })
  assert.equal(groups.length, 3)
  assert.deepEqual(groups.map((g) => g.items.map((t) => t.id)).sort(), [['deep'], ['kid'], ['own']])
  assert.equal(new Set(groups.map((g) => g.id)).size, 3)                     // fold keys are distinct too
  // By category: keyed by the category's id, so two categories with one name don't merge.
  const byCat = arrangeInside([
    { id: 'a', name: 'A', category_id: 'c1', category: 'Games', places: [[]] },
    { id: 'b', name: 'B', category_id: 'c2', category: 'Games', places: [[]] },
  ], { arrange: 'category', order: 'az' })
  assert.equal(byCat.length, 2)
  assert.deepEqual(byCat.map((g) => g.name), ['Games', 'Games'])
})

test('review 7: group ids come from the group\'s place in the list, so names that differ only by accents never collide', () => {
  const s = read('components/CollectionBody.vue')
  const t = template('components/CollectionBody.vue')
  assert.match(t, /v-for="\(g, i\) in groups"/)
  assert.match(s, /const gid = \(i\) => `\$\{uid\}-g-\$\{i\}`/)
  assert.doesNotMatch(t, /gid\(g\./)
  const groups = arrangeInside([
    { id: '1', name: 'A', places: [['Pokémon']] },
    { id: '2', name: 'B', places: [['Pokémón']] },
  ], { arrange: 'collection', order: 'az', selfName: 'Games' })
  assert.equal(groups.length, 2)
  const ids = groups.map((_, i) => `u-g-${i}`)
  assert.equal(new Set(ids).size, 2)
})

test('review 3: the tag is one line at 24 px, cut with an ellipsis, the whole path in its title', () => {
  const t = template('components/ui/Tile.vue')
  const s = read('components/ui/Tile.vue')
  assert.match(t, /<span v-if="tag" class="photo-tag[^"]*\bh-6\b[^"]*max-w-\[calc\(100%-16px\)\][^"]*text-\[11px\] font-semibold" :title="tag"/)
  assert.match(t, /<span class="one-line">\{\{ tag \}\}<\/span>/)
  assert.match(s, /\.one-line \{ min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; \}/)
})

test('reviews 4 and 5: only the latest of two overlapping loads is used, whatever order they answer in', async () => {
  const loads = latestOnly()
  let shown = null
  let loading = true
  const answers = {}
  const fetchOne = (name) => new Promise((resolve) => { answers[name] = resolve })
  async function load(name) {
    const ticket = loads.next()
    loading = true
    const out = await fetchOne(name)
    if (!loads.isLatest(ticket)) return
    shown = out
    loading = false
  }
  const first = load('Manga')
  const second = load('Trigun')
  answers.Trigun('Trigun')                                                   // the later one answers first
  await second
  assert.equal(shown, 'Trigun')
  assert.equal(loading, false)
  answers.Manga('Manga')                                                     // the stale one answers after
  await first
  assert.equal(shown, 'Trigun')
  assert.equal(loading, false)
  // Both pages use it: the shared page's load and refresh, the owner's Everything inside.
  const shared = read('views/SharedCollectionView.vue')
  assert.match(shared, /const loads = latestOnly\(\)/)
  assert.match(shared, /const out = await api\.getSharedCollection\(props\.token, props\.cid \|\| null\)\s*if \(!loads\.isLatest\(ticket\)\) return\s*shared\.value = out/)
  assert.match(shared, /if \(!loads\.isLatest\(ticket\)\) return\s*if \(e\.status === 404\)/)
  assert.match(shared, /finally \{\s*if \(loads\.isLatest\(ticket\)\) loading\.value = false/)
  assert.match(shared, /if \(loads\.isLatest\(ticket\) && fresh\.collection\.id === shared\.value\?\.collection\.id\) shared\.value = fresh/)
  const own = read('views/CollectionView.vue')
  assert.match(own, /const insideLoads = latestOnly\(\)/)
  assert.match(own, /if \(insideLoads\.isLatest\(ticket\) && c\.value\?\.id === id\) inside\.value = things/)
  assert.match(own, /if \(insideLoads\.isLatest\(ticket\)\) insideError\.value = e\.message/)
  assert.match(own, /finally \{\s*if \(insideLoads\.isLatest\(ticket\)\) insideLoading\.value = false/)
})
