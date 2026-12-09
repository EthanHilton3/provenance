// V4b: Just added (lib/justAdded.js, components/JustAdded.vue, views/ItemsView.vue).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { JUST_ADDED_COUNT, justAdded, whenWords } from './justAdded.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')

const at = (day, h = 12) => new Date(2026, 11, day, h, 0, 0).toISOString()
const thing = (n, day) => ({ id: `i${n}`, name: `Thing ${n}`, created_at: at(day, n % 24) })

test('Just added is the 8 newest things, whatever order they come in', () => {
  const items = Array.from({ length: 12 }, (_, n) => thing(n + 1, n + 1))
  const shown = justAdded(items.slice().reverse())
  assert.equal(JUST_ADDED_COUNT, 8)
  assert.equal(shown.length, 8)
  assert.deepEqual(shown.map((t) => t.id), ['i12', 'i11', 'i10', 'i9', 'i8', 'i7', 'i6', 'i5'])
  assert.deepEqual(justAdded(items.slice(0, 3)).map((t) => t.id), ['i3', 'i2', 'i1'], 'fewer than 8: all of them')
})

test('Just added hides while searching and when there is nothing', () => {
  const items = [thing(1, 3), thing(2, 4)]
  assert.equal(justAdded(items, { query: 'lamp' }).length, 0)
  assert.equal(justAdded(items, { query: '   ' }).length, 2, 'spaces are not a search')
  assert.deepEqual(justAdded([]), [])
  assert.deepEqual(justAdded(undefined), [])
  assert.equal(justAdded([{ id: 'x', name: 'No date' }]).length, 0, 'a thing with no date cannot be placed')
})

test('the meta line says when: Today, Yesterday, then the date', () => {
  const now = new Date(2026, 11, 9, 15, 30)
  assert.equal(whenWords(at(9, 1), now), 'Today')
  assert.equal(whenWords(at(9, 23), now), 'Today')
  assert.equal(whenWords(at(8, 23), now), 'Yesterday')
  assert.equal(whenWords(at(3), now), 'Dec 3')
  assert.equal(whenWords(new Date(2025, 11, 3, 12).toISOString(), now), 'Dec 3, 2025', 'another year says so')
  assert.equal(whenWords(new Date(2026, 0, 31, 12).toISOString(), new Date(2026, 1, 1, 9)), 'Yesterday', 'across a month')
  assert.equal(whenWords('not a date', now), '')
})

test('Items shows Just added under the search and above the switch; a row of tiles 128 px wide (176 on a laptop), snapping', () => {
  const t = read('views', 'ItemsView.vue').split('<script')[0]
  assert.match(t, /<template #between>\s*<JustAdded v-if="justList\.length" :items="justList" \/>\s*<Segmented v-model="by"/)
  assert.match(read('views', 'ItemsView.vue'), /justAdded\(items\.value, \{ query: query\.value \}\)/)
  const c = read('components', 'JustAdded.vue')
  assert.match(c, /text-\[17px\] font-semibold/)
  assert.match(c, /\.row \{[^}]*gap: 10px;[^}]*overflow-x: auto; scroll-snap-type: x proximity;/)
  assert.match(c, /\.row > li \{ flex: none; width: 128px; scroll-snap-align: start; \}/)
  assert.match(c, /\.row \{ gap: 16px;/)
  assert.match(c, /\.row > li \{ width: 176px; \}/)
  assert.match(c, /:meta="whenWords\(it\.created_at, now\)" v-bind="coverPicture\(it\.id\)"/)
  assert.match(c, /data-grow-place="just-added"/)
})

test('Just added re-reads the date when the tab comes back or the window is focused, so Today and Yesterday stay right overnight', () => {
  const c = read('components', 'JustAdded.vue')
  assert.match(c, /const now = ref\(new Date\(\)\)/)
  assert.match(c, /document\.addEventListener\('visibilitychange', refresh\); window\.addEventListener\('focus', refresh\)/)
  assert.match(c, /document\.removeEventListener\('visibilitychange', refresh\); window\.removeEventListener\('focus', refresh\)/)
  assert.match(c, /if \(!document\.hidden\) now\.value = new Date\(\)/)
})
