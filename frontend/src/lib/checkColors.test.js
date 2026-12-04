// scripts/check_colors.mjs against fixtures: a clean tree passes, and each kind of bad input fails with a message that
// names it. The script takes --root <dir> (a folder with frontend/src under it), so nothing here touches the real source.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const repo = join(dirname(fileURLToPath(import.meta.url)), '..', '..', '..')
const script = join(repo, 'scripts', 'check_colors.mjs')
const schemes = readFileSync(join(repo, 'frontend', 'src', 'theme', 'schemes.css'), 'utf8')

function run(files = {}, css = schemes) {
  const root = mkdtempSync(join(tmpdir(), 'pv-colors-'))
  try {
    for (const [path, body] of Object.entries({ 'frontend/src/theme/schemes.css': css, ...files })) {
      mkdirSync(dirname(join(root, path)), { recursive: true })
      writeFileSync(join(root, path), body)
    }
    const r = spawnSync(process.execPath, [script, '--root', root], { encoding: 'utf8' })
    return { code: r.status, out: r.stdout + r.stderr }
  } finally {
    rmSync(root, { recursive: true, force: true })
  }
}
const vue = (style = '', tpl = '<div></div>') => ({ 'frontend/src/components/X.vue': `<template>${tpl}</template>\n<style scoped>\n${style}\n</style>\n` })

test('a clean tree passes', () => {
  const r = run(vue('.a { color: rgb(var(--text)); border: 1px solid transparent; background: rgb(var(--card) / 0.5); }', '<p class="text-muted bg-accent/15"></p>'))
  assert.equal(r.code, 0, r.out)
})

for (const [name, files, expect] of [
  ['a hex', vue('.a { color: #ff0000; }'), /a hex colour/],
  ['an rgb() literal', vue('.a { background: rgb(0 0 0 / 0.5); }'), /rgb\(\) or hsl\(\)/],
  ['a named colour', vue('.a { color: white; }'), /a named colour/],
  ['a named colour in a border', vue('.a { border: 1px solid black; }'), /a named colour/],
  ['a Tailwind palette class', vue('', '<p class="text-red-500"></p>'), /palette name/],
  ['bg-white', vue('', '<p class="bg-white"></p>'), /palette name/],
  ['a dark: variant', vue('', '<p class="dark:text-muted"></p>'), /dark: variant/],
  ['a stacked dark: variant', vue('', '<p class="md:dark:bg-card"></p>'), /dark: variant/],
  // Only src/theme is exempt, not any folder that happens to be called theme.
  ['a hex under components/theme', { 'frontend/src/components/theme/Y.vue': '<style>.a { color: #fff; }</style>' }, /a hex colour/],
]) {
  test(`fails on ${name}`, () => {
    const r = run(files)
    assert.equal(r.code, 1, r.out)
    assert.match(r.out, expect)
  })
}

test('src/theme itself may hold colours', () => {
  assert.equal(run({ 'frontend/src/theme/extra.css': '.a { color: #fff; }' }).code, 0)
})

test('fails when a role is missing from a scheme', () => {
  const r = run({}, schemes.replace(/^ {2}--flag-line:.*$/m, ''))
  assert.equal(r.code, 1)
  assert.match(r.out, /light has no --flag-line/)
})

test('fails when faint is dimmed in dark', () => {
  const r = run({}, schemes.replace('--faint:        151 149 161;', '--faint:        90 90 95;'))
  assert.equal(r.code, 1)
  assert.match(r.out, /dark faint on ground/)
})

test('fails when the roles on raised or flag fall under 4.5:1', () => {
  const onRaised = run({}, schemes.replace('--muted:        165 163 174;', '--muted:        70 70 80;'))
  assert.match(onRaised.out, /dark muted on raised/)
  const onFlag = run({}, schemes.replace('--flag:         44 37 22;', '--flag:         110 100 60;'))
  assert.match(onFlag.out, /dark (text|muted|faint|accent|good|warn-text) on flag/)
})
