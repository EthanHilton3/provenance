// T2: Continuity's component layer is in style.css, the icons the templates name exist, and no template draws a chevron
// as a text character or an inline svg (the Icon component draws them, in one weight).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { ICONS } from '../components/ui/icons.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const walk = (d) => readdirSync(d).flatMap((n) => {
  const p = join(d, n)
  return statSync(p).isDirectory() ? walk(p) : n.endsWith('.vue') ? [p] : []
})
const vues = walk(src)
const css = readFileSync(join(src, 'style.css'), 'utf8')
const template = (f) => readFileSync(f, 'utf8').split(/<script|<style/)[0].replace(/<!--[\s\S]*?-->/g, '')

test('the component layer has the button looks, the lit surfaces, the field, the labels and the page column', () => {
  for (const c of ['btn', 'btn-primary', 'btn-soft', 'btn-quiet', 'btn-danger', 'btn-danger-quiet', 'btn-sm', 'btn-block',
    'lit', 'lit-accent', 'lit-warn', 'lift', 'card', 'field', 'input', 'form-row', 'eyebrow', 'page-col', 'page-col-wide', 'page-title', 'page-lede']) {
    assert.match(css, new RegExp(String.raw`\.${c}\b`), `.${c}`)
  }
})

test('every button look is at least 44 px tall', () => {
  assert.match(css, /\.btn \{[^}]*min-h-\[46px\]/)
  assert.match(css, /\.btn-sm \{[^}]*min-h-11/)
})

test('every icon a template names exists', () => {
  const missing = []
  for (const f of vues) for (const m of template(f).matchAll(/<Icon\b[^>]*?\sname="([^"]+)"/g)) {
    if (m[1] !== 'more' && !(m[1] in ICONS)) missing.push(`${m[1]} (${f.slice(src.length + 1)})`)
  }
  assert.deepEqual(missing, [])
})

test('no template has a text chevron or an inline svg other than the logo', () => {
  const found = []
  for (const f of vues.filter((f) => !/(BellJar|Icon|TabIcon)\.vue$/.test(f))) {
    const t = template(f)
    if (/[›‹]/.test(t)) found.push(`text chevron in ${f.slice(src.length + 1)}`)
    if (/<svg\b/.test(t)) found.push(`inline svg in ${f.slice(src.length + 1)}`)
  }
  assert.deepEqual(found, [])
})

test('the kit page is added to the router only in development', () => {
  const router = readFileSync(join(src, 'router.js'), 'utf8')
  assert.match(router, /import\.meta\.env\.DEV\s*\?\s*\[[^\]]*\/kit/s)
})

// ---- T2 review fixes ----
const read = (...p) => readFileSync(join(src, ...p), 'utf8')

test('the label rule is the first span, so an error or a flag note after a field is not turned into a label', () => {
  assert.match(css, /\.form-row > span:first-child, \.label \{/)
  assert.doesNotMatch(css, /\.form-row > span:not\(/)
  // The templates that put an error or a flag note in a form-row put it after the label span.
  for (const f of ['components/ItemForm.vue', 'components/CategoryFields.vue']) {
    for (const m of read(f).matchAll(/<label class="form-row[^>]*>\s*<(\w+)/g)) assert.equal(m[1], 'span', `${f}: the label's first child is its name`)
  }
})

test('a button is at least 44 px wide and shows a pointer, as a label that looks like a button does too', () => {
  assert.match(css, /\.btn \{[^}]*min-w-11/)
  assert.match(css, /\.btn \{[^}]*cursor-pointer/)
  for (const f of vues) assert.doesNotMatch(template(f), /✕/, `${f}: use <Icon name="close">`)
})

test('the review screens go two columns from 1024 px, where the wide column is wide enough, and the save bar follows the column', () => {
  for (const f of ['components/IntakeCard.vue', 'components/IntakeGrid.vue']) {
    assert.doesNotMatch(read(f), /min-width:\s*900px/, f)
    assert.match(read(f), /min-width:\s*1024px/, f)
  }
  assert.match(read('components/IntakeGrid.vue'), /padding: 10px var\(--pv-col-edge\)/)
  assert.doesNotMatch(read('components/IntakeGrid.vue'), /50vw - 504px/)
})

test('the kit page is not a second main inside the app\'s main', () => {
  assert.doesNotMatch(template(join(src, 'views', 'KitView.vue')), /<main/)
})

test('a flagged field is drawn for .field as well as .input, with its focus ring', () => {
  assert.match(css, /\.flagged \.field, /)
  assert.match(css, /\.field\.flagged:focus/)
})

test('a link-button that is busy or disabled says so and ignores taps', () => {
  const b = read('components', 'ui', 'Button.vue')
  assert.match(b, /'aria-disabled': off \|\| undefined/)
  assert.match(b, /tabindex: off \? -1/)
  assert.match(b, /pointer-events-none/)
})

test('a lifted card keeps its accent or warn ring on hover', () => {
  assert.match(css, /\.lit-accent\.lift:hover \{[^}]*--accent/)
  assert.match(css, /\.lit-warn\.lift:hover \{[^}]*--warn/)
})
