// The sheet's decisions (when a swipe closes it, where Tab goes) and the thumbnail's, without a browser.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { DISMISS_DISTANCE, nextFocusIndex, shouldDismiss } from './sheet.js'
import { THUMB_TINTS, nameSize, thumbHeight, tintFor } from './thumb.js'

test('a swipe of 110 px or more closes the sheet, however slowly', () => {
  assert.equal(DISMISS_DISTANCE, 110)
  assert.equal(shouldDismiss(DISMISS_DISTANCE, 900), true)
  assert.equal(shouldDismiss(300, 50), true)
})

test('a short, slow drag springs back', () => {
  assert.equal(shouldDismiss(60, 600), false)
  assert.equal(shouldDismiss(DISMISS_DISTANCE - 1, 900), false)
})

test('a quick flick closes it from less far, but a twitch does not', () => {
  assert.equal(shouldDismiss(50, 40), true) // 1.25 px per ms
  assert.equal(shouldDismiss(20, 5), false) // fast but tiny
})

test('an upward, zero or nonsense drag never closes it', () => {
  for (const [d, ms] of [[-200, 100], [0, 100], [Number.NaN, 100], [50, 0]]) assert.equal(shouldDismiss(d, ms), false)
})

test('Tab wraps at both ends of a sheet, and lands inside from outside', () => {
  assert.equal(nextFocusIndex(0, 3, false), 1)
  assert.equal(nextFocusIndex(2, 3, false), 0)
  assert.equal(nextFocusIndex(0, 3, true), 2)
  assert.equal(nextFocusIndex(2, 3, true), 1)
  assert.equal(nextFocusIndex(-1, 3, false), 0)
  assert.equal(nextFocusIndex(-1, 3, true), 2)
})

test('Tab with nothing or one thing to land on', () => {
  assert.equal(nextFocusIndex(0, 0, false), -1)
  assert.equal(nextFocusIndex(0, 1, false), 0)
  assert.equal(nextFocusIndex(0, 1, true), 0)
})

test('a thumbnail tint is stable, in range, and spreads across names', () => {
  const names = ['Zelda', 'Dune', 'Trigun', 'Mario Kart', 'Akira', 'Lego Ship', 'Totoro', 'Halo']
  const seen = new Set(names.map(tintFor))
  for (const n of names) assert.equal(tintFor(n), tintFor(`  ${n.toUpperCase()} `))
  for (const t of seen) assert.ok(t >= 0 && t < THUMB_TINTS)
  assert.ok(seen.size >= 3)
  assert.equal(tintFor(''), 0)
  assert.equal(tintFor(undefined), 0)
})

test('thumbnail shapes: square or 4:3; the name never drops under 8 px', () => {
  assert.equal(thumbHeight(58), 58)
  assert.equal(thumbHeight(80, '4:3'), 60)
  assert.equal(nameSize(58), 10)
  assert.equal(nameSize(20), 8)
})
