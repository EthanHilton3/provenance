// Ethan (2026-12-04): a barcode read off a photo is offered on the review card, never linked until "Use it" (P2's
// question, answered B). A scan is deliberate; a barcode in a photo can be on something else in the picture.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { HIT_PENDING_HINT, hitState } from './barcode.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const card = readFileSync(join(src, 'components', 'IntakeCard.vue'), 'utf8')
const HIT = { barcode: '0200000001230', release: { id: 'r1', title: 'Test Pattern' } }

test('a hit starts offered, and only "Use it" links it', () => {
  assert.equal(hitState(null), 'none')
  assert.equal(hitState(HIT), 'pending')
  assert.equal(hitState(HIT, { used: true }), 'used')
  assert.equal(hitState(HIT, { declined: true }), 'declined')
  assert.equal(hitState(HIT, { used: true, declined: true }), 'declined', 'Not this one wins')
  assert.match(HIT_PENDING_HINT, /Nothing is linked until you tap Use it/)
})

test('the card offers Use it and Not this one, and saving waits for one of them', () => {
  assert.match(card, />Use it<\/button>/)
  assert.match(card, /@click="useHit"/)
  assert.match(card, /\{\{ offer \? 'Saving makes this your copy of it\.' : HIT_PENDING_HINT \}\}/)
  // Only a used hit is the release the item is saved with (the edition question, the full price, saveOnHit).
  assert.match(card, /const offer = computed\(\(\) => \(hitNow\.value === 'used' \? hit\.value : null\)\)/)
  assert.match(card, /hitNow\.value !== 'pending'/, 'Save waits while the hit is only offered')
  // The release's own format and edition go in when it is used, not before.
  assert.match(card, /function useHit\(\) \{[\s\S]*?releaseFacts\(/)
  assert.doesNotMatch(card, /if \(hit\.value && !fromHit\) \(\{ draft/)
  // The share matcher stays hidden while the hit is only offered (its barcode would make a second release).
  assert.match(card, /v-else-if="ready && !offer && !pending && shareable\(kind\)/)
})

test('a failed job, which the AI could not read, still uses its hit (there is nothing else to choose between)', () => {
  assert.match(card, /hitUsed\.value = !!kept\?\.hitUsed \|\| !!fromHit/)
})
