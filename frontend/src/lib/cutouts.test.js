// V4a: cutouts and framing (lib/cutouts.js), and where the views use them.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  CUTOUT_BOX, SECONDS_PER_PHOTO, STALE_SECONDS, cleanFraming, cutoutBoxStyle, cutoutIds, cutoutOn, cutoutProgress,
  cutoutSignature, entryCutout, failedSays, framingStyle, KEEP_URL_MS, mergePhotos, newCutoutPick, stampSigned, shouldPoll, showsCutout, thumbMark, tilePicture,
  tileVersion, timeLeft,
} from './cutouts.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')

const at = (s) => new Date(Date.UTC(2026, 11, 9, 12, 0, s)).toISOString()
const NOW = Date.UTC(2026, 11, 9, 12, 0, 30)
const p = (id, status, over = {}) => ({ id, cutout_wanted: true, cutout_status: status, cutout_changed_at: at(0), ...over })

// ---- choosing ----------------------------------------------------------------------------------------------------

test('the main photo starts with Cut out on and the others off, until picked', () => {
  const photos = [{ id: 'a' }, { id: 'b' }, { id: 'c' }]
  assert.deepEqual(cutoutIds(photos), ['a'])
  assert.deepEqual(cutoutIds(photos, { a: false, c: true }), ['c'])
  assert.equal(cutoutOn('b', 1, {}), false)
  assert.equal(cutoutOn('b', 0, {}), true)     // made main: on, unless picked
  assert.equal(cutoutOn('b', 0, { b: false }), false)
  assert.equal(newCutoutPick(0), true)
  assert.equal(newCutoutPick(2), false)
})

test('Edit: the Cut out switch is kept in the sheet and saved with it, only what changed, and asks before closing', async () => {
  const { asksBeforeClosing, photoChanges, photoDraft, savePhotoChanges } = await import('./itemPage.js')
  const photos = [{ id: 'a', turn: 0, cutout_wanted: true }, { id: 'b', turn: 0, cutout_wanted: false }]
  const pd = photoDraft(photos)
  assert.deepEqual(pd.cutouts, { a: true, b: false })
  pd.cutouts.b = true
  pd.cutouts.a = false
  assert.deepEqual(photoChanges(photos, pd).cutouts, [{ id: 'a', wanted: false }, { id: 'b', wanted: true }])
  const { draftFrom } = await import('./item.js')
  const item = { id: 'i', version: 1, name: 'x', category_id: 'c', attributes: {}, givers: [] }
  assert.equal(asksBeforeClosing({ base: item, draft: draftFrom(item), photos, photoDraft: photoDraft(photos) }), false)
  assert.equal(asksBeforeClosing({ base: item, draft: draftFrom(item), photos, photoDraft: pd }), true)
  const calls = []
  const api = { turnPhoto: async () => {}, makeMainPhoto: async () => {},
    setPhotoCutout: async (id, on) => { calls.push([id, on]); if (id === 'a') throw Object.assign(new Error('gone'), { status: 404 }) } }
  assert.deepEqual(await savePhotoChanges(photoChanges(photos, pd), api), { gone: 1 })
  assert.deepEqual(calls, [['a', false], ['b', true]])
})

// ---- the progress line -------------------------------------------------------------------------------------------

test('the estimate counts 42 s a photo, in whole minutes, never under one', () => {
  assert.equal(SECONDS_PER_PHOTO, 42)
  assert.equal(timeLeft(3), 'about 2 min left')    // 126 s
  assert.equal(timeLeft(1), 'about 1 min left')
  assert.equal(timeLeft(10), 'about 7 min left')
})

test('"Cutting out 3 of 5" counts the photos switched on, done ones included', () => {
  const photos = [p('a', 'done'), p('b', 'done'), p('c', 'working'), p('d', 'queued'), p('e', 'queued'),
    { id: 'f', cutout_wanted: false, cutout_status: 'none' }]
  const got = cutoutProgress(photos, { now: NOW })
  assert.equal(got.text, 'Cutting out 3 of 5 · about 2 min left')
  assert.equal(got.fraction, 2 / 5)
  assert.equal(got.stale, false)
  assert.deepEqual(got.failed, [])
})

test('no line when nothing waits and nothing failed; a switched-off photo is not counted', () => {
  assert.equal(cutoutProgress([p('a', 'done')], { now: NOW }), null)
  assert.equal(cutoutProgress([{ id: 'a', cutout_wanted: false, cutout_status: 'queued' }], { now: NOW }), null)
  assert.equal(cutoutProgress([], { now: NOW }), null)
})

test('after two minutes with no change it says the worker is missing; a change seen here resets it', () => {
  const photos = [p('a', 'queued', { cutout_changed_at: at(0) })]
  const late = Date.UTC(2026, 11, 9, 12, 0, 0) + (STALE_SECONDS + 1) * 1000
  assert.equal(cutoutProgress(photos, { now: late }).text, 'Waiting for the cutout worker')
  assert.equal(cutoutProgress(photos, { now: late }).stale, true)
  assert.equal(cutoutProgress(photos, { now: late, seenMove: late - 5000 }).stale, false)
  assert.equal(cutoutProgress(photos, { now: Date.UTC(2026, 11, 9, 12, 1, 59) }).stale, false)
})

test('a failed one is reported for Try again, beside or without a line', () => {
  const both = cutoutProgress([p('a', 'failed'), p('b', 'queued')], { now: NOW })
  assert.deepEqual(both.failed, ['a'])
  assert.equal(both.text, 'Cutting out 1 of 1 · about 1 min left')
  const only = cutoutProgress([p('a', 'failed'), p('b', 'done')], { now: NOW })
  assert.equal(only.text, null)
  assert.deepEqual(only.failed, ['a'])
  assert.equal(failedSays(1), "Couldn't cut this one out")
  assert.equal(failedSays(2), "Couldn't cut 2 of these out")
})

test('the page asks again only while something switched on waits or is being cut out', () => {
  assert.equal(shouldPoll([p('a', 'queued')]), true)
  assert.equal(shouldPoll([p('a', 'working')]), true)
  assert.equal(shouldPoll([p('a', 'done'), p('b', 'failed')]), false)
  assert.equal(shouldPoll([{ id: 'a', cutout_wanted: false, cutout_status: 'working' }]), false)
})

test('the thumbnail pulses while being cut out and carries a dot while waiting', () => {
  assert.equal(thumbMark(p('a', 'working')), 'working')
  assert.equal(thumbMark(p('a', 'queued')), 'waiting')
  assert.equal(thumbMark(p('a', 'done')), null)
  assert.equal(thumbMark({ id: 'a', cutout_wanted: false, cutout_status: 'working' }), null)
})

test('the frame shows a cutout only when switched on, done and signed', () => {
  assert.equal(showsCutout(p('a', 'done', { cutout_url: 'u' })), true)
  assert.equal(showsCutout(p('a', 'done', { cutout_url: null })), false)
  assert.equal(showsCutout({ ...p('a', 'done', { cutout_url: 'u' }), cutout_wanted: false }), false)
  assert.equal(showsCutout(p('a', 'working', { cutout_url: 'u' })), false)
})

test('a fresh ask keeps the URLs already shown, so pictures do not reload; a new cutout takes its URL', () => {
  const T = NOW - 60_000
  const old = stampSigned([{ id: 'a', url: 'a.jpg?token=1', cutout_url: null, cutout_status: 'working' },
    { id: 'b', url: 'b.jpg?token=1' }], T)
  const fresh = [{ id: 'a', url: 'a.jpg?token=2', cutout_url: 'a-cut.webp?token=2', cutout_status: 'done' },
    { id: 'c', url: 'c.jpg?token=2' }]
  assert.deepEqual(mergePhotos(old, fresh, { now: NOW }), [
    { id: 'a', url: 'a.jpg?token=1', cutout_url: 'a-cut.webp?token=2', cutout_status: 'done', signed_at: T, cutout_signed_at: NOW },
    { id: 'c', url: 'c.jpg?token=2', signed_at: NOW, cutout_signed_at: NOW }])
  assert.notEqual(cutoutSignature(old), cutoutSignature(fresh))
  assert.equal(cutoutSignature([p('a', 'queued')]), cutoutSignature([p('a', 'queued', { url: 'x' })]))
})

// Found in the browser walk: Try again after a failed run with an older file kept the old URL, whose file the new run
// had removed, so the frame cross-faded to nothing.
test('a cutout made again takes the fresh URL; the same file keeps the one shown', () => {
  const old = stampSigned([{ id: 'a', url: 'a.jpg?token=1', cutout_url: 'a-cutout-111.webp?token=1' }], NOW)
  const again = [{ id: 'a', url: 'a.jpg?token=2', cutout_url: 'a-cutout-222.webp?token=2' }]
  assert.equal(mergePhotos(old, again, { now: NOW })[0].cutout_url, 'a-cutout-222.webp?token=2')
  const same = [{ id: 'a', url: 'a.jpg?token=2', cutout_url: 'a-cutout-111.webp?token=2' }]
  assert.equal(mergePhotos(old, same, { now: NOW })[0].cutout_url, 'a-cutout-111.webp?token=1')
  assert.equal(mergePhotos(old, [{ id: 'a', url: 'a.jpg?token=2', cutout_url: null }], { now: NOW })[0].cutout_url, null)
})

test('review fix 7: kept URLs are replaced before their hour runs out', () => {
  const old = stampSigned([{ id: 'a', url: 'a.jpg?token=1', cutout_url: 'a-cut.webp?token=1' }], NOW)
  const fresh = [{ id: 'a', url: 'a.jpg?token=2', cutout_url: 'a-cut.webp?token=2' }]
  const soon = mergePhotos(old, fresh, { now: NOW + KEEP_URL_MS - 1000 })[0]
  assert.equal(soon.url, 'a.jpg?token=1')
  const later = mergePhotos(old, fresh, { now: NOW + KEEP_URL_MS + 1000 })[0]
  assert.equal(later.url, 'a.jpg?token=2')
  assert.equal(later.cutout_url, 'a-cut.webp?token=2')
  assert.equal(later.signed_at, NOW + KEEP_URL_MS + 1000)
  assert.ok(KEEP_URL_MS < 60 * 60 * 1000)        // inside the hour the list signs them for
})

test('review fix 7: an older ask answering after a newer one is dropped; the item page keys its photos by item (fix 6)', () => {
  const view = read('views', 'ItemDetailView.vue')
  assert.match(view, /<ItemPhotos :key="id"/)
  assert.match(view, /const seq = \+\+photosSeq[\s\S]*?if \(seq !== photosSeq\) return/)          // loadPhotos
  assert.match(view, /if \(id !== props\.id \|\| seq !== photosSeq\) return/)                       // pollPhotos
  assert.match(view, /photos\.value = stampSigned\(got\)/)
  assert.match(view, /if \(sigFor !== id\) \{ sigFor = id; lastSig = ''; seenMove\.value = 0 \}/)
})

test('review fix 3: a move anywhere in my queue means the worker is running', () => {
  const late = Date.UTC(2026, 11, 9, 12, 0, 0) + (STALE_SECONDS + 60) * 1000
  const waiting = [p('a', 'queued', { cutout_changed_at: at(0) })]
  assert.equal(cutoutProgress(waiting, { now: late }).text, 'Waiting for the cutout worker')
  const busy = [p('a', 'queued', { cutout_changed_at: at(0), cutout_queue_moved_at: new Date(late - 30_000).toISOString() })]
  assert.equal(cutoutProgress(busy, { now: late }).stale, false)
  assert.match(cutoutProgress(busy, { now: late }).text, /^Cutting out 1 of 1/)
})

test('review fix 5: an untouched add-form switch shows the server default and sends nothing', () => {
  assert.equal(entryCutout({}, 0), true)
  assert.equal(entryCutout({}, 1), false)            // the first photo removed: this one becomes index 0 and shows on
  assert.equal(entryCutout({ cutout: false }, 0), false)
  assert.equal(entryCutout({ cutout: true }, 3), true)
  const add = read('views', 'AddItemView.vue')
  assert.match(add, /function addFiles\(files\) \{\s*uploads\.add\(files\)\s*\}/)
  assert.match(read('components', 'UploadList.vue'), /:model-value="entryCutout\(e, i\)"/)
  assert.match(read('lib', 'uploads.js'), /typeof entry\.cutout === 'boolean' \? \{ cutout: entry\.cutout \} : \{\}/)
})

// ---- tiles -------------------------------------------------------------------------------------------------------

test('a tile shows the cutout when the list gives one, else the photo as taken', () => {
  const plain = tilePicture({ photo_url: 'p', photo_turn: 90 })
  assert.deepEqual(plain, { src: 'p', turn: 90, cutout: null, cutoutFraming: null, framing: null })
  const cut = tilePicture({ photo_url: 'p', photo_cutout_url: 'c', photo_cutout_framing: { zoom: 2, x: 0, y: 0 } })
  assert.equal(cut.cutout, 'c')
  assert.equal(tileVersion(cut), 'cutout')
  assert.equal(tileVersion({ ...cut, cutoutFailed: true }), 'photo')
  assert.equal(tileVersion(plain), 'photo')
  assert.equal(tileVersion({ src: null }), 'none')
  assert.equal(tileVersion({ src: 'p', photoFailed: true }), 'none')
})

test('the default cutout framing: 4% from each side, 6% from the top, 20% from the bottom', () => {
  assert.deepEqual({ ...CUTOUT_BOX }, { top: 6, right: 4, bottom: 20, left: 4 })
  assert.deepEqual(cutoutBoxStyle(), { top: '6%', right: '4%', bottom: '20%', left: '4%' })
  assert.equal(framingStyle(null), null)
  assert.equal(framingStyle({ zoom: 1, x: 0, y: 0 }), null)
})

test('saved framing moves by fractions of the tile and scales about its centre, clamped to what the database keeps', () => {
  assert.deepEqual(framingStyle({ zoom: 1.5, x: -0.25, y: 0.1 }), { transform: 'translate(-25%, 10%) scale(1.5)', transformOrigin: '50% 50%' })
  assert.deepEqual(cleanFraming({ zoom: 9, x: -4, y: 2 }), { zoom: 3, x: -1, y: 1 })
  assert.deepEqual(cleanFraming({ zoom: '1.2500', x: '0', y: '-0.1' }), { zoom: 1.25, x: 0, y: -0.1 })
  assert.equal(cleanFraming({ zoom: 1, x: 0 }), null)
  assert.equal(cleanFraming('x'), null)
})

// ---- the views ---------------------------------------------------------------------------------------------------

test('every list of things binds the cutout on its tiles', () => {
  // A collection (its things, Everything inside, and the shared link, which is the same body), an occasion, a person or a
  // group page, and a set.
  for (const file of [['components', 'CollectionBody.vue'], ['views', 'GroupingView.vue'], ['views', 'SetView.vue']]) {
    const text = read(...file)
    assert.ok((text.match(/<Tile [^>]*v-bind="tilePicture\(/g) || []).length, `${file.join('/')} binds tilePicture`)
    assert.doesNotMatch(text, /<Tile [^>]*photo_url/, `${file.join('/')} has a tile without its cutout`)
  }
  assert.match(read('views', 'SharedCollectionView.vue'), /<CollectionBody/)
})

test('a tile draws the cutout over the tint at 20% with the drop shadow, and the 2 x 2 cover does too', () => {
  const tile = read('components', 'ui', 'Tile.vue')
  assert.match(tile, /opacity-\[\.2\]/)
  assert.match(tile, /drop-shadow\(0 10px 14px rgb\(var\(--pv-photo-scrim\) \/ 0\.35\)\)/)
  assert.match(tile, /grid && p\?\.cutout_url/)
})

test('motion stops under reduced motion: the cross-fade and the pulse', () => {
  const photos = read('components', 'item', 'ItemPhotos.vue')
  assert.match(photos, /opacity 0\.25s ease-out/)
  assert.match(photos, /animation: pv-cut-pulse 1\.2s/)
  assert.match(photos, /prefers-reduced-motion: reduce\) \{[^\n]*\.pic\.cut-layer[^\n]*\.thumb-btn\.working \{ animation: none; \}/)
})

test('the item page stops asking when the tab is hidden and when nothing waits', () => {
  const page = read('views', 'ItemDetailView.vue')
  assert.match(page, /document\.visibilityState === 'hidden'/)
  assert.match(page, /shouldPoll\(photos\.value\)/)
  assert.match(page, /onBeforeUnmount\(stopPolling\)/)
})
