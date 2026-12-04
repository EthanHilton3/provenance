// Compiles style.css the way the build does and checks what Tailwind's preflight leaves behind: no raw colour from the
// palette Provenance removed (preflight falls back to a grey hex for the placeholder), and the placeholder colour is the
// faint role, set after preflight's own rule.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import postcss from 'postcss'
import tailwindcss from 'tailwindcss'
import config from '../../tailwind.config.js'

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..')
const from = join(root, 'src', 'style.css')
const out = (await postcss([tailwindcss({ ...config, content: [{ raw: 'x', extension: 'html' }] })]).process(readFileSync(from, 'utf8'), { from })).css

test('no raw hex colour survives in the compiled CSS, other than Tailwind\'s own white and transparent defaults', () => {
  const hex = [...out.replace(/\/\*[\s\S]*?\*\//g, '').matchAll(/#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])/g)].map((m) => m[0])
  // #9ca3af is preflight's placeholder grey; it is present, and the next test shows it is overridden.
  assert.deepEqual([...new Set(hex)].filter((h) => !['#fff', '#0000', '#9ca3af'].includes(h)), [])
})

test('the last placeholder colour on inputs and textareas is the faint role', () => {
  const rules = [...out.matchAll(/([^{}]*)\{([^}]*)\}/g)].filter(([, sel]) => /input::placeholder/.test(sel))
  assert.ok(rules.length >= 2, 'preflight and the base rule are both there')
  assert.match(rules.at(-1)[2], /color:\s*rgb\(var\(--faint\)\)/)
})
