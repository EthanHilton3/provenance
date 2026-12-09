// V4b: the item page's photos as slides (lib/slides.js, components/item/ItemPhotos.vue).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  VIEW_SWITCH, arrowKey, arrowState, dotsFor, keepInView, keysMove, slideIndexAt, slideLeft, slideNear, slideVersion,
} from './slides.js'
import { frameTag, stepIndex } from './itemPage.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')

test('a scroll position is on the nearest slide, kept inside the photos', () => {
  assert.equal(slideIndexAt(0, 300, 8), 0)
  assert.equal(slideIndexAt(149, 300, 8), 0)
  assert.equal(slideIndexAt(151, 300, 8), 1)
  assert.equal(slideIndexAt(900, 300, 8), 3)
  assert.equal(slideIndexAt(99999, 300, 8), 7, 'never past the last')
  assert.equal(slideIndexAt(-40, 300, 8), 0)
  assert.equal(slideIndexAt(500, 0, 8), 0, 'no width yet')
  assert.equal(slideIndexAt(500, 300, 0), 0, 'no photos')
  assert.equal(slideLeft(3, 300), 900)
  assert.equal(slideLeft(-1, 300), 0)
})

test('the tag says which photo: "Main photo · 1 of 8", "Photo 3 of 8"', () => {
  assert.equal(frameTag(0, 8), 'Main photo · 1 of 8')
  assert.equal(frameTag(2, 8), 'Photo 3 of 8')
  assert.equal(frameTag(0, 1), 'Main photo · 1 of 1')
})

test('the arrows fade at the first and last photo, and a single photo has none to use', () => {
  assert.deepEqual(arrowState(0, 8), { prev: false, next: true })
  assert.deepEqual(arrowState(3, 8), { prev: true, next: true })
  assert.deepEqual(arrowState(7, 8), { prev: true, next: false })
  assert.deepEqual(arrowState(0, 1), { prev: false, next: false })
  assert.deepEqual(arrowState(0, 0), { prev: false, next: false })
  // An arrow never goes past the ends.
  assert.equal(stepIndex(0, 8, -1), 0)
  assert.equal(stepIndex(7, 8, 1), 7)
  assert.equal(stepIndex(3, 8, 1), 4)
})

test('the dots: one per photo, the shown one current, none for a single photo', () => {
  const d = dotsFor(8, 2)
  assert.equal(d.length, 8)
  assert.deepEqual(d.filter((x) => x.current).map((x) => x.index), [2])
  assert.deepEqual(dotsFor(1, 0), [])
  assert.deepEqual(dotsFor(0, 0), [])
})

test('the arrow keys move the slides, unless typing, holding a modifier, under a dialog, or with one photo', () => {
  assert.equal(arrowKey('ArrowLeft'), -1)
  assert.equal(arrowKey('ArrowRight'), 1)
  assert.equal(arrowKey('ArrowUp'), 0)
  assert.equal(keysMove({ key: 'ArrowRight', count: 3 }), true)
  assert.equal(keysMove({ key: 'ArrowRight', count: 1 }), false)
  assert.equal(keysMove({ key: 'ArrowRight', count: 3, typing: true }), false)
  assert.equal(keysMove({ key: 'ArrowRight', count: 3, dialogOpen: true }), false)
  assert.equal(keysMove({ key: 'ArrowRight', count: 3, alt: true }), false, 'Alt+Arrow is the browser\'s Back')
  assert.equal(keysMove({ key: 'a', count: 3 }), false)
})

test('the thumbnail row keeps the shown photo in view', () => {
  // A row 300 px wide showing 0 to 300, thumbnails 58 px wide and 68 apart.
  assert.equal(keepInView(0, 300, 136, 58), 0, 'already in view: stays')
  assert.equal(keepInView(0, 300, 340, 58), 340 + 58 + 8 - 300, 'off to the right: scrolls just enough')
  assert.equal(keepInView(400, 300, 68, 58), 60, 'off to the left: scrolls back')
  assert.equal(keepInView(0, 300, 0, 58), 0, 'never below 0')
})

test('Cut out · As taken: only on a photo whose cutout is made and on; this view only', () => {
  const cut = { id: 'a', cutout_wanted: true, cutout_status: 'done', cutout_url: 'c' }
  assert.equal(slideVersion(cut), 'cut')
  assert.equal(slideVersion(cut, new Set(['a'])), 'taken')
  assert.equal(slideVersion(cut, new Set(['b'])), 'cut')
  assert.equal(slideVersion({ ...cut, cutout_wanted: false }), null, 'switched off in Edit: nothing to switch')
  assert.equal(slideVersion({ ...cut, cutout_status: 'working' }), null)
  assert.equal(slideVersion({ ...cut, cutout_url: null }), null)
  assert.equal(slideVersion(null), null)
  assert.deepEqual(VIEW_SWITCH.map((o) => o.label), ['Cut out', 'As taken'])
  // Only the shown photo and its neighbours draw their blurred copy, so eight photos stay light.
  assert.equal(slideNear(3, 3), true)
  assert.equal(slideNear(4, 3), true)
  assert.equal(slideNear(5, 3), false)
})

test('ItemPhotos draws every photo as a slide in the 3b recipe, with the arrows, dots, switch and a thumbnail row that follows', () => {
  const f = read('components', 'item', 'ItemPhotos.vue')
  assert.match(f, /\.slides \{[^}]*scroll-snap-type: x mandatory;/)
  assert.match(f, /\.slide \{[^}]*flex: 0 0 100%;[^}]*scroll-snap-align: start;/)
  assert.match(f, /v-for="\(p, i\) in photos" :key="p\.id" class="slide"/)
  // Arrows: round, 44 px, mid-height, 30% at the ends, a laptop's only.
  assert.match(f, /\.arrow:disabled \{ opacity: 0\.3;/)
  assert.match(f, /@media \(min-width: 1024px\) \{ \.round\.arrow \{ display: inline-flex; \} \}/)
  assert.match(f, /\.round\.arrow \{ display: none; position: absolute; top: 50%;/)
  assert.match(f, /width: 44px; height: 44px;/)
  assert.match(f, /document\.addEventListener\('keydown', onKey\)/)
  // Dots: 6 px, wrapping, the current one accent and a touch larger.
  assert.match(f, /\.dots \{ display: flex; flex-wrap: wrap;/)
  assert.match(f, /\.dot \{ width: 6px; height: 6px;/)
  assert.match(f, /\.dot\.on \{ background: rgb\(var\(--accent\)\); transform: scale\(1\.4\); \}/)
  // The switch: 28 px segments, top right.
  assert.match(f, /\.view-switch button \{[^}]*height: 28px;/)
  assert.match(f, /\.view-switch \{[^}]*right: 12px; top: 12px;/)
  assert.match(f, /v-for="o in VIEW_SWITCH"/)
  // The thumbnails scroll sideways, and a tap slides the frame.
  assert.match(f, /\.thumbs \{[^}]*overflow-x: auto;/)
  assert.match(f, /keepInView\(el\.scrollLeft/)
  assert.match(f, /@click="emit\('update:index', i\)"/)
  // The dots sit under the frame, before the progress line.
  const t = f.split('<script')[0]
  assert.ok(t.indexOf('data-dots') < t.indexOf('data-cutout-progress'), 'dots, then the progress line')
  assert.ok(t.indexOf('data-frame ') < t.indexOf('data-dots'))
  // Motion stops under reduced motion (the scroll then jumps).
  assert.match(f, /smooth && motionWanted\(\) \? 'smooth' : 'auto'/)
  assert.match(f, /prefers-reduced-motion: reduce\) \{[^\n]*\.dot,/)
})

test('the item page is washed with the item\'s tint behind its top (560 px, 45%, clear by 72%) and the frame is the grow\'s target', () => {
  const v = read('views', 'ItemDetailView.vue')
  assert.match(v, /class="item-wash" :style="\{ '--wash': tintWash\(item\.name\) \}"/)
  assert.match(v, /\.item-wash \{[^}]*height: 560px;[^}]*radial-gradient\(ellipse at 50% 0%, var\(--wash\) 0%, transparent 72%\)/)
  assert.match(read('style.css'), /\.app-body:has\(\.item-wash\) \{ position: relative; \}/)
  assert.match(read('components', 'item', 'ItemPhotos.vue'), /class="frame" data-frame data-grow-target="item"/)
})
