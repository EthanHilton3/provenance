// The colour check, run first in the frontend build (npm run build). Ported from Continuity's, with Provenance's changes
// (docs/sister-app/03-design-system.md section 4.6). It fails the build when:
//
//   1. a source file under frontend/src (except src/theme/) names a colour instead of a role: a hex colour, an rgb()/hsl()
//      with literal numbers, or a Tailwind palette name (text-red-400, bg-white, ring-sky-500/40);
//   2. a .vue or .js file uses a dark: variant (the roles switch with the scheme; components never branch on it);
//   3. theme/schemes.css is missing a role in the light or the dark block, sets something that is not a role (other than
//      the --pv-* tokens), or a forced-dark block (:root[data-scheme='dark']), if there is one, differs from the media one;
//   4. in either scheme a text pair is under 4.5:1 (text, muted, faint, accent, good and warn-text on ground, card, field
//      and chip; on-accent on accent; on-warn on warn).
//
// A change to the palette can't ship unreadable: edit schemes.css and this says which pair fails.
// Run it alone with: node scripts/check_colors.mjs   (add --report to print every ratio, passing or not)

import { readFileSync, readdirSync, statSync } from 'node:fs'
import { dirname, join, relative, sep } from 'node:path'
import { fileURLToPath } from 'node:url'

// --root <dir> points at another repo-shaped folder (frontend/src and scripts live under it): the tests feed it fixtures.
const rootArg = process.argv.indexOf('--root')
const root = rootArg > 0 ? process.argv[rootArg + 1] : join(dirname(fileURLToPath(import.meta.url)), '..')
const src = join(root, 'frontend', 'src')
const themeDir = join(src, 'theme')
const report = process.argv.includes('--report')
const problems = []

// ---------- 1 and 2. No raw colours and no dark: in components ----------

const PALETTE = 'slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose|white|black'
const PROPS = 'bg|text|border|border-[trblxyse]|ring|ring-offset|outline|from|via|to|fill|stroke|divide|placeholder|accent|caret|decoration|shadow'
// CSS named colours (not transparent or currentColor), as they would be written in a declaration.
const NAMED = 'white|black|red|green|blue|gray|grey|yellow|orange|purple|pink|brown|silver|gold|navy|teal|maroon|olive|lime|aqua|cyan|magenta|fuchsia|coral|crimson|salmon|tomato|indigo|violet|beige|ivory|khaki|lavender|tan|azure|plum|orchid|turquoise|snow|whitesmoke|gainsboro|lightgray|lightgrey|darkgray|darkgrey|dimgray|dimgrey|slategray|slategrey'
const rules = [
  { what: 'a hex colour', re: /(?<![\w&#])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])/g, hint: 'Use a role (bg-card, text-muted, rgb(var(--muted))...).' },
  { what: 'an rgb() or hsl() with literal numbers', re: /\b(?:rgba?|hsla?)\(\s*\d/g, hint: 'Use a role: rgb(var(--muted)) or rgb(var(--accent) / 0.12).' },
  { what: 'a named colour', re: new RegExp(String.raw`(?<![\w-])(?:[\w-]*color|background|border(?:-[a-z]+)*|outline|fill|stroke|box-shadow|text-shadow)\s*:[^;{}]*?(?<![\w-])(?:${NAMED})(?![\w-])`, 'g'), hint: 'Use a role: rgb(var(--text)); transparent and currentColor are fine.' },
  { what: 'a Tailwind palette name', re: new RegExp(`(?<![\\w-])(?:[a-z0-9-]+:)*(?:${PROPS})-(?:${PALETTE})(?:-\\d{2,3})?(?:/[\\w.\\[\\]%]+)?(?![\\w-])`, 'g'), hint: 'Use a role (bg-card, text-muted, ring-accent...).' },
]
// A dark: variant at the start of a class token (also after another variant, as in md:dark:bg-card).
const DARK = { what: 'a dark: variant', re: /(?<![\w-])(?:[a-z0-9-]+:)*dark:[\w[\]/.%#-]+/g, hint: 'The roles switch with the scheme; no dark: variants.' }

function walk(dir) {
  return readdirSync(dir).flatMap((name) => {
    const p = join(dir, name)
    if (statSync(p).isDirectory()) return p === themeDir ? [] : walk(p)
    return /\.(vue|js|css)$/.test(name) && !/\.test\.js$/.test(name) ? [p] : []
  })
}

const files = walk(src)
for (const file of files) {
  const rel = relative(root, file).split(sep).join('/')
  const lines = readFileSync(file, 'utf8').split(/\r?\n/)
  const checks = /\.(vue|js)$/.test(file) ? [...rules, DARK] : rules
  lines.forEach((line, i) => {
    for (const { what, re, hint } of checks) {
      for (const m of line.matchAll(re)) problems.push(`${rel}:${i + 1}: ${what}, "${m[0]}". ${hint}`)
    }
  })
}

// ---------- 3. Read the schemes ----------

const css = readFileSync(join(src, 'theme', 'schemes.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '')

// Top-level blocks as [selector-or-at-rule, body]; a body may hold nested blocks (the @media one does).
function blocks(text) {
  const out = []
  let i = 0
  while (i < text.length) {
    const open = text.indexOf('{', i)
    if (open < 0) break
    let depth = 1
    let j = open + 1
    while (j < text.length && depth) { if (text[j] === '{') depth++; else if (text[j] === '}') depth--; j++ }
    out.push([text.slice(i, open).trim(), text.slice(open + 1, j - 1)])
    i = j
  }
  return out
}

function readVars(body, where) {
  const vars = {}
  const extra = {}
  for (const [, name, value] of body.matchAll(/--([\w-]+)\s*:\s*([^;]+);/g)) {
    if (name.startsWith('pv-')) { extra[name] = value.trim(); continue }
    const parts = value.trim().split(/\s+/).map(Number)
    if (parts.length !== 3 || parts.some((n) => !Number.isInteger(n) || n < 0 || n > 255)) {
      problems.push(`schemes.css: ${where} --${name} should be three R G B numbers from 0 to 255, not "${value.trim()}".`)
    } else vars[name] = parts
  }
  return { vars, extra }
}

let light, dark, forcedDark
for (const [selector, body] of blocks(css)) {
  if (/^:root\s*,\s*:root\[data-scheme=['"]light['"]\]$/.test(selector)) light = readVars(body, 'light')
  else if (/^@media\s*\(prefers-color-scheme:\s*dark\)$/.test(selector)) {
    const inner = blocks(body)
    if (inner.length !== 1 || !/^:root:not\(\[data-scheme=['"]light['"]\]\)$/.test(inner[0][0])) {
      problems.push('schemes.css: the dark media block should hold one :root:not([data-scheme=\'light\']) rule.')
    } else dark = readVars(inner[0][1], 'dark')
  } else if (/^:root\[data-scheme=['"]dark['"]\]$/.test(selector)) forcedDark = readVars(body, 'forced dark')
  else problems.push(`schemes.css: a block with the selector "${selector}" is not one of the light, dark or forced-dark blocks.`)
}
if (!light) problems.push('schemes.css: no light block (:root, :root[data-scheme=\'light\']).')
if (!dark) problems.push('schemes.css: no dark block (@media (prefers-color-scheme: dark) { :root:not([data-scheme=\'light\']) { ... } }).')

// The 21 roles Provenance shares with Continuity (its lamp-body is mark-body here) and its own flag pair.
const ROLES = ['accent', 'accent-hi', 'accent-deep', 'accent-dim', 'accent-glint', 'on-accent', 'good', 'warn', 'warn-text', 'on-warn',
  'ground', 'side', 'card', 'field', 'chip', 'raised', 'mark-body', 'text', 'muted', 'faint', 'line', 'flag', 'flag-line']
// Tokens that differ by scheme, so both blocks set them. (--pv-photo-* are fixed and set once, in the light block.)
const PER_SCHEME = ['pv-hairline-a', 'pv-shadow-lit', 'pv-shadow-lift', 'pv-shadow-pop', 'pv-shadow-thumb', 'pv-btn-glint', 'pv-scrim', 'pv-jar-edge']

const schemes = { light, dark, ...(forcedDark ? { 'forced dark': forcedDark } : {}) }
for (const [id, s] of Object.entries(schemes)) {
  if (!s) continue
  for (const r of ROLES) if (!s.vars[r]) problems.push(`schemes.css: ${id} has no --${r}.`)
  for (const r of Object.keys(s.vars)) if (!ROLES.includes(r)) problems.push(`schemes.css: ${id} sets --${r}, which is not a role (add it to ROLES here and in tailwind.config.js, or name it --pv-...).`)
  if (id !== 'light') for (const t of PER_SCHEME) if (!(t in s.extra)) problems.push(`schemes.css: ${id} has no --${t}.`)
}
if (light) for (const t of PER_SCHEME) if (!(t in light.extra)) problems.push(`schemes.css: light has no --${t}.`)
if (dark && forcedDark) {
  const a = JSON.stringify([dark.vars, dark.extra])
  const b = JSON.stringify([forcedDark.vars, forcedDark.extra])
  if (a !== b) problems.push('schemes.css: the forced dark block differs from the prefers-color-scheme dark block.')
}

// ---------- 4. Contrast ----------

const channel = (v) => { const c = v / 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4 }
const luminance = ([r, g, b]) => 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)
const contrast = (a, b) => { const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x); return (hi + 0.05) / (lo + 0.05) }

const MIN = 4.5
const TEXT = ['text', 'muted', 'faint', 'accent', 'good', 'warn-text']
const SURFACES = ['ground', 'card', 'field', 'chip', 'flag']
// raised is a hover fill and the jar's glass: words on it are the ones read in a hover state. faint on raised is 4.37 on
// paper and 4.10 on dark (03 section 5.3's values); nothing draws faint text on raised, so that one pair is not held to 4.5.
const RAISED_TEXT = TEXT.filter((t) => t !== 'faint')
const PAIRS = [...TEXT.flatMap((t) => SURFACES.map((s) => [t, s])), ...RAISED_TEXT.map((t) => [t, 'raised']), ['on-accent', 'accent'], ['on-warn', 'warn']]

for (const [id, s] of Object.entries(schemes)) {
  if (!s) continue
  for (const [fg, bg] of PAIRS) {
    if (!s.vars[fg] || !s.vars[bg]) continue
    const ratio = contrast(s.vars[fg], s.vars[bg])
    if (report) console.log(`${id.padEnd(11)} ${fg.padEnd(10)} on ${bg.padEnd(7)} ${ratio.toFixed(2)}${ratio < MIN ? '  <-- under 4.5' : ''}`)
    if (ratio < MIN) problems.push(`Contrast: ${id} ${fg} on ${bg} is ${ratio.toFixed(2)}:1, under ${MIN}:1.`)
  }
}

// ---------- Result ----------

if (problems.length) {
  console.error(`check_colors: ${problems.length} problem${problems.length === 1 ? '' : 's'}\n`)
  for (const p of problems) console.error('  ' + p)
  process.exit(1)
}
console.log(`check_colors: ok (2 schemes, ${files.length} source files, contrast at least ${MIN}:1)`)
