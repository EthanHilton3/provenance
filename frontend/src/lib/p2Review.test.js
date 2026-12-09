// P2 review fixes (progress/p2-barcode-photos.md "Review"): each test failed before its fix.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { lookupToDraft, releaseFacts } from './barcode.js'
import { hitMatcherShown, hitPick } from './catalog.js'
import { afterSaveQuery } from './intake.js'
import { lookupsBlocked, lookupsLine } from './limits.js'
import { codeReader } from './photoCodes.js'
import { readingStacks, sameCodeStacks } from './stacks.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const A = '0200000001230'
const B = '0200000004569'
const entry = (key, stack) => ({ key, stack, status: 'done', photo: { id: `p${key}` } })

// --- 2: a pick made under a matcher no longer shown never links the shared release ---------------------------------

test('a hit links the Catalog match pick only while that matcher shows', () => {
  const picked = { choice: 'tmdb_movie:1' }
  assert.equal(hitPick('movie', { id: 'r1', work: null }, picked), picked)
  assert.equal(hitPick(null, { id: 'r1', work: null }, picked), null, 'category changed to one with no catalog')
  assert.equal(hitPick('game', { id: 'r1', work: null }, picked), null)
  assert.equal(hitMatcherShown(null, { id: 'r1', work: { title: 'X' } }), true, 'a release with its work still shows it')
  assert.match(read('components', 'IntakeCard.vue'), /linkPickedWork\(api, offer\.value\.release, hitPick\(kind\.value, offer\.value\.release, catalog\.value\)\)/)
})

// --- 3: the link's note reaches the owner ----------------------------------------------------------------------

test("the save's note goes with the finished card to the next card or the list", () => {
  assert.deepEqual(afterSaveQuery(2, 'Someone already linked this release to Z (2001); it stays that way.'),
    { saved: '2', note: 'Someone already linked this release to Z (2001); it stays that way.' })
  assert.deepEqual(afterSaveQuery(1, ''), { saved: '1' })
  assert.deepEqual(afterSaveQuery(0), {})
  const card = read('components', 'IntakeCard.vue')
  assert.match(card, /return saveItem\(offer\.value\.release\.id, note\)/)
  // R1 adds the full price's note after it.
  assert.match(card, /emit\('finished', \{ saved: items\.length, items,\s+note: \[note, keptNote \|\| fullPriceNote\(items\[0\]\?\.full_price\)\]\.filter\(Boolean\)\.join\(' '\) \}\)/)
  const review = read('views', 'ReviewView.vue')
  assert.match(review, /<Message v-if="note" tone="info" live="status">\{\{ note \}\}<\/Message>/)
  assert.match(review, /query: afterSaveQuery\(savedSoFar, note\.value\)/)
  assert.match(read('views', 'IntakeView.vue'), /\{\{ route\.query\.note \}\}/, 'the Review page carries the note')
})

// --- 4: upload waits for the codes at most so long, and says so ----------------------------------------------

test('the wait for unread codes is capped; the rest go without a code', async () => {
  const r = codeReader(() => new Promise(() => {}), {}, { timeoutMs: 60, hardMs: 120 })
  r.read('a', 'hung')
  const t0 = Date.now()
  assert.equal(await r.settled(30), false)
  assert.ok(Date.now() - t0 < 500)
  assert.equal(r.store.a, 'reading')
  const ok = codeReader(async () => ({ code: A, kind: 'EAN-13' }), {})
  ok.read('b', 'x')
  assert.equal(await ok.settled(1000), true)
})

test('tiles still being read say so, and upload says it is reading barcodes', () => {
  const list = [entry(1, 's1'), entry(2, 's2')]
  assert.deepEqual([...readingStacks(list, { 1: 'reading', 2: null })], ['s1'])
  assert.equal(readingStacks(list, { 1: 'reading' }, { mode: 'group' }).size, 0)
  assert.match(read('components', 'IntakeStacks.vue'), /Reading barcode…/)
  const intake = read('components', 'PhotoBatch.vue')
  assert.match(intake, /await reader\.settled\(BATCH_WAIT_MS\)/)
  assert.match(read('lib', 'photoBatch.js'), /readingCodes \? 'Reading barcodes…' : 'Uploading…'/)
})

// --- 5: never two decodes at once, even past the timeout -------------------------------------------------------

test('a slow photo reads as no code at its timeout, but the next decode waits for it, and a late code is kept', async () => {
  let running = 0
  let most = 0
  const decode = async (f) => {
    running += 1
    most = Math.max(most, running)
    await new Promise((r) => setTimeout(r, f === 'slow' ? 80 : 5))
    running -= 1
    return { code: f === 'slow' ? A : B, kind: 'EAN-13' }
  }
  const store = {}
  const r = codeReader(decode, store, { timeoutMs: 20, hardMs: 1000 })
  r.read('slow', 'slow')
  r.read('next', 'next')
  await new Promise((res) => setTimeout(res, 40))
  assert.equal(store.slow, null, 'no code yet, after its timeout')
  assert.equal(store.next, 'reading', 'the next has not started')
  await r.settled()
  assert.equal(most, 1)
  assert.deepEqual(store, { slow: { code: A, kind: 'EAN-13' }, next: { code: B, kind: 'EAN-13' } })
})

// --- 6: the release's own format and edition win on a photo's card too -------------------------------------------

test("a hit's release format and edition go into the AI's draft and their check marks go", () => {
  const fields = [{ key: 'format', type: 'choice', options: ['Blu-ray', 'DVD', '4K UHD'] }, { key: 'edition', type: 'text' }]
  const draft = { name: 'Test Pattern', attributes: { format: 'DVD', barcode: A } }
  const flags = { 'attributes.format': 'AI guess', name: 'check' }
  const out = releaseFacts(draft, flags, { format: 'Blu-ray', edition: 'Steelbook' }, fields)
  assert.deepEqual(out.draft.attributes, { format: 'Blu-ray', edition: 'Steelbook', barcode: A })
  assert.deepEqual(out.flags, { name: 'check' })
  assert.deepEqual(releaseFacts(draft, flags, { format: null, edition: null }, fields).draft.attributes, draft.attributes,
    'a release without them leaves the AI reading (and the edition question)')
  // The scan page's card still takes them the same way.
  const lookup = { barcode: A, release: { id: 'r1', title: 'T', format: 'Blu-ray', edition: null }, hints: { format: 'DVD' } }
  assert.equal(lookupToDraft(lookup, fields).draft.attributes.format, 'Blu-ray')
  assert.match(read('components', 'IntakeCard.vue'), /releaseFacts\(draft\.value, flags\.value, hit\.value\.release, fields\.value\)/)
})

// --- 7: lookups paused for everyone ----------------------------------------------------------------------------

test('the lookups line says when lookups are paused for everyone, even with your share free', () => {
  const now = new Date(2026, 11, 3, 10, 0)
  const paused = { barcode_lookups: { used: 3, limit: 20, next_at: null, paused_until: new Date(2026, 11, 3, 10, 30).toISOString() } }
  assert.equal(lookupsLine(paused, now), 'Barcode lookups are paused for everyone until 10:30 am')
  assert.equal(lookupsBlocked(paused, now), true)
  const over = { barcode_lookups: { used: 3, limit: 20, next_at: null, paused_until: new Date(2026, 11, 3, 9, 0).toISOString() } }
  assert.equal(lookupsLine(over, now), 'Barcode lookups today: 3 of 20')
  assert.equal(lookupsBlocked(over, now), false)
  assert.match(read('lib', 'addItems.js'), /lookupsFull: lookupsBlocked\(limits, now\)/)
  assert.match(read('components', 'AddItemsSheet.vue'), /:class="\{ full: lines\.lookupsFull \}"/)
})

// --- 9: a second copy's tile says why it sends no code ----------------------------------------------------------

test('a stack showing a code another stack carries is named, and its tile says so', () => {
  const list = [entry(1, 's1'), entry(2, 's2'), entry(3, 's3')]
  const codes = { 1: { code: A }, 2: { code: B }, 3: { code: A } }
  assert.deepEqual([...sameCodeStacks(list, codes)], ['s3'])
  assert.equal(sameCodeStacks(list, codes, { mode: 'group' }).size, 0)
  assert.match(read('components', 'IntakeStacks.vue'), /Same barcode as another photo; read once/)
  assert.match(read('components', 'PhotoBatch.vue'), /:same="sameCode" :reading="stillReading"/)
})
