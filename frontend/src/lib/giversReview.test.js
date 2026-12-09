// G1's review fixes on the screens (progress/g1-givers.md "Review"). Made-up names: the repo is public.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { emptyGroup, picksFromGivers, togglePick } from './givers.js'
import { countThings, groupItems } from './groupings.js'
import { buildPatch, differences, display, keepNames } from './item.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const template = (f) => read(f).split(/<script/)[0].replace(/<!--[\s\S]*?-->/g, '')

const g = (person, name, extra = {}) => ({ person, name, group: null, group_name: null, sent: false, sent_on: null, to_send: true, ...extra })
const inAunts = (person, name, extra = {}) => g(person, name, { group: 'g1', group_name: 'Aunts and Uncles', ...extra })

// 1: the fields and the givers are one save, so a refused save leaves the page's version as it was and the retry
// goes on that version.
test('a save the server refused (a giver was deleted) is retried on the same version, without the one who is gone', () => {
  const base = { id: 'i', version: 4, name: 'Lamp', attributes: {}, givers: [g('sue', 'Aunt Sue')] }
  const draft = { ...base, name: 'Brass lamp', givers: [{ person: 'sue' }, { person: 'gone' }] }
  assert.equal(buildPatch(base, draft).version, 4)
  const retry = buildPatch(base, { ...draft, givers: [{ person: 'sue' }, { person: 'al' }] })
  assert.deepEqual(retry, { name: 'Brass lamp', givers: [{ person: 'sue' }, { person: 'al' }], version: 4 })
  const page = read('components', 'item', 'EditItemSheet.vue')   // U3: Edit's save moved into the sheet
  const refused = page.slice(page.indexOf('} else {\n      saveError.value = e.message'), page.indexOf('} finally {\n    saving.value = false'))
  assert.match(refused, /e.status === 422 && e.body\?.detail\?.reason\) \{ loadPeople\(\{ fresh: true \}\); loadGroups\(\{ fresh: true \}\) \}/)
  assert.doesNotMatch(refused, /base.value =/, 'nothing was saved, so the page keeps its version')
})

// 3: Items by Person puts a thing under each heading it belongs to; "Show N things" counts it once.
test('"Show N things" counts each thing once, though it sits under several headings', () => {
  const items = [
    { id: 'q', givers: [{ person_id: 'sue', via_group_id: 'g1' }, { person_id: 'al', via_group_id: null }] },
    { id: 'l', givers: [{ person_id: 'sue', via_group_id: null }] },
  ]
  const groups = groupItems(items, 'person', { people: [{ id: 'sue', name: 'Aunt Sue' }, { id: 'al', name: 'Cousin Al' }],
    groups: [{ id: 'g1', name: 'Aunts and Uncles' }] })
  assert.equal(groups.reduce((n, x) => n + x.items.length, 0), 3)
  assert.equal(countThings(groups), 2)
  assert.equal(countThings([]), 0)
  assert.match(read('views', 'ItemsView.vue'), /Show \$\{plural\(countThings\(groups.value\), 'thing'\)\}/)
})

// 4: a group with no one in it can't be picked.
test('a group with no one in it is greyed in the picker and can not be ticked (only taken out, if it was)', () => {
  assert.equal(emptyGroup({ members: [] }), true)
  assert.equal(emptyGroup({}), true)
  assert.equal(emptyGroup({ members: [{ person: 'sue', name: 'Aunt Sue' }] }), false)
  const t = template('components/FromPicker.vue')
  assert.match(t, /class="pick-row" :class="\{ off: emptyGroup\(g\) && !isPicked\(picks, 'group', g.id\) \}"/)
  assert.match(t, /:disabled="emptyGroup\(g\) && !isPicked\(picks, 'group', g.id\)" data-pick-group/)
  assert.match(read('components', 'FromPicker.vue'), /\.pick-row\.off \{ @apply cursor-default opacity-40; \}/)
})

// 5: after a 409 the conflict's row carries who gave it; the panel says so, and the page shows theirs.
test('the conflict panel lists a change of givers, and a save on top shows the givers as they are now', () => {
  const base = { id: 'i', version: 3, name: 'Quilt', attributes: {}, givers: [g('sue', 'Aunt Sue')] }
  const current = { ...base, version: 4, givers: [g('sue', 'Aunt Sue'), g('al', 'Cousin Al')] }
  assert.deepEqual(differences(base, current), [{ key: 'givers', label: 'From', from: 'Aunt Sue', to: 'Aunt Sue, Cousin Al' }])
  assert.equal(display('givers', 'Aunt Sue, Cousin Al'), 'Aunt Sue, Cousin Al')
  // A draft holds picks, not rows: the same people is no change; another pick is.
  assert.deepEqual(differences(base, { ...base, givers: [{ person: 'sue' }] }), [])
  assert.deepEqual(differences(base, { ...base, givers: [{ person: 'al' }] }).map((d) => d.key), ['givers'])
  // A side without givers (an older reply) says nothing about them.
  assert.deepEqual(differences(base, { ...base, givers: undefined }), [])
  // Use their version: their givers.
  assert.deepEqual(keepNames(current, base).givers, current.givers)
  const page = read('components', 'item', 'EditItemSheet.vue')   // U3: Edit's save moved into the sheet
  assert.match(page, /const shown = onto \? keepNames\(onto, props.item\) : props.item/)
  assert.match(page, /const saved = keepNames\(row, shown\)[\s\S]*?emit\('saved', \{ item: saved/)
})

// 6: taking a group out in Edit and ticking it again brings back who was in it for this gift.
test('a group ticked again in Edit comes back with who was in it then, not everyone in it now', () => {
  const saved = picksFromGivers([inAunts('sue', 'Aunt Sue', { sent: true, sent_on: '2026-11-02' }), inAunts('may', 'Aunt May')])
  let picks = togglePick(saved, 'group', 'g1', saved)
  assert.deepEqual(picks, [])
  picks = togglePick(picks, 'group', 'g1', saved)
  assert.deepEqual(picks, [{ group: 'g1', people: ['sue', 'may'] }])
  assert.equal(buildPatch({ version: 2, attributes: {}, givers: [inAunts('sue', 'Aunt Sue'), inAunts('may', 'Aunt May')] },
    { attributes: {}, givers: picks }), null, 'no change, so nothing is sent')
  // A group the item never had: everyone in it now.
  assert.deepEqual(togglePick([], 'group', 'g2', saved), [{ group: 'g2', people: null }])
  const t = template('components/FromPicker.vue')
  assert.match(t, /togglePick\(picks, c.kind, c.id, saved\)/)
  assert.match(t, /togglePick\(picks, 'group', g.id, saved\)/)
  assert.match(read('components', 'ItemForm.vue'), /:saved="savedGivers"/)
  assert.match(read('components', 'item', 'EditItemSheet.vue'), /const savedPicks = computed\(\(\) => picksFromGivers\(base.value\?.givers\)\)/)
})
