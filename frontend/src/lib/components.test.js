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
