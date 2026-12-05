// R1: full price on the shared release, the price rows and the saving line, and the tag and gift icons. Made-up prices.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { buildPatch, createBody, detailRows, differences, display, draftFrom, emptyDraft, keepNames, same } from './item.js'
import { confirmItem } from './intake.js'
import { CURRENCIES, MAX_FULL_PRICE, MY_CURRENCY, amountError, formatMoney, fullAmountError, fullPriceNote, fullPriceOf, priceProblem,
  savingLine } from './money.js'
import { ICONS } from '../components/ui/icons.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const US = 'en-US'
const usd = (n) => formatMoney(n, 'USD', US)

// --- money ----------------------------------------------------------------------------------------------------------

test("amounts use the reader's own currency formatting", () => {
  assert.equal(formatMoney(59.99, 'USD', US), '$59.99')
  assert.equal(formatMoney('1234.5', 'USD', US), '$1,234.50')
  assert.equal(formatMoney(59.99, 'EUR', 'de-DE'), new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' }).format(59.99))
  assert.equal(formatMoney(null), '')
  assert.equal(formatMoney(''), '')
  assert.equal(MY_CURRENCY, 'USD')
  assert.deepEqual(CURRENCIES, ['USD'], 'USD only for now (Ethan, 2026-12-04)')
  const form = readFileSync(new URL('../components/ItemForm.vue', import.meta.url), 'utf8')
  assert.doesNotMatch(form, /aria-label="Currency"/, 'no currency picker')
})

test('the saving line: what you paid, how much off and the percent, rounded', () => {
  assert.equal(savingLine(39.99, 59.99, 'USD', US), 'You paid $39.99 · $20.00 off (33%)')
  assert.equal(savingLine('10.00', '15.00', 'USD', US), 'You paid $10.00 · $5.00 off (33%)')
  assert.equal(savingLine(0, 20, 'USD', US), 'You paid $0.00 · $20.00 off (100%)')
  assert.equal(savingLine(99.5, 100, 'USD', US), 'You paid $99.50 · $0.50 off (under 1%)')
})

test('no saving line when there is no saving, or the two prices cannot be compared', () => {
  assert.equal(savingLine(59.99, 59.99, 'USD', US), '', 'paid full price')
  assert.equal(savingLine(64.99, 59.99, 'USD', US), '', 'paid more than full price')
  assert.equal(savingLine(39.99, 59.99, 'CAD', US), '', 'full price in another currency than the price paid')
  assert.equal(savingLine(null, 59.99, 'USD', US), '')
  assert.equal(savingLine(39.99, null, 'USD', US), '')
  assert.equal(savingLine(0, 0, 'USD', US), '', 'a full price of 0 has no percent')
})

test('typed amounts: plain numbers with up to two decimals', () => {
  for (const ok of ['', '39', '39.9', '39.99', ' $59.99 ', '0']) assert.equal(amountError(ok), '', ok)
  for (const bad of ['39.999', '-5', 'abc', '39,99', '1e3']) assert.equal(amountError(bad), 'Use an amount like 39.99.', bad)
  assert.deepEqual(fullPriceOf({ full_price: ' $59.99', full_price_currency: 'CAD' }), { amount: '59.99', currency: 'USD' }, 'USD only for now (Ethan, 2026-12-04)')
  assert.deepEqual(fullPriceOf({ full_price: '20', full_price_currency: 'XXX' }), { amount: '20', currency: 'USD' })
  assert.equal(fullPriceOf({ full_price: '' }), null)
  assert.equal(fullPriceOf({ full_price: 'abc' }), null)
})

test('the saved note says when the shared catalog kept its own full price', () => {
  assert.equal(fullPriceNote({ status: 'kept', msrp: 59.99, msrp_currency: 'USD' }, US),
    'The shared catalog already had a full price for this ($59.99), so it was kept.')
  assert.equal(fullPriceNote({ status: 'set', msrp: 59.99, msrp_currency: 'USD' }), '')
  assert.match(fullPriceNote({ status: 'failed', message: 'Try again from Edit.' }), /Edit/)
  assert.equal(fullPriceNote(undefined), '')
})

// --- what a save sends -------------------------------------------------------------------------------------------

test('a new item sends its price paid, and a full price only with a release', () => {
  const draft = { ...emptyDraft('c1'), name: 'Steelbook', price_paid: ' $39.99 ', full_price: '59.99', full_price_currency: 'USD' }
  const without = createBody(draft)
  assert.equal(without.price_paid, '39.99')
  assert.equal('full_price' in without, false, 'no release: no full price')
  const withRelease = confirmItem({ ...draft, release_id: 'r1', occasion_id: '' })
  assert.deepEqual(withRelease.full_price, { amount: '59.99', currency: 'USD' })
  assert.equal(withRelease.release_id, 'r1')
  assert.equal(createBody({ ...draft, price_paid: '' }).price_paid, null)
})

test('an edit sends the full price on its own, and an unchanged price paid not at all', () => {
  const loaded = { id: 'i1', version: 2, name: 'Steelbook', category_id: 'c1', price_paid: 40, release_id: 'r1', attributes: {} }
  const d = draftFrom(loaded)
  assert.equal(d.price_paid, '40.00')
  assert.equal(d.full_price, '')
  assert.equal(buildPatch(loaded, d), null, '"40.00" is the 40 that was loaded')
  assert.deepEqual(buildPatch(loaded, { ...d, full_price: '59.99' }),
    { full_price: { amount: '59.99', currency: 'USD' }, version: 2 })
  assert.deepEqual(buildPatch(loaded, { ...d, price_paid: '35' }), { price_paid: '35', version: 2 })
  assert.deepEqual(buildPatch(loaded, { ...d, price_paid: '' }), { price_paid: null, version: 2 })
  assert.deepEqual(differences(loaded, { ...loaded, price_paid: 35 }).map((r) => r.label), ['Price paid'])
  assert.equal(display('price_paid', 35), formatMoney(35))
})

// --- the item page's rows ------------------------------------------------------------------------------------------

const item = { id: 'i1', name: 'Steelbook', price_paid: 39.99, release_id: 'r1', giver_id: 'p1', occasion_id: 'o1',
  thank_you_sent: false, giver: { name: 'A made-up aunt' }, occasion: { name: 'A made-up birthday' }, source: 'Gift' }
const release = { msrp: 59.99, msrp_currency: 'USD' }

test('prices carry the tag icon and the saving line is in good', () => {
  const rows = detailRows(item, release, US)
  const at = (label) => rows.find((r) => r.label === label)
  assert.deepEqual(at('Price paid'), { label: 'Price paid', value: '$39.99', icon: 'tag' })
  assert.deepEqual(at('Full price'), { label: 'Full price', value: '$59.99', icon: 'tag' })
  const saving = rows.find((r) => r.tone === 'good')
  assert.deepEqual(saving, { label: '', value: 'You paid $39.99 · $20.00 off (33%)', icon: 'tag', tone: 'good' })
  assert.equal(rows.indexOf(saving), rows.indexOf(at('Full price')) + 1, 'right under the full price')
})

test('From (giver and occasion) and the thank-you row carry the gift icon', () => {
  const rows = detailRows(item, release, US)
  assert.deepEqual(rows.find((r) => r.label === 'From'), { id: 'from', label: 'From', value: 'A made-up aunt · A made-up birthday', icon: 'gift' })
  // CK2: a birthday's thank-yous are off unless the occasion or the item turns them on.
  assert.equal(rows.some((r) => r.label === 'Thank-you'), false, 'not needed: no "Not sent yet"')
  const on = detailRows({ ...item, occasion: { ...item.occasion, thank_yous: true } }, release, US)
  assert.deepEqual(on.find((r) => r.label === 'Thank-you'), { label: 'Thank-you', value: 'Not sent yet', icon: 'gift' })
  const mine = detailRows({ ...item, thank_you_needed: true }, release, US)
  assert.equal(mine.find((r) => r.label === 'Thank-you').value, 'Not sent yet')
  // The date sent (CK2); one marked before dates just says Sent.
  const dated = detailRows({ ...item, thank_you_sent: true, thank_you_sent_on: '2026-12-01' }, null, US)
  assert.equal(dated.find((r) => r.label === 'Thank-you').value, 'Sent December 1, 2026')
  const sent = detailRows({ ...item, thank_you_sent: true, giver: null, giver_id: 'p1' }, null, US)
  assert.equal(sent.find((r) => r.label === 'Thank-you').value, 'Sent')
  assert.equal(sent.find((r) => r.label === 'From').value, 'A made-up birthday')
  const occasionOnly = detailRows({ ...item, giver_id: null, giver: null, thank_you_needed: true }, null, US)
  assert.equal(occasionOnly.some((r) => r.label === 'Thank-you'), false, 'no giver, no thank-you to send')
})

test('only what is known shows', () => {
  const none = detailRows({ ...item, price_paid: null, giver_id: null, giver: null, occasion: null, occasion_id: null }, null, US)
  assert.deepEqual(none.map((r) => r.label), ['Where from'])
  const paidOnly = detailRows(item, null, US)
  assert.equal(paidOnly.some((r) => r.label === 'Full price' || r.tone), false)
  const fullOnly = detailRows({ ...item, price_paid: null }, release, US)
  assert.equal(fullOnly.some((r) => r.label === 'Price paid' || r.tone), false)
  const over = detailRows({ ...item, price_paid: 70 }, release, US)
  assert.equal(over.some((r) => r.tone), false, 'paid above full price: both rows, no saving line')
})

test("a save's row keeps the occasion's and giver's names while it points at the same ones", () => {
  const saved = { ...item, giver: undefined, occasion: undefined, name: 'Renamed' }
  delete saved.giver
  delete saved.occasion
  assert.deepEqual(keepNames(saved, item).giver, { name: 'A made-up aunt' })
  assert.deepEqual(keepNames({ ...saved, occasion_id: 'o2' }, item).occasion, null)
  assert.deepEqual(keepNames({ ...saved, giver_id: null }, item).giver, null)
})

// --- the screens ----------------------------------------------------------------------------------------------------

test('the tag and gift icons are 24-grid line icons', () => {
  assert.match(ICONS.tag, /^M/)
  assert.match(ICONS.gift, /^M/)
})

test('the edit form: Full price beside Price paid, read-only once the release has one, hidden with no release', () => {
  const form = read('components', 'ItemForm.vue')
  assert.match(form, /<div v-if="release && hasFullPrice" class="form-row">/)
  assert.match(form, /, from the shared catalog<\/p>/)
  assert.match(form, /<div v-else-if="release" class="form-row">/)
  assert.match(form, /Price paid<\/span>/)
  const page = read('views', 'ItemDetailView.vue')
  assert.match(page, /<ItemForm v-model:draft="draft" :errors="fieldErrors" :release="release" \/>/)
  assert.match(page, /text-good/)
  const card = read('components', 'IntakeCard.vue')
  assert.match(card, /:release="cardRelease"/)
  assert.match(card, /if \(offer\.value\) return offer\.value\.release/)
  assert.match(card, /shareable\(kind\.value\) && catalog\.value\?\.share/)
  assert.match(read('views', 'ScanView.vue'), /:release="result\.release"/)
})

// --- R1 review fixes (progress/r1-full-price.md "Review"): each test failed before its fix ----------------------------

test('1: a full price that cannot be saved holds the save instead of being dropped', () => {
  const editable = { msrp: null, msrp_currency: null }
  assert.equal(priceProblem({ full_price: '39.999' }, editable), 'Use an amount like 39.99.')
  assert.equal(priceProblem({ full_price: '59,99' }, editable), 'Use an amount like 39.99.')
  assert.equal(priceProblem({ price_paid: 'abc' }, null), 'Use an amount like 39.99.')
  assert.equal(priceProblem({ full_price: '39.999' }, null), '', 'a hidden field never holds the save')
  assert.equal(priceProblem({ full_price: '39.999' }, { msrp: 59.99, msrp_currency: 'USD' }), '', 'read-only: not sent')
  assert.equal(priceProblem({ full_price: '59.99', price_paid: '39.99' }, editable), '')
  const card = read('components', 'IntakeCard.vue')
  assert.match(card, /&& !priceProblem\(draft\.value, cardRelease\.value\)\)/)
  assert.match(card, /if \(priceProblem\(draft\.value, releaseId \? cardRelease\.value : null\)\) \{/)
  assert.match(read('views', 'ScanView.vue'), /&& !priceProblem\(draft\.value, result\.value\?\.release\)\)/)
  const page = read('views', 'ItemDetailView.vue')
  const save = page.slice(page.indexOf('async function save(onto)'))
  assert.ok(save.indexOf('priceProblem(draft.value, release.value)') < save.indexOf('api.updateItem('), 'checked before any API call')
  assert.match(page, /!!priceProblem\(draft, release\)/)
})

test('2: a full price is more than 0 and at most 1,000,000', () => {
  assert.equal(fullAmountError('0'), 'A full price is more than 0.')
  assert.equal(fullAmountError('0.00'), 'A full price is more than 0.')
  assert.equal(fullAmountError('1000000.01'), 'A full price is at most 1,000,000.')
  assert.equal(fullAmountError('1000000'), '')
  assert.equal(fullAmountError('0.01'), '')
  assert.equal(fullAmountError(''), '')
  assert.equal(fullPriceOf({ full_price: '0' }), null)
  assert.equal(MAX_FULL_PRICE, 1000000)
  assert.equal(amountError('0'), '', 'a price paid of 0 (a gift) is fine')
  assert.match(read('components', 'ItemForm.vue'), /fullAmountError\(props\.draft\.full_price\)/)
})

test("4: saving without sharing says the full price isn't kept; a resolved release's own price is read-only", () => {
  const card = read('components', 'IntakeCard.vue')
  assert.match(card, /<span v-if="typedFullPrice" class="block">The full price you typed isn't saved without a shared release\.<\/span>/)
  assert.match(card, /if \(r\.release\) resolved\.value = r\.release/)
  assert.match(card, /const got = await api\.getRelease\(id\)/)
  assert.match(card, /return resolved\.value \|\| \{ msrp: null, msrp_currency: null \}/)
  assert.match(card, /const keptNote = priced && typedFullPrice\.value \? fullPriceNote\(\{ status: 'kept', \.\.\.rel \}\) : ''/)
})

test('5: a price typed "$40" is the 40 that was loaded; "03" is still not 3 elsewhere', () => {
  const loaded = { id: 'i1', version: 2, name: 'x', category_id: 'c1', price_paid: 40, attributes: { volume: 3 } }
  const d = draftFrom(loaded)
  assert.equal(buildPatch(loaded, { ...d, price_paid: '$40' }), null)
  assert.equal(buildPatch(loaded, { ...d, price_paid: ' 40.0 ' }), null)
  assert.equal(same('03', 3), false)
  assert.equal(same('40.00', 40, 'price_paid'), true)
  assert.deepEqual(buildPatch(loaded, { ...d, attributes: { volume: '03' } }), { attributes: { volume: '03' }, version: 2 })
})

test('6: a near-free price is 99% off, never 100%, unless it was free', () => {
  assert.equal(savingLine(0.01, 59.99, 'USD', US), 'You paid $0.01 · $59.98 off (99%)')
  assert.equal(savingLine(0, 59.99, 'USD', US), 'You paid $0.00 · $59.99 off (100%)')
})
