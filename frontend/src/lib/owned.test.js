// AO: Already own it? The candidate each surface sends, the question's line, the check on Save (a match never shown
// asks once more, one shown doesn't, a failed check never stops a save), the grid's per-row check, and the
// question's three choices, the grid's mark and each surface's recheck on Save, read from the components.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { nextTick, ref } from 'vue'
import { canAsk, candidateOf, checkOne, checkRows, matchLine, pickedRefs, unseen, useOwnedCheck } from './owned.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const tick = () => new Promise((r) => setTimeout(r, 0))

const m = (id, match = 'release', extra = {}) => ({ item_id: id, name: `Mine ${id}`, match, ...extra })

/** An API whose answers come from a list, one per call; records every call's candidates. */
function fakeApi(answers) {
  const calls = []
  return {
    calls,
    checkOwned: async (candidates) => {
      calls.push(candidates)
      const next = answers.length > 1 ? answers.shift() : answers[0]
      if (next instanceof Error) throw next
      return { matches: candidates.map(() => next) }
    },
  }
}

// --- what each surface sends -------------------------------------------------------------------------------------

test('a candidate carries what the card knows, blanks left out', () => {
  assert.deepEqual(candidateOf({ draft: { name: '  Spirited Away ', category_id: 'c1', attributes: { barcode: '0786936224276' } } }),
    { name: 'Spirited Away', category_id: 'c1', barcode: '0786936224276' })
  assert.deepEqual(candidateOf({ draft: { name: '', category_id: '' }, releaseId: 'r1', barcode: '0786936224276' }),
    { release_id: 'r1', barcode: '0786936224276' })
  assert.deepEqual(candidateOf({ draft: { name: 'X' }, workRefs: ['tmdb_movie:1', 'tmdb_movie:1', 'tmdb_collection:9', 'none'] }),
    { name: 'X', work_refs: ['tmdb_movie:1'] })
  assert.deepEqual(candidateOf(), {})
})

test('it asks only with something to compare', () => {
  assert.equal(canAsk({}), false)
  assert.equal(canAsk({ name: 'X' }), false, 'a name needs its category')
  assert.equal(canAsk({ category_id: 'c' }), false)
  assert.equal(canAsk({ name: 'X', category_id: 'c' }), true)
  assert.equal(canAsk({ release_id: 'r' }), true)
  assert.equal(canAsk({ barcode: '1' }), true)
  assert.equal(canAsk({ work_refs: ['tmdb_movie:1'] }), true)
})

test('the films a card picked, as refs', () => {
  assert.deepEqual(pickedRefs(null), [])
  assert.deepEqual(pickedRefs({ choice: 'none' }), [])
  assert.deepEqual(pickedRefs({ choice: 'tmdb_movie:129' }), ['tmdb_movie:129'])
  assert.deepEqual(pickedRefs({ choice: 'tmdb_collection:1', parts: ['tmdb_movie:1', 'tmdb_movie:2'] }), ['tmdb_movie:1', 'tmdb_movie:2'])
})

// --- the question's words ----------------------------------------------------------------------------------------

test('the line says how it matched', () => {
  assert.equal(matchLine(m(1, 'release')), 'You have this already: Mine 1, the same release.')
  assert.equal(matchLine(m(1, 'barcode')), 'You have this already: Mine 1, the same barcode.')
  assert.equal(matchLine(m(1, 'name')), 'You have this already: Mine 1, a close name in the same category.')
  const dvd = m(1, 'work', { work_title: 'Spirited Away', work_kind: 'movie', release_format: 'DVD' })
  assert.equal(matchLine(dvd, 'Blu-ray'), 'You have Spirited Away on DVD; this is the Blu-ray.')
  assert.equal(matchLine(dvd, 'dvd'), 'You have Spirited Away on DVD already: Mine 1.')
  assert.equal(matchLine(dvd, ''), 'You have Spirited Away on DVD already: Mine 1.')
  assert.equal(matchLine(m(1, 'work', { work_title: 'Dune', work_kind: 'book' })),
    'You have this already: Mine 1, the same book in another release.')
})

test('unseen keeps only matches never shown', () => {
  assert.deepEqual(unseen([m(1), m(2)], new Set([1])).map((x) => x.item_id), [2])
  assert.deepEqual(unseen(undefined, new Set()), [])
})

// --- one card: the live check and the check on Save --------------------------------------------------------------

test('a card asks once it is ready, and a failed check asks nothing', async () => {
  const api = fakeApi([[m(1)]])
  const ready = ref(false)
  const owned = useOwnedCheck(api, () => ({ release_id: 'r1' }), { enabled: () => ready.value })
  await tick()
  assert.equal(api.calls.length, 0, 'not before the card is ready')
  ready.value = true
  await nextTick(); await tick()
  assert.equal(owned.asking.value, true)
  assert.deepEqual(owned.matches.value.map((x) => x.item_id), [1])

  const broken = useOwnedCheck(fakeApi([new Error('offline')]), () => ({ release_id: 'r1' }))
  await tick()
  assert.equal(broken.asking.value, false)
  assert.equal(await broken.beforeSave(), true, 'a failed check never stops a save')
})

test('Save another copy hides the question; Save goes on when nothing new turned up', async () => {
  const api = fakeApi([[m(1)]])
  const owned = useOwnedCheck(api, () => ({ release_id: 'r1' }))
  await tick()
  owned.anotherCopy()
  assert.equal(owned.asking.value, false)
  assert.equal(await owned.beforeSave(), true)
  assert.equal(owned.asking.value, false, 'a match already shown does not ask again')
  assert.equal(api.calls.length, 2, 'the check runs again on Save')
})

test('two tabs: a match saved since the card opened asks once more, then saves', async () => {
  const api = fakeApi([[], [m(9)], [m(9)]])
  const owned = useOwnedCheck(api, () => ({ release_id: 'r1' }))
  await tick()
  assert.equal(owned.asking.value, false, 'nothing of mine when the card opened')
  assert.equal(await owned.beforeSave(), false, 'the other tab saved one: ask')
  assert.equal(owned.asking.value, true)
  assert.ok(owned.nudge.value > 0, 'the question scrolls into view')
  assert.equal(await owned.beforeSave(), true, 'asked once; the next Save goes')
})

test('a new card in the same view starts fresh', async () => {
  const api = fakeApi([[m(1)]])
  const owned = useOwnedCheck(api, () => ({ release_id: 'r1' }))
  await tick()
  owned.reset()
  assert.equal(owned.matches.value.length, 0)
  assert.equal(await owned.beforeSave(), false, 'the same item is new to the next card')
})

test('checkOne sends nothing without something to compare', async () => {
  const api = fakeApi([[m(1)]])
  assert.deepEqual(await checkOne(api, { name: 'X' }), [])
  assert.equal(api.calls.length, 0)
})

// --- the group grid ----------------------------------------------------------------------------------------------

test('the grid checks every row that can ask, in one call, by row key', async () => {
  const calls = []
  const api = { checkOwned: async (cs) => { calls.push(cs); return { matches: cs.map((c) => (c.name === 'Two' ? [m(2)] : [])) } } }
  const rows = [{ key: 1, draft: { name: 'One', category_id: 'c' } }, { key: 2, draft: { name: 'Two', category_id: 'c' } },
    { key: 3, draft: { name: 'No category', category_id: '' } }]
  const out = await checkRows(api, rows, (r) => candidateOf({ draft: r.draft }))
  assert.deepEqual(out, { 1: [], 2: [m(2)] })
  assert.equal(calls.length, 1)
  assert.equal(calls[0].length, 2)
  const many = Array.from({ length: 150 }, (_, i) => ({ key: i, draft: { name: `R${i}`, category_id: 'c' } }))
  await checkRows(api, many, (r) => candidateOf({ draft: r.draft }))
  assert.deepEqual(calls.slice(1).map((c) => c.length), [100, 50], 'the API takes 100 at a time, in the body')
  assert.deepEqual(await checkRows(api, [], () => ({})), {})
})

// --- the components ----------------------------------------------------------------------------------------------

test('the question offers Save another copy, Open the one I have (a new tab) and, on an intake card, Discard this photo', () => {
  const q = read('components', 'OwnedQuestion.vue')
  assert.match(q, /<Message[^>]*tone="info"/)
  assert.match(q, />Save another copy</)
  assert.match(q, /:to="`\/items\/\$\{first\.item_id\}`" target="_blank"[^>]*>Open the one I have</)
  assert.match(q, /v-if="intake"[^>]*@click="\$emit\('discard'\)">Discard this photo</)
  assert.match(q, /v-if="row"[^>]*>Leave this one out</)
  const card = read('components', 'IntakeCard.vue')
  assert.match(card, /<OwnedQuestion[^>]*intake @another="saveAnother" @discard="asking = true"/)
})

test('each surface asks, and checks again on Save', () => {
  for (const [file, where] of [[['components', 'IntakeCard.vue'], 'photo card'], [['views', 'ScanView.vue'], 'barcode card'],
    [['views', 'AddItemView.vue'], 'add by hand']]) {
    const s = read(...file)
    assert.match(s, /<OwnedQuestion /, where)
    assert.match(s, /useOwnedCheck\(api,/, where)
    assert.match(s, /await owned\.beforeSave\(\)/, `${where} rechecks on Save`)
    assert.match(s, /owned\.anotherCopy\(\)\s*\n\s*save\(\)/, `${where}: Save another copy saves`)
  }
  assert.match(read('views', 'AddItemView.vue'), /enabled: \(\) => !!canSave\.value/, 'add by hand asks once name and category are set')
  assert.match(read('views', 'ScanView.vue'), /owned\.reset\(\)/, 'the next scan starts fresh')
})

test('the grid marks a row "You have this", keeps it selected and rechecks on Save', () => {
  const g = read('components', 'IntakeGrid.vue')
  assert.match(g, /v-if="owned\[r\.key\]\?\.length"[^>]*class="owned-mark"[\s\S]*?You have this<\/button>/)
  assert.match(g, /function keepRow\(r\) \{[^}]*r\.selected = true/)
  assert.doesNotMatch(g.split('function keepRow')[0], /selected = false/, 'a match never unticks a row by itself')
  assert.match(g, /if \(!\(await ownedBeforeSave\(chosen\)\)\)/)
})
