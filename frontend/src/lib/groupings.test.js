// S14b: Items by Category · Occasion · Person, the folds kept per grouping, and an occasion's or a person's page
// (lib/groupings.js), plus the views' wiring read from their source (docs/VISUAL_DIRECTION.md sections 6.1, 6.3, 7).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  GROUPINGS, NONE, afterTick, conflictSays, namesProblem, deleteSays, foldKey, groupItems, mergeChoices, mergeSays,
  occasionDate, pageLede, readFolded, thanksGroups, thanksLeft, tileMeta, writeFolded,
} from './groupings.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const template = (f) => read(f).split(/<script/)[0].replace(/<!--[\s\S]*?-->/g, '')

function memory(init = {}) {
  const m = new Map(Object.entries(init))
  return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), map: m }
}

const OCCASIONS = [   // newest first, as the server sends them
  { id: 'wed', name: 'Our wedding' },
  { id: 'xmas', name: 'Christmas 2019' },
]
const PEOPLE = [{ id: 'zed', name: 'Zed' }, { id: 'gma', name: 'grandma' }]
const ITEMS = [
  { id: 'a', name: 'Quilt', category_id: 'c1', occasion_id: 'xmas', giver_id: 'gma' },
  { id: 'b', name: 'Mixer', category_id: 'c1', occasion_id: 'wed', giver_id: 'zed' },
  { id: 'c', name: 'Lamp', category_id: 'c2', occasion_id: null, giver_id: null },
  { id: 'd', name: 'Vase', category_id: 'c2', occasion_id: 'wed', giver_id: null },
]

// ---- the switch ----

test('the switch is Category · Occasion · Person', () => {
  assert.deepEqual(GROUPINGS.map((g) => g.label), ['Category', 'Occasion', 'Person'])
})

test('by occasion: newest occasion first, its page linked, and the no-occasion group last', () => {
  const groups = groupItems(ITEMS, 'occasion', { occasions: OCCASIONS })
  assert.deepEqual(groups.map((g) => [g.name, g.items.map((i) => i.id)]),
    [['Our wedding', ['b', 'd']], ['Christmas 2019', ['a']], ['No occasion', ['c']]])
  assert.equal(groups[0].to, '/occasions/wed')
  assert.equal(groups.at(-1).id, NONE)
  assert.equal(groups.at(-1).to, undefined)
})

test('by person: by name, and "Not a gift" last', () => {
  const groups = groupItems(ITEMS, 'person', { people: PEOPLE })
  assert.deepEqual(groups.map((g) => g.name), ['grandma', 'Zed', 'Not a gift'])
  assert.equal(groups[0].to, '/people/gma')
  assert.deepEqual(groups.at(-1).items.map((i) => i.id), ['c', 'd'])
})

test('a name not loaded yet still makes a group, before the last one', () => {
  const groups = groupItems(ITEMS, 'occasion', { occasions: [] })
  assert.deepEqual(groups.map((g) => g.name), ['An occasion', 'An occasion', 'No occasion'])
})

test('there is no last group when everything has an occasion', () => {
  assert.ok(!groupItems([ITEMS[0]], 'occasion', { occasions: OCCASIONS }).some((g) => g.id === NONE))
})

test('by category still works as before: by path, parent first', () => {
  const categoryById = { c1: { id: 'c1', name: 'Games', parent_id: 'p' }, p: { id: 'p', name: 'Video Games' }, c2: { id: 'c2', name: 'Art' } }
  const groups = groupItems(ITEMS, 'category', { categoryById })
  assert.deepEqual(groups.map((g) => [g.parent ?? null, g.name]), [[null, 'Art'], ['Video Games', 'Games']])
  assert.ok(!('sort' in groups[0]))
})

test("when a grouping's names don't load, Items says so with Try again (review)", () => {
  assert.match(namesProblem('occasion', { occasions: 'Could not reach the server.' }), /occasions' names didn't load.*Could not reach/)
  assert.match(namesProblem('person', { people: 'x' }), /people who gave things didn't load/)
  assert.equal(namesProblem('occasion', { people: 'x' }), null)        // only the grouping on screen
  assert.equal(namesProblem('category', { occasions: 'x', people: 'x' }), null)
  assert.equal(namesProblem('person', {}), null)
  const t = template('views/ItemsView.vue')
  assert.match(t, /<Message v-if="namesError" tone="stop"[\s\S]*?@click="reloadNames">Try again</)
  assert.match(read('views/ItemsView.vue'), /if \(by.value === 'occasion'\) loadOccasions\(\{ fresh: true \}\)\s*else if \(by.value === 'person'\) loadPeople\(\{ fresh: true \}\)/)
})

// ---- the folds, per grouping ----

test('the folded set is kept per grouping on the device', () => {
  const store = memory()
  writeFolded('occasion', new Set(['wed']), store)
  writeFolded('person', ['gma'], store)
  assert.deepEqual(readFolded('occasion', store), ['wed'])
  assert.deepEqual(readFolded('person', store), ['gma'])
  assert.deepEqual(readFolded('category', store), [])
  assert.equal(foldKey('occasion'), 'provenance.folded.occasion')
})

test("the category grouping keeps the folds saved before S14b; the others don't take them", () => {
  const store = memory({ 'provenance.collapsed': '["c1"]' })
  assert.deepEqual(readFolded('category', store), ['c1'])
  assert.deepEqual(readFolded('occasion', store), [])
  writeFolded('category', [], store)
  assert.deepEqual(readFolded('category', store), [])
})

test('a broken or missing store folds nothing', () => {
  assert.deepEqual(readFolded('person', memory({ 'provenance.folded.person': '{nope' })), [])
  assert.deepEqual(readFolded('person', memory({ 'provenance.folded.person': '{"a":1}' })), [])
  assert.deepEqual(readFolded('person', null), [])
  assert.doesNotThrow(() => writeFolded('person', ['x'], { setItem: () => { throw new Error('full') } }))
})

test('Fold all and Open all are two buttons in the quiet line (changed 2026-12-04; it was one word that flipped)', () => {
  const t = template('views/ItemsView.vue')
  assert.match(t, /<button type="button" class="fold-all" data-fold-all @click="foldAll\(true\)">Fold all<\/button>/)
  assert.match(t, /<button type="button" class="fold-all" data-open-all @click="foldAll\(false\)">Open all<\/button>/)
  const s = read('views/ItemsView.vue')
  assert.match(s, /function foldAll\(fold\) \{\s*for \(const g of groups\.value\) fold \? folded\.add\(g\.id\) : folded\.delete\(g\.id\)\s*writeFolded\(by\.value, folded\)/)
  assert.doesNotMatch(s, /foldAllWord/)
})

test('Merge into… starts with nothing chosen, and Merge waits for a pick (changed 2026-12-04)', () => {
  const t = template('views/GroupingView.vue')
  assert.match(t, /<select v-model="mergeTarget"[^>]*data-merge-target>\s*<option :value="null" disabled>/)
  assert.match(t, /data-merge @click="merge"/)
  assert.match(t, /:disabled="choicesLoading \|\| !mergeTarget"/)
  const s = read('views/GroupingView.vue')
  assert.match(s, /mergeTarget\.value = null\s*merging\.value = true/)
  assert.doesNotMatch(s, /mergeTarget\.value = choices\.value\[0\]/)
})

// ---- a page ----

test("the page's words", () => {
  assert.equal(occasionDate({ occurred_on: '2025-12-25' }), 'December 25, 2025')
  assert.equal(occasionDate({ occurred_on: '2019-06-01', date_is_approximate: true }), 'About June 2019')
  assert.equal(occasionDate({ occurred_on: null }), '')
  assert.equal(pageLede('occasion', { occurred_on: '2025-12-25' }, 3), 'December 25, 2025 · 3 things')
  assert.equal(pageLede('occasion', {}, 1), '1 thing')
  assert.equal(pageLede('person', { relationship: 'Aunt' }, 2), 'Aunt · 2 things given')
  assert.equal(tileMeta('occasion', { giver_name: 'Sam' }), 'From Sam')
  assert.equal(tileMeta('occasion', { giver_name: null }), '')
  assert.equal(tileMeta('person', { occasion_name: 'Our wedding' }), 'Our wedding')
})

test('delete says the things are kept; merge says what moves and that it is for good', () => {
  assert.equal(deleteSays('occasion', 3), "The 3 things from it are kept; they just won't have an occasion.")
  assert.equal(deleteSays('occasion', 1), "The 1 thing from it is kept; it just won't have an occasion.")
  assert.equal(deleteSays('person', 2), "The 2 things they gave are kept; they just won't say who gave them.")
  assert.equal(deleteSays('person', 0), 'Nothing else is deleted.')
  assert.match(mergeSays('occasion', 'Wedding'), /Everything from “Wedding” moves.*can't be undone/)
  assert.match(mergeSays('person', 'Gma'), /Everything “Gma” gave moves to the person you pick/)
})

test('merge offers every other one, by name, never itself', () => {
  assert.deepEqual(mergeChoices(PEOPLE, 'zed').map((p) => p.id), ['gma'])
  assert.deepEqual(mergeChoices(OCCASIONS, 'none').map((o) => o.name), ['Christmas 2019', 'Our wedding'])
})

// ---- thank-yous ----

const THINGS = [
  { id: '1', name: 'Quilt', giver_id: 'g', giver_name: 'grandma', needs_thanks: true, thank_you_sent: false, version: 2 },
  { id: '2', name: 'Plates', giver_id: 'g', giver_name: 'grandma', needs_thanks: false, thank_you_sent: true, version: 1 },
  { id: '3', name: 'Mixer', giver_id: 's', giver_name: 'Sam', needs_thanks: true, thank_you_sent: false, version: 1 },
  { id: '4', name: 'Lamp', giver_id: null, needs_thanks: false, thank_you_sent: false, version: 1 },
  { id: '5', name: 'Watch', giver_id: 'g', giver_name: 'grandma', occasion_kind: 'inherited', needs_thanks: false, thank_you_sent: false, version: 1 },
]

test('thank-yous to send: with a giver and none sent, grouped by person by name', () => {
  const groups = thanksGroups(THINGS)
  assert.deepEqual(groups.map((g) => [g.name, g.items.map((t) => t.id)]), [['grandma', ['1']], ['Sam', ['3']]])
  assert.equal(thanksLeft(THINGS), 2)
})

test('a row ticked on this visit stays put, ticked, and the count goes down', () => {
  const ticked = afterTick(THINGS[0], { version: 3, thank_you_sent: true })
  assert.deepEqual([ticked.version, ticked.thank_you_sent, ticked.needs_thanks], [3, true, false])
  const now = [ticked, ...THINGS.slice(1)]
  assert.deepEqual(thanksGroups(now, new Set(['1']))[0].items.map((t) => t.id), ['1'])
  assert.equal(thanksLeft(now), 1)
  // Unticked again, it wants one again.
  assert.equal(afterTick(ticked, { version: 4, thank_you_sent: false }).needs_thanks, true)
  // An inheritance never does.
  assert.equal(afterTick(THINGS[4], { version: 2, thank_you_sent: false }).needs_thanks, false)
})

test('a stale tick says so in plain words', () => {
  assert.match(conflictSays('Quilt'), /“Quilt” was changed somewhere else since this page opened, so nothing was saved/)
})

// ---- the views ----

test('Items: the list top with the switch between the search and the quiet line, and Fold all in it', () => {
  const t = template('views/ItemsView.vue')
  assert.match(t, /<ListTop\b[^>]*title="Items"[^>]*search-label="Search your things"/)
  // Section 5.2: the labelled button beside Items' title is "Add items" (review).
  assert.match(t, /<template #action><Button to="\/items\/new" data-add>Add items<\/Button><\/template>/)
  assert.match(t, /<template #between><Segmented v-model="by" :options="GROUPINGS"/)
  assert.match(t, /<template v-if="groups.length" #quiet-after>[\s\S]*Fold all[\s\S]*Open all/)
  assert.doesNotMatch(t, /My things|class="[^"]*\bfab\b/)
  // Section 6.3: a folded group shows three 30 px photos; a real occasion or person has an Open link to its page.
  assert.match(t, /v-if="folded.has\(g.id\)"[^\n]*class="peek"[\s\S]*?<Thumb v-for="it in g.items.slice\(0, 3\)"[^>]*:size="30"/)
  assert.match(t, /<RouterLink v-if="g.to" :to="g.to"[^>]*>Open<\/RouterLink>/)
  const s = read('views/ItemsView.vue')
  assert.match(s, /readFolded\(v\)/)                      // switching grouping reads that grouping's folds
  assert.match(s, /writeFolded\(by.value, folded\)/)
  assert.match(s, /min-height: 48px/)
  assert.match(s, /font: 600 17px/)
})

test('the list top has a slot for Fold all in its quiet line', () => {
  assert.match(template('components/ui/ListTop.vue'), /<template v-if="\$slots\['quiet-after'\]"> · <slot name="quiet-after" \/><\/template>/)
})

test('an occasion and a person have their pages, and Items is called Items everywhere', () => {
  const r = read('router.js')
  assert.match(r, /path: '\/occasions\/:id'[^\n]*GroupingView[^\n]*kind: 'occasion'/)
  assert.match(r, /path: '\/people\/:id'[^\n]*GroupingView[^\n]*kind: 'person'/)
  for (const f of ['ItemDetailView', 'AddItemView', 'IntakeView', 'ScanView']) {
    assert.doesNotMatch(read('views', `${f}.vue`), /my things/i, f)
  }
})

test('the page: More has Rename, Merge into… and Delete; Delete is the danger sheet (focus on Cancel)', () => {
  const s = read('views/GroupingView.vue')
  assert.match(s, /\{ id: 'rename', label: 'Rename'[\s\S]*\{ id: 'merge', label: 'Merge into…'[\s\S]*\{ id: 'delete', label: 'Delete'[^}]*danger: true/)
  assert.match(template('views/GroupingView.vue'), /<ConfirmSheet v-model="deleting"[^>]*:message="deleteSays\(kind, things.length\)"[^>]*danger/)
})

test('the page: thank-yous with the gift icon and a real checkbox that saves with the version', () => {
  const t = template('views/GroupingView.vue')
  assert.match(t, /<Icon name="gift"[^>]*\/>\s*<span>Thank-yous to send · <span class="tabular-nums">\{\{ thanksLeft\(things\) \}\}/)
  assert.match(t, /<input type="checkbox"[^>]*:checked="t.thank_you_sent"[^>]*data-thank-tick/)
  const s = read('views/GroupingView.vue')
  assert.match(s, /api.updateItem\(t.id, \{ version: t.version, thank_you_sent: sent \}\)/)
  assert.match(s, /e instanceof ConflictError/)
  // Review: a stale tick reads the whole page again (the giver or occasion may have changed too), rather than patching
  // the one row with what the page had; and (found in the walk) the hidden checkbox then shows what is saved.
  assert.match(s, /e instanceof ConflictError\) \{[\s\S]*?await load\(\)[\s\S]*?box.checked = Boolean\(now\?.thank_you_sent\)[\s\S]*?conflictSays\(t.name\)/)
  assert.doesNotMatch(s, /afterConflict/)
  assert.match(s, /box.checked = t.thank_you_sent/)
  assert.match(t, /<Tile :to="`\/items\/\$\{t.id\}`"/)
})
