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

test('faint is a touch darker in light (#5E645C) and a touch lighter, for more contrast, in dark (#9795A1), and passes on raised', () => {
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
  assert.equal(ADDED_PHOTO_HINT, "Add up to 15. These are for you; they aren't sent to the AI.")   // Ethan, 2026-12-04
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

test('the screens show them: the photo step (the line and the camera count), the review card, and the barcode card', () => {
  const intake = read('components', 'PhotoBatch.vue')
  assert.match(intake, /Each photo is its own item\. Front and back of one thing\? Stack them\. \{\{ ENOUGH_HINT \}\}/, 'the stacking sentence stays')
  assert.match(intake, /\{\{ stackHint\(stackSize\(uploads\.state\.list, cameraStack\)\) \}\}/)
  assert.match(read('components', 'IntakeCard.vue'), /ADDED_PHOTO_HINT : ADDED_FULL_HINT/)
  const sheet = read('components', 'AddItemsSheet.vue')
  assert.match(sheet, /Scan a barcode<\/Button>[\s\S]*\{\{ lines\.barcode \}\}/)
})

test('no screen that offers a barcode scan leaves out its second line', () => {
  // Today the Items card is the one place a scan is offered (the Scan page is the scan itself).
  const offers = ['views/ItemsView.vue', 'views/IntakeView.vue', 'components/PhotoBatch.vue', 'components/AddItemsSheet.vue', 'components/IntakeCard.vue']
    .filter((f) => /to="\/scan"/.test(read(...f.split('/'))))
  assert.deepEqual(offers, ['components/AddItemsSheet.vue'])
})

test('a review card takes at most 15 added photos (Ethan, 2026-12-04), the same as the backend, and says so', async () => {
  const { MAX_ADDED, canAddPhoto } = await import('./stacks.js')
  const { ADDED_FULL_HINT } = await import('./hints.js')
  const backend = readFileSync(join(src, '..', '..', 'backend', 'app', 'intake.py'), 'utf8')
  assert.equal(MAX_ADDED, Number(backend.match(/^MAX_EXTRA = (\d+)/m)[1]), 'the client cap is the backend\'s MAX_EXTRA')
  assert.equal(MAX_ADDED, 15)
  const full = Array.from({ length: 15 }, (_, i) => ({ id: `p${i}` }))
  assert.equal(canAddPhoto(full.slice(0, 14)), true)
  assert.equal(canAddPhoto(full), false, 'a 16th is refused')
  assert.equal(ADDED_FULL_HINT, "That's 15 photos, the most for one card.")
  const card = read('components', 'IntakeCard.vue')
  assert.match(card, /<li v-if="canAddPhoto\(added\)">/, 'the slot goes at the cap')
  assert.match(card, /canAddPhoto\(added\) \? ADDED_PHOTO_HINT : ADDED_FULL_HINT/)
  // Several at once since Ethan's check of batch U (2026-12-09): addPlan takes only what fits under the cap.
  assert.match(card, /const \{ take, over \} = addPlan\(picked\.length, added\.value\.length\)\s*\n\s*if \(!take\) return/, 'a stray 16th file is ignored')
})

test('the Add items sheet carries the front-and-back hint under Take a photo (review 2), and the photo step names the cap from MAX_STACK (review 6)', () => {
  assert.match(read('components', 'AddItemsSheet.vue'), /<span>Take a photo<\/span>[\s\S]*\{\{ lines\.enough \}\}[\s\S]*Scan a barcode/)
  const intake = read('components', 'PhotoBatch.vue')
  assert.match(intake, /That's \{\{ MAX_STACK \}\} photos, the most for one item\./)
  assert.doesNotMatch(intake, /That's 4 photos/)
})

test('canAddTo uses stackSize and the doc comment sits on it (review 6)', () => {
  const s = read('lib', 'stacks.js')
  assert.match(s, /export const canAddTo = \(list, stackId\) => stackSize\(list, stackId\) < MAX_STACK/)
  assert.ok(s.indexOf('export const stackSize') < s.indexOf('export const canAddTo'))
})

test('the dark faint is called lighter, not darker (review 3), and 03\'s table says so (review 4)', () => {
  const css = read('theme', 'schemes.css')
  assert.match(css, /--faint:\s+151 149 161;[^\n]*lighter/)
  assert.doesNotMatch(css, /151 149 161;[^\n]*darker/)
  const doc = readFileSync(join(src, '..', '..', 'docs', 'sister-app', '03-design-system.md'), 'utf8')
  assert.match(doc, /\| `faint` \| third step[^\n]*`#9795A1`/)
  assert.match(doc, /dark a touch lighter \(was `#8E8C98`\)/)
})
