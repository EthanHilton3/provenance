// S15a: the Sets tab's Filter and sort, the steppers, the range, the tiles' words, and New set's pieces (lib/sets.js),
// plus the pages and components built to docs/VISUAL_DIRECTION.md section 7 "Sets", read from their source.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  MIN_FIND, SET_SORTS, SHOWS, askCounter, defaultFilters, filterCount, filterSets, filtersAfterAdd, makeSetLabel,
  moveHandle, newPiece, nextPieceName,
  DONE_TICKS, nothingShown, piecesToSend, quietLine, rangeWords, resultLine, setProgress, setTileMeta, showLabel, shows, sortSets,
  startPieces, stepDown, stepUp, stepWords, topHandle,
} from './sets.js'
import { createApi } from './api.js'
import { toggleTick } from './collections.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const template = (f) => read(f).split(/<script/)[0].replace(/<!--[\s\S]*?-->/g, '')

// Trigun 8 of 13, Rings 3 of 3, Pokémon 0 of 4, Mugs 1 of 2 (added newest), Empty 0 of 0.
const SETS = [
  { id: 't', name: 'Trigun manga', total: 13, have: 8, need: 5, done: 62, added_at: '2026-12-01' },
  { id: 'r', name: 'The Lord of the Rings Collection', total: 3, have: 3, need: 0, done: 100, added_at: '2026-12-02' },
  { id: 'p', name: 'Pokémon Collection', total: 4, have: 0, need: 4, done: 0, added_at: '2026-12-03' },
  { id: 'm', name: 'Mugs', total: 2, have: 1, need: 1, done: 50, added_at: '2026-12-04' },
  { id: 'e', name: 'Empty', total: 0, have: 0, need: 0, done: 0, added_at: '2026-11-30' },
]
const ids = (list) => list.map((s) => s.id)
const f = (over = {}) => ({ ...defaultFilters(), ...over })

// ---- Filter ----

test('the default is All, closest to done, nothing else on (changed 2026-12-04; it was In progress)', () => {
  assert.deepEqual(defaultFilters(), { show: 'all', done: [0, 100], haveAtLeast: null, needAtMost: null, sort: 'closest' })
  assert.equal(filterCount(defaultFilters()), 0)
  assert.deepEqual(ids(sortSets(filterSets(SETS, f()), 'closest')), ['r', 't', 'm', 'e', 'p'])   // every set, nearest done first
})

test('Reset goes back to All, closest to done', () => {
  const s = read('views/SetsView.vue')
  assert.match(s, /function reset\(\) \{\s*Object\.assign\(f, defaultFilters\(\)\)/)
  assert.match(s, /const f = reactive\(defaultFilters\(\)\)/)
})

test('Show: all, in progress, complete, not started', () => {
  assert.deepEqual(SHOWS.map((o) => o.label), ['All', 'In progress', 'Complete', 'Not started'])
  assert.deepEqual(ids(filterSets(SETS, f({ show: 'all' }))), ['t', 'r', 'p', 'm', 'e'])
  assert.deepEqual(ids(filterSets(SETS, f({ show: 'complete' }))), ['r'])
  assert.deepEqual(ids(filterSets(SETS, f({ show: 'none' }))), ['p', 'e'])     // an empty set is not started
  assert.equal(shows({ have: 0, total: 0 }, 'complete'), false)
})

test('Done is a range, both ends kept', () => {
  assert.deepEqual(ids(filterSets(SETS, f({ show: 'all', done: [50, 62] }))), ['t', 'm'])
  assert.deepEqual(ids(filterSets(SETS, f({ show: 'all', done: [100, 100] }))), ['r'])
  assert.deepEqual(ids(filterSets(SETS, f({ show: 'all', done: [0, 0] }))), ['p', 'e'])
})

test('Have at least and Still need at most start at Any', () => {
  assert.deepEqual(ids(filterSets(SETS, f({ show: 'all', haveAtLeast: 3 }))), ['t', 'r'])
  assert.deepEqual(ids(filterSets(SETS, f({ show: 'all', needAtMost: 1 }))), ['r', 'm', 'e'])
  assert.deepEqual(ids(filterSets(SETS, f({ show: 'all', needAtMost: 0 }))), ['r', 'e'])
  assert.deepEqual(ids(filterSets(SETS, f({ show: 'all', haveAtLeast: 1, needAtMost: 4 }))), ['r', 'm'])
})

test('the search field filters by name, every word, any order', () => {
  assert.deepEqual(ids(filterSets(SETS, f({ show: 'all' }), 'rings lord')), ['r'])
  assert.deepEqual(ids(filterSets(SETS, f({ show: 'all' }), 'pokemon')), ['p'])
})

test('the badge counts the filters that differ from the default; sorting is not one', () => {
  assert.equal(filterCount(f({ sort: 'name' })), 0)
  assert.equal(filterCount(f({ show: 'all' })), 0)
  assert.equal(filterCount(f({ show: 'progress' })), 1)
  assert.equal(filterCount(f({ show: 'progress', done: [10, 100], haveAtLeast: 1, needAtMost: 0 })), 4)
})

// ---- Sort ----

test('the five sorts', () => {
  assert.deepEqual(SET_SORTS.map((o) => o.label), ['Closest to done', 'Fewest to go', 'Most to go', 'Name', 'Newest'])
  const all = filterSets(SETS, f({ show: 'all' }))
  assert.deepEqual(ids(sortSets(all, 'closest')), ['r', 't', 'm', 'e', 'p'])
  assert.deepEqual(ids(sortSets(all, 'fewest')), ['r', 'e', 'm', 'p', 't'])
  assert.deepEqual(ids(sortSets(all, 'most')), ['t', 'p', 'm', 'e', 'r'])
  assert.deepEqual(ids(sortSets(all, 'name')), ['e', 'm', 'p', 'r', 't'])
  assert.deepEqual(ids(sortSets(all, 'newest')), ['m', 'p', 'r', 't', 'e'])
})

test('closest to done: a tie in share goes to the one with fewer to go', () => {
  const tie = [{ id: 'big', name: 'B', have: 5, total: 10, need: 5 }, { id: 'small', name: 'S', have: 1, total: 2, need: 1 }]
  assert.deepEqual(ids(sortSets(tie, 'closest')), ['small', 'big'])
})

// ---- Words ----

test('the quiet line, the Show button and the empty words', () => {
  assert.deepEqual(quietLine(defaultFilters()), { lead: 'All sets · sorted by', value: 'closest to done' })
  assert.deepEqual(quietLine(f({ show: 'progress' })), { lead: 'In progress · sorted by', value: 'closest to done' })
  assert.deepEqual(quietLine(f({ show: 'all', sort: 'newest' })), { lead: 'All sets · sorted by', value: 'newest' })
  assert.equal(showLabel(1), 'Show 1 set')
  assert.equal(showLabel(4), 'Show 4 sets')
  assert.equal(nothingShown(defaultFilters(), ''), 'No sets yet.')
  assert.equal(nothingShown(f({ show: 'complete' }), ''), 'No sets match these filters.')
  assert.equal(nothingShown(defaultFilters(), ' Zelda '), 'No set called “Zelda”.')
})

test('a set tile says "8 of 13 · 62%" and its bar takes the same percent', () => {
  assert.equal(setTileMeta(SETS[0]), '8 of 13 · 62%')
  assert.equal(setProgress(SETS[0]), 0.62)
  assert.equal(setTileMeta({ have: 249, total: 250, done: 99 }), '249 of 250 · 99%')   // the server's: 100 only when done
})

// ---- Steppers and the range ----

test('a stepper goes Any, then its first number, and back to Any', () => {
  assert.equal(stepUp(null, { min: 1 }), 1)          // Have at least: "at least 0" is Any
  assert.equal(stepUp(1, { min: 1 }), 2)
  assert.equal(stepDown(1, { min: 1 }), null)
  assert.equal(stepUp(null, { min: 0 }), 0)          // Still need at most 0: the complete sets
  assert.equal(stepDown(0, { min: 0 }), null)
  assert.equal(stepDown(null), null)
  assert.equal(stepUp(13, { min: 1, max: 13 }), 13)
  assert.equal(stepWords(null), 'Any')
  assert.equal(stepWords(0), '0')
})

test('the Done range: two handles that never cross', () => {
  assert.deepEqual(moveHandle([0, 100], 'lo', 40), [40, 100])
  assert.deepEqual(moveHandle([40, 60], 'lo', 80), [60, 60])
  assert.deepEqual(moveHandle([40, 60], 'hi', 10), [40, 40])
  assert.deepEqual(moveHandle([0, 100], 'hi', '150'), [0, 100])
  assert.equal(rangeWords([0, 100]), 'Any')
  assert.equal(rangeWords([25, 75]), '25% to 75%')
})

// ---- New set ----

test('a find result says how many pieces and where it is from', () => {
  assert.equal(resultLine({ pieces: 3, source: 'tmdb', on_tab: false }), '3 pieces · Films, from TMDB')
  assert.equal(resultLine({ pieces: 1, source: 'catalog', on_tab: true }), '1 piece · In your sets')
})

test('make your own: names in order, fills kept, empty rows at the end dropped, a gap stops it', () => {
  const p = [newPiece('Volume 1'), newPiece(' Volume 2 '), newPiece(''), newPiece('')]
  p[1].itemId = 'item-2'
  assert.deepEqual(piecesToSend(p), { pieces: [{ name: 'Volume 1' }, { name: 'Volume 2', item_id: 'item-2' }], problem: '' })
  assert.equal(makeSetLabel(p), 'Make the set · 2 pieces')
  assert.equal(piecesToSend([newPiece('A'), newPiece(''), newPiece('C')]).problem, 'Piece 2 needs a name.')
  const filledButNameless = [newPiece('A'), newPiece('')]
  filledButNameless[1].itemId = 'x'
  assert.equal(piecesToSend(filledButNameless).problem, 'Piece 2 needs a name.')
  assert.match(piecesToSend(startPieces()).problem, /Add a piece/)
  assert.equal(makeSetLabel(startPieces()), 'Make the set')
  assert.equal(startPieces().length, 1)
  assert.notEqual(newPiece().key, newPiece().key)
})

test('Add a piece carries on a numbered name', () => {
  assert.equal(nextPieceName('Volume 2'), 'Volume 3')
  assert.equal(nextPieceName('#12'), '#13')
  assert.equal(nextPieceName('Disc 09 (bonus)'), 'Disc 10 (bonus)')
  assert.equal(nextPieceName('Vol. 1.'), 'Vol. 2.')
  assert.equal(nextPieceName('Blue mug'), '')
  assert.equal(nextPieceName(''), '')
})

test('the API client: find, add (a set or a collection), make', async () => {
  const calls = []
  const api = createApi({ getToken: async () => 't', fetch: async (url, init) => {
    calls.push({ url: String(url), method: init.method, body: init.body ? JSON.parse(init.body) : null })
    return new Response('{}', { status: 200, headers: { 'Content-Type': 'application/json' } })
  } })
  await api.listSets()
  await api.findSets('Lord')
  await api.addSet({ setId: 's1' })
  await api.addSet({ ref: 'tmdb_collection:119' })
  await api.createSet({ name: 'Mugs', pieces: [{ name: 'Blue' }] })
  assert.deepEqual(calls.map((c) => [c.method, c.url.replace(/^.*\/api/, '')]),
    [['GET', '/sets'], ['POST', '/sets/find'], ['POST', '/sets/add'], ['POST', '/sets/add'], ['POST', '/sets']])
  assert.deepEqual(calls.slice(1).map((c) => c.body), [
    { query: 'Lord' }, { set_id: 's1' }, { ref: 'tmdb_collection:119' }, { name: 'Mugs', pieces: [{ name: 'Blue' }] }])
})

// ---- The pages, read from their source ----

test('Sets: the list top with New set beside the title, Filter and sort with every control', () => {
  const t = template('views/SetsView.vue')
  assert.match(t, /<ListTop[^>]*title="Sets"[^>]*search-label="Search sets"/)
  assert.match(t, /<template #action>[\s\S]*?New set/)
  const filter = t.match(/<template #filter>([\s\S]*?)<\/template>\s*<\/ListTop>/)[1]
  for (const bit of [/v-model="f\.show"[^>]*:options="SHOWS"/, /<RangeSlider v-model="f\.done" label="Done"/,
    /<Stepper v-model="f\.haveAtLeast" label="Have at least" :min="1"/, /<Stepper v-model="f\.needAtMost" label="Still need at most" :min="0"/,
    /SET_SORTS/]) assert.match(filter, bit)
  assert.match(t, /:filter-count="filterCount\(f\)"/)
  assert.match(t, /:show-label="showLabel\(shown\.length\)"/)
  assert.match(t, /<Tile :to="`\/sets\/\$\{s\.id\}`" :name="s\.name" :meta="setTileMeta\(s\)" :progress="setProgress\(s\)"/)
  assert.match(template('App.vue'), /to="\/sets"[^>]*>Sets</)
  assert.match(read('router.js'), /path: '\/sets', name: 'sets'/)
})

test('ListTop: Filter is a panel under its button from 1024 px and a sheet below, Reset left, Show at the bottom', () => {
  const t = template('components/ui/ListTop.vue')
  assert.match(t, /v-if="open && wide"[^>]*class="[^"]*absolute right-0 top-full/)
  assert.match(t, /Reset<\/Button>\s*<Button class="flex-1"[^>]*>\{\{ showLabel \}\}/)
})

test('New set: find first, then Make your own with numbered pieces, Add a piece and a tick to fill one', () => {
  const t = template('components/NewSetSheet.vue')
  assert.ok(t.indexOf('Search ready-made sets') < t.indexOf('Not here?'))
  assert.ok(t.indexOf('Not here?') < t.indexOf('data-make-own'))
  assert.match(t, /\{\{ i \+ 1 \}\}/)
  assert.match(t, /Add a piece/)
  assert.match(t, /<TickList v-model="fillPick"[^>]*:max="1"/)
  assert.match(t, /makeSetLabel\(pieces\)/)
  assert.match(t, /<TmdbCredit v-if=/)                       // TMDB's notice wherever its data shows
  assert.doesNotMatch(read('components/NewSetSheet.vue'), /work_id|workId/)   // a typed piece is a name only
})

test('the stepper and the range are real controls with names', () => {
  const st = template('components/ui/Stepper.vue')
  assert.match(st, /:aria-label="`\$\{label\}: less`"/)
  assert.match(st, /:aria-label="`\$\{label\}: more`"/)
  assert.match(st, /class="step"/)
  assert.match(read('components/ui/Stepper.vue'), /\.step \{ @apply flex h-11 w-11/)   // 44 px targets
  const r = template('components/ui/RangeSlider.vue')
  assert.equal((r.match(/type="range"/g) || []).length, 2)
  assert.match(r, /aria-label="`\$\{label\}: from`"/)
  assert.match(r, /aria-label="`\$\{label\}: to`"/)
})

test('the Done range has labelled ticks at 0, 25, 50, 75 and 100%, and its handles still stop anywhere (CK1)', () => {
  assert.deepEqual(DONE_TICKS, [0, 25, 50, 75, 100])
  assert.match(template('views/SetsView.vue'), /<RangeSlider v-model="f\.done" label="Done" :step="1" :ticks="DONE_TICKS" \/>/)
  const r = template('components/ui/RangeSlider.vue')
  assert.match(r, /<span v-for="t in ticks" :key="t" class="tick-mark[^"]*"/)       // a mark on the track for each
  assert.match(r, /data-range-ticks>[\s\S]*\{\{ t \}\}%<\/span>/)                    // and its label under it
  assert.match(r, /aria-hidden="true" data-range-ticks/)                           // the inputs already say the value
})

test('the top bar has Items, Collections and Sets until U1 (CK1)', () => {
  const t = template('App.vue')
  assert.ok(t.indexOf('data-nav="items"') < t.indexOf('data-nav="collections"'))
  assert.match(t, /<RouterLink to="\/" class="btn btn-quiet btn-sm" data-nav="items">Items<\/RouterLink>/)
})

test('before U1 the top bar fits 390 px: About and Items step out under 430 px, the wordmark keeps its word', () => {
  const css = read('style.css')
  const under430 = css.match(/@media \(max-width: 429px\) \{(.*)\}$/m)[1]
  assert.match(under430, /\.nav \[data-nav="about"\], \.nav \[data-nav="items"\] \{ display: none; \}/)
  // CK1 review: the wordmark is the jar beside "Provenance" at every width (VISUAL_DIRECTION 3 and 5.1); it goes to /,
  // so on a phone it is the way to Items until U1
  assert.doesNotMatch(css, /brand-word/)
  assert.doesNotMatch(under430, /\.brand/)
  assert.match(template('App.vue'), /<RouterLink to="\/" class="brand"><BellJar :size="24" \/>Provenance<\/RouterLink>/)
  assert.match(template('App.vue'), /to="\/about"[^>]*data-nav="about"/)
  assert.match(template('views/KitView.vue'), /<Stepper v-model="kitHave"[\s\S]*<RangeSlider v-model="kitDone"/)
})

// ---- S15a review fixes ----

test('where the two handles meet, the one that can still move is on top', () => {
  assert.equal(topHandle([100, 100]), 'lo')   // the high one can't go higher: the low one takes the drag
  assert.equal(topHandle([0, 0]), 'hi')       // the low one can't go lower: the high one takes it
  assert.equal(topHandle([40, 60]), 'hi')
  assert.equal(topHandle([70, 70]), 'lo')
  const r = read('components/ui/RangeSlider.vue')
  assert.match(r, /data-handle="lo" :class="\{ 'on-top': topHandle\(modelValue\) === 'lo' \}"/)
  assert.match(r, /\.range input\.on-top \{ z-index: 1; \}/)
})

test('a late search answer is dropped once the field is short or the sheet opens again', () => {
  const asks = askCounter()
  const first = asks.next()
  assert.ok(asks.current(first))
  asks.cancel()                                // the field got short, or the sheet opened again
  assert.ok(!asks.current(first))
  const second = asks.next()
  assert.ok(asks.current(second) && !asks.current(first))
  asks.next()
  assert.ok(!asks.current(second))             // a newer search came after it
  const s = read('components/NewSetSheet.vue')
  assert.doesNotMatch(s, /\basked\b/)
  const stop = s.match(/function stopFinding\(\) \{([\s\S]*?)\r?\n\}/)[1]
  assert.match(stop, /asks\.cancel\(\)/)
  assert.match(stop, /finding\.value = false/)
  assert.match(s, /< MIN_FIND\) \{\s*stopFinding\(\)/)                // the field got short
  assert.match(s, /if \(!open\) return\s*stopFinding\(\)/)            // the sheet opened again
  assert.match(s, /if \(!asks\.current\(mine\)\) return/)
})

test('after New set the new set shows: search cleared, Show all, every filter Any, the sort kept', () => {
  const f = { show: 'complete', done: [30, 60], haveAtLeast: 4, needAtMost: 0, sort: 'name' }
  assert.deepEqual(filtersAfterAdd(f), { show: 'all', done: [0, 100], haveAtLeast: null, needAtMost: null, sort: 'name' })
  const newSet = { id: 'n', name: 'New', have: 0, total: 3, need: 3, done: 0 }
  assert.deepEqual(filterSets([newSet], filtersAfterAdd(f), ''), [newSet])
  const s = read('views/SetsView.vue')
  const done = s.match(/async function onDone\(\) \{([\s\S]*?)\r?\n\}/)[1]
  assert.match(done, /query\.value = ''/)
  assert.match(done, /showAll\(\)/)
  assert.match(s, /function showAll\(\) \{\s*Object\.assign\(f, filtersAfterAdd\(f\)\)/)
})

test('New set searches from three letters, as the server asks TMDB only from three', () => {
  assert.equal(MIN_FIND, 3)
  const backend = readFileSync(join(src, '..', '..', 'backend', 'app', 'sets.py'), 'utf8')
  assert.equal(Number(backend.match(/^MIN_CATALOG_QUERY = (\d+)/m)[1]), MIN_FIND)
})

test('a one-choice tick list: a tap on another row moves the tick there (Fill piece)', () => {
  assert.deepEqual(toggleTick([], 'a', 1), ['a'])
  assert.deepEqual(toggleTick(['a'], 'b', 1), ['b'])
  assert.deepEqual(toggleTick(['a'], 'a', 1), [])
  assert.deepEqual(toggleTick(['a', 'b'], 'c', 2), ['a', 'b'])   // a larger cap still holds
  const t = read('components/ui/TickList.vue')
  assert.match(t, /const isOff = \(id\) => lockedSet\.value\.has\(id\) \|\| \(props\.max > 1 &&/)   // no row waits at max 1
  assert.match(t, /v-if="max !== Infinity && max > 1 && modelValue\.length >= max"/)
})
