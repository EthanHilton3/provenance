// T3: the feedback primitives replace the legacy notice, tag, chip and segmented rules, every message has an icon, a problem
// is an alert, chips report their checked state, and reduced motion stops the shimmer and the bar's fill.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { ICONS } from '../components/ui/icons.js'
import { motionWanted, percent } from './motion.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const walk = (d) => readdirSync(d).flatMap((n) => {
  const p = join(d, n)
  return statSync(p).isDirectory() ? walk(p) : n.endsWith('.vue') ? [p] : []
})
const vues = walk(src)
const rel = (f) => f.slice(src.length + 1)
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const template = (f) => readFileSync(f, 'utf8').split(/<script|<style/)[0].replace(/<!--[\s\S]*?-->/g, '')
const styles = (f) => [...readFileSync(f, 'utf8').matchAll(/<style[^>]*>([\s\S]*?)<\/style>/g)].map((m) => m[1]).join('\n')
const css = read('style.css')
const app = vues.filter((f) => !/KitView\.vue$/.test(f))

test('no template or style names the legacy notice, tag, chip or segmented classes', () => {
  const found = []
  for (const f of vues) {
    for (const m of template(f).matchAll(/(?<![:\w-])class="([^"]*)"/g)) {
      for (const c of m[1].split(/\s+/)) if (/^(notice(-.*)?|tag|chips?|seg|sm)$/.test(c)) found.push(`${c} in ${rel(f)}`)
    }
    if (/\.(notice|tag|chips?|seg)\b/.test(styles(f))) found.push(`a legacy rule in ${rel(f)}`)
  }
  assert.deepEqual(found, [])
  assert.doesNotMatch(css, /\.(notice|chips?|seg)\b/)
})

test('no template says "Loading…" (a Skeleton stands in, with a spoken label)', () => {
  const found = app.filter((f) => /Loading(…|\.\.\.)/.test(template(f))).map(rel)
  assert.deepEqual(found, [])
  for (const f of app) for (const m of template(f).matchAll(/<Skeleton\b[^>]*>/g)) {
    assert.match(m[0], /label=/, `${rel(f)}: a Skeleton with no label`)
  }
})

test('every Message has an icon that exists, and a stop message is an alert unless told otherwise', () => {
  const m = read('components/ui/Message.vue')
  const defaults = Object.fromEntries([...m.match(/DEFAULT_ICON = \{([^}]*)\}/)[1].matchAll(/(\w+): '([\w-]+)'/g)].map((x) => [x[1], x[2]]))
  assert.deepEqual(Object.keys(defaults).sort(), ['good', 'info', 'stop', 'warn'])
  for (const icon of Object.values(defaults)) assert.ok(icon in ICONS, icon)
  assert.match(m, /<Icon :name="shownIcon"/)
  assert.match(m, /props\.tone === 'stop' \? 'alert' : 'none'/)
  // Every use names a tone that exists, and an icon named in a use exists.
  for (const f of vues) for (const u of template(f).matchAll(/<Message\b((?:[^>"]|"[^"]*")*)>/g)) {
    const tone = u[1].match(/\stone="(\w+)"/)
    assert.ok(tone && tone[1] in defaults, `${rel(f)}: ${u[0]}`)
    const icon = u[1].match(/\sicon="([\w-]+)"/)
    if (icon) assert.ok(icon[1] in ICONS, icon[1])
  }
})

test('a stop message is never given a quieter role than an alert, except the four listed below', () => {
  for (const f of vues) for (const u of template(f).matchAll(/<Message\b((?:[^>"]|"[^"]*")*)>/g)) {
    if (/tone="stop"/.test(u[1])) assert.doesNotMatch(u[1], /live="status"/, `${rel(f)}: ${u[0]}`)
  }
})

test('chips and segmented controls report their checked state', () => {
  const chip = read('components/ui/Chip.vue')
  assert.match(chip, /role: 'radio', 'aria-checked': props\.selected/)
  assert.match(chip, /'aria-pressed': props\.selected/)
  assert.match(chip, /min-h-11/)
  const seg = read('components/ui/Segmented.vue')
  assert.match(seg, /role="radiogroup"/)
  assert.match(seg, /role="radio"[^>]*:aria-checked="o\.value === modelValue"|:aria-checked="o\.value === modelValue"/)
  for (const k of ['ArrowRight', 'ArrowLeft', 'Home', 'End']) assert.match(seg, new RegExp(k))
  assert.match(read('components/ui/Switch.vue'), /role="switch"[^>]*:aria-checked="modelValue"/)
  // A tap that answers at once and removes the question is an action, not a radio: a group of action chips, no radio role.
  for (const f of ['components/FollowUps.vue', 'components/IntakeGrid.vue']) {
    const t = template(join(src, f))
    assert.doesNotMatch(t, /role="radiogroup"/, f)
    assert.doesNotMatch(t, /mode="single"/, f)
    assert.match(t, /role="group"[^>]*aria-labelledby/, f)
    assert.match(t, /<Chip\b[^>]*mode="action"[^>]*@click/, f)
  }
  // The answers still reach the parent.
  assert.match(template(join(src, 'components/FollowUps.vue')), /@click="\$emit\('answer', q\.key, o\.value\)"/)
  assert.match(template(join(src, 'components/IntakeGrid.vue')), /Chip mode="action" @click="onRow\(r, \{ \.\.\.r\.draft, sealed: true \}\)"/)
})

test('the tappable chips are 44 px (no compact chip in the grid or the follow-ups)', () => {
  for (const f of ['components/FollowUps.vue', 'components/IntakeGrid.vue']) assert.doesNotMatch(template(join(src, f)), /<Chip\b[^>]*\bcompact\b/, f)
})

test('a processing upload says so to a screen reader', () => {
  const t = template(join(src, 'components/UploadList.vue'))
  assert.match(t, /'Processing' : 'Uploading'/)
  assert.match(t, /e\.status === 'processing' \? 'Processing' :/)
  assert.match(t, /animate-pulse motion-reduce:animate-none/)
})

test('the bar fills in 600 ms from empty and in 150 ms after that', () => {
  const bar = read('components/ui/ProgressBar.vue')
  assert.match(bar, /\.bar > \.bar-fill \{[^}]*transition: width 0\.15s/)
  assert.match(bar, /\.bar-fill\.first \{ transition-duration: 0\.6s/)
  assert.match(bar, /watch\(shown, \(v\) => \{ first\.value = false/)
})

test('a message that is on the page from the start, or sits in an alert dialog, is not announced as an alert', () => {
  const quiet = { 'views/SignInView.vue': /<Message v-if="!configured"[^>]*live="none"/, 'components/CategoryFields.vue': /<Message v-if="error"[^>]*live="none"/,
    'views/ItemDetailView.vue': /<Message v-if="photoError"[^>]*live="none"/, 'components/ui/ConfirmSheet.vue': /<Message v-if="error"[^>]*live="none"/ }
  for (const [f, re] of Object.entries(quiet)) assert.match(template(join(src, f)), re, f)
})

test('a skeleton is marked busy, and the segmented control finds its radios inside itself', () => {
  assert.match(read('components/ui/Skeleton.vue'), /role="status" aria-busy="true"/)
  const seg = read('components/ui/Segmented.vue')
  assert.match(seg, /root\.value\?\.querySelectorAll\('\[role=radio\]'\)\[to\]/)
  assert.doesNotMatch(seg, /ref="buttons"/)
})

test('the sign-in switch, the sealed choice and the intake mode are Segmented controls', () => {
  for (const f of ['views/SignInView.vue', 'components/ItemForm.vue', 'components/PhotoBatch.vue']) {
    assert.match(template(join(src, f)), /<Segmented\b/, f)
  }
})

test('the upload bar is the ProgressBar, which names itself and says its value', () => {
  assert.match(template(join(src, 'components/UploadList.vue')), /<ProgressBar\b[^>]*:label=[^>]*:value-text=/s)
  const bar = read('components/ui/ProgressBar.vue')
  assert.match(bar, /role="progressbar"/)
  assert.match(bar, /:aria-valuetext="valueText"/)
  assert.match(bar, /motionWanted\(\)/)
})

test('reduced motion stops the shimmer, the bar fill and the switch', () => {
  assert.match(css, /@media \(prefers-reduced-motion: reduce\) \{\s*\*\s*\{\s*transition: none !important;\s*animation: none !important;/)
  assert.match(css, /@keyframes pv-shimmer/)
  assert.match(read('components/ui/Skeleton.vue'), /animation: pv-shimmer/)
  assert.match(read('components/ui/ProgressBar.vue'), /transition: width/)
})

test('motionWanted follows the reduced-motion setting, and percent stays inside the track', () => {
  const was = globalThis.matchMedia
  try {
    globalThis.matchMedia = (q) => ({ matches: /reduce/.test(q) })
    assert.equal(motionWanted(), false)
    globalThis.matchMedia = () => ({ matches: false })
    assert.equal(motionWanted(), true)
  } finally {
    globalThis.matchMedia = was
  }
  assert.equal(percent(50, 0, 100), 50)
  assert.equal(percent(150, 0, 100), 100)
  assert.equal(percent(-3, 0, 100), 0)
  assert.equal(percent(1, 0, 0), 0)
})

test('the kit shows every feedback primitive', () => {
  const kit = read('views/KitView.vue')
  for (const c of ['Message', 'StatusChip', 'Chip', 'Skeleton', 'ProgressBar', 'Segmented', 'Switch']) assert.match(kit, new RegExp(String.raw`<${c}\b`), c)
  assert.match(kit, /variant="thumb-row"/)
})
