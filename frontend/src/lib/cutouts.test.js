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

// ---- V4b: Adjust (the framing maths, shared with the tiles) --------------------------------------------------------------

import {
  CUTOUT_PAN, DEFAULT_FRAMING, clampFraming, dragFraming, framingToSave, isDefaultFraming, panLimit, photoFramings, photoLook,
  pinchFraming, sameFraming, zoomPercent, zoomTo,
} from './cutouts.js'

test('a photo as taken may only move as far as keeps its edge outside the tile; a cutout may float', () => {
  assert.equal(panLimit('taken', 1), 0, 'unzoomed, a photo that fills the tile cannot move')
  assert.equal(panLimit('taken', 2), 0.5)
  assert.equal(panLimit('taken', 3), 1)
  assert.equal(panLimit('cutout', 1), CUTOUT_PAN)
  assert.deepEqual(clampFraming({ zoom: 1, x: 0.4, y: -0.4 }, 'taken'), { zoom: 1, x: 0, y: 0 })
  assert.deepEqual(clampFraming({ zoom: 2, x: 0.9, y: -0.9 }, 'taken'), { zoom: 2, x: 0.5, y: -0.5 })
  assert.deepEqual(clampFraming({ zoom: 1, x: 0.9, y: -0.9 }, 'cutout'), { zoom: 1, x: 0.5, y: -0.5 })
  assert.deepEqual(clampFraming({ zoom: 9, x: 9, y: 9 }, 'cutout'), { zoom: 3, x: 1, y: 1 }, 'what the database takes: zoom 1 to 3, shift -1 to 1')
  assert.deepEqual(clampFraming(null, 'cutout'), DEFAULT_FRAMING)
})

test('a drag moves the picture by the finger, as a fraction of the frame; the tile draws the same numbers', () => {
  // A 280 x 350 frame (4:5). A cutout dragged 28 px right and 35 px down moves 10% each way.
  const f = dragFraming(null, 28, 35, 280, 350, 'cutout')
  assert.deepEqual(f, { zoom: 1, x: 0.1, y: 0.1 })
  assert.deepEqual(framingStyle(f), { transform: 'translate(10%, 10%) scale(1)', transformOrigin: '50% 50%' })
  // Dragging on from where it is adds up, and stops at the edge.
  assert.equal(dragFraming(f, 28, 0, 280, 350, 'cutout').x, 0.2)
  assert.equal(dragFraming(f, 2800, 0, 280, 350, 'cutout').x, 0.5)
  // A photo as taken, unzoomed, doesn't move at all.
  assert.deepEqual(dragFraming(null, 50, 50, 280, 350, 'taken'), DEFAULT_FRAMING)
  // A frame with no size yet changes nothing.
  assert.deepEqual(dragFraming({ zoom: 2, x: 0.1, y: 0 }, 5, 5, 0, 0, 'taken'), { zoom: 2, x: 0.1, y: 0 })
})

test('a pinch scales the zoom by how the fingers moved apart, between 100% and 300%, and the slider sets it, keeping the move in range', () => {
  assert.equal(pinchFraming(null, 2, 0, 0, 280, 350, 'taken').zoom, 2)
  assert.equal(pinchFraming({ zoom: 2, x: 0, y: 0 }, 5, 0, 0, 280, 350, 'taken').zoom, 3, 'never past 300%')
  assert.equal(pinchFraming({ zoom: 2, x: 0, y: 0 }, 0.1, 0, 0, 280, 350, 'taken').zoom, 1, 'never under 100%')
  assert.equal(pinchFraming({ zoom: 1, x: 0, y: 0 }, 0, 0, 0, 280, 350).zoom, 1, 'a pinch with no gap changes nothing')
  // The middle moving drags too.
  assert.equal(pinchFraming({ zoom: 2, x: 0, y: 0 }, 1, 28, 0, 280, 350, 'taken').x, 0.1)
  // The slider: zooming out pulls a photo's move back inside what its new zoom allows.
  const zoomedIn = { zoom: 3, x: 1, y: 0 }
  assert.deepEqual(zoomTo(zoomedIn, 2, 'taken'), { zoom: 2, x: 0.5, y: 0 })
  assert.equal(zoomTo(null, 1.5, 'cutout').zoom, 1.5)
  assert.equal(zoomPercent(1), '100%')
  assert.equal(zoomPercent(1.5), '150%')
  assert.equal(zoomPercent(3), '300%')
  assert.equal(zoomPercent(7), '300%')
})

test('Reset and a framing that draws as the default are saved as null (put the default back), not as numbers', () => {
  assert.equal(isDefaultFraming(null), true)
  assert.equal(isDefaultFraming({ zoom: 1, x: 0, y: 0 }), true)
  assert.equal(isDefaultFraming({ zoom: 1.2, x: 0, y: 0 }), false)
  assert.equal(framingToSave({ zoom: 1, x: 0, y: 0 }), null)
  assert.deepEqual(framingToSave({ zoom: 1.23456789, x: 0.123456789, y: -0.2 }, 'cutout'), { zoom: 1.2346, x: 0.1235, y: -0.2 })
  assert.deepEqual(framingToSave({ zoom: 1, x: 0.3, y: 0 }, 'taken'), null, 'a photo that cannot move at 100% is the default')
  assert.equal(sameFraming(null, { zoom: 1, x: 0, y: 0 }), true)
  assert.equal(sameFraming({ zoom: 2, x: 0.1, y: 0 }, { zoom: 2, x: 0.1, y: 0 }), true)
  assert.equal(sameFraming({ zoom: 2, x: 0.1, y: 0 }, null), false)
})

test('a photo from the list has its two framings, each kept apart; its tile look carries the cutout only when it shows', () => {
  const photo = {
    id: 'a', url: 'u', turn: 90, cutout_wanted: true, cutout_status: 'done', cutout_url: 'c',
    cutout_zoom: 1.5, cutout_x: 0.1, cutout_y: -0.1, taken_zoom: null, taken_x: null, taken_y: null,
  }
  assert.deepEqual(photoFramings(photo), { cutout: { zoom: 1.5, x: 0.1, y: -0.1 }, taken: null })
  assert.deepEqual(photoLook(photo), { url: 'u', turn: 90, cutout: 'c', cutoutFraming: { zoom: 1.5, x: 0.1, y: -0.1 }, framing: null })
  assert.deepEqual(photoLook({ ...photo, cutout_wanted: false }).cutout, null, 'switched off: the photo as taken')
  assert.deepEqual(photoLook({ ...photo, cutout_wanted: false }).cutoutFraming, null)
  assert.deepEqual(photoLook({ id: 'b', url: 'v' }), { url: 'v', turn: 0, cutout: null, cutoutFraming: null, framing: null })
  assert.deepEqual(photoFramings({ id: 'c', taken_zoom: 2, taken_x: 0, taken_y: 0.2 }).taken, { zoom: 2, x: 0, y: 0.2 })
})

test('Edit saves a framing only for what changed, each version on its own, null to put the default back', async () => {
  const { asksBeforeClosing, photoChanges, photoDraft, savePhotoChanges } = await import('./itemPage.js')
  const { draftFrom } = await import('./item.js')
  const photos = [
    { id: 'a', turn: 0, cutout_zoom: 1.5, cutout_x: 0, cutout_y: 0, taken_zoom: null, taken_x: null, taken_y: null },
    { id: 'b', turn: 0 },
  ]
  const pd = photoDraft(photos)
  assert.deepEqual(pd.framings.a, { cutout: { zoom: 1.5, x: 0, y: 0 }, taken: null })
  assert.deepEqual(photoChanges(photos, pd).framings, [])
  const item = { id: 'i', version: 1, name: 'Lamp', attributes: {}, givers: [] }
  assert.equal(asksBeforeClosing({ base: item, draft: draftFrom(item), photos, photoDraft: pd }), false)
  pd.framings.a = { cutout: null, taken: { zoom: 2, x: 0.25, y: 0 } }   // Reset the cutout, frame the photo as taken
  pd.framings.b = { cutout: { zoom: 1.2, x: 0.05, y: 0 }, taken: null }
  const changes = photoChanges(photos, pd)
  assert.deepEqual(changes.framings, [
    { id: 'a', changes: { cutout_framing: null, taken_framing: { zoom: 2, x: 0.25, y: 0 } } },
    { id: 'b', changes: { cutout_framing: { zoom: 1.2, x: 0.05, y: 0 } } },
  ])
  assert.equal(asksBeforeClosing({ base: item, draft: draftFrom(item), photos, photoDraft: pd }), true, 'a framing is something to lose')
  const calls = []
  const api = { setPhotoFraming: async (id, c) => { calls.push([id, c]); if (id === 'a') throw Object.assign(new Error('gone'), { status: 404 }) } }
  assert.deepEqual(await savePhotoChanges(changes, api), { gone: 1 }, 'a photo deleted meanwhile is skipped, the rest saved')
  assert.equal(calls.length, 2)
  assert.deepEqual(calls[1], ['b', { cutout_framing: { zoom: 1.2, x: 0.05, y: 0 } }])
})

test('Adjust: a real Tile previews the photo, each version keeps its own framing, a laptop gets the slider, Reset and Done', () => {
  const a = read('components', 'item', 'AdjustSheet.vue')
  assert.match(a, /<Tile :name="name" :src="photo\?\.url \?\? null"[^>]*:cutout-framing="frames\.cutout" :framing="frames\.taken"/)
  assert.match(a, /v-if="hasCutout" v-model="version" :options="VERSIONS"/)
  assert.match(a, /\{ value: 'cutout', label: 'Cut out' \}, \{ value: 'taken', label: 'As taken' \}/)
  assert.match(a, /class="zoom hidden lg:grid"/)
  assert.match(a, /type="range" :min="100" :max="300"/)
  assert.match(a, /data-adjust-reset @click="reset">Reset<\/Button>/)
  assert.match(a, /data-adjust-done @click="done">Done<\/Button>/)
  assert.match(a, /touch-action: none/)
  assert.match(a, /pinchFraming\(start\.f/)
  assert.match(a, /dragFraming\(start\.f/)
  const e = read('components', 'item', 'EditItemSheet.vue')
  assert.match(e, /data-edit-adjust @click="adjusting = p">Adjust<\/button>/)
  assert.match(e, /<AdjustSheet :model-value="!!adjusting"/)
  assert.match(read('lib', 'api.js'), /setPhotoFraming: \(photoId, changes\) => request\('PATCH', `\/photos\/\$\{enc\(photoId\)\}`, changes\)/)
})

test('Just added and the lists read each cover\'s cutout and framing from the same photo row the item page does', () => {
  const p = read('lib', 'photos.js')
  assert.match(p, /coverLooks\[id\] = photoLook\(main\)/)
  assert.match(read('views', 'ItemDetailView.vue'), /setCover\(id, main\?\.url \?\? null, main\?\.turn \?\? 0, main\)/)
})

test('a thing whose main photo is gone shows no cutout: setCover always rewrites the look, and a failed read drops it', () => {
  const p = read('lib', 'photos.js')
  assert.match(p, /^  coverLooks\[itemId\] = photoLook\(main\)/m)
  assert.doesNotMatch(p, /if \(main\) coverLooks/)
  assert.match(p, /\.catch\(\(\) => \{ covers\[id\] = null; delete coverLooks\[id\] \}\)/)
  const gone = photoLook(null)
  assert.equal(gone.cutout, null)
  assert.equal(gone.cutoutFraming, null)
  assert.equal(gone.url, null)
})

test('sameFraming clamps as the version it is told, and Adjust forgets its fingers whenever the sheet opens or closes', () => {
  const drifted = { zoom: 1, x: 0.3, y: 0 }
  assert.equal(sameFraming(drifted, null, 'taken'), true)
  assert.equal(sameFraming(drifted, null, 'cutout'), false)
  const a = read('components', 'item', 'AdjustSheet.vue')
  assert.match(a, /watch\(\(\) => props\.modelValue, \(open\) => \{\s*pointers\.clear\(\)\s*start = null\s*if \(!open\) return/)
  assert.match(a, /@pointercancel="up" @lostpointercapture="up"/)
  assert.ok(a.indexOf('const pointers = new Map()') < a.indexOf('watch(() => props.modelValue'), 'declared before the immediate watch reads it')
})
