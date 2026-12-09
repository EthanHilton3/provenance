// V4 check: fixes from Ethan's walk of the V4 look on his own data (progress/v4-check-fixes.md).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { HANDOFF_MS, handOff, isMosaic, picturesOf, standInCollection, standInPicture, takeHandoff } from './growHandoff.js'
import { collectionName, firstPageAgain, forget, recall, remember } from './pageCache.js'
import { backPlan, knownName } from './backRow.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')

// A stand-in for a tile's DOM: images with a source, some inside a cutout layer (a tile's, or V4c, a row thumbnail's).
function img(url, { cutout = false, turn, layer = '[data-tile-cutout]' } = {}) {
  return {
    currentSrc: url, getAttribute: (n) => (n === 'src' ? url : null),
    closest: (sel) => (cutout && sel.split(/,\s*/).includes(layer) ? {} : null),
    dataset: turn ? { turn: String(turn) } : {},
  }
}
const tile = (imgs, mosaic = false) => ({ querySelectorAll: () => imgs, querySelector: (s) => (s === '.mosaic' && mosaic ? {} : null) })

test('fix 1: a tile\'s pictures are read in order, a cutout marked, an empty one left out', () => {
  const t = tile([img('a.webp', { cutout: true, turn: 90 }), img(''), img('b.jpg')])
  assert.deepEqual(picturesOf(t), [{ url: 'a.webp', cutout: true, turn: 90 }, { url: 'b.jpg', cutout: false, turn: 0 }])
  assert.deepEqual(picturesOf(null), [])
  // V4c: a thank-you row's thumbnail shows the cutout too, and hands it on as one.
  assert.deepEqual(picturesOf(tile([img('c.webp', { cutout: true, layer: '[data-thumb-cutout]' })])), [{ url: 'c.webp', cutout: true, turn: 0 }])
  assert.equal(isMosaic(tile([], true)), true)
  assert.equal(isMosaic(tile([])), false)
})

test('fix 1: a hand-off is for one page, for a short while', () => {
  handOff({ kind: 'item', id: 'a', name: 'Kan Jam', pictures: [{ url: 'x', cutout: true, turn: 0 }] }, 1000)
  assert.equal(takeHandoff('item', 'a', 1000 + HANDOFF_MS)?.name, 'Kan Jam')
  assert.equal(takeHandoff('item', 'a', 1001 + HANDOFF_MS), null, 'too late: the usual skeleton')
  assert.equal(takeHandoff('item', 'b', 1000), null, 'another item')
  assert.equal(takeHandoff('collection', 'a', 1000), null, 'another kind')
  assert.deepEqual(standInPicture(takeHandoff('item', 'a', 1000)), { url: 'x', cutout: true, turn: 0 })
  assert.equal(standInPicture(null), null)
  handOff(null)
  assert.equal(takeHandoff('item', 'a', 1000), null)
})

test('fix 1: a collection\'s stand-in band: an uploaded cover fills it; a mosaic\'s things sit side by side', () => {
  const cover = standInCollection({ kind: 'collection', id: 'c', name: 'Kitchen', pictures: [{ url: 'cover.jpg' }], mosaic: false })
  assert.deepEqual(cover, { id: 'c', name: 'Kitchen', cover_url: 'cover.jpg', mosaic: [] })
  const grid = standInCollection({ kind: 'collection', id: 'c', name: 'Nintendo', mosaic: true,
    pictures: [{ url: 'a.webp', cutout: true, turn: 0 }, { url: 'b.jpg', cutout: false, turn: 90 }] })
  assert.deepEqual(grid.mosaic, [{ name: 'Nintendo', cutout_url: 'a.webp', turn: 0 }, { name: 'Nintendo', url: 'b.jpg', turn: 90 }])
  assert.equal(grid.cover_url, null)
  assert.equal(standInCollection(null), null)
})

test('fix 2: the page cache keeps the newest, forgets on sign-out, and knows a collection\'s name', () => {
  forget()
  remember('collection:n', { collection: { name: 'Nintendo' } })
  assert.equal(collectionName('n'), 'Nintendo')
  assert.equal(collectionName('z'), '')
  for (let i = 0; i < 45; i++) remember(`k${i}`, i)
  assert.equal(recall('collection:n'), undefined, 'the oldest go first')
  assert.equal(recall('k44'), 44)
  forget('k44')
  assert.equal(recall('k44'), undefined)
  forget()
  assert.equal(recall('k43'), undefined)
})

test('fix 2: Items\' first page asked again keeps the pages loaded before it, without repeats', () => {
  const ids = (n, from = 0) => Array.from({ length: n }, (_, i) => ({ id: `i${from + i}` }))
  assert.deepEqual(firstPageAgain(ids(3), 'n1', ids(2), 'old', 50), { items: ids(3), next: 'n1' }, 'one page: the fresh one')
  const kept = ids(60)
  const fresh = [{ id: 'new' }, ...ids(49)]
  const got = firstPageAgain(fresh, 'n1', kept, 'n2', 50)
  assert.equal(got.items.length, 50 + 10)
  assert.equal(got.next, 'n2', 'the kept pages\' own next')
  assert.equal(new Set(got.items.map((x) => x.id)).size, got.items.length, 'no repeats')
  assert.deepEqual(firstPageAgain(fresh, 'n1', kept.map((x, i) => (i === 55 ? { id: 'new' } : x)), 'n2', 50).items.filter((x) => x.id === 'new').length, 1)
})

test('fix 6: the item page\'s back link names the collection it came from, when this visit has seen it', () => {
  forget()
  const state = { back: '/collections/n' }
  assert.equal(backPlan(state, { name: 'Items', to: '/items' }, knownName).name, 'Collection', 'not seen yet: the kind of page')
  remember('collection:n', { collection: { name: 'Nintendo' } })
  assert.equal(backPlan(state, { name: 'Items', to: '/items' }, knownName).name, 'Nintendo')
  assert.equal(backPlan({ back: '/items' }, { name: 'Items', to: '/items' }, knownName).name, 'Items')
  assert.equal(knownName('/sets/x'), '')
  assert.match(read('components', 'BackRow.vue'), /backPlan\([^)]*\{ name: props\.name, to: props\.to \}, knownName\)/)
  forget()
})

test('fix 3: the thumbnail row keeps its hidden file input inside (no sideways page on a phone) and shows no scrollbar', () => {
  const photos = read('components', 'item', 'ItemPhotos.vue')
  assert.match(photos, /\.thumbs \{ position: relative; display: flex; flex: 1; gap: 10px; overflow-x: auto; padding: 6px; margin: -6px; scrollbar-width: none; \}/)
  assert.match(photos, /\.thumbs::-webkit-scrollbar \{ display: none; \}/)
  assert.match(photos, /\.add-slot \{ position: relative; \}/)
  assert.match(read('components', 'JustAdded.vue'), /scrollbar-color: rgb\(var\(--faint\) \/ 0\.45\) transparent;/)
})

test('fix 5: when the slides change width, the shown photo stays put and the re-snap is not read as a swipe', () => {
  const photos = read('components', 'item', 'ItemPhotos.vue')
  assert.match(photos, /if \(lastWidth && el\.clientWidth !== lastWidth\) \{ onSlidesResize\(\); return \}/)
  assert.match(photos, /if \(had\) goTo\(props\.index, false\)/)
  assert.match(photos, /sizeWatch = new ResizeObserver\(onSlidesResize\); sizeWatch\.observe\(el\)/)
  assert.match(photos, /sizeWatch\?\.disconnect\(\)/)
})
