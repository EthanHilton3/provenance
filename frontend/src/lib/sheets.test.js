// T4: the sheet, the confirm, the menu, rows and thumbnails are built as the plan (03 S23) and the spec (VISUAL_DIRECTION 2.3,
// 5) say. The behaviour (focus, Escape, swipe) was walked in a browser; these keep the parts that make it work from being lost.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { ICONS } from '../components/ui/icons.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const template = (...p) => read(...p).split(/<script|<style/)[0].replace(/<!--[\s\S]*?-->/g, '')
const walk = (d) => readdirSync(d).flatMap((n) => {
  const p = join(d, n)
  return statSync(p).isDirectory() ? walk(p) : n.endsWith('.vue') ? [p] : []
})
const vues = walk(src)

test('Sheet is a real modal dialog: trapped Tab, one Escape stack, focus back to the opener, a locked page', () => {
  const s = read('components/ui/Sheet.vue')
  assert.match(s, /aria-modal="true"/)
  assert.match(s, /<Teleport to="body">/)
  assert.match(s, /aria-labelledby="titleId"|:aria-labelledby="titleId"/)
  assert.match(s, /stack\[stack\.length - 1\] !== me/, 'Escape closes only the top sheet')
  assert.match(s, /nextFocusIndex/, 'Tab wraps inside the sheet')
  assert.match(s, /target\.focus\(/, 'focus goes back to what opened it')
  assert.match(s, /document\.body\.style\.overflow = 'hidden'/)
  assert.match(s, /data-autofocus/, 'a sheet names its own first choice')
})

test('Sheet: a swipe on the handle uses the 110 px / flick rule, springs back, and is off on a laptop', () => {
  const s = read('components/ui/Sheet.vue')
  assert.match(s, /shouldDismiss\(e\.clientY - startY, e\.timeStamp - startAt\)/)
  assert.match(s, /matchMedia\('\(min-width: 1024px\)'\)/)
  assert.match(s, /if \(props\.modelValue\) dragY\.value = 0/, 'a parent that asks first sees it spring back')
  // The drag is on the handle and header only, never on the scrolling content.
  const handle = s.slice(s.indexOf('@pointerdown'), s.indexOf('<slot />'))
  assert.match(handle, /@pointerup/)
  assert.doesNotMatch(s.slice(s.indexOf('<slot />') - 200, s.indexOf('<slot />')), /@pointerdown/)
})

test('Sheet: a 560 px centred dialog from 1024 px, and an Edit panel variant', () => {
  const s = read('components/ui/Sheet.vue')
  assert.match(s, /lg:max-w-\[560px\]/)
  assert.match(s, /lg:items-center/)
  assert.match(s, /variant === 'panel'/)
  assert.match(s, /lg:justify-end/)
  assert.match(s, /rounded-t-sheet/)
})

test("Sheet header is Continuity's (T5): title left, a round 44 px close button, no Cancel text, nothing else on the bar", () => {
  const s = read('components/ui/Sheet.vue')
  const header = template('components/ui/Sheet.vue').match(/<header[\s\S]*?<\/header>/)[0]
  assert.doesNotMatch(header, /Cancel|closeLabel|grid-cols|text-center/, 'no Cancel text and no centred title')
  assert.match(header, /<h2[^>]*class="m-0 min-w-0 flex-1 break-words"/, 'the title is on the left and wraps, never cut')
  assert.match(header, /titleClass \?\? 'font-display text-xl font-semibold'/)
  assert.match(header, /aria-label="Close"/)
  assert.match(header, /h-11 w-11 shrink-0[^"]*rounded-full bg-chip text-text[^"]*hover:bg-raised/)
  assert.match(header, /<Icon name="close" :size="18" :stroke="2\.2" \/>/)
  assert.doesNotMatch(s, /header: \{ type|closeLabel/, 'the old Cancel-left header and its props are gone')
  // Shown only when the sheet can be closed that way: not while saving, not when only Escape closes it.
  assert.match(header, /v-if="canClose && showClose"/)
  assert.match(s, /const canClose = computed\(\(\) => props\.dismissible && props\.closeWith === 'any'\)/)
  // A confirm keeps its two bottom buttons and no round close.
  assert.match(read('components/ui/ConfirmSheet.vue'), /:show-close="false"/)
  assert.ok(ICONS.close, 'the close icon exists')
})

test('Sheet: motion is 250 ms up, 200 ms on a laptop, and all of it stops under reduced motion', () => {
  const s = read('components/ui/Sheet.vue')
  assert.match(s, /transition: transform 0\.25s ease-out/)
  assert.match(s, /transition: transform 0\.25s ease-in/)
  assert.match(s, /translateY\(12px\) scale\(0\.98\)/)
  assert.match(s, /@media \(prefers-reduced-motion: reduce\)[\s\S]*transition: none/)
  assert.match(read('style.css'), /prefers-reduced-motion: reduce[\s\S]*transition: none !important/)
})

test('ConfirmSheet is an alert dialog that starts on Cancel for a delete, and shows its error as a stop message', () => {
  const c = read('components/ui/ConfirmSheet.vue')
  assert.match(c, /role="alertdialog"/)
  assert.match(c, /:data-autofocus="onCancel \? '' : undefined"/, 'Cancel takes focus for a danger confirm')
  assert.match(c, /:data-autofocus="onCancel \? undefined : ''"/, 'the confirm takes it otherwise')
  // CK2: startOnCancel starts on Cancel too, with the plain primary button (marking a thank-you sent, or undoing it).
  assert.match(c, /const onCancel = computed\(\(\) => props\.danger \|\| props\.startOnCancel\)/)
  assert.match(c, /<Button :variant="danger \? 'danger' : 'primary'"/)
  assert.match(c, /<Message v-if="error" tone="stop" live="none">/)
  assert.match(c, /:dismissible="!busy"/)
  assert.equal(existsSync(join(src, 'components/ConfirmSheet.vue')), false, 'the old one is gone')
})

test('every ConfirmSheet in the app is the ui one and every delete or discard is danger', () => {
  const found = []
  for (const f of vues.filter((f) => !/KitView|ui[\\/]ConfirmSheet/.test(f))) {
    const t = readFileSync(f, 'utf8')
    for (const imp of t.matchAll(/import ConfirmSheet from '([^']+)'/g)) if (!/ui\/ConfirmSheet\.vue$/.test(imp[1])) found.push(`${f}: ${imp[1]}`)
    for (const m of template(...f.slice(src.length + 1).split(/[\\/]/)).matchAll(/<ConfirmSheet\b[\s\S]*?\/>/g)) {
      // CK2: marking a thank-you sent (or undoing it) isn't a delete but starts on Cancel too (start-on-cancel).
      if (!/\bdanger\b|\bstart-on-cancel\b/.test(m[0])) found.push(`${f}: not danger`)
      if (/:open=|@cancel=/.test(m[0]) && /:open=/.test(m[0])) found.push(`${f}: the old :open prop`)
    }
  }
  assert.deepEqual(found, [])
})

test('no legacy sheet or scrim rule is left', () => {
  for (const f of vues) {
    const css = [...readFileSync(f, 'utf8').matchAll(/<style[^>]*>([\s\S]*?)<\/style>/g)].map((m) => m[1]).join('\n')
    assert.doesNotMatch(css, /^\.(scrim|sheet)\b(?!-)/m, f)
  }
})

test('Menu is a real menu button: arrows, Home, End, Escape, and a danger item last under a line', () => {
  const m = read('components/ui/Menu.vue')
  for (const k of ['ArrowDown', 'ArrowUp', 'Home', 'End', 'Escape', 'Tab']) assert.match(m, new RegExp(`'${k}'`))
  assert.match(m, /aria-haspopup="menu"/)
  assert.match(m, /role="menuitem"/)
  assert.match(m, /e\.stopPropagation\(\)/, 'Escape in a menu does not also close the sheet under it')
  assert.match(m, /item\.danger/)
})

test('the item page: Edit, then the More menu with Delete, on the back row; no bare Delete button', () => {
  const v = read('views/ItemDetailView.vue')
  // U3 (VISUAL_DIRECTION section 7, the back row): Edit is its own button, then More ⋯, where Delete lives.
  assert.match(template('views/ItemDetailView.vue'), /<BackRow[^>]*>[\s\S]*?data-edit @click="openEdit"[\s\S]*?<Menu\b[^>]*:items="MENU"[\s\S]*?<\/BackRow>/)
  assert.match(v, /const MENU = ITEM_MENU/)
  assert.match(v, /if \(id === 'edit'\) openEdit\(\)/)
  assert.doesNotMatch(template('views/ItemDetailView.vue'), /askDelete = true/)
  for (const m of read('lib/itemPage.js').matchAll(/icon: '([a-z-]+)'/g)) assert.ok(ICONS[m[1]], `the icon ${m[1]} exists`)
})

test('Thumb: 58 px, radius 10, the ring, the scheme shadow, the name in Fraunces on a tint', () => {
  const t = read('components/ui/Thumb.vue')
  assert.match(t, /rounded-thumb/)
  assert.match(t, /var\(--pv-shadow-thumb\)/)
  assert.match(t, /font-display/)
  assert.match(t, /inset_0_0_0_1px/)
  assert.match(read('lib/thumb.js'), /THUMB_SIZE = 58/)
  assert.match(readFileSync(join(src, '..', 'tailwind.config.js'), 'utf8'), /borderRadius: \{ thumb: '10px' \}/)
  // Six tints, all from roles (the colour check would also catch a palette name). S14a moved them to lib/thumb.js, for Tile too.
  assert.match(t, /TINT_CLASSES/)
  assert.equal([...read('lib/thumb.js').matchAll(/'bg-gradient-to-br [^']+'/g)].length, 6)
})

test('ListRow has a leading slot and can be a link; DetailRow can be read-only; the item page uses them', () => {
  assert.match(read('components/ui/ListRow.vue'), /<slot name="leading" \/>/)
  assert.match(read('components/ui/ListRow.vue'), /RouterLink/)
  assert.match(read('components/ui/DetailRow.vue'), /readOnly: Boolean/)
  // V4c: Items' groups are tiles now (section 6.2), not rows.
  assert.doesNotMatch(template('views/ItemsView.vue'), /<ListRow\b/)
  // U3: the item page's details are two columns of cells (a <dl>), not rows; CategoryFields' read-only rows remain.
  assert.match(template('views/ItemDetailView.vue'), /<dl v-if="cells.length" class="details m-0">/)
  assert.match(template('components/CategoryFields.vue'), /<DetailRow\b[^>]*read-only/)
})

test('/kit shows every one in its states', () => {
  const k = template('views/KitView.vue')
  for (const tag of ['Sheet', 'ConfirmSheet', 'Menu', 'ListRow', 'DetailList', 'DetailRow', 'Thumb']) assert.match(k, new RegExp(`<${tag}\\b`), tag)
  assert.match(k, /variant="panel"/)
  assert.match(k, /:dismissible="false"/)
  assert.match(k, /close-with/)
  assert.match(k, /:error="confirmError"/)
  assert.match(k, /ratio="4:3"/)
})

// ---- T4 review ----

import { canRestoreFocus, menuOpensUp } from './sheet.js'

test('Thumb fill is absolute and inset, and not also relative (Tailwind emits relative last and it would win)', () => {
  const t = template('components/ui/Thumb.vue')
  assert.match(t, /:class="\[fill \? 'absolute inset-0' : 'relative'/)
  assert.doesNotMatch(t, /class="relative shrink-0/)
  assert.match(template('views/KitView.vue'), /<Thumb fill\b/)
})

test('focus is restored to an opener on the page, not to one that is gone or inside a sheet that is closing too', () => {
  const el = (over) => ({ isConnected: true, closest: () => null, ...over })
  assert.equal(canRestoreFocus(el()), true)
  assert.equal(canRestoreFocus(el({ isConnected: false })), false)
  assert.equal(canRestoreFocus(null), false)
  assert.equal(canRestoreFocus(el({ closest: (sel) => (sel === '.sheet-leave-active' ? {} : null) })), false)
  // The nested case: a confirm's opener is a button in the sheet under it; both close in one tick, the outer one first or last.
  const s = read('components/ui/Sheet.vue')
  assert.match(s, /void nextTick\(\(\) => \{ if \(canRestoreFocus\(target\)\)/, 'asked after the redraw, when the leaving sheet is marked')
})

test('Menu measures the tab bar on a probe (it may be a calc), and opens up only with no room below and more above', () => {
  const m = read('components/ui/Menu.vue')
  assert.doesNotMatch(m, /parseFloat/)
  assert.match(m, /height:var\(--pv-nav-h, 0px\)/)
  assert.match(m, /probe\.offsetHeight/)
  assert.equal(menuOpensUp(300, 500, 2), false) // plenty of room below
  assert.equal(menuOpensUp(60, 500, 2), true) // 2 rows need 120 px: opens up
  assert.equal(menuOpensUp(60, 40, 2), false) // no more room above, so it stays below
  assert.equal(menuOpensUp(120 - 1, 500, 2), true)
  assert.equal(menuOpensUp(120, 500, 2), false)
})

test('a sheet can name where focus goes (the photo viewer\'s button is gone when its confirm closes), and the photo confirm does', () => {
  assert.match(read('components/ui/Sheet.vue'), /returnFocus: \{ type: Function/)
  assert.match(read('components/ui/Sheet.vue'), /props\.returnFocus\?\.\(\) \?\? before/)
  assert.match(read('components/ui/ConfirmSheet.vue'), /:return-focus="returnFocus"/)
  // U3: the thumbnails are in ItemPhotos; deleting a photo is in Edit, whose photo's buttons go with it.
  assert.match(template('components/item/ItemPhotos.vue'), /:data-photo-id="p\.id"/)
  assert.match(template('components/item/EditItemSheet.vue'), /title="Delete this photo\?"[\s\S]*:return-focus="photoFocusTarget"/)
})

test('detail rows: the label is capped, a note keeps its line breaks and spaces, and an empty read-only value is a dash', () => {
  const d = template('components/ui/DetailRow.vue')
  assert.match(d, /max-w-\[45%\] shrink-0 break-words/)
  assert.match(d, /whitespace-pre-wrap/)
  assert.doesNotMatch(d, /whitespace-pre-line/)
  assert.match(d, /value \|\| '—'/)
})
