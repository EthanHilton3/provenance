// T5: Ethan's look picks after batch B (VISUAL_DIRECTION section 1, "Changed 2026-12-03"): a darker faint with no
// exemption in the colour check, and the photo and barcode hints on today's screens.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { ADDED_PHOTO_HINT, BARCODE_HINT, ENOUGH_HINT, stackHint } from './hints.js'
import { stackSize } from './stacks.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const check = readFileSync(join(src, '..', '..', 'scripts', 'check_colors.mjs'), 'utf8')

// The same formula the colour check uses.
const channel = (v) => { const c = v / 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4 }
const lum = ([r, g, b]) => 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)
const ratio = (a, b) => { const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x); return (hi + 0.05) / (lo + 0.05) }
const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16))

test('faint is a touch darker in both schemes (light #5E645C, dark #9795A1), and passes on raised', () => {
  const css = read('theme', 'schemes.css')
  assert.match(css, /--faint:\s+94 100 92;/)
  assert.match(css, /--faint:\s+151 149 161;/)
  assert.doesNotMatch(css, /97 103 95|142 140 152/, 'the old values are gone')
  assert.deepEqual(hex('#5E645C'), [94, 100, 92])
  assert.deepEqual(hex('#9795A1'), [151, 149, 161])
  assert.ok(ratio(hex('#5E645C'), hex('#E3DFD6')) >= 4.5, 'light faint on raised')
  assert.ok(ratio(hex('#9795A1'), hex('#29302A')) >= 4.5, 'dark faint on raised')
  assert.equal(ratio(hex('#5E645C'), hex('#E3DFD6')).toFixed(2), '4.57')
  assert.equal(ratio(hex('#9795A1'), hex('#29302A')).toFixed(2), '4.60')
})

test('the colour check holds every text role, faint included, to 4.5:1 on raised (no exemption)', () => {
  assert.doesNotMatch(check, /RAISED_TEXT/)
  assert.match(check, /const SURFACES_ALL = \[\.\.\.SURFACES, 'raised'\]/)
  assert.match(check, /TEXT\.flatMap\(\(t\) => SURFACES_ALL\.map/)
})

test('03 section 5.3 gives the two new faint values, marked as changed 2026-12-03', () => {
  const doc = readFileSync(join(src, '..', '..', 'docs', 'sister-app', '03-design-system.md'), 'utf8')
  const row = doc.split('\n').find((l) => l.startsWith('| `faint` | `#5E645C`'))
  assert.ok(row, 'the faint row has the new light value')
  assert.match(row, /`#9795A1`/)
  assert.match(row, /changed 2026-12-03/)
})

test('the hints say what the plan says', () => {
  assert.equal(ENOUGH_HINT, 'Front and back is enough to identify it. Add detail photos later, on the card.')
  assert.equal(ADDED_PHOTO_HINT, "Add as many as you like. These are for you; they aren't sent to the AI.")
  assert.equal(BARCODE_HINT, 'Most exact, if it has one.')
  assert.equal(stackHint(2), '2 of 4 · front and back is enough')
  assert.equal(stackHint(4), '4 of 4 · front and back is enough')
})

test('stackSize counts one stack\'s photos', () => {
  const list = [{ stack: 'a' }, { stack: 'b' }, { stack: 'a' }]
  assert.equal(stackSize(list, 'a'), 2)
  assert.equal(stackSize(list, 'b'), 1)
  assert.equal(stackSize(list, 'zz'), 0)
})

test('the screens show them: Add from photos (the line and the camera count), the review card, and the barcode card', () => {
  const intake = read('views', 'IntakeView.vue')
  assert.match(intake, /Each photo is its own item\. Front and back of one thing\? Stack them\. \{\{ ENOUGH_HINT \}\}/, 'the stacking sentence stays')
  assert.match(intake, /\{\{ stackHint\(stackSize\(uploads\.state\.list, cameraStack\)\) \}\}/)
  assert.match(read('components', 'IntakeCard.vue'), /\{\{ ADDED_PHOTO_HINT \}\}/)
  const items = read('views', 'ItemsView.vue')
  assert.match(items, /<span class="name">Scan a barcode<\/span>[\s\S]*\{\{ BARCODE_HINT \}\}/)
})

test('no screen that offers a barcode scan leaves out its second line', () => {
  // Today the Items card is the one place a scan is offered (the Scan page is the scan itself).
  const offers = ['views/ItemsView.vue', 'views/IntakeView.vue', 'components/IntakeCard.vue'].filter((f) => /to="\/scan"/.test(read(...f.split('/'))))
  assert.deepEqual(offers, ['views/ItemsView.vue'])
})
