// U3: the item page (VISUAL_DIRECTION section 7, "The item page [9]"): the turn arithmetic and the CSS for a turned photo,
// the full screen's keys and place, the Edit sheet's photos and its ask-first rule, and the page's parts in the spec's order.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { coverTurnStyle, nextTurn, normTurn, sideways, turnStyle, turnedSize, TURNS } from './turn.js'
import {
  ITEM_MENU, asksBeforeClosing, clampPan, clampZoom, deleteSays, detailCells, doubleTapZoom, draftOrder, frameTag, itemSubline,
  photoChanges, photoDraft, photoSaveSays, photosChanged, savePhotoChanges, stepIndex, swipeAction, viewerCount, viewerKey,
} from './itemPage.js'
import { draftFrom } from './item.js'
import { attributeRows } from './fields.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const template = (f) => read(f).split(/<script/)[0].replace(/<!--[\s\S]*?-->/g, '')

// ---- the turn ----------------------------------------------------------------------------------------------------

test('a turn is one of four quarters, and each tap goes a quarter on clockwise', () => {
  assert.deepEqual(TURNS, [0, 90, 180, 270])
  assert.deepEqual([0, 90, 180, 270].map(nextTurn), [90, 180, 270, 0])
  assert.deepEqual([360, 450, -90, -180, 720, 89, 91].map(normTurn), [0, 90, 270, 180, 0, 90, 90])
  assert.equal(normTurn('nonsense'), 0)
  assert.equal(normTurn(undefined), 0)
  assert.equal(nextTurn(undefined), 90)
  assert.deepEqual([0, 90, 180, 270, 450, -90].map(sideways), [false, true, false, true, true, true])
  assert.deepEqual(turnedSize(400, 300, 90), { width: 300, height: 400 })
  assert.deepEqual(turnedSize(400, 300, 180), { width: 400, height: 300 })
})

/** Lays out the style in a `w` x `h` box (cq units are the box's size) and gives the box the turned image covers. */
function laidOut(style, w, h) {
  const px = (v) => (v.endsWith('cqw') ? (parseFloat(v) / 100) * w : (parseFloat(v) / 100) * h)
  const width = px(style.width)
  const height = px(style.height)
  const deg = Number(/rotate\((-?\d+)deg\)/.exec(style.transform)[1])
  const centred = style.left === '50%' && style.top === '50%' && style.transform.startsWith('translate(-50%, -50%)')
  return { centred, ...turnedSize(width, height, deg) }
}

test('a turned photo still fills (cover) or fits (contain) exactly the box an unturned one would', () => {
  for (const [w, h] of [[58, 58], [160, 200], [420, 470], [390, 280], [1280, 800]]) {
    for (const deg of [0, 90, 180, 270, 450, 540]) {
      const box = laidOut(turnStyle(deg), w, h)
      assert.ok(box.centred, `centred at ${deg}`)
      // The image's own box, once turned, is exactly the frame: object-fit then covers or contains it as usual.
      assert.deepEqual([Math.round(box.width), Math.round(box.height)], [w, h], `${w}x${h} at ${deg}`)
    }
  }
  // Sideways, the image is laid out the other way round (as tall as the frame is wide), then turned.
  assert.deepEqual({ w: turnStyle(90).width, h: turnStyle(90).height }, { w: '100cqh', h: '100cqw' })
  assert.deepEqual({ w: turnStyle(180).width, h: turnStyle(180).height }, { w: '100cqw', h: '100cqh' })
  // Seen in the walk: Tailwind's base `img { max-width: 100% }` squashed a sideways photo in a 4:5 tile. The style lifts it.
  for (const deg of [0, 90, 180, 270]) assert.deepEqual([turnStyle(deg).maxWidth, turnStyle(deg).maxHeight], ['none', 'none'])
  // A running count keeps turning clockwise (no spin back from 270 to 0).
  assert.match(turnStyle(360).transform, /rotate\(360deg\)/)
  assert.match(turnStyle(450).transform, /rotate\(450deg\)/)
})

test('a tile or thumbnail with no turn is drawn as before; a turned one gets the turned box', () => {
  assert.equal(coverTurnStyle(0), null)
  assert.equal(coverTurnStyle(undefined), null)
  assert.equal(coverTurnStyle(360), null)
  assert.deepEqual(coverTurnStyle(270), turnStyle(270))
  const thumb = read('components/ui/Thumb.vue')
  assert.match(thumb, /class="turn-box shrink-0 overflow-hidden rounded-thumb"/)
  assert.match(thumb, /:class="turned \? '' : 'inset-0 h-full w-full'" :style="turned"/)
  assert.match(thumb, /turn: \{ type: Number, default: 0 \}/)
  const tile = read('components/ui/Tile.vue')
  assert.match(tile, /<div class="turn-box absolute inset-0">\s*<img :src="p\.url"/)   // each mosaic slot (V4a: inside its framing layer)
  assert.match(tile, /:style="coverTurnStyle\(p\.turn\)"/)
  assert.match(tile, /<div v-else-if="shows === 'photo'" class="absolute inset-0" :style="framingStyle\(framing\)" aria-hidden="true">\s*<div class="turn-box absolute inset-0">/)
  assert.match(read('style.css'), /\.turn-box \{ container-type: size; \}/)
})

test('every list that shows a photo passes its stored turn', () => {
  assert.match(read('lib/photos.js'), /coverTurns\[id\] = main\?\.turn \?\? 0/)
  // V4c: Items' tiles and peeks bind coverPicture(id) (lib/photos.js), which passes the main photo's turn on.
  assert.match(template('views/ItemsView.vue'), /<Tile [^>]*v-bind="coverPicture\(it.id\)"/)
  assert.match(read('lib/photos.js'), /turn: coverTurns\[itemId\] \?\? 0,/)
  // V4a: a tile binds tilePicture(t) (lib/cutouts.js), which passes t.photo_turn on as its turn, with the cutout.
  const turned = (s) => (s.match(/:turn="t.photo_turn \?\? 0"|v-bind="tilePicture\(t\)"/g) || []).length
  assert.equal(turned(template('components/CollectionBody.vue')), 4)
  assert.ok(turned(template('views/GroupingView.vue')) >= 6)
  assert.match(template('views/SetView.vue'), /v-bind="tilePicture\(t.thing\)"/)
  assert.match(read('lib/cutouts.js'), /turn: t\?\.photo_turn \?\? 0/)
  assert.match(template('views/IntakeView.vue'), /:turn="j.photo\?.turn \?\? 0"/)
  assert.match(template('components/ui/TickList.vue'), /<Thumb v-bind="picture \? picture\(t\) : coverPicture\(t.id\)"/)
  assert.match(template('views/CollectionView.vue'), /:picture="tilePicture"/)
  assert.match(template('components/NewSetSheet.vue'), /v-bind="coverPicture\(p.itemId\)"/)
  // A mosaic's photos carry their own turn from the server ({ url, name, turn }), which Tile reads per slot.
  assert.match(read('lib/givers.js'), /photo_turn: t.photo_turn \?\? 0/)
  const api = read('lib/api.js')
  assert.match(api, /turnPhoto: \(photoId, turn\) => request\('PATCH', `\/photos\/\$\{enc\(photoId\)\}`, \{ turn \}\)/)
  assert.match(api, /makeMainPhoto: \(photoId\) => request\('POST', `\/photos\/\$\{enc\(photoId\)\}\/main`\)/)
})

// ---- the frame and full screen -------------------------------------------------------------------------------------

test('the frame says which photo it shows', () => {
  assert.equal(frameTag(0, 2), 'Main photo · 1 of 2')
  assert.equal(frameTag(1, 3), 'Photo 2 of 3')
  assert.equal(frameTag(0, 0), '')
})

test('the frame is 3b: the recipe, Turn and Full screen at the bottom right, the 58 px thumbnails and Make main', () => {
  const f = read('components/item/ItemPhotos.vue')
  assert.match(f, /border-radius: 22px; background: rgb\(var\(--card\)\); border: 1px solid rgb\(var\(--line\) \/ var\(--pv-hairline-a\)\);/)
  assert.match(f, /box-shadow: 0 10px 28px rgb\(var\(--pv-photo-scrim\) \/ 0.18\)/)   // black in both schemes
  assert.match(f, /\.area \{ position: relative; height: 280px; isolation: isolate;/)
  assert.match(f, /@media \(min-width: 1024px\) \{ \.area \{ height: 470px; \} \}/)
  assert.match(f, /\.blur \{ position: absolute; inset: -20%; filter: blur\(48px\) saturate\(1.3\); opacity: 0.55; \}/)
  assert.match(f, /linear-gradient\(to bottom, rgb\(var\(--field\) \/ 0.1\), rgb\(var\(--field\) \/ 0.55\)\)/)
  assert.match(f, /width: 84%; height: 88%; filter: drop-shadow\(0 10px 14px rgb\(var\(--pv-photo-scrim\) \/ 0.35\)\)/)
  assert.match(f, /object-fit: contain; transition: transform 0.2s ease-out/)        // the Turn takes 200 ms
  assert.match(f, /@media \(prefers-reduced-motion: reduce\) \{ \.pic/)
  const t = template('components/item/ItemPhotos.vue')
  assert.match(t, /data-frame-turn @click="emit\('turn', shown.id\)"/)
  assert.match(t, /aria-label="Full screen" data-frame-full @click="openFull\(\$event\)"/)
  assert.match(t, /data-frame-photo @click="openFull\(\$event\)"/)                    // tapping the photo opens it too
  assert.match(t, /<Thumb :src="p.url" :turn="p.turn \|\| 0" :name="name" \/>/)      // 58 px: Thumb's own size
  assert.match(t, /class="add-slot"[\s\S]*?type="file" accept="image\/\*" multiple/)
  assert.match(f, /\.add-slot \{[\s\S]*?border: 1.5px dashed/)
  assert.match(t, /<Button v-if="index > 0 && shown"[^>]*data-make-main/)
  // Make main hides itself once it works: focus goes to the new main photo's thumbnail, not to the page.
  assert.match(read('views/ItemDetailView.vue'), /await nextTick\(\)\s+document\.querySelector\(`\[data-item-photos\] \[data-photo-id="\$\{photoId\}"\]`\)\?\.focus\(/)
  assert.match(f, /\.thumb-btn\.on \{ box-shadow: 0 0 0 2px rgb\(var\(--ground\)\), 0 0 0 4px rgb\(var\(--accent\)\); \}/)
})

test('the view turn is only the page\'s: added on top of the stored turn, a quarter per tap, forgotten on leaving', () => {
  const s = read('views/ItemDetailView.vue')
  assert.match(s, /const viewTurns = reactive\(\{\}\)/)
  assert.match(s, /function turnView\(photoId\) \{ viewTurns\[photoId\] = \(viewTurns\[photoId\] \|\| 0\) \+ 90 \}/)
  assert.match(s, /watch\(\(\) => props.id, \(\) => \{ closeSheets\(\); resetView\(\); load\(\) \}/)
  // The watch runs at once (immediate), so it must come after the state it resets, or setup throws and the page is blank.
  const watchAt = s.indexOf('watch(() => props.id, () => { closeSheets(); resetView(); load() }')
  for (const decl of ['const shownIndex = ref(', 'const viewTurns = reactive(', 'const viewing = ref(', 'function resetView(',
    'const editing = ref(', 'const askDelete = ref(', 'const deleteError = ref(', 'const asking = ref(', 'function closeSheets(']) {
    assert.ok(s.indexOf(decl) > -1 && s.indexOf(decl) < watchAt, `${decl} is declared before the immediate watch`)
  }
  assert.doesNotMatch(s, /turnPhoto/, 'the page never saves a view turn')
  assert.match(read('components/item/ItemPhotos.vue'), /\(shown.value.turn \|\| 0\) \+ \(props.viewTurns\[shown.value.id\] \|\| 0\)/)
  assert.match(read('components/item/PhotoViewer.vue'), /\(photo.value.turn \|\| 0\) \+ \(props.viewTurns\[photo.value.id\] \|\| 0\)/)
})

test('full screen: arrows move, Escape closes, "2 of 5", and it stays inside the photos', () => {
  assert.equal(viewerKey('ArrowLeft'), 'prev')
  assert.equal(viewerKey('ArrowRight'), 'next')
  assert.equal(viewerKey('Escape'), 'close')
  assert.equal(viewerKey('Esc'), 'close')
  assert.equal(viewerKey('Tab'), null)
  assert.equal(viewerKey('a'), null)
  assert.equal(viewerCount(1, 5), '2 of 5')
  assert.equal(viewerCount(0, 0), '')
  assert.equal(stepIndex(0, 5, 1), 1)
  assert.equal(stepIndex(4, 5, 1), 4, 'the last stays the last')
  assert.equal(stepIndex(0, 5, -1), 0, 'the first stays the first')
  assert.equal(stepIndex(2, 5, -1), 1)
  assert.equal(stepIndex(0, 0, 1), 0)
})

test('full screen on a phone: a swipe sideways moves, a pull down closes, pinch and double tap zoom within limits', () => {
  assert.equal(swipeAction(-80, 10), 'next')
  assert.equal(swipeAction(80, -5), 'prev')
  assert.equal(swipeAction(30, 0), null, 'too short')
  assert.equal(swipeAction(10, 140), 'close')
  assert.equal(swipeAction(10, -140), null, 'up is nothing')
  assert.equal(swipeAction(90, 120), 'close', 'mostly down')
  assert.equal(clampZoom(0.5), 1)
  assert.equal(clampZoom(9), 4)
  assert.equal(doubleTapZoom(1), 2.5)
  assert.equal(doubleTapZoom(2.5), 1)
  assert.deepEqual(clampPan(500, -500, 2, 400, 800), { x: 200, y: -400 })
  assert.deepEqual(clampPan(10, 10, 1, 400, 800), { x: 0, y: 0 })
})

test('full screen is a real dialog: on black, contained, focus in and back, Tab trapped, reduced motion', () => {
  const v = read('components/item/PhotoViewer.vue')
  const t = template('components/item/PhotoViewer.vue')
  assert.match(t, /role="dialog" aria-modal="true"/)
  assert.match(t, /@keydown="onKey"/)
  assert.match(v, /if \(e.key === 'Tab'\) return trap\(e\)/)
  assert.match(v, /const action = viewerKey\(e.key\)/)
  assert.match(v, /closeBtn.value\?.focus/)
  assert.match(v, /const target = props.returnFocus\?.\(\) \?\? before/)
  assert.match(v, /background: rgb\(var\(--pv-photo-scrim\)\);/)
  assert.match(v, /object-fit: contain/)
  assert.match(v, /@media \(prefers-reduced-motion: reduce\) \{\s*\.zoom, \.pic \{ transition: none; \}/)
  assert.match(t, /data-viewer-count>\{\{ count \}\}/)
  assert.match(t, /data-viewer-turn @click="emit\('turn', photo.id\)"/)
})

// ---- Edit ----------------------------------------------------------------------------------------------------------

const PHOTOS = [{ id: 'a', turn: 0 }, { id: 'b', turn: 90 }, { id: 'c', turn: 0 }]

test('Edit\'s photos: Main and Turn are kept in the sheet and saved with it, only what changed', () => {
  const pd = photoDraft(PHOTOS)
  assert.deepEqual(pd, { main: 'a', turns: { a: 0, b: 90, c: 0 }, cutouts: { a: false, b: false, c: false },
    framings: { a: { cutout: null, taken: null }, b: { cutout: null, taken: null }, c: { cutout: null, taken: null } } })
  assert.deepEqual(photoChanges(PHOTOS, pd), { main: null, turns: [], cutouts: [], framings: [] })
  assert.equal(photosChanged(PHOTOS, pd), false)
  pd.turns.c = nextTurn(pd.turns.c)
  pd.turns.b = nextTurn(nextTurn(nextTurn(pd.turns.b)))   // three taps from 90 is back to 0
  pd.main = 'c'
  assert.deepEqual(photoChanges(PHOTOS, pd), { main: 'c', turns: [{ id: 'b', turn: 0 }, { id: 'c', turn: 90 }], cutouts: [], framings: [] })
  assert.deepEqual(draftOrder(PHOTOS, pd).map((p) => p.id), ['c', 'a', 'b'])
  // A photo deleted meanwhile is left out; four taps is no change.
  pd.turns.a = 360
  assert.deepEqual(photoChanges(PHOTOS.slice(1), { ...pd, main: 'a' }).main, null)
  assert.deepEqual(photoChanges(PHOTOS, { main: 'a', turns: { a: 360 } }), { main: null, turns: [], cutouts: [], framings: [] })
  assert.deepEqual(photoChanges(PHOTOS, null), { main: null, turns: [], cutouts: [], framings: [] })
})

const ITEM = { id: 'i', version: 3, name: 'Spirited Away', category_id: 'c1', attributes: { format: 'Blu-ray' }, givers: [],
  price_paid: 39.99, sealed: null }

test('closing Edit asks first only when something would be lost, and never while saving', () => {
  const draft = draftFrom(ITEM)
  const pd = photoDraft(PHOTOS)
  assert.equal(asksBeforeClosing({ base: ITEM, draft, photos: PHOTOS, photoDraft: pd }), false, 'nothing changed')
  assert.equal(asksBeforeClosing({ base: ITEM, draft: { ...draft, name: 'Spirited Away 4K' }, photos: PHOTOS, photoDraft: pd }), true)
  assert.equal(asksBeforeClosing({ base: ITEM, draft: { ...draft, attributes: { format: 'DVD' } }, photos: PHOTOS, photoDraft: pd }), true)
  assert.equal(asksBeforeClosing({ base: ITEM, draft, photos: PHOTOS, photoDraft: { ...pd, turns: { ...pd.turns, a: 90 } } }), true, 'a turn')
  assert.equal(asksBeforeClosing({ base: ITEM, draft, photos: PHOTOS, photoDraft: { ...pd, main: 'b' } }), true, 'a main')
  assert.equal(asksBeforeClosing({ base: ITEM, draft: { ...draft, name: 'x' }, photos: PHOTOS, photoDraft: pd, saving: true }), false)
  assert.equal(asksBeforeClosing({ base: null, draft: null }), false)
  // Changed and changed back is no change.
  assert.equal(asksBeforeClosing({ base: ITEM, draft: { ...draft, price_paid: '39.99' }, photos: PHOTOS, photoDraft: pd }), false)
})

test('Edit is the pull-up sheet (a 480 px panel on a laptop), with the photos, the add form, the conflict panel inside and Delete photo', () => {
  const t = template('components/item/EditItemSheet.vue')
  const s = read('components/item/EditItemSheet.vue')
  assert.match(t, /<Sheet :model-value="modelValue" title="Edit" variant="panel" :dismissible="!saving" @update:model-value="onSheet">/)
  assert.match(read('components/ui/Sheet.vue'), /lg:max-w-\[480px\]/)
  assert.match(read('components/ui/Sheet.vue'), /lg:backdrop-blur-\[3px\]/)                   // the page behind dimmed and blurred
  assert.match(t, /data-edit-main @click="pd.main = p.id"/)
  assert.match(t, /data-edit-turn\s*@click="pd.turns\[p.id\] = nextTurn\(pd.turns\[p.id\] \?\? p.turn\)"/)
  assert.match(t, /<ItemForm v-model:draft="draft"/)
  assert.match(t, /<ConflictPanel v-if="conflict"[\s\S]*?@overwrite="save\(conflict\)"/)
  assert.match(t, /<ConfirmSheet v-model="asking" title="Discard your changes\?"[^>]*danger @confirm="discard" \/>/)
  assert.match(s, /if \(asksBeforeClosing\(\{ base: base.value, draft: draft.value, photos: props.photos, photoDraft: pd, saving: saving.value \}\)\) \{/)
  // The item goes first, with its version (a 409 stops there); then the photos, each its own write.
  assert.ok(s.indexOf('await api.updateItem(') < s.indexOf('await savePhotos()'))
  assert.match(s, /return await savePhotoChanges\(changes, api\)/)
  // Condition as chips in the add form (the Edit sheet's fields are the add form's).
  assert.match(template('components/ItemForm.vue'), /role="radiogroup"[^>]*data-condition-chips>\s*<Chip v-for="\[v, label\] in CONDITIONS"[^>]*mode="single"/)
  assert.doesNotMatch(template('components/ItemForm.vue'), /<select class="input" :value="draft.condition_grade/)
})

// ---- the page ------------------------------------------------------------------------------------------------------

test('the page\'s parts are in the spec\'s order, two columns on a laptop, with Delete on Cancel', () => {
  const t = template('views/ItemDetailView.vue')
  const order = ['<BackRow', '<ItemPhotos', 'font-display text-[24px]', 'data-subline', 'data-details', 'data-item-thanks', '<ItemSets', '<ItemCollections']
  const at = order.map((bit) => t.indexOf(bit))
  assert.ok(at.every((n) => n >= 0), JSON.stringify(at))
  assert.deepEqual([...at].sort((a, b) => a - b), at)
  assert.match(t, /font-display text-\[24px\][^"]*lg:text-\[36px\]/)
  const s = read('views/ItemDetailView.vue')
  assert.match(s, /grid-template-columns: 420px minmax\(0, 1fr\)/)
  assert.match(s, /\.dlabel \{[^}]*font-size: 12px;[^}]*color: rgb\(var\(--muted\)\)/)
  assert.match(t, /text-\[15px\] font-semibold text-text">\{\{ c.value \}\}/)
  assert.match(t, /<ConfirmSheet :model-value="askDelete"[\s\S]*?danger :message="deleteSays\(photos.length\)"/)
  assert.doesNotMatch(s, /FloatingAdd/)
  assert.match(read('router.js'), /ItemDetailView.vue'\), props: true, meta: pageMeta\('item', \{ wide: true \}\)/)
})

test('the page\'s words: the subline, Delete\'s line', () => {
  assert.equal(itemSubline({ category_id: 'c', attributes: { format: 'Blu-ray' } }, () => 'Movies & TV › Discs'), 'Movies & TV › Discs · Blu-ray')
  assert.equal(itemSubline({ category_id: 'c', attributes: {} }, () => 'Toys'), 'Toys')
  assert.equal(itemSubline(null), '')
  assert.equal(deleteSays(2), 'The item and its 2 photos will be gone for good.')
  assert.equal(deleteSays(1), 'The item and its 1 photo will be gone for good.')
  assert.equal(deleteSays(0), 'The item will be gone for good.')
})

test('the details as two columns: fields, then From with the switch right under it, the saving line and notes on their own line', () => {
  const fields = attributeRows([{ key: 'format', label: 'Format' }, { key: 'region', label: 'Region' }],
    { format: 'Blu-ray', region: '', old_thing: true })
  assert.deepEqual(fields, [{ key: 'format', label: 'Format', value: 'Blu-ray' }, { key: 'old_thing', label: 'Old thing', value: 'Yes' }])
  const rows = [
    { label: 'Condition', value: 'Good' },
    { id: 'from', label: 'From', value: 'Christmas', chips: [{ key: 'p', name: 'Aunt Sue' }], icon: 'gift' },
    { label: 'Price paid', value: '$39.99', icon: 'tag' },
    { label: 'Full price', value: '$59.99', icon: 'tag' },
    { label: '', value: 'You paid $39.99 · $20.00 off (33%)', icon: 'tag', tone: 'good' },
    { label: 'Notes', value: 'Short' },
  ]
  const cells = detailCells(fields, rows, true)
  assert.deepEqual(cells.map((c) => c.kind), ['field', 'field', 'field', 'from', 'thanks', 'field', 'field', 'saving', 'field'])
  assert.equal(cells.find((c) => c.key === 'b:Notes').wide, true)
  assert.equal(cells.find((c) => c.key === 'b:Price paid').icon, 'tag')
  assert.equal(cells.find((c) => c.kind === 'saving').value, 'You paid $39.99 · $20.00 off (33%)')
  assert.deepEqual(detailCells([], rows, false).map((c) => c.kind).includes('thanks'), false)
  assert.equal(detailCells([{ key: 'x', label: 'X', value: 'y'.repeat(41) }]).at(0).wide, true)
})

// ---- review fixes ----------------------------------------------------------------------------------------------------

function fakeApi(missing = [], failOn = null) {
  const calls = []
  const answer = (what, id) => {
    calls.push([what, id])
    if (id === failOn) return Promise.reject(Object.assign(new Error('Failed to fetch'), { status: 0 }))
    if (missing.includes(id)) return Promise.reject(Object.assign(new Error('gone'), { status: 404 }))
    return Promise.resolve(null)
  }
  return { calls, turnPhoto: (id, turn) => answer(`turn ${turn}`, id), makeMainPhoto: (id) => answer('main', id) }
}

test('review: a photo deleted elsewhere is skipped and the other photo changes are still saved', async () => {
  const changes = { main: 'c', turns: [{ id: 'a', turn: 90 }, { id: 'b', turn: 180 }] }
  const api = fakeApi(['a'])
  assert.deepEqual(await savePhotoChanges(changes, api), { gone: 1 })
  assert.deepEqual(api.calls, [['turn 90', 'a'], ['turn 180', 'b'], ['main', 'c']])   // b and the main still saved
  const all = fakeApi(['a', 'b', 'c'])
  assert.deepEqual(await savePhotoChanges(changes, all), { gone: 3 })
  assert.deepEqual(await savePhotoChanges({ main: null, turns: [] }, fakeApi()), { gone: 0 })
  // Any other failure stops there and is thrown: what is left stays in the sheet.
  const down = fakeApi([], 'b')
  await assert.rejects(savePhotoChanges(changes, down), /Failed to fetch/)
  assert.deepEqual(down.calls, [['turn 90', 'a'], ['turn 180', 'b']])
})

test('review: after a photo write fails, Edit says whether the details were saved', () => {
  const error = new Error('Failed to fetch')
  assert.equal(photoSaveSays({ error, itemSaved: true }),
    'The details are saved, but not every photo change was. Failed to fetch Save again to try the rest.')
  assert.equal(photoSaveSays({ error, itemSaved: false }), 'Not every photo change was saved. Failed to fetch Save again to try the rest.')
  assert.equal(photoSaveSays({ gone: 1 }), 'A photo was deleted somewhere else, so its change was not saved.')
  assert.equal(photoSaveSays({ gone: 2 }), '2 photos were deleted somewhere else, so their changes were not saved.')
  assert.equal(photoSaveSays({ gone: 0 }), '')
  const s = read('components/item/EditItemSheet.vue')
  assert.match(s, /\} else if \(e\.photos\) \{\s*\/\/[^\n]*\n\s*saveError\.value = photoSaveSays\(\{ error: e, itemSaved \}\)/)
  assert.match(s, /emit\('notice', \['Saved\.', photoSaveSays\(\{ gone \}\), \.\.\.notes\]/)
  assert.doesNotMatch(s, /The rest is saved/)
  // Closed from outside, its own confirms close too.
  assert.match(s, /watch\(\(\) => props.modelValue, \(open\) => \{\s*if \(open\) return\s*asking.value = false/)
})

test('review: another item opened closes Edit and the confirms, and a late photo list for the old item is dropped', () => {
  const s = read('views/ItemDetailView.vue')
  const close = s.slice(s.indexOf('function closeSheets('), s.indexOf('}', s.indexOf('function closeSheets(')))
  for (const bit of ['editing.value = false', 'askDelete.value = false', 'asking.value = false']) assert.ok(close.includes(bit), bit)
  const load = s.slice(s.indexOf('async function loadPhotos('), s.indexOf('const subline'))
  assert.match(load, /const id = props.id[\s\S]*await api.listPhotos\(id\)\s*if \(id !== props.id\) return/)
  assert.match(load, /setCover\(id, /)
})

test('review: Make main keeps the photo you picked meanwhile; Edit clears an old notice; the details are a proper list', () => {
  const s = read('views/ItemDetailView.vue')
  const mm = s.slice(s.indexOf('async function makeMain('), s.indexOf('// Adding photos'))
  assert.ok(mm.indexOf('const looking = photos.value[shownIndex.value]?.id') < mm.indexOf('await loadPhotos()'))
  assert.match(mm, /const keep = looking \?\? photoId[\s\S]*if \(keep !== photoId\) return[\s\S]*\.focus\(/)
  const t = template('views/ItemDetailView.vue')
  assert.match(t, /data-edit @click="openEdit"/)
  assert.match(s, /function openEdit\(\) \{\s*notice.value = ''/)
  // Every cell of the dl is a dt and a dd: the saving line has a hidden term, the thank-you switch its own pair.
  assert.match(t, /data-saving>\s*<dt class="sr-only">Saving<\/dt>\s*<dd/)
  assert.match(t, /data-needs-thanks>\s*<dt[^>]*>[\s\S]*?<\/dt>\s*<dd[^>]*><Switch /)
  // The cell's own grid would stack the switch under its words: the thank-you cell is a row (beats .cell's display).
  assert.match(s, /\.cell\.thanks-cell \{ display: flex; align-items: center; gap: 12px; \}/)
})

test('More on the item page: Edit first, then Delete last as the danger item (Ethan, 2026-12-09)', () => {
  assert.deepEqual(ITEM_MENU.map((m) => m.id), ['edit', 'delete'])
  assert.equal(ITEM_MENU[0].label, 'Edit')
  assert.ok(!ITEM_MENU[0].danger)
  assert.ok(ITEM_MENU.at(-1).danger)
})

test('a framing is compared under its own version\'s clamp: a pan a photo as taken can\'t hold is no change, a cutout can', () => {
  const photos = [{ id: 'a', turn: 0 }]
  const drifted = { zoom: 1, x: 0.3, y: 0 } // a photo as taken at 100% can't move; a cutout can
  const taken = photoChanges(photos, { framings: { a: { cutout: null, taken: drifted } } })
  assert.deepEqual(taken.framings, [], 'as taken clamps back to the default: nothing to save')
  const cut = photoChanges(photos, { framings: { a: { cutout: drifted, taken: null } } })
  assert.deepEqual(cut.framings, [{ id: 'a', changes: { cutout_framing: { zoom: 1, x: 0.3, y: 0 } } }])
  assert.match(readFileSync(join(dirname(fileURLToPath(import.meta.url)), 'itemPage.js'), 'utf8'), /sameFraming\(now\.taken, was\.taken, 'taken'\)/)
})
