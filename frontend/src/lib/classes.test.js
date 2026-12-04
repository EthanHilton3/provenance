// Every class a template names must have a rule somewhere (style.css or a <style> block) or be a Tailwind utility.
// T1 renamed .field to .form-row with a sed that also caught .field-error, and the errors showed unstyled; this is the net.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const walk = (d) => readdirSync(d).flatMap((n) => {
  const p = join(d, n)
  return statSync(p).isDirectory() ? walk(p) : /\.(vue|css)$/.test(n) ? [p] : []
})
const files = walk(src)
const text = (f) => readFileSync(f, 'utf8')

// Every ".name" that appears in a selector anywhere in the CSS (style.css and every <style> block).
const defined = new Set()
for (const f of files) {
  const css = f.endsWith('.css') ? text(f) : [...text(f).matchAll(/<style[^>]*>([\s\S]*?)<\/style>/g)].map((m) => m[1]).join('\n')
  for (const m of css.replace(/\/\*[\s\S]*?\*\//g, '').matchAll(/\.(-?[_a-zA-Z][\w-]*)/g)) defined.add(m[1])
}

// What a template says in plain class="..." attributes (a :class binding is dynamic and not read here).
const used = new Map()
for (const f of files.filter((f) => f.endsWith('.vue'))) {
  const tpl = text(f).split(/<script|<style/)[0]
  for (const m of tpl.matchAll(/(?<![:\w-])class="([^"]*)"/g)) {
    for (const c of m[1].split(/\s+/).filter(Boolean)) if (!/[{}$]/.test(c)) used.set(c, f)
  }
}

// Classes that are Tailwind utilities (the generated CSS carries them) or markers with no rule on purpose (linked-films, add-text).
const UTILITY = /^(linked-films|add-text|shrink-0|flex|grid|items-center|gap-\d+|stroke-.+|fill-.+|sr-only|router-link-.*)$/

test('every class a template names has a rule', () => {
  const missing = [...used].filter(([c]) => !defined.has(c) && !UTILITY.test(c)).map(([c, f]) => `${c} (${f.slice(src.length + 1)})`)
  assert.deepEqual(missing, [])
})

test('the error and form-row classes in particular are defined in style.css', () => {
  const css = text(join(src, 'style.css'))
  for (const c of ['field-error', 'form-row']) assert.match(css, new RegExp(String.raw`\.${c}\b`))
})
