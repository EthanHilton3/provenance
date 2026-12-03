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
  assert.match(s, /before\.focus\(/, 'focus goes back to what opened it')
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

test('Sheet: a 560 px centred dialog from 1024 px, an Edit panel variant, and Cancel left with the title centred', () => {
  const s = read('components/ui/Sheet.vue')
  assert.match(s, /lg:max-w-\[560px\]/)
  assert.match(s, /lg:items-center/)
  assert.match(s, /variant === 'panel'/)
  assert.match(s, /lg:justify-end/)
  assert.match(s, /grid-cols-\[1fr_auto_1fr\]/)
  assert.match(s, /text-center/)
  assert.match(s, /closeLabel: \{ type: String, default: 'Cancel' \}/)
  assert.match(s, /rounded-t-sheet/)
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
  assert.match(c, /:data-autofocus="danger \? '' : undefined"/, 'Cancel takes focus for a danger confirm')
  assert.match(c, /:data-autofocus="danger \? undefined : ''"/, 'the confirm takes it otherwise')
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
      if (!/\bdanger\b/.test(m[0])) found.push(`${f}: not danger`)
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

test('the item page has the More menu (Edit, Delete) and no longer a bare Delete button', () => {
  const v = read('views/ItemDetailView.vue')
  assert.match(template('views/ItemDetailView.vue'), /<Menu\b[^>]*:items="MENU"/)
  assert.match(v, /id: 'edit'[\s\S]*id: 'delete', label: 'Delete', icon: 'trash', danger: true/)
  assert.doesNotMatch(template('views/ItemDetailView.vue'), /askDelete = true/)
  for (const m of v.matchAll(/icon: '([a-z-]+)'/g)) assert.ok(ICONS[m[1]], `the icon ${m[1]} exists`)
})

test('Thumb: 58 px, radius 10, the ring, the scheme shadow, the name in Fraunces on a tint', () => {
  const t = read('components/ui/Thumb.vue')
  assert.match(t, /rounded-thumb/)
  assert.match(t, /var\(--pv-shadow-thumb\)/)
  assert.match(t, /font-display/)
  assert.match(t, /inset_0_0_0_1px/)
  assert.match(read('lib/thumb.js'), /THUMB_SIZE = 58/)
  assert.match(readFileSync(join(src, '..', 'tailwind.config.js'), 'utf8'), /borderRadius: \{ thumb: '10px' \}/)
  // Six tints, all from roles (the colour check would also catch a palette name).
  assert.equal([...t.matchAll(/'bg-gradient-to-br [^']+'/g)].length, 6)
})

test('ListRow has a leading slot and can be a link; DetailRow can be read-only; Items and the item page use them', () => {
  assert.match(read('components/ui/ListRow.vue'), /<slot name="leading" \/>/)
  assert.match(read('components/ui/ListRow.vue'), /RouterLink/)
  assert.match(read('components/ui/DetailRow.vue'), /readOnly: Boolean/)
  assert.match(template('views/ItemsView.vue'), /<ListRow\b[\s\S]*<Thumb\b/)
  assert.match(template('views/ItemDetailView.vue'), /<DetailList[^>]*>[\s\S]*<DetailRow[^>]*read-only/)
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
