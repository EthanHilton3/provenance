// G1: several givers on one thing, and groups that give (lib/givers.js), plus the screens' wiring read from their
// source (docs/G1_PLAN.md; docs/VISUAL_DIRECTION.md section 7 "Items" and "The item page" part 6, section 4's group icon).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  deleteGroupSays, fromChips, giversWords, groupLede, groupPeople, isPicked, itemThankRows, membersLine, personHeadings,
  personLede, personSections, pickChips, pickerLists, picksBody, picksFromGivers, samePicks, sentWords, thankRows,
  toggleGroupPerson, togglePick, whoCouldBeIn, whoSays,
} from './givers.js'
import { NONE, groupItems } from './groupings.js'
import { buildPatch, createBody, draftFrom, emptyDraft } from './item.js'
import { confirmItem } from './intake.js'
import { ICONS } from '../components/ui/icons.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const template = (f) => read(f).split(/<script/)[0].replace(/<!--[\s\S]*?-->/g, '')

// Made-up names (the repo is public).
const AUNTS = {
  id: 'g1', name: 'Aunts and Uncles',
  members: [{ person: 'sue', name: 'Aunt Sue' }, { person: 'bob', name: 'Uncle Bob' }, { person: 'may', name: 'Aunt May' }],
}
const PEOPLE = [
  { id: 'sue', name: 'Aunt Sue' }, { id: 'bob', name: 'Uncle Bob' }, { id: 'may', name: 'Aunt May' }, { id: 'al', name: 'Cousin Al' },
]
const g = (person, name, extra = {}) => ({ person, name, group: null, group_name: null, sent: false, sent_on: null, to_send: true, ...extra })
const inAunts = (person, name, extra = {}) => g(person, name, { group: 'g1', group_name: 'Aunts and Uncles', ...extra })
// A gift from the group (two of its three people this time) and from Cousin Al on his own.
const GIVERS = [
  inAunts('sue', 'Aunt Sue', { sent: true, sent_on: '2026-12-01', to_send: false }),
  inAunts('bob', 'Uncle Bob'),
  g('al', 'Cousin Al'),
]

// ---- the From picker ----

test('the picks an item came from: a group once, with exactly who was in it, then each lone giver', () => {
  assert.deepEqual(picksFromGivers(GIVERS), [{ group: 'g1', people: ['sue', 'bob'] }, { person: 'al' }])
  assert.deepEqual(picksFromGivers([]), [])
  assert.deepEqual(picksFromGivers(undefined), [])
})

test('ticking: a group goes in with all its people now; a second tick takes it out', () => {
  let picks = togglePick([], 'group', 'g1')
  assert.deepEqual(picks, [{ group: 'g1', people: null }])
  assert.deepEqual(picksBody(picks), [{ group: 'g1' }], 'null people: the members as they are now')
  picks = togglePick(picks, 'person', 'al')
  assert.equal(isPicked(picks, 'person', 'al'), true)
  assert.equal(isPicked(picks, 'group', 'g1'), true)
  assert.deepEqual(togglePick(picks, 'group', 'g1'), [{ person: 'al' }])
  assert.deepEqual(togglePick(picks, 'person', 'al'), [{ group: 'g1', people: null }])
})

test('"Who was in it for this gift": ticks people in and out, never the last one', () => {
  let picks = [{ group: 'g1', people: null }]
  assert.deepEqual(groupPeople(picks[0], AUNTS), ['sue', 'bob', 'may'])
  picks = toggleGroupPerson(picks, 'g1', 'may', AUNTS)
  assert.deepEqual(picks, [{ group: 'g1', people: ['sue', 'bob'] }])
  picks = toggleGroupPerson(toggleGroupPerson(picks, 'g1', 'sue', AUNTS), 'g1', 'bob', AUNTS)
  assert.deepEqual(picks, [{ group: 'g1', people: ['bob'] }], 'the last one stays')
  assert.deepEqual(picksBody(picks), [{ group: 'g1', people: ['bob'] }])
})

test('Edit lists the group now, and anyone who was in it for this gift and has left since', () => {
  const left = { group: 'g1', people: ['sue', 'old'] }
  assert.deepEqual(whoCouldBeIn(left, AUNTS, { old: { name: 'Uncle Ned' } }).map((m) => m.name),
    ['Aunt Sue', 'Uncle Bob', 'Aunt May', 'Uncle Ned'])
})

test('a save sends the givers only when they changed; same picks in the same order are the same', () => {
  assert.equal(samePicks([{ group: 'g1', people: ['sue', 'bob'] }, { person: 'al' }], picksFromGivers(GIVERS)), true)
  assert.equal(samePicks([{ person: 'al' }, { group: 'g1', people: ['sue', 'bob'] }], picksFromGivers(GIVERS)), false)
  assert.equal(samePicks([{ group: 'g1', people: null }], [{ group: 'g1', people: ['sue'] }]), false)
})

test('the chips: a person by name, a group by its own name', () => {
  const chips = pickChips([{ group: 'g1', people: null }, { person: 'al' }, { person: 'gone' }],
    { peopleById: { al: { name: 'Cousin Al' } }, groupsById: { g1: AUNTS } })
  assert.deepEqual(chips.map((c) => [c.kind, c.name]), [['group', 'Aunts and Uncles'], ['person', 'Cousin Al'], ['person', 'Someone']])
})

test("the picker's lists: Groups (a member's name finds its group) then People, by name", () => {
  const lists = pickerLists('', [AUNTS], PEOPLE)
  assert.deepEqual(lists.people.map((p) => p.name), ['Aunt May', 'Aunt Sue', 'Cousin Al', 'Uncle Bob'])
  assert.deepEqual(lists.groups.map((x) => x.name), ['Aunts and Uncles'])
  const bob = pickerLists('bob', [AUNTS], PEOPLE)
  assert.deepEqual(bob.groups.map((x) => x.id), ['g1'])
  assert.deepEqual(bob.people.map((p) => p.id), ['bob'])
  assert.deepEqual(pickerLists('al', [AUNTS], PEOPLE).groups, [])
  assert.equal(membersLine(AUNTS.members), 'Aunt Sue, Uncle Bob and Aunt May')
  assert.equal(membersLine([...AUNTS.members, { name: 'Cousin Al' }]), 'Aunt Sue, Uncle Bob and 2 more')
  assert.equal(membersLine([{ name: 'Aunt Sue' }]), 'Aunt Sue')
})

test('the form keeps the picks: empty to start, from the item in Edit, in the body only when there are some', () => {
  assert.deepEqual(emptyDraft().givers, [])
  const item = { id: 'i', name: 'Quilt', category_id: 'c', version: 3, attributes: {}, givers: GIVERS }
  const d = draftFrom(item)
  assert.deepEqual(d.givers, [{ group: 'g1', people: ['sue', 'bob'] }, { person: 'al' }])
  assert.equal('givers' in createBody({ ...emptyDraft('c'), name: 'x' }), false)
  assert.deepEqual(createBody({ ...emptyDraft('c'), name: 'x', givers: [{ group: 'g1', people: null }] }).givers, [{ group: 'g1' }])
  assert.equal(buildPatch(item, d), null, 'nothing changed: nothing sent')
  assert.deepEqual(buildPatch(item, { ...d, givers: [{ person: 'al' }] }), { givers: [{ person: 'al' }], version: 3 })
  assert.deepEqual(buildPatch(item, { ...d, givers: [] }), { givers: [], version: 3 }, 'taking every giver out is a change')
  // The review card's confirm carries them too.
  assert.deepEqual(confirmItem({ ...emptyDraft('c'), name: 'x', givers: [{ person: 'al' }] }).givers, [{ person: 'al' }])
})

// ---- the item page ----

test('From is a chip per giver: a group once, by its name, opening its page', () => {
  assert.deepEqual(fromChips(GIVERS), [
    { key: 'g:g1', kind: 'group', name: 'Aunts and Uncles', to: '/groups/g1' },
    { key: 'p:al', kind: 'person', name: 'Cousin Al', to: '/people/al' },
  ])
  assert.equal(giversWords(GIVERS), 'From Aunts and Uncles and Cousin Al')
  assert.equal(giversWords([g('a', 'A'), g('b', 'B'), g('c', 'C'), g('d', 'D')]), 'From A, B and 2 more')
})

test("the thank-yous card: one row per person, a group's people folded under '‹group› · N of M sent'", () => {
  const rows = itemThankRows(GIVERS)
  assert.deepEqual(rows.map((r) => r.kind), ['group', 'person'])
  assert.equal(rows[0].line, 'Aunts and Uncles · 1 of 2 sent')
  assert.deepEqual(rows[0].givers.map((x) => x.name), ['Aunt Sue', 'Uncle Bob'])
  assert.equal(rows[1].giver.name, 'Cousin Al')
  // Thank-yous off and none sent: no rows (only the ones that ask, or are a record).
  assert.deepEqual(itemThankRows(GIVERS.map((x) => ({ ...x, to_send: false, sent: false }))), [])
  assert.equal(sentWords(GIVERS[0]), 'Sent December 1, 2026')
  assert.equal(sentWords(GIVERS[1]), 'Not sent yet')
  assert.equal(sentWords({ sent: true, sent_on: null }), 'Sent')
})

// ---- the pages ----

const THINGS = [
  { id: 't1', name: 'Quilt', version: 2, givers: GIVERS },
  { id: 't2', name: 'Lamp', version: 1, givers: [g('sue', 'Aunt Sue')] },
  { id: 't3', name: 'Vase', version: 1, givers: [inAunts('sue', 'Aunt Sue'), inAunts('may', 'Aunt May')] },
]

test("a page's thank-yous: a row per person and thing; a person's page has theirs, a group's its people's", () => {
  assert.deepEqual(thankRows('occasion', 'o', THINGS).map((r) => r.key), ['t1:sue', 't1:bob', 't1:al', 't2:sue', 't3:sue', 't3:may'])
  assert.deepEqual(thankRows('person', 'sue', THINGS).map((r) => r.key), ['t1:sue', 't2:sue', 't3:sue'])
  assert.deepEqual(thankRows('group', 'g1', THINGS).map((r) => r.key), ['t1:sue', 't1:bob', 't3:sue', 't3:may'])
  assert.equal(thankRows('person', 'sue', THINGS)[0].version, 2, "each row has its thing's version")
})

test("a person's page: 'From ‹name›' first, then a 'With ‹group›' per group; the lede counts both", () => {
  const { own, groups } = personSections('sue', THINGS)
  assert.deepEqual(own.map((t) => t.id), ['t2'])
  assert.deepEqual(groups.map((x) => [x.name, x.things.map((t) => t.id)]), [['Aunts and Uncles', ['t1', 't3']]])
  assert.equal(personLede({ id: 'sue', relationship: 'Aunt' }, THINGS), 'Aunt · 1 thing from them · 2 with a group')
  assert.equal(personLede({ id: 'al' }, THINGS), '1 thing from them')
})

test("a group's page: its lede, Who's in it and Delete say what happens to the gifts", () => {
  assert.equal(groupLede({ ...AUNTS, people: 3 }, 2), '3 people · 2 things from the group')
  assert.equal(whoSays(4), 'The 4 gifts so far stay as they were. Gifts from now on are from the people ticked here.')
  assert.equal(whoSays(1), 'The 1 gift so far stays as it was. Gifts from now on are from the people ticked here.')
  assert.match(whoSays(0), /from now on/)
  assert.equal(deleteGroupSays(4), 'Its 4 gifts stay, as gifts from each person who was in it. The people are kept.')
  assert.equal(deleteGroupSays(0), 'No gifts came from it. The people in it are kept.')
})

// ---- Items by Person ----

test('Items by Person: a group is a heading of its own, and a thing shows under every heading it belongs to', () => {
  const items = [
    { id: 'q', name: 'Quilt', givers: [{ person_id: 'sue', via_group_id: 'g1' }, { person_id: 'bob', via_group_id: 'g1' }, { person_id: 'al', via_group_id: null }] },
    { id: 'l', name: 'Lamp', givers: [{ person_id: 'sue', via_group_id: null }] },
    { id: 'm', name: 'Mug', givers: [] },
  ]
  assert.deepEqual(personHeadings(items[0]), ['g:g1', 'al'])
  const groups = groupItems(items, 'person', { people: PEOPLE, groups: [AUNTS] })
  assert.deepEqual(groups.map((x) => [x.name, x.items.map((i) => i.id)]),
    [['Aunt Sue', ['l']], ['Aunts and Uncles', ['q']], ['Cousin Al', ['q']], ['Not a gift', ['m']]])
  const aunts = groups.find((x) => x.id === 'g:g1')
  assert.equal(aunts.icon, 'group')
  assert.equal(aunts.to, '/groups/g1')
  assert.equal(groups.at(-1).id, NONE)
})

// ---- the screens ----

test('the group icon is a 24-grid line icon (section 4)', () => {
  assert.match(ICONS.group, /^M/)
})

test('the From picker: chips, the search, Groups then People, New person and New group…, and the hint (board 2)', () => {
  const t = template('components/FromPicker.vue')
  assert.match(t, /placeholder="Find or add a person or group"/)
  assert.ok(t.indexOf('>Groups</p>') < t.indexOf('>People</p>'), 'Groups first')
  assert.match(t, /membersLine\(g.members\)/)
  assert.match(t, /data-new-person/)
  assert.match(t, /New group…<\/Button>/)
  assert.match(t, /Pick as many as gave it\. Each gets their own thank-you\./)
  assert.match(t, /<template v-if="edit">[\s\S]*?Who was in it for this gift/)
  assert.match(t, /data-take-out/)
  const form = template('components/ItemForm.vue')
  assert.match(form, /<FromPicker v-if="from" :model-value="draft.givers \|\| \[\]" :edit="edit"/)
  assert.match(read('views', 'AddItemView.vue'), /<ItemForm v-model:draft="draft" :errors="fieldErrors" from \/>/)
  assert.match(read('components', 'item', 'EditItemSheet.vue'), /:release="release" from edit :saved-givers="savedPicks" \/>/)
  assert.match(read('components', 'IntakeCard.vue'), /<ItemForm [^>]*:release="cardRelease" from /)
})

test("the item page: From's chips with the group icon, and the thank-yous card with Mark sent and Undo (board 1)", () => {
  const t = template('views/ItemDetailView.vue')
  assert.match(t, /<RouterLink v-for="ch in c.chips"[^>]*:to="ch.to"[\s\S]*?<Icon v-if="ch.kind === 'group'" name="group"/)
  assert.match(t, /<section v-if="thankRowsHere.length"[^>]*data-item-thanks>/)
  assert.match(t, /· \{\{ row.sent \}\} of \{\{ row.total \}\} sent/)
  assert.match(t, /data-mark @click="askMark\(row.giver, true\)">Mark sent/)
  assert.match(t, /data-undo @click="askMark\(g, false\)">Undo/)
  assert.match(t, /<ConfirmSheet v-model="asking"[^>]*start-on-cancel[^>]*@confirm="confirmMark">/)
  assert.match(t, /<span>Sent on<\/span>\s*<input v-model="sentOn" type="date"/)
  const s = read('views', 'ItemDetailView.vue')
  assert.match(s, /await api.markThankYous\(rowsBody\(\[r\]\), askSent.value, askSent.value \? sentOn.value : null\)/)
})

test("a group's page: eyebrow Group, the members as chips, Change who's in it, and the Who's in it sheet (boards 3 and 5)", () => {
  const t = template('views/GroupingView.vue')
  assert.match(t, /<p v-if="kind === 'group'"[^>]*data-eyebrow>Group<\/p>/)
  assert.match(t, /data-member-chip>\{\{ m.name \}\}/)
  assert.match(t, /data-change-who @click="startWho">Change who's in it</)
  assert.match(t, /<Sheet v-model="changingWho" title="Who's in it"[^>]*:description="whoSays\(row\?.things \?\? 0\)"/)
  assert.match(t, /<PeopleTicks v-model="whoIds"[^>]*:keep="1"/)
  assert.match(read('views', 'GroupingView.vue'), /await api.setGroupMembers\(row.value.id, whoIds.value\)/)
})

test("a person's page: In ‹group› links, From ‹name›, then 'With ‹group› · N' folding like 6.3 (board 4)", () => {
  const t = template('views/GroupingView.vue')
  assert.match(t, /:to="`\/groups\/\$\{g.id\}`"[^>]*data-in-group>[\s\S]*?In \{\{ g.name \}\}/)
  assert.match(t, /From \{\{ row.name \}\}<\/h2>/)
  assert.match(t, /<button type="button" class="group-head" :aria-expanded="!foldedWith.has\(g.id\)"/)
  assert.match(t, /With \{\{ g.name \}\} <span class="count tabular-nums">· \{\{ g.things.length \}\}<\/span>/)
  assert.match(t, /v-if="foldedWith.has\(g.id\)" class="peek"[\s\S]*?:size="30"/)
})

test('Items by Person shows the group icon on a group heading', () => {
  assert.match(template('views/ItemsView.vue'), /<Icon v-if="g.icon" :name="g.icon"/)
  assert.match(read('views', 'ItemsView.vue'), /groups: groupStore.list \}/)
})

test('the API: thank-yous on (item, person), and the groups', () => {
  const api = read('lib', 'api.js')
  for (const m of ['listGroups', 'createGroup', 'getGroup', 'renameGroup', 'setGroupMembers', 'deleteGroup']) assert.match(api, new RegExp(`${m}: `))
  assert.match(api, /setGroupMembers: \(id, members\) => request\('PATCH', `\/groups\/\$\{enc\(id\)\}`, \{ members \}\)/)
})
