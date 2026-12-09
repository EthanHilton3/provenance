// S15b: a set's page, "Fill this piece", and the item page's In sets and In collections (lib/sets.js), plus the pages and
// components built to docs/VISUAL_DIRECTION.md section 7 ("A set", "The item page" parts 7 and 8) and section 6.2 (the
// missing-piece tile), read from their source.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  CELL_STATES, FILL_TITLE, SET_QUIET, boxLine, cellName, chipParts, chipWords, collectionsLine, collectionsToAdd, deleteSetMessage,
  TAKE_OUT, fillLabel, fillLine, filterPieces, missingLabel, missingPieces, moreSets, noPieces, numberWords, pieceTiles,
  removeSetMessage, setCount, setMenu, setStats, stripLabel, takeOutMessage, takeOutTitle, thingTileMeta,
  REMOVE_FROM_COLLECTION, REMOVE_FROM_SAYS, removeFromTitle,
} from './sets.js'
import { createApi } from './api.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const template = (f) => read(f).split(/<script|<style/)[0].replace(/<!--[\s\S]*?-->/g, '')
const backend = (f) => readFileSync(join(src, '..', '..', 'backend', 'app', f), 'utf8')

const thing = (id, name = id) => ({ id, name, category_id: 'c', photo_url: null })
const have = (position, t, over = {}) => ({ position, name: `Piece ${position}`, state: 'have', filled: false, thing: t, ...over })
const miss = (position, name = `Volume ${position}`) => ({ position, name, state: 'missing', filled: false, thing: null })
// The Trigun shape: 1 missing, 2 to 4 held, 5 and 6 missing, 7 held.
const TRIGUN = [miss(1), have(2, thing('v2', 'Trigun, Volume 2')), have(3, thing('v3', 'Trigun, Volume 3')), have(4, thing('v4', 'Trigun, Volume 4')),
  miss(5), miss(6), have(7, thing('v7', 'Trigun, Volume 7'))]

// ---- The stat row, More, the words ----

test('the stat row is Have, Still need, Done', () => {
  assert.deepEqual(setStats({ have: 3, need: 2, done: 60 }), [
    { label: 'Have', value: 3 }, { label: 'Still need', value: 2 }, { label: 'Done', value: '60%' }])
  assert.deepEqual(setStats({}).map((s) => s.value), [0, 0, '0%'])
})

test('More: Rename and Delete (last, danger) for my own set; only Remove from my sets for a ready-made one', () => {
  const mine = setMenu({ mine: true })
  assert.deepEqual(mine.map((m) => m.id), ['rename', 'delete'])
  assert.equal(mine.at(-1).danger, true)
  assert.deepEqual(setMenu({ mine: false }).map((m) => [m.id, m.label]), [['remove', 'Remove from my sets']])
  assert.deepEqual(setMenu(null).map((m) => m.id), ['remove'])
})

test('Delete says the pieces go and the things are kept; Remove says it comes back from the catalog', () => {
  assert.match(deleteSetMessage({ total: 13 }), /13 pieces.*things you filled it with are kept/)
  assert.match(deleteSetMessage({ total: 1 }), /1 piece\b/)
  assert.match(removeSetMessage, /leaves your Sets tab/)
  assert.match(removeSetMessage, /add it again/)
})

test('the quiet line says In number order', () => {
  assert.equal(SET_QUIET.value, 'In number order')
})

// ---- Search this set ----

test('Search this set matches a piece name, the name of the thing in it, or its number', () => {
  const nums = (q) => filterPieces(TRIGUN, q).map((p) => p.position)
  assert.deepEqual(nums(''), [1, 2, 3, 4, 5, 6, 7])
  assert.deepEqual(nums('volume 7'), [7])                  // a piece name and a thing name both match "volume 7"
  assert.deepEqual(nums('trigun'), [2, 3, 4, 7])           // only the things' names say Trigun
  assert.deepEqual(nums('#5'), [5])
  assert.deepEqual(nums('6'), [6])
  assert.deepEqual(nums('zzz'), [])
  assert.match(noPieces('  zzz '), /No piece called “zzz”/)
})

// ---- The tiles: missing pieces in their place ----

test('tiles are in number order, my things as item tiles and the missing pieces as missing tiles in their place', () => {
  const tiles = pieceTiles(TRIGUN)
  assert.deepEqual(tiles.map((t) => [t.kind, t.kind === 'missing' ? t.position : t.thing.id]), [
    ['missing', 1], ['thing', 'v2'], ['thing', 'v3'], ['thing', 'v4'], ['missing', 5], ['missing', 6], ['thing', 'v7']])
  assert.equal(tiles[0].name, 'Volume 1')
  assert.deepEqual(tiles.filter((t) => t.kind === 'thing').map(thingTileMeta), ['#2', '#3', '#4', '#7'])
})

test('a box that holds several pieces is one tile, where its first piece is, with all its numbers', () => {
  const box = thing('box', 'Ghibli box')
  const pieces = [miss(1), miss(2), miss(3), have(4, box), have(5, box), have(6, box), have(7, box), miss(8), miss(9)]
  const tiles = pieceTiles(pieces)
  assert.equal(tiles.length, 6)                                                  // 3 missing, the box once, 2 missing
  assert.equal(tiles[3].kind, 'thing')
  assert.deepEqual(tiles[3].positions, [4, 5, 6, 7])
  assert.equal(thingTileMeta(tiles[3]), '#4 to #7')
  assert.deepEqual(tiles.map((t) => t.kind), ['missing', 'missing', 'missing', 'thing', 'missing', 'missing'])
})

test('Search this set filters the tiles and keeps them in number order', () => {
  assert.deepEqual(pieceTiles(filterPieces(TRIGUN, 'volume')).length, 7)
  assert.deepEqual(pieceTiles(filterPieces(TRIGUN, 'trigun')).map((t) => t.thing.id), ['v2', 'v3', 'v4', 'v7'])
})

test('a missing tile is named with its number, its name and that it opens Fill this piece', () => {
  const t = pieceTiles(TRIGUN)[0]
  assert.equal(missingLabel(t), 'Piece 1, Volume 1, missing. Fill this piece')
})

test('the pieces a thing could fill are the ones nothing holds, by number', () => {
  assert.deepEqual(missingPieces([...TRIGUN].reverse()).map((p) => p.position), [1, 5, 6])
})

test('"In your collections" lists the names, and says nothing when there are none', () => {
  assert.equal(collectionsLine([{ name: 'Trigun' }]), 'In your collections: Trigun')
  assert.equal(collectionsLine([{ name: 'Trigun' }, { name: 'Films' }]), 'In your collections: Trigun, Films')
  assert.equal(collectionsLine([]), '')
})

test('Fill this piece: the title, the piece line and the action', () => {
  assert.equal(FILL_TITLE, 'Fill this piece')
  assert.equal(fillLine({ position: 4, name: 'Volume 4' }), '#4 · Volume 4')
  assert.equal(fillLabel({ position: 4 }), 'Fill piece 4')
})

// ---- Numbers in words ----

test('numbers in words: spelled out for what is still needed, a run compressed for what a thing holds', () => {
  assert.equal(numberWords([1, 2, 3, 8, 9]), '#1, #2, #3, #8 and #9')
  assert.equal(numberWords([4, 5, 6, 7], { compress: true }), '#4 to #7')
  assert.equal(numberWords([4, 5], { compress: true }), '#4 and #5')                          // two in a row are not a run
  assert.equal(numberWords([1, 2, 3, 5, 9, 10], { compress: true }), '#1 to #3, #5, #9 and #10')
  assert.equal(numberWords([4]), '#4')
  assert.equal(numberWords([]), '')
  assert.equal(numberWords([9, 1, 5]), '#1, #5 and #9')                                        // always in number order
  assert.equal(numberWords([1, 2, 3, 4, 5, 6], { cap: 3 }), '#1, #2, #3 and 3 more')
})

// ---- The strip and the "This box is" line ----

const cells = (states) => states.split('').map((c, i) => ({ position: i + 1, name: `Piece ${i + 1}`, state: { T: 'this', o: 'owned', g: 'gap' }[c] }))

test('the strip has three states: this thing, another thing of mine, a gap', () => {
  assert.deepEqual(CELL_STATES, ['this', 'owned', 'gap'])
  const c = cells('goTg')
  assert.equal(cellName(c[0]), '#1 Piece 1: still need')
  assert.equal(cellName(c[1]), '#2 Piece 2: you have it')
  assert.equal(cellName(c[2]), '#3 Piece 3: this one')
  assert.equal(cellName({ position: 9, name: '', state: 'gap' }), '#9: still need')
  assert.match(stripLabel({ name: 'Ghibli', have: 2, total: 4, cells: c }), /^Ghibli: 2 of 4\. #1 Piece 1: still need; #2/)
  assert.equal(setCount({ have: 8, total: 13 }), '8 of 13')
  // SetStrip draws them: solid accent, accent at 45%, dashed faint
  const strip = read('components/SetStrip.vue')
  assert.match(strip, /\.cell\.this \{ background: rgb\(var\(--accent\)\); \}/)
  assert.match(strip, /\.cell\.owned \{ background: rgb\(var\(--accent\) \/ 0\.45\); \}/)
  assert.match(strip, /\.cell\.gap \{ border: 1\.5px dashed rgb\(var\(--faint\) \/ 0\.7\); \}/)
  assert.match(strip, /:data-cell="c\.state"/)
  assert.match(strip, /:aria-label="cellName\(c\)"/)
})

test('the "This box is" line, with gaps', () => {
  // 9 pieces: gaps at 1 to 3 and 8 and 9, the box holds 4 to 7 (the spec's example)
  assert.equal(boxLine(cells('gggTTTTgg')), 'This box is #4 to #7 · still need #1, #2, #3, #8 and #9')
  // one piece reads "This is", others I own are not gaps
  assert.equal(boxLine(cells('oTog')), 'This is #2 · still need #4')
  assert.equal(boxLine(cells('oTTo')), 'This box is #2 and #3 · that\'s every piece')
  assert.equal(boxLine(cells('TTTTT')), 'This box is #1 to #5 · that\'s every piece')
  // a long list is cut and says how many more
  assert.equal(boxLine(cells(`T${'g'.repeat(12)}`)), 'This is #1 · still need #2, #3, #4, #5, #6, #7, #8, #9 and 4 more')
  assert.equal(boxLine([]), '')
})

// ---- In collections ----

const ALL = [
  { id: 'a', name: 'Anime and manga', parent_id: null, depth: 0 },
  { id: 'm', name: 'Manga', parent_id: 'a', depth: 1 },
  { id: 't', name: 'Trigun', parent_id: 'm', depth: 2 },
  { id: 'f', name: 'Films', parent_id: null, depth: 0 },
]

test('a collection chip names its full path with the leaf last', () => {
  const c = { id: 't', name: 'Trigun', path: [{ id: 'a', name: 'Anime and manga' }, { id: 'm', name: 'Manga' }] }
  assert.deepEqual(chipParts(c), { path: ['Anime and manga', 'Manga'], leaf: 'Trigun' })
  assert.equal(chipWords(c), 'Anime and manga › Manga › Trigun')
  assert.equal(chipWords({ id: 'f', name: 'Films', path: [] }), 'Films')
  assert.deepEqual(chipParts({ name: 'Films' }), { path: [], leaf: 'Films' })
})

test('Add to a collection offers the collections it is not in, in tree order, with full paths', () => {
  assert.deepEqual(collectionsToAdd(ALL, [{ id: 'f' }]).map((c) => c.label), ['Anime and manga', 'Anime and manga › Manga', 'Anime and manga › Manga › Trigun'])
  assert.deepEqual(collectionsToAdd(ALL, []).map((c) => c.id), ['a', 'm', 't', 'f'])
  assert.deepEqual(collectionsToAdd(ALL, ALL), [])
})

// ---- The API client ----

test('the API client: a set, rename, delete, remove from my sets, fill and empty a piece, the item page', async () => {
  const calls = []
  const api = createApi({ getToken: async () => 't', fetch: async (url, init) => {
    calls.push({ url: String(url), method: init.method, body: init.body ? JSON.parse(init.body) : null })
    return new Response('{}', { status: 200, headers: { 'Content-Type': 'application/json' } })
  } })
  await api.getSet('s1')
  await api.renameSet('s1', 'Trigun, all of it')
  await api.deleteSet('s1')
  await api.removeSetFromMine('s1')
  await api.fillPiece('s1', 4, 'i1')
  await api.fillPiece('s1', 4, null)
  await api.itemSets('i1')
  await api.itemCollections('i1')
  assert.deepEqual(calls.map((c) => [c.method, c.url.replace(/^.*\/api/, '')]), [
    ['GET', '/sets/s1'], ['PATCH', '/sets/s1'], ['DELETE', '/sets/s1'], ['DELETE', '/sets/s1/tab'],
    ['PUT', '/sets/s1/pieces/4'], ['PUT', '/sets/s1/pieces/4'], ['GET', '/items/i1/sets'], ['GET', '/items/i1/collections']])
  assert.deepEqual(calls.map((c) => c.body), [null, { name: 'Trigun, all of it' }, null, null, { item_id: 'i1' }, { item_id: null }, null, null])
  assert.ok(calls.every((c) => !/in\.\(|[?&]ids?=/.test(c.url)), 'no id list in a URL')
})

// ---- The pages, read from their source ----

test('A set: back to Sets and More, the stat row, Search this set, no add button, missing tiles that open Fill this piece', () => {
  const t = template('views/SetView.vue')
  assert.match(t, /<BackRow name="Sets" to="\/sets">/)
  assert.match(t, /<Menu v-if="data" :items="setMenu\(s\)"/)
  assert.match(t, /<ListTop v-model="query" :title="s\.name" :stats="setStats\(s\)" search-label="Search this set" :quiet="SET_QUIET">/)
  assert.doesNotMatch(t, /<template #filter>/)                               // no filter on a set's page: search and number order only
  assert.doesNotMatch(t.match(/<ListTop[\s\S]*?<\/ListTop>/)[0], /#action/)          // No +: nothing beside the title
  assert.doesNotMatch(t, /data-add|New set|Add things|Add an item/)
  assert.match(t, /In your collections:/)
  assert.match(t, /<Tile v-if="t\.kind === 'thing'" :to="`\/items\/\$\{t\.thing\.id\}`"[^>]*:meta="thingTileMeta\(t\)"/)
  assert.match(t, /<Tile v-else missing action :number="t\.position" :name="t\.name" :aria-label="missingLabel\(t\)"[^>]*@click="startFill\(t\.piece\)"/)
  assert.match(t, /<FillPieceSheet v-model="filling" :set-id="id" :piece="fillPiece"/)
  // Delete starts on Cancel (ConfirmSheet's danger), and a delete or a remove leaves the page for the list
  assert.match(t, /<ConfirmSheet v-model="deleting"[^>]*confirm-label="Delete" danger/)
  assert.match(t, /<ConfirmSheet v-model="removing"[^>]*confirm-label="Remove" danger/)
  assert.match(read('components/ui/ConfirmSheet.vue'), /:data-autofocus="onCancel \? '' : undefined"/)
  const code = read('views/SetView.vue')
  assert.match(code, /api\.deleteSet\(props\.id\)[\s\S]*?router\.replace\('\/sets'\)/)
  assert.match(code, /api\.removeSetFromMine\(props\.id\)[\s\S]*?router\.replace\('\/sets'\)/)
  assert.match(read('router.js'), /path: '\/sets\/:id', name: 'set'/)
  assert.match(template('views/SetsView.vue'), /<Tile :to="`\/sets\/\$\{s\.id\}`"/)   // the Sets tab's tiles open it
})

test('the missing-piece tile is a button with a dashed edge, its number in Fraunces and its name (section 6.2)', () => {
  const tile = read('components/ui/Tile.vue')
  assert.match(tile, /:is="to \? RouterLink : action \? 'button' : 'div'"/)
  assert.match(tile, /\.missing \{ border: 1\.5px dashed rgb\(var\(--faint\) \/ 0\.7\); \}/)
  assert.match(tile, /font-display text-\[36px\][^"]*text-faint/)
  assert.match(tile, /text-\[12px\][^"]*text-muted/)
})

test('Fill this piece is the one-choice tick list with the piece named (it opens only from a missing tile, so no Empty it)', () => {
  const t = template('components/FillPieceSheet.vue')
  assert.match(t, /:title="FILL_TITLE" :description="piece \? fillLine\(piece\) : ''"/)
  assert.match(t, /<TickList v-model="pick"[^>]*:max="1"/)
  assert.doesNotMatch(t, /Empty it|data-fill-clear|save\(null\)/)                 // was dead code: a hand-filled piece is an item tile
  assert.match(read('components/FillPieceSheet.vue'), /api\.fillPiece\(props\.setId, props\.piece\.position, itemId\)/)
})

test('the item page has In sets and In collections, as components, after the details', () => {
  const t = template('views/ItemDetailView.vue')
  assert.match(t, /<ItemSets :item-id="props\.id" :item-name="item\.name" \/>\s*<ItemCollections :item-id="props\.id"/)
  // U3: after the details and the thank-yous, and they are the page's last parts (7 and 8).
  assert.ok(t.indexOf('<ItemSets') > t.indexOf('data-details') && t.indexOf('<ItemSets') > t.indexOf('data-item-thanks'))
  assert.ok(t.indexOf('<ItemCollections') < t.indexOf('<PhotoViewer'))
})

test('In sets: the name (a link), "8 of 13", the strip, the box line and Add to a set', () => {
  const t = template('components/ItemSets.vue')
  assert.match(t, /<h2 id="in-sets-h">In sets/)
  assert.match(t, /<RouterLink :to="`\/sets\/\$\{s\.id\}`"[^>]*>\{\{ s\.name \}\}<\/RouterLink>/)
  assert.match(t, /\{\{ setCount\(s\) \}\}/)
  assert.match(t, /<SetStrip :set="s" \/>/)
  assert.match(t, /boxLine\(s\.cells\)/)
  assert.match(t, /Add to a set/)
  assert.match(read('components/ItemSets.vue'), /api\.itemSets\(id\)/)
  const picker = read('components/AddToSetSheet.vue')
  assert.match(picker, /api\.getSet\(s\.id\)/)
  assert.match(picker, /api\.fillPiece\(chosen\.value\.id, p\.position, props\.itemId\)/)
  assert.match(picker, /sets\.value\.filter\(\(s\) => \(s\.need \?\? 0\) > 0\)/)   // a complete set has no piece to fill
})

test('In collections: a chip per collection with its full path, Add to a collection, and Remove from this collection', () => {
  const t = template('components/ItemCollections.vue')
  assert.match(t, /<h2 id="in-collections-h">In collections/)
  assert.match(t, /chipParts\(c\)\.path/)
  assert.match(t, /<span class="leaf"[^>]*>\{\{ c\.name \}\}<\/span>/)
  assert.match(t, /Add to a collection/)
  assert.match(t, /:aria-label="chipWords\(c\)"/)
  assert.match(read('components/ItemCollections.vue'), /api\.addToCollection\(c\.id, \[props\.itemId\]\)/)
  // CK1 (Ethan, 2026-12-04): each chip's quiet close button asks first, in a sheet that starts on Cancel (danger), and
  // takes this thing out of that collection only, through remove_collection_items().
  assert.match(t, /<button type="button" class="coll-remove" :aria-label="`\$\{REMOVE_FROM_COLLECTION\}: \$\{chipWords\(c\)\}`"[^>]*@click="askRemove\(c\)"/)
  assert.match(t, /<ConfirmSheet v-model="removing"[^>]*confirm-label="Remove" danger/)
  const s = read('components/ItemCollections.vue')
  assert.match(s, /await api\.removeFromCollection\(leaving\.value\.id, \[props\.itemId\]\)\s*removing\.value = false\s*await load\(\)/)
  assert.match(s, /\.coll-remove \{ @apply inline-flex min-h-\[44px\] w-11/)    // a 44 px target
  assert.equal(REMOVE_FROM_COLLECTION, 'Remove from this collection')
  assert.equal(removeFromTitle({ name: 'Trigun' }, 'Trigun Deluxe 1'), 'Remove “Trigun Deluxe 1” from “Trigun”?')
  assert.match(REMOVE_FROM_SAYS, /stays in your things and in any other collection/)
})

test('Remove from this collection posts this one thing to that one collection', async () => {
  const calls = []
  const api = createApi({ getToken: async () => 't', fetch: async (url, init) => {
    calls.push({ url: String(url), method: init.method, body: JSON.parse(init.body) })
    return new Response('{"removed":1}', { status: 200, headers: { 'Content-Type': 'application/json' } })
  } })
  assert.deepEqual(await api.removeFromCollection('c1', ['i1']), { removed: 1 })
  assert.equal(calls[0].method, 'POST')
  assert.match(calls[0].url, /\/api\/collections\/c1\/items\/remove$/)
  assert.deepEqual(calls[0].body, { item_ids: ['i1'] })
})

test('the backend sends no id list in a URL and decides which sets count in one place', () => {
  const py = backend('sets.py')
  assert.doesNotMatch(py, /['"]in\.\(|=in\.|in\.%28/)
  assert.equal((py.match(/async def sets_that_count/g) || []).length, 1)
  assert.match(py, /await sets_that_count\(db, candidates\)/)
  assert.equal((py.match(/await sets_that_count\(db/g) || []).length, 1)
})


// ---- The review's fixes (S15b, code-review medium) ----

test('"In your collections" sits right after the stat row, before the search and "In number order" (section 7, "A set")', () => {
  const list = template('components/ui/ListTop.vue')
  assert.ok(list.indexOf('data-stat-row') < list.indexOf('<slot name="after-stats" />'))
  assert.ok(list.indexOf('<slot name="after-stats" />') < list.indexOf('<input :value="modelValue"'))
  assert.ok(list.indexOf('<input :value="modelValue"') < list.indexOf('data-quiet-line'))            // number order comes after
  const t = template('views/SetView.vue')
  const top = t.match(/<ListTop[\s\S]*?<\/ListTop>/)[0]
  assert.match(top, /<template #after-stats>[\s\S]*data-in-your-collections[\s\S]*In your collections:/)
  assert.doesNotMatch(t.replace(top, ''), /In your collections:/)                                      // and not again below it
})

test('a hand-filled piece has a way out: In sets offers "Take it out of this set" where this thing fills a piece by hand', () => {
  const t = template('components/ItemSets.vue')
  assert.match(t, /<Button v-if="s\.hand\?\.length" variant="quiet"[^>]*data-take-out @click="askTakeOut\(s\)">\{\{ TAKE_OUT \}\}<\/Button>/)
  assert.match(t, /<ConfirmSheet v-model="takingOut"[^>]*confirm-label="Take it out" danger/)            // danger: it starts on Cancel
  assert.match(read('components/ui/ConfirmSheet.vue'), /:data-autofocus="onCancel \? '' : undefined"/)
  assert.match(read('components/ItemSets.vue'), /for \(const position of outSet\.value\.hand\) await api\.fillPiece\(outSet\.value\.id, position, null\)/)
  assert.equal(TAKE_OUT, 'Take it out of this set')
  assert.equal(takeOutTitle({ name: 'Trigun manga' }, 'Volume 2'), 'Take “Volume 2” out of “Trigun manga”?')
  assert.match(takeOutMessage({ hand: [4] }), /^Piece #4 goes back to missing unless another of your things is that film\./)
  assert.match(takeOutMessage({ hand: [4, 5] }), /^Pieces #4 and #5 go back/)
  assert.match(takeOutMessage({ hand: [2] }), /The thing itself stays in your things\.$/)
})

test('the empty call is the existing PUT with a null item', async () => {
  const calls = []
  const api = createApi({ getToken: async () => 't', fetch: async (url, init) => {
    calls.push({ url, init })
    return { ok: true, status: 200, json: async () => ({ filled: false, cleared: true }) }
  } })
  await api.fillPiece('s1', 4, null)
  assert.equal(calls[0].init.method, 'PUT')
  assert.match(calls[0].url, /\/sets\/s1\/pieces\/4$/)
  assert.deepEqual(JSON.parse(calls[0].init.body), { item_id: null })
})

test('a number in "Search this set" is a piece number only: "5" and "#5" do not find 15 or "Volume 15"', () => {
  const pieces = [1, 5, 15, 50].map((n) => ({ position: n, name: `Volume ${n}`, thing: n === 1 ? { id: 'x', name: 'Box 5 of 5' } : null }))
  const nums = (q) => filterPieces(pieces, q).map((p) => p.position)
  assert.deepEqual(nums('5'), [5])
  assert.deepEqual(nums('#5'), [5])
  assert.deepEqual(nums(' #15 '), [15])
  assert.deepEqual(nums('volume 1'), [1, 15])       // words still match names (and the thing's name)
  assert.deepEqual(nums('box'), [1])
  assert.deepEqual(nums('#'), [1, 5, 15, 50])        // a lone # is no search
})

test('a long In sets list says how many it left out', () => {
  assert.equal(moreSets(1), 'and 1 more set')
  assert.equal(moreSets(3), 'and 3 more sets')
  const t = template('components/ItemSets.vue')
  assert.match(t, /<p v-if="more"[^>]*data-more-sets>\{\{ moreSets\(more\) \}\}<\/p>/)
  assert.match(read('components/ItemSets.vue'), /sets\.value = out\.sets; more\.value = out\.more/)
})
