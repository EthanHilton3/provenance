// V4c: Items' groups as tiles, and the cutout in every small picture of a thing (docs/VISUAL_DIRECTION.md sections 6.2, 6.3,
// 6.4 "Thumbnails" and 7 "Items"). The pure parts are called; the views' wiring is read from their source.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { CUTOUT_BOX, RETRY_COVER_MS, THUMB_CUTOUT_BOX, retryDue, thumbCutoutBoxStyle, tilePicture, tileVersion } from './cutouts.js'
import { groupLabel, itemTileMeta } from './groupings.js'
import { thankRows } from './givers.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const template = (f) => read(f).split(/<script/)[0].replace(/<!--[\s\S]*?-->/g, '')

// ---- the pure parts ----

test('a thumbnail\'s cutout sits 8% inside every side (no name over it), unlike a tile\'s', () => {
  assert.deepEqual({ ...THUMB_CUTOUT_BOX }, { top: 8, right: 8, bottom: 8, left: 8 })
  assert.deepEqual(thumbCutoutBoxStyle(), { top: '8%', right: '8%', bottom: '8%', left: '8%' })
  assert.notDeepEqual({ ...THUMB_CUTOUT_BOX }, { ...CUTOUT_BOX }, 'a tile leaves room at the bottom for the name')
  assert.ok(Object.isFrozen(THUMB_CUTOUT_BOX))
})

test('an Items tile\'s meta line: the category unless grouped by it, the condition, Sealed', () => {
  const it = { sealed: true }
  assert.equal(itemTileMeta(it, 'category', 'Nintendo Switch', 'Like new'), 'Like new · Sealed')
  assert.equal(itemTileMeta(it, 'occasion', 'Nintendo Switch', 'Like new'), 'Nintendo Switch · Like new · Sealed')
  assert.equal(itemTileMeta({ sealed: false }, 'person', 'Books'), 'Books')
  assert.equal(itemTileMeta({}, 'category'), '')
  assert.equal(itemTileMeta(null, 'person', ''), '')
})

test('a group\'s tile grid is named by its path for a screen reader', () => {
  assert.equal(groupLabel({ parent: 'Video games', name: 'Nintendo Switch' }), 'Video games › Nintendo Switch')
  assert.equal(groupLabel({ name: 'Christmas 2025' }), 'Christmas 2025')
  assert.equal(groupLabel(null), '')
})

test('a thank-you row carries the thing\'s cutout and framings, so its thumbnail matches the tile', () => {
  const cut = { zoom: 1.4, x: 0.1, y: 0 }
  const thing = {
    id: 'i', name: 'Lamp', version: 2, photo_url: 'p.jpg', photo_turn: 90, photo_cutout_url: 'c.webp', photo_cutout_framing: cut,
    photo_framing: null, givers: [{ person: 'sue', name: 'Aunt Sue', to_send: true }],
  }
  const [row] = thankRows('occasion', 'o', [thing])
  assert.deepEqual(tilePicture(row), { src: 'p.jpg', turn: 90, cutout: 'c.webp', cutoutFraming: cut, framing: null })
  // A thing with no cutout gives none (never undefined, which a prop would read as missing).
  const [plain] = thankRows('occasion', 'o', [{ ...thing, photo_cutout_url: undefined, photo_cutout_framing: undefined }])
  assert.equal(plain.photo_cutout_url, null)
  assert.equal(plain.photo_cutout_framing, null)
})

test('a thumbnail chooses as a tile does: the cutout, else the photo (a broken cutout falls back), else the tint', () => {
  assert.equal(tileVersion({ src: 'p', cutout: 'c' }), 'cutout')
  assert.equal(tileVersion({ src: 'p', cutout: 'c', cutoutFailed: true }), 'photo')
  assert.equal(tileVersion({ src: 'p', cutout: 'c', cutoutFailed: true, photoFailed: true }), 'none')
  assert.equal(tileVersion({ src: null }), 'none')
})

// ---- Thumb ----

test('Thumb takes a tile\'s picture: the cutout framed over its tint at 20%, the photo framed, the tint and name otherwise', () => {
  const t = read('components/ui/Thumb.vue')
  for (const prop of ['cutout:', 'cutoutFraming:', 'framing:', 'turn:', 'src:']) assert.match(t, new RegExp(`\\b${prop}`), prop)
  assert.match(t, /tileVersion\(\{ src: props\.src, cutout: props\.cutout, cutoutFailed: cutFailed\.value, photoFailed: failed\.value \}\)/)
  assert.match(t, /<template v-if="shows === 'cutout'">\s*<div class="absolute inset-0 opacity-\[\.2\]" :class="TINTS\[tint\]"/)
  assert.match(t, /:style="framingStyle\(cutoutFraming\)" data-thumb-cutout>\s*<div class="cut-box turn-box absolute" :style="BOX">/)
  assert.match(t, /class="absolute object-contain"[^>]*@error="cutFailed = true"/)
  assert.match(t, /v-else-if="shows === 'photo'" class="absolute inset-0" :style="framingStyle\(framing\)"/)
  assert.match(t, /const BOX = thumbCutoutBoxStyle\(\)/)
  assert.match(t, /'bg-field': shows === 'cutout'/)               // the tint at 20% is over the field colour, as on a tile
  assert.match(t, /\.cut-box \{ filter: drop-shadow\(/)
  // A new cutout (a refreshed list) gets a fresh try.
  assert.match(t, /watch\(\(\) => props\.cutout, \(\) => \{ cutFailed\.value = false \}\)/)
})

// ---- where a thing shows small ----

test('every small picture of a thing passes its cutout: peeks, thank-you rows, the tick list, the set pickers', () => {
  const peeks = [['views/ItemsView.vue', 'coverPicture(it.id)'], ['components/CollectionBody.vue', 'tilePicture(t)'], ['views/GroupingView.vue', 'tilePicture(t)']]
  for (const [f, bind] of peeks) {
    const t = template(f)
    const peek = t.slice(t.indexOf('class="peek"'), t.indexOf('</span>', t.indexOf('class="peek"')))
    assert.ok(peek.includes(`v-bind="${bind}"`), `${f}'s folded peek`)
    assert.doesNotMatch(peek, /:src=/, `${f}'s folded peek passes the whole picture, not just the photo`)
  }
  const g = template('views/GroupingView.vue')
  assert.equal((g.match(/<Thumb [^>]*v-bind="tilePicture\(t\)"/g) || []).length, 4, 'two peeks and the two kinds of thank-you row')
  assert.doesNotMatch(g, /<Thumb :src=/)
  assert.match(template('components/ui/TickList.vue'), /<Thumb v-bind="picture \? picture\(t\) : coverPicture\(t.id\)" :name="t.name" \/>/)
  assert.match(read('components/ui/TickList.vue'), /picture: \{ type: Function, default: null \}/)
  assert.doesNotMatch(read('components/ui/TickList.vue'), /\bphoto: \{ type: Function/)
  assert.match(template('views/CollectionView.vue'), /<TickList v-model="coverPicks"[^>]*:picture="tilePicture"/)
  assert.match(read('views/CollectionView.vue'), /import \{ tilePicture \} from '\.\.\/lib\/cutouts'/)
  assert.match(template('components/NewSetSheet.vue'), /<Thumb v-if="p.itemId"[^\n]*v-bind="coverPicture\(p.itemId\)"[^\n]*fill \/>/)
  // FillPieceSheet and New collection use the tick list without `picture`: covers come from lib/photos.js, cutouts too.
  assert.doesNotMatch(template('components/FillPieceSheet.vue'), /:photo=/)
})

test('item photo strips stay photos: the item page\'s and Edit\'s thumbnails pass only the photo', () => {
  for (const f of ['components/item/ItemPhotos.vue', 'components/item/EditItemSheet.vue']) {
    const t = template(f)
    assert.doesNotMatch(t, /<Thumb[^>]*(cutout|v-bind=)/, f)
  }
  // A review's photo waiting to be read is a photo, not a thing yet.
  assert.doesNotMatch(template('views/IntakeView.vue'), /<Thumb[^>]*cutout/)
})

// ---- Items ----

test('Items: each group\'s things are tiles in the tile grid, from the cover the list keeps, with no rows', () => {
  const t = template('views/ItemsView.vue')
  assert.match(t, /<TileGrid v-show="!folded.has\(g.id\)" :id="`g-\$\{g.id\}`" :label="groupLabel\(g\)">/)
  assert.match(t, /<li v-for="it in g.items" :key="it.id" v-visible="\(\) => wantCover\(it.id\)">\s*<Tile :to="`\/items\/\$\{it.id\}`" :name="it.name" :meta="tileMeta\(it\)" v-bind="coverPicture\(it.id\)" @photo-error="retryCover\(it.id\)" \/>/)
  assert.doesNotMatch(t, /<ListRow\b|class="list"|group card/)
  // The heading keeps section 6.3's button and the Open link; it sits on the page with a hairline under it, as a collection's groups do.
  assert.match(t, /<div class="head-row">\s*<button class="group-head" :aria-expanded="!folded.has\(g.id\)" :aria-controls="`g-\$\{g.id\}`"/)
  assert.match(t, /<RouterLink v-if="g.to" :to="g.to"[^>]*>Open<\/RouterLink>/)
  const s = read('views/ItemsView.vue')
  assert.match(s, /\.head-row \{[^}]*border-bottom: 1px solid rgb\(var\(--line\) \/ var\(--pv-hairline-a\)\)/)
  assert.match(s, /\.peek > \* \{ box-shadow: 0 0 0 2px rgb\(var\(--ground\)\); \}/)   // the ring is the page's colour now, not a card's
  assert.match(s, /itemTileMeta\(it, by\.value, categories\.byId\[it\.category_id\]\?\.name \?\? '', condition\)/)
  assert.doesNotMatch(s, /import ListRow|subline\(/)
  // Loading is four tile-shaped blocks, as a collection's grid loads.
  assert.match(t, /<Skeleton v-for="n in 4" :key="n" variant="block" height="aspect-\[4\/5\]"/)
})

test('Items\' tiles grow into the item page: they are tiles grow.js finds, and Back shrinks into the list', () => {
  assert.match(read('components/ui/Tile.vue'), /:data-tile="variant"/)
  assert.match(read('lib/grow.js'), /\[data-tile\]/)
})

// ---- review ----

test('review: a tile whose photo stopped loading asks for its cover again, at most once every five minutes', () => {
  assert.equal(RETRY_COVER_MS, 5 * 60 * 1000)
  const now = 1_000_000_000
  assert.equal(retryDue(undefined, now), true)                       // never asked again yet
  assert.equal(retryDue(now - 1000, now), false)                      // just asked: a broken photo doesn't loop
  assert.equal(retryDue(now - RETRY_COVER_MS, now), true)
  assert.equal(retryDue(NaN, now), true)
  const photos = read('lib/photos.js')
  assert.match(photos, /export function retryCover\(itemId, now = Date\.now\(\)\) \{\s*if \(!retryDue\(retried\[itemId\], now\)\) return false\s*retried\[itemId\] = now\s*forgetCover\(itemId\)\s*wantCover\(itemId\)/)
  // Items' tiles and Just added's both ask (Tile says photo-error when the photo as taken fails, after a cutout falls back to it).
  assert.match(template('views/ItemsView.vue'), /@photo-error="retryCover\(it.id\)"/)
  assert.match(template('components/JustAdded.vue'), /@photo-error="retryCover\(it.id\)"/)
  assert.match(read('components/ui/Tile.vue'), /@error="failed = true; emit\('photo-error'\)"/)
})
