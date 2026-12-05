// CK3: a collection's views (the Show switch, Arrange by and Order, kept per collection on the device), the uploaded
// cover, and the shared link laid out like a collection's page (VISUAL_DIRECTION section 7 "A collection", changed
// 2026-12-04). The decisions are tested in lib/collections.js; the pages' wiring is read from their source.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  ARRANGES, COVER_ACCEPT, COVER_WAYS, DEFAULT_VIEW, ORDERS, SHOWS, arrangeInside, foldScope, orderThings, placeName, readView,
  sharedTo, viewKey, viewQuiet, writeView,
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
  assert.match(t, /:tag="placeName\(t\.places, title\)"/)
  assert.match(t, /:tag="view\.arrange === 'collection' \? '' : placeName\(t\.places, title\)"/)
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
  assert.match(s, /data\.value = out\s+inside\.value = null/)                // fresh after any change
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
