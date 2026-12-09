// V4b: the two grows and the tile press (lib/grow.js, style.css, Tile.vue) and the item page's wash (lib/thumb.js).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { GROW_EASING, GROW_MS, GROW_NAME, MAX_WAIT_MS, PENDING_MS, growPath, growableClick, pickCandidate, planGrow, routeKind, supported, waitsForTarget } from './grow.js'
import { WASH, tintFor, tintWash } from './thumb.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')

test('only an item\'s or a collection\'s page can be grown into', () => {
  assert.deepEqual(growPath('/items/abc-1'), { kind: 'item', id: 'abc-1' })
  assert.deepEqual(growPath('/collections/c9/'), { kind: 'collection', id: 'c9' })
  assert.equal(growPath('/items/new'), null, 'the add form is not a thing')
  assert.equal(growPath('/items'), null)
  assert.equal(growPath('/sets/5'), null)
  assert.equal(growPath('/items/abc/photos'), null)
  assert.equal(growPath(undefined), null)
  assert.equal(routeKind({ name: 'item' }), 'item')
  assert.equal(routeKind({ name: 'collection' }), 'collection')
  assert.equal(routeKind({ name: 'items' }), null)
})

test('a tapped tile\'s page grows forward; leaving that page for the list it grew from shrinks back; anything else just changes', () => {
  const now = 1000
  const pending = { kind: 'item', id: 'a', at: now - 50 }
  const toItem = { path: '/items/a', fullPath: '/items/a' }
  assert.equal(planGrow({ pending, to: toItem, from: { name: 'items', fullPath: '/items' }, now }), 'forward')
  assert.equal(planGrow({ pending: { kind: 'item', id: 'b', at: now }, to: toItem, from: {}, now }), null, 'another thing opened')
  assert.equal(planGrow({ pending: { ...pending, at: now - PENDING_MS - 1 }, to: toItem, from: {}, now }), null, 'a tap long ago')
  assert.equal(planGrow({ pending: { kind: 'collection', id: 'a', at: now }, to: toItem, from: {}, now }), null, 'the wrong kind of page')
  assert.equal(planGrow({ to: toItem, from: {}, now }), null, 'a plain navigation')
  const origin = { kind: 'item', id: 'a', listPath: '/collections/c1' }
  const back = { name: 'collection', fullPath: '/collections/c1' }
  assert.equal(planGrow({ origin, to: back, from: { name: 'item', params: { id: 'a' } }, now }), 'back')
  assert.equal(planGrow({ origin, to: { fullPath: '/items' }, from: { name: 'item', params: { id: 'a' } }, now }), null, 'to a different list')
  assert.equal(planGrow({ origin, to: back, from: { name: 'item', params: { id: 'z' } }, now }), null, 'from another thing')
  assert.equal(planGrow({ origin, to: back, from: { name: 'collection', params: { id: 'a' } }, now }), null, 'from another kind of page')
})

test('Back shrinks into the same tile that was tapped, on screen if it can be told', () => {
  const c = (place, top, visible = true) => ({ place, top, bottom: top + 100, visible })
  // Just added and the list below both have the thing; the one tapped was in Just added.
  assert.equal(pickCandidate([c('', 700), c('just-added', 100)], 'just-added', 800), 1)
  assert.equal(pickCandidate([c('', 700), c('just-added', 100)], '', 800), 0)
  // The same place, but off screen: still that one rather than a different place's.
  assert.equal(pickCandidate([c('', 100), c('just-added', -400)], 'just-added', 800), 1)
  // A tile in a folded group has no size: never picked.
  assert.equal(pickCandidate([c('', 100, false), c('', 300)], '', 800), 1)
  assert.equal(pickCandidate([c('', 100, false)], '', 800), -1)
  assert.equal(pickCandidate([], '', 800), -1)
  // Nothing in the same place: any one on screen, else the first.
  assert.equal(pickCandidate([c('a', 2000), c('b', 100)], 'x', 800), 1)
  assert.equal(pickCandidate([c('a', 2000), c('b', 3000)], 'x', 800), 0)
})

test('the grows are View Transitions: 320 ms on the spec\'s curve, one shared name, nothing without them or under reduced motion', () => {
  assert.equal(GROW_MS, 320)
  assert.equal(GROW_EASING, 'cubic-bezier(.2,.8,.2,1)')
  assert.equal(GROW_NAME, 'grow')
  assert.ok(MAX_WAIT_MS <= 1500, 'the page never waits long for the other end')
  const yes = { startViewTransition() {}, hidden: false }
  assert.equal(supported(yes, () => true), true)
  assert.equal(supported(yes, () => false), false, 'reduced motion')
  assert.equal(supported({ hidden: false }, () => true), false, 'no View Transitions')
  assert.equal(supported({ ...yes, hidden: true }, () => true), false, 'a hidden tab')
  assert.equal(supported(null, () => true), false)
  const css = read('style.css')
  assert.match(css, /@media \(prefers-reduced-motion: no-preference\) \{\s*::view-transition-old\(root\)/)
  assert.match(css, /::view-transition-group\(grow\) \{\s*animation-duration: 320ms; animation-timing-function: cubic-bezier\(0\.2, 0\.8, 0\.2, 1\);\s*overflow: clip; border-radius: 16px;/)
  const grow = read('lib', 'grow.js')
  assert.match(grow, /doc\.startViewTransition\(/)
  assert.match(grow, /style\.viewTransitionName = GROW_NAME/)
  assert.match(grow, /if \(!mode \|\| !supported\(doc\)\) return undefined/)
  // Wired once, with the router, and the targets exist on the pages.
  assert.match(read('main.js'), /installGrow\(router\)/)
  assert.match(read('components', 'CoverBand.vue'), /data-grow-target="collection"/)
  assert.match(read('components', 'item', 'ItemPhotos.vue'), /data-grow-target="item"/)
  assert.match(read('components', 'ui', 'Thumb.vue'), /:data-thumb="shows">/) // V4c: says which version it shows; grow.js finds [data-thumb]
})

test('a tile scales to .97 while pressed, 150 ms ease-out, and not under reduced motion', () => {
  const tile = read('components', 'ui', 'Tile.vue')
  assert.match(tile, /@media \(prefers-reduced-motion: no-preference\) \{[^@]*a\.tile:active, button\.tile:active \{ transform: scale\(0\.97\); \}/)
  assert.match(read('style.css'), /\.lift \{ transition: transform 0\.15s ease-out, box-shadow 0\.15s ease-out; \}/)
})

test('the wash is the item\'s own tint at 45%, 560 px, clear by 72%', () => {
  assert.deepEqual(WASH, { height: 560, from: 0.45, clearBy: 72 })
  const wash = tintWash('Trigun')
  assert.match(wash, /^rgb\(var\(--(raised|mark-body|chip|accent-deep|good|warn)\) \/ 0\.45\)$/)
  assert.equal(tintWash('Trigun'), tintWash('Trigun'), 'the same name, the same colour')
  assert.equal(tintWash('Trigun'), tintWash('  trigun '), 'as its tile')
  assert.ok(tintFor('Trigun') >= 0)
})

// ---- Fixes from V4b's review ----

test('a router.replace (a delete, a missing page) is a plain change, never a grow', () => {
  const now = 1000
  const origin = { kind: 'item', id: 'a', listPath: '/items', place: '' }
  const from = { name: 'item', params: { id: 'a' } }
  assert.equal(planGrow({ origin, to: { fullPath: '/items' }, from, now }), 'back')
  assert.equal(planGrow({ origin, to: { fullPath: '/items' }, from, now, replace: true }), null, 'Delete replaces /items')
  const pending = { kind: 'item', id: 'a', at: now }
  assert.equal(planGrow({ pending, to: { path: '/items/a' }, from: {}, now, replace: true }), null, 'a created thing replacing the add page')
})

test('installGrow notes router.replace and push-with-replace, and clears the note after every navigation', () => {
  assert.match(read('lib', 'grow.js'), /router\.replace = \(loc\) => \{ replacing = true;/)
  assert.match(read('lib', 'grow.js'), /loc\.replace\) replacing = true/)
  assert.match(read('lib', 'grow.js'), /router\.afterEach\(\(to, _from, failure\) => \{ replacing = false;/)
  assert.match(read('lib', 'grow.js'), /const replace = replacing\s+replacing = false\s+const mode = planGrow\(\{ pending, origin, to, from, replace \}\)/)
})

test('Back looks for its tile once and gives up at once; only the way in waits', () => {
  assert.equal(waitsForTarget('forward'), true)
  assert.equal(waitsForTarget('back'), false)
  assert.match(read('lib', 'grow.js'), /if \(el \|\| !waitsForTarget\(job\.mode\) \|\| Date\.now\(\) > deadline\) break/)
  assert.match(read('lib', 'grow.js'), /if \(!el\) return settle\(job, false\)/)
})

test('only a plain click on a link that stays here starts a grow', () => {
  assert.equal(growableClick({ button: 0 }, {}), true)
  assert.equal(growableClick({ button: 0 }, { target: '_self' }), true)
  assert.equal(growableClick({ button: 0 }, { target: '_blank' }), false)
  assert.equal(growableClick({ button: 0 }, { download: true }), false)
  assert.equal(growableClick({ button: 0 }, { rel: 'noopener external' }), false)
  assert.equal(growableClick({ button: 0, defaultPrevented: true }, {}), false)
  assert.equal(growableClick({ button: 1 }, {}), false)
  assert.equal(growableClick({ button: 0, ctrlKey: true }, {}), false)
  assert.match(read('lib', 'grow.js'), /growableClick\(e, \{ target: a\.getAttribute\('target'\), download: a\.hasAttribute\('download'\), rel: a\.getAttribute\('rel'\) \}\)/)
})
