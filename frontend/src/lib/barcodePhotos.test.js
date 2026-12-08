// P2: barcodes read off photos on the device, and the daily counters (docs/BATCH_B2_PLAN.md "P2").
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createApi } from './api.js'
import { pickCode } from './barcode.js'
import { linkPickedWork } from './catalog.js'
import { freesAt, limitLine, lookupsLine, photosLine } from './limits.js'
import { codeReader } from './photoCodes.js'
import { FORMATS } from './scanner.js'
import { readyCodes, readyStacks, stackCode, stackCodes } from './stacks.js'

const here = dirname(fileURLToPath(import.meta.url))
const src = join(here, '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')

// --- the decoder on a photo -------------------------------------------------------------------------------------

// The scan page's decoder is zxing-cpp (the ponyfill's engine) behind BarcodeDetector; in Node, without a browser's
// Image, the same engine reads the photo file's bytes. The formats are the scanner's, in zxing's spelling.
const ZXING = { ean_13: 'EAN13', upc_a: 'UPCA', upc_e: 'UPCE', ean_8: 'EAN8' }
async function decodeFixture(name) {
  const { readBarcodes } = await import('zxing-wasm/reader')
  const bytes = readFileSync(join(here, 'fixtures', name))
  const found = await readBarcodes(new Blob([bytes]), { formats: FORMATS.map((f) => ZXING[f]) })
  return pickCode(found.map((r) => ({ rawValue: r.text })))   // the BarcodeDetector shape pickCode() reads
}

test('a drawn box photo with a printed barcode reads as its made-up code, in canonical form', async () => {
  assert.deepEqual(await decodeFixture('barcode-box.jpg'), { code: '0200000001230', kind: 'EAN-13' })
})

test('the same box with no barcode reads as no code', async () => {
  assert.equal(await decodeFixture('plain-box.jpg'), null)
})

test('a code whose check digit fails is never taken', () => {
  assert.equal(pickCode([{ rawValue: '0200000001231' }]), null)
  assert.deepEqual(pickCode([{ rawValue: '0200000001231' }, { rawValue: '200000001230' }]), { code: '0200000001230', kind: 'UPC-A' })
})

// --- reading every photo, one at a time -------------------------------------------------------------------------

test('the reader reads one photo at a time, keeps each result by entry, and settles when all are read', async () => {
  const order = []
  let running = 0
  const decode = async (file) => {
    running += 1
    assert.equal(running, 1, 'never two at once')
    order.push(file)
    await new Promise((r) => setTimeout(r, 5))
    running -= 1
    return file === 'with' ? { code: '0200000001230', kind: 'EAN-13' } : null
  }
  const r = codeReader(decode, {})
  r.read(1, 'with')
  r.read(2, 'without')
  assert.equal(r.store[1], 'reading')
  await r.settled()
  assert.deepEqual(order, ['with', 'without'])
  assert.deepEqual(r.store, { 1: { code: '0200000001230', kind: 'EAN-13' }, 2: null })
})

test('a photo that cannot be opened, or is too slow, reads as no code and never blocks the rest', async () => {
  const r = codeReader(async (f) => {
    if (f === 'heic') throw new Error('cannot decode')
    if (f === 'slow') return new Promise(() => {})
    return { code: '0200000001230', kind: 'EAN-13' }
  }, {}, { timeoutMs: 20 })
  r.read('a', 'heic')
  r.read('b', 'slow')
  r.read('c', 'fine')
  await r.settled()
  assert.deepEqual(r.store, { a: null, b: null, c: { code: '0200000001230', kind: 'EAN-13' } })
})

// --- a stack's code: one code per stack, one stack per code ------------------------------------------------------

const A = '0200000001230'
const B = '0200000004569'
const entry = (key, stack, extra = {}) => ({ key, stack, status: 'done', photo: { id: `p${key}` }, ...extra })

test("a stack's code is the first read off its photos, in order", () => {
  const codes = { 1: null, 2: { code: B }, 3: { code: A }, 4: 'reading' }
  assert.equal(stackCode([entry(1, 's'), entry(2, 's'), entry(3, 's')], codes), B)
  assert.equal(stackCode([entry(4, 's'), entry(1, 's')], codes), null)
})

test('a code read off two stacks stays with the first; the second sends none', () => {
  const list = [entry(1, 's1'), entry(2, 's2'), entry(3, 's3')]
  const codes = { 1: { code: A }, 2: { code: A }, 3: { code: B } }
  assert.deepEqual([...stackCodes(list, codes)], [['s1', A], ['s3', B]])
  assert.deepEqual(readyCodes(list, codes), [A, null, B])
  assert.equal(readyStacks(list).length, 3, 'in the same order as the stacks sent')
})

test('a stack in "Many items" mode never takes a code, nor while a scanned barcode is kept', () => {
  const list = [entry(1, 's1')]
  const codes = { 1: { code: A } }
  assert.equal(stackCodes(list, codes, { mode: 'group' }).size, 0)
  assert.equal(readyCodes(list, codes, { mode: 'group' }), null)
  assert.equal(stackCodes(list, codes, { scanned: B }).size, 0)
})

test('only stacks ready to send are listed, and no codes at all sends none', () => {
  const list = [entry(1, 's1', { status: 'uploading', photo: null }), entry(2, 's2')]
  assert.deepEqual(readyCodes(list, { 1: { code: A }, 2: { code: B } }), [B])
  assert.equal(readyCodes(list, { 1: { code: A } }), null)
})

// --- the API --------------------------------------------------------------------------------------------------

function fakeFetch(body = {}) {
  const calls = []
  const fn = async (url, init) => {
    calls.push({ url, init })
    return { ok: true, status: 200, statusText: 'OK', json: async () => body, text: async () => JSON.stringify(body),
      headers: { get: () => 'application/json' } }
  }
  fn.calls = calls
  return fn
}

test('the codes go with the stacks, only when there is one, and the counters are one GET', async () => {
  const fetch = fakeFetch({})
  const api = createApi({ getToken: async () => 't', fetch })
  await api.createIntakeStacks([['p1'], ['p2']], 'single', null, null, [null, A])
  assert.deepEqual(JSON.parse(fetch.calls[0].init.body), { stacks: [['p1'], ['p2']], mode: 'single', stack_barcodes: [null, A] })
  await api.createIntakeStacks([['p1']], 'single', null, null, [null])
  assert.deepEqual(JSON.parse(fetch.calls[1].init.body), { stacks: [['p1']], mode: 'single' })
  await api.limitsToday()
  assert.equal(fetch.calls[2].url, '/api/limits/today')
  assert.equal(fetch.calls[2].init.method, 'GET')
})

// --- the counters -----------------------------------------------------------------------------------------------

test('the counter lines say today against the limit, and at the limit when one frees up', () => {
  const now = new Date(2026, 11, 3, 10, 0)
  const limits = { photos: { used: 150, limit: 200, next_at: null }, barcode_lookups: { used: 10, limit: 20, next_at: null } }
  assert.equal(photosLine(limits, now), 'Photos read today: 150 of 200')
  assert.equal(lookupsLine(limits, now), 'Barcode lookups today: 10 of 20')
  const full = { used: 20, limit: 20, next_at: new Date(2026, 11, 3, 15, 15).toISOString() }
  assert.equal(limitLine('Barcode lookups', full, now), 'Barcode lookups today: 20 of 20. More from 3:15 pm')
  const tomorrow = { used: 200, limit: 200, next_at: new Date(2026, 11, 4, 9, 2).toISOString() }
  assert.equal(limitLine('Photos read', tomorrow, now), 'Photos read today: 200 of 200. More from tomorrow, 9:02 am')
  assert.equal(freesAt(new Date(2026, 11, 3, 0, 5), now), '12:05 am')
  assert.equal(photosLine(null, now), '', 'unknown: no line, the button still works')
  assert.equal(limitLine('Photos read', { used: 200, limit: 200, next_at: 'not a date' }, now), 'Photos read today: 200 of 200')
})

// --- saving onto a found release --------------------------------------------------------------------------------

test('saving onto a release links the picked work only when it has none, and never stops the save', async () => {
  const calls = []
  const api = { linkReleaseWork: async (id, pick) => { calls.push([id, pick]); return { linked: true, work: { title: 'X' } } } }
  assert.equal(await linkPickedWork(api, { id: 'r1', work: { title: 'Y' } }, { choice: 'tmdb_movie:1' }), '')
  assert.equal(await linkPickedWork(api, { id: 'r1', work: null }, { choice: 'none' }), '')
  assert.equal(await linkPickedWork(api, { id: 'r1', work: null }, null), '')
  assert.equal(calls.length, 0)
  assert.equal(await linkPickedWork(api, { id: 'r1', work: null }, { choice: 'tmdb_movie:1' }), '')
  assert.deepEqual(calls, [['r1', { ref: 'tmdb_movie:1' }]])
  assert.match(await linkPickedWork(api, { id: 'r1' }, { choice: 'tmdb_collection:9', parts: [] }), /no film of the set/)
  const taken = { linkReleaseWork: async () => ({ linked: false, work: { title: 'Z', year: 2001 } }) }
  assert.match(await linkPickedWork(taken, { id: 'r1' }, { choice: 'tmdb_movie:1' }), /already linked this release to Z/)
  const down = { linkReleaseWork: async () => { throw new Error('Catalog down') } }
  assert.equal(await linkPickedWork(down, { id: 'r1' }, { choice: 'tmdb_movie:1' }), 'Not linked to the catalog: Catalog down')
})

// --- the screens (VISUAL_DIRECTION §7 "Items", added 2026-12-03) ------------------------------------------------

test('each Add button shows its counter under its hint, in the Add items sheet', () => {
  const sheet = read('components', 'AddItemsSheet.vue')
  assert.match(sheet, /\{\{ lines\.enough \}\}<\/p>\s*<p v-if="lines\.photos"[^>]*>\{\{ lines\.photos \}\}/)
  assert.match(sheet, /\{\{ lines\.barcode \}\}<\/p>\s*<p v-if="lines\.lookups"[^>]*>\{\{ lines\.lookups \}\}/)
  assert.match(read('views', 'ItemsView.vue'), /api\.limitsToday\(\)/)
})

test('the Photos to read step reads every photo it is given and sends the codes with the stacks', () => {
  const intake = read('components', 'PhotoBatch.vue')
  assert.match(intake, /codeReader\(decodePhoto, codes\)/)
  assert.match(intake, /readAll\(uploads\.state\.list\.slice\(-files\.length\)\)/, 'picked or taken')
  assert.match(intake, /readAll\(\[shot\]\)/, '"+ Another photo of this item"')
  assert.match(intake, /await reader\.settled\(BATCH_WAIT_MS\)/)
  assert.match(intake, /createIntakeStacks\(stacks, mode\.value, occasionId\.value \|\| null, barcode\.value \|\| null, stackBarcodes\)/)
  assert.match(read('components', 'IntakeStacks.vue'), /Barcode read/)
})

test('the review card offers a hit and lets the owner say it is not this one', () => {
  const card = read('components', 'IntakeCard.vue')
  assert.match(card, /Found by barcode \{\{ displayBarcode\(\(offer \|\| pending\)\.barcode\) \}\}, read off the photo/)
  assert.match(card, /Not this one/)
  assert.match(card, /editionQuestion\(draft\.value, fields\.value, offer\.value\.hints\)/, 'the edition stays a question')
  assert.match(card, /if \(offer\.value\) return saveOnHit\(\)/)
})
