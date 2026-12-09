// S14b: Items by Category · Occasion · Person, the folds kept per grouping, and an occasion's or a person's page
// (lib/groupings.js), plus the views' wiring read from their source (docs/VISUAL_DIRECTION.md sections 6.1, 6.3, 7).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  GROUPINGS, NONE, deleteSays, foldKey, groupItems, itemThanks, longDate, mergeChoices, mergeSays, namesProblem,
  nextNeeded, occasionDate, pageLede, readFolded, showSwitch, tileMeta, todayIso, writeFolded,
} from './groupings.js'
import { anyRows, rowLine, rowMarkSays, rowMarkedSays, rowsBody, rowsSent, rowsToSend, thankRows } from './givers.js'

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
// G1: Items' list rows carry each thing's givers as [{person_id, via_group_id}].
const ITEMS = [
  { id: 'a', name: 'Quilt', category_id: 'c1', occasion_id: 'xmas', givers: [{ person_id: 'gma', via_group_id: null }] },
  { id: 'b', name: 'Mixer', category_id: 'c1', occasion_id: 'wed', givers: [{ person_id: 'zed', via_group_id: null }] },
  { id: 'c', name: 'Lamp', category_id: 'c2', occasion_id: null, givers: [] },
  { id: 'd', name: 'Vase', category_id: 'c2', occasion_id: 'wed', givers: [] },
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
  assert.match(read('views/ItemsView.vue'), /if \(by.value === 'occasion'\) loadOccasions\(\{ fresh: true \}\)\s*else if \(by.value === 'person'\) \{ loadPeople\(\{ fresh: true \}\); loadGroups\(\{ fresh: true \}\) \}/)
  assert.match(namesProblem('person', { groups: 'y' }), /people who gave things didn't load.*y/)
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
  // G1: an occasion's tile names every giver, a group once by its name.
  assert.equal(tileMeta('occasion', { givers: [{ person: 's', name: 'Sam' }] }), 'From Sam')
  assert.equal(tileMeta('occasion', { givers: [
    { person: 'a', name: 'Aunt Sue', group: 'g', group_name: 'Aunts and Uncles' },
    { person: 'b', name: 'Uncle Bob', group: 'g', group_name: 'Aunts and Uncles' },
    { person: 'c', name: 'Cousin Al', group: null },
  ] }), 'From Aunts and Uncles and Cousin Al')
  assert.equal(tileMeta('occasion', { givers: [] }), '')
  assert.equal(tileMeta('person', { occasion_name: 'Our wedding' }), 'Our wedding')
})

test('delete says the things are kept; merge says what moves and that it is for good', () => {
  assert.equal(deleteSays('occasion', 3), "The 3 things from it are kept; they just won't have an occasion.")
  assert.equal(deleteSays('occasion', 1), "The 1 thing from it is kept; it just won't have an occasion.")
  assert.equal(deleteSays('person', 2), "The 2 things they gave are kept; they just won't be one of the givers. They leave any group they are in.")
  assert.equal(deleteSays('person', 0), 'Nothing else is deleted.')
  assert.match(mergeSays('occasion', 'Wedding'), /Everything from “Wedding” moves.*can't be undone/)
  assert.match(mergeSays('person', 'Gma'), /Everything “Gma” gave moves to the person you pick/)
})

test("merging occasions whose thank-you switches differ says the things follow the kept one's (review)", () => {
  const wed = { name: 'Wedding', thank_yous: true }
  const party = { name: 'Party', thank_yous: false }
  assert.equal(mergeSays('occasion', 'Wedding', wed, party),
    "Everything from “Wedding” moves to the occasion you pick, then “Wedding” goes. This can't be undone. "
    + "Its things will follow “Party”'s thank-yous: off, unless one is set on its own page.")
  assert.match(mergeSays('occasion', 'Party', party, wed), /follow “Wedding”'s thank-yous: on,/)
  assert.doesNotMatch(mergeSays('occasion', 'Wedding', wed, { name: 'Shower', thank_yous: true }), /follow/)
  assert.doesNotMatch(mergeSays('occasion', 'Wedding', wed, null), /follow/)               // nothing picked yet
  assert.match(template('views/GroupingView.vue'), /mergeSays\(kind, row.name, row, choices.find\(\(o\) => o.id === mergeTarget\)\)/)
})

test('merge offers every other one, by name, never itself', () => {
  assert.deepEqual(mergeChoices(PEOPLE, 'zed').map((p) => p.id), ['gma'])
  assert.deepEqual(mergeChoices(OCCASIONS, 'none').map((o) => o.name), ['Christmas 2019', 'Our wedding'])
})

// ---- thank-yous (CK2; G1: a row per person and thing) ----

const giver = (person, name, extra = {}) => ({ person, name, group: null, group_name: null, sent: false, sent_on: null, to_send: false, ...extra })
const THINGS = [
  { id: '1', name: 'Quilt', occasion_name: 'Our wedding', needs_thank_you: true, version: 2, givers: [giver('g', 'grandma', { to_send: true })] },
  { id: '2', name: 'Plates', needs_thank_you: true, version: 1, givers: [giver('g', 'grandma', { sent: true, sent_on: '2026-11-02' })] },
  { id: '3', name: 'Mixer', needs_thank_you: true, version: 1, givers: [giver('s', 'Sam', { to_send: true })] },
  { id: '4', name: 'Lamp', needs_thank_you: false, version: 1, givers: [] },
  { id: '5', name: 'Watch', needs_thank_you: false, version: 1, givers: [giver('g', 'grandma')] },
  { id: '6', name: 'Bowl', needs_thank_you: true, version: 4, givers: [giver('s', 'Sam', { sent: true, sent_on: '2026-12-01' })] },
  { id: '7', name: 'Card', needs_thank_you: true, version: 1, givers: [giver('s', 'Sam', { sent: true })] },
  // Sent, then its switch turned off: still on the record (review).
  { id: '8', name: 'Vase', needs_thank_you: false, version: 3, givers: [giver('s', 'Sam', { sent: true, sent_on: '2026-10-05' })] },
]
const ROWS = thankRows('occasion', 'wed', THINGS)
const row = (id) => ROWS.find((r) => r.id === id)

test("to send and Sent follow the server's rule; Sent newest first, an undated one last", () => {
  assert.deepEqual(rowsToSend(ROWS).map((t) => t.id), ['1', '3'])          // by person, then name
  assert.deepEqual(rowsSent(ROWS).map((t) => t.id), ['6', '2', '8', '7'])
  assert.equal(anyRows(ROWS), true)
  assert.equal(anyRows(thankRows('occasion', 'wed', [THINGS[3], THINGS[4]])), false)
})

test('Sent is a record: a switch turned off never hides a sent one or its Undo (review)', () => {
  const off = thankRows('occasion', 'wed', THINGS.map((t) => ({ ...t, needs_thank_you: false, givers: t.givers.map((g) => ({ ...g, to_send: false })) })))
  assert.deepEqual(rowsToSend(off), [])
  assert.deepEqual(rowsSent(off).map((t) => t.id), ['6', '2', '8', '7'])
  assert.equal(anyRows(off), true)                                       // the section stays for the record
  const t = template('views/GroupingView.vue')
  assert.match(t, /<Button v-else variant="quiet" size="sm"[^>]*data-undo @click="ask\(\[t\], false\)">Undo<\/Button>/)
})

test("the occasion's switch shows on an occasion's page when it is on or a thing has a giver, never on a person's", () => {
  assert.equal(showSwitch('occasion', { thank_yous: false }, THINGS), true)
  assert.equal(showSwitch('occasion', { thank_yous: false }, [THINGS[3]]), false)
  assert.equal(showSwitch('occasion', { thank_yous: true }, []), true)
  assert.equal(showSwitch('person', { thank_yous: true }, THINGS), false)
  assert.equal(showSwitch('group', { thank_yous: true }, THINGS), false)
})

test("each row's line: who it is to, or the occasion, and a sent one's date", () => {
  assert.equal(rowLine('occasion', row('1')), 'To grandma')
  assert.equal(rowLine('person', row('1')), 'Our wedding')
  assert.equal(rowLine('occasion', row('6')), 'Sent December 1, 2026 · To Sam')
  assert.equal(rowLine('person', row('2')), 'Sent November 2, 2026')
  assert.equal(rowLine('occasion', row('7')), 'Sent · To Sam')          // marked before dates
  assert.equal(longDate('2026-12-04'), 'December 4, 2026')
})

test('"Sent on" starts at today on this device', () => {
  assert.equal(todayIso(new Date(2026, 0, 5, 23, 30)), '2026-01-05')
})

test('the sheet asks first, one or several, per person, and undo says the date goes', () => {
  assert.deepEqual(rowMarkSays([row('1')], true), {
    title: 'Mark grandma’s thank-you for “Quilt” sent?', message: 'It moves to Sent, with the date below.', confirm: 'Mark sent' })
  assert.deepEqual(rowMarkSays([row('1'), row('3')], true), {
    title: 'Mark 2 thank-yous sent?', message: 'They move to Sent, each with the date below.', confirm: 'Mark 2 sent' })
  assert.deepEqual(rowMarkSays([row('6')], false), {
    title: 'Undo Sam’s thank-you for “Bowl”?',
    message: 'It goes back to Thank-yous to send, and its date (December 1, 2026) is cleared.', confirm: 'Undo' })
  assert.equal(rowMarkSays([row('7')], false).message, 'It goes back to Thank-yous to send.')
  // One whose thing no longer wants thank-yous just stops being marked sent.
  assert.equal(rowMarkSays([row('8')], false).message, 'It is no longer marked sent, and its date (October 5, 2026) is cleared.')
  assert.equal(rowMarkedSays([row('8')], false), 'Sam’s thank-you for “Vase” is no longer marked sent.')
  assert.equal(rowMarkedSays([row('1'), row('3')], true), 'Marked 2 thank-yous sent.')
  assert.equal(rowMarkedSays([row('1')], true), 'Marked grandma’s thank-you for “Quilt” sent.')
})

test('several at once send each (thing, person) with the version the page read', () => {
  assert.deepEqual(rowsBody([row('1'), row('3')]), [{ item: '1', person: 'g', version: 2 }, { item: '3', person: 's', version: 1 }])
})

test('the item page: "Needs a thank-you" follows the occasion unless set; only a gift asks', () => {
  const g = [giver('g', 'grandma')]
  const gift = { givers: g, occasion: { name: 'Our wedding', thank_yous: true }, thank_you_needed: null }
  assert.deepEqual(itemThanks(gift), { on: true, own: false, line: 'As “Our wedding”' })
  assert.deepEqual(itemThanks({ ...gift, thank_you_needed: false }),
    { on: false, own: true, line: 'Off for this one; “Our wedding” has thank-yous on' })
  const bday = { givers: g, occasion: { name: 'Birthday', thank_yous: false }, thank_you_needed: true }
  assert.equal(itemThanks(bday).line, 'On for this one; “Birthday” has thank-yous off')
  assert.deepEqual(itemThanks({ givers: g, occasion: null, thank_you_needed: null }), { on: false, own: false, line: 'It has no occasion' })
  assert.equal(itemThanks({ givers: g, occasion: null, thank_you_needed: true }).line, 'On for this one')
  assert.equal(itemThanks({ givers: [], thank_you_needed: true }), null)
  // A flip that matches the occasion goes back to following it; one that doesn't is this item's own choice.
  assert.equal(nextNeeded(gift, false), false)
  assert.equal(nextNeeded({ ...gift, thank_you_needed: false }, true), null)
  assert.equal(nextNeeded(bday, false), null)
  assert.equal(nextNeeded({ givers: g, occasion: null }, true), true)
})

test('a new occasion can be any kind the database allows, graduation and shower too', () => {
  const kinds = [...read('lib', 'occasions.js').matchAll(/\{ value: '([a-z]+)', label: '[^']+' \}/g)].map((m) => m[1])
  const sql = read('..', '..', 'supabase', 'migrations', '20261204200000_thank_yous.sql')
  const allowed = /occasions_kind_check\s+check \(kind in \(([^)]*)\)/.exec(sql)[1]
  assert.deepEqual(kinds.sort(), [...allowed.matchAll(/'([a-z]+)'/g)].map((m) => m[1]).sort())
  assert.match(template('components/OccasionPicker.vue'), /<select v-model="kind" class="input" data-occasion-kind>/)
  assert.match(read('components', 'OccasionPicker.vue'), /api\.createOccasion\(\{ name: name\.value\.trim\(\), kind: kind\.value/)
})

// ---- the views ----

test('Items: the list top with the switch between the search and the quiet line, and Fold all in it', () => {
  const t = template('views/ItemsView.vue')
  assert.match(t, /<ListTop\b[^>]*title="Items"[^>]*search-label="Search your things"/)
  // Section 5.2: the labelled button beside Items' title is "Add items" (review).
  assert.match(t, /<template #action><Button data-add @click="openAdd">Add items<\/Button><\/template>/)
  assert.match(t, /<template #between>\s*<JustAdded v-if="justList.length" :items="justList" \/>\s*<Segmented v-model="by" :options="GROUPINGS"/)   // V4: Just added first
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
  assert.match(r, /path: '\/groups\/:id'[^\n]*GroupingView[^\n]*kind: 'group'/)          // G1
  for (const f of ['ItemDetailView', 'AddItemView', 'IntakeView', 'ScanView']) {
    assert.doesNotMatch(read('views', `${f}.vue`), /my things/i, f)
  }
})

test('the page: More has Rename, Merge into… and Delete; Delete is the danger sheet (focus on Cancel)', () => {
  const s = read('views/GroupingView.vue')
  assert.match(s, /\{ id: 'rename', label: 'Rename'[\s\S]*\{ id: 'merge', label: 'Merge into…'[\s\S]*\{ id: 'delete', label: 'Delete'[^}]*danger: true/)
  assert.match(template('views/GroupingView.vue'), /<ConfirmSheet v-model="deleting"[^>]*:message="kind === 'group' \? deleteGroupSays\(row\?\.things \?\? 0\) : deleteSays\(kind, things.length\)"[^>]*danger/)
  // G1: a group has no Merge.
  assert.match(s, /const MORE = computed\(\(\) => \(props.kind === 'group' \? ALL_MORE.filter\(\(m\) => m.id !== 'merge'\) : ALL_MORE\)\)/)
})

test('the page: the thank-yous above the tiles, two foldable groups, Sent folded, the switch and Select (CK2)', () => {
  const t = template('views/GroupingView.vue')
  // Above every thing as tiles; shown when any thing needs one, or for the occasion's switch.
  assert.ok(t.indexOf('data-thanks') < t.indexOf('<TileGrid>'))
  assert.match(t, /<section v-if="anyRows\(rows\) \|\| switchShown"[^>]*data-thanks>/)
  assert.match(t, /<Icon name="gift"[^>]*\/>Thank-yous/)
  // Section 6.3 folds: a heading button with aria-expanded, the chevron, "name · N", three photos when folded.
  assert.match(t, /<button type="button" class="group-head" :aria-expanded="openThanks.has\(g.id\)"/)
  assert.match(t, /\{\{ g.name \}\} <span class="count tabular-nums">· \{\{ g.items.length \}\}<\/span>/)
  assert.match(t, /v-if="!openThanks.has\(g.id\) && g.items.length" class="peek"[\s\S]*?<Thumb v-for="t in g.items.slice\(0, 3\)"[^>]*:size="30"/)
  const s = read('views/GroupingView.vue')
  assert.match(s, /\{ id: 'send', name: 'Thank-yous to send', items: toSend.value \}/)
  assert.match(s, /\{ id: 'sent', name: 'Sent', items: rowsSent\(rows.value\) \}/)
  assert.match(s, /const rows = computed\(\(\) => thankRows\(props.kind, props.id, things.value\)\)/)
  assert.match(s, /const openThanks = reactive\(new Set\(\['send'\]\)\)/)                    // Sent starts folded
  assert.match(s, /openThanks.clear\(\)\s*openThanks.add\('send'\)/)                          // and again on each page
  assert.match(s, /min-height: 48px/)
  assert.match(s, /font: 600 17px/)
  // The switch: on an occasion's page; it saves and reads the page again.
  assert.match(t, /<div v-if="switchShown"[^>]*data-thanks-switch>[\s\S]*?Thank-yous for this occasion[\s\S]*?<Switch :model-value="Boolean\(row.thank_yous\)" labelledby="thanks-switch"/)
  assert.match(s, /api.setOccasionThankYous\(row.value.id, on\)[\s\S]*?await load\(\)/)
  // Select ticks several; the bar marks them in one go.
  assert.match(t, /<Button v-if="toSend.length" variant="quiet" size="sm" :aria-pressed="selecting" data-select/)
  assert.match(t, /<input type="checkbox" class="sr-only" :checked="picked.has\(t.key\)" data-thank-tick/)
  assert.match(t, /data-mark-several @click="ask\(toSend.filter\(\(t\) => picked.has\(t.key\)\), true\)"/)
  // One row: Mark sent (to send) or Undo (sent), each asking first.
  assert.match(t, /data-mark @click="ask\(\[t\], true\)">Mark sent<\/Button>/)
  assert.match(t, /data-undo @click="ask\(\[t\], false\)">Undo<\/Button>/)
  assert.match(t, /<Tile :to="`\/items\/\$\{t.id\}`"/)
  assert.doesNotMatch(s, /api.updateItem/)                  // no tick saving on its own any more
})

test('the page: marking asks first in a sheet that starts on Cancel, with "Sent on" (today unless changed); one call', () => {
  const t = template('views/GroupingView.vue')
  assert.match(t, /<ConfirmSheet v-model="asking"[^>]*start-on-cancel[^>]*@confirm="confirmMark">/)
  assert.doesNotMatch(t.match(/<ConfirmSheet v-model="asking"[^>]*>/)[0], /\bdanger\b/)
  assert.match(t, /<label v-if="askSent" class="form-row"><span>Sent on<\/span>\s*<input v-model="sentOn" type="date"[^>]*:max="todayIso\(\)"/)
  const s = read('views/GroupingView.vue')
  assert.match(s, /sentOn.value = todayIso\(\)/)
  assert.match(s, /await api.markThankYous\(rowsBody\(list\), askSent.value, askSent.value \? sentOn.value : null\)/)
  // A conflict (or a thing gone) saves none: the page is read again and says which, from the server's message.
  assert.match(s, /e.status === 409 \|\| e.status === 404\) \{[\s\S]*?await load\(\)\s*error.value = e.message/)
  // The api sends the ids in the body, never in the URL; undo sends no date.
  const api = read('lib', 'api.js')
  assert.match(api, /markThankYous: \(rows, sent, sentOn = null\) => request\('POST', '\/thank-yous', sent \? \{ rows, sent, sent_on: sentOn \} : \{ rows, sent \}\)/)
})

test('the item page: "Needs a thank-you" under From, a switch that saves with the version', () => {
  const t = template('views/ItemDetailView.vue')
  // U3: the details are two-column cells; the switch is its own cell, right after From (lib/itemPage.js detailCells).
  assert.match(t, /<div v-else-if="c.kind === 'thanks'"[^>]*data-needs-thanks>[\s\S]*?Needs a thank-you[\s\S]*?<Switch :model-value="thanksChoice.on" labelledby="needs-thanks"/)
  const s = read('views/ItemDetailView.vue')
  assert.match(s, /api.updateItem\(props.id, \{ version: item.value.version, thank_you_needed: nextNeeded\(item.value, on\) \}\)/)
  // Review: a conflict reads the item again with its occasion (name and switch), not the bare conflict row, so the
  // line and the next flip follow the occasion it has now.
  assert.match(s, /e instanceof ConflictError\) \{[\s\S]*?item.value = await api.getItem\(props.id\)/)
})
