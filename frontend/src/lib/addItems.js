/**
 * The Add items sheet (docs/VISUAL_DIRECTION.md section 7 "Items", U2): behind Items' + on a phone and its "Add items" button on a
 * laptop. Two steps in one sheet: the four ways in ("Add items"), then, once photos are picked, "Photos to read". The words, the
 * counts, the step rule, where an upload leads and the old addresses are here so a test can run them without a browser.
 */
import { BARCODE_HINT, ENOUGH_HINT } from './hints.js'
import { atLimit, lookupsBlocked, lookupsLine, photosLine } from './limits.js'
import { parseBarcode } from './barcode.js'

export const STEPS = { choose: 'choose', photos: 'photos' }

/** The sheet's title for its step. */
export const sheetTitle = (step) => (step === STEPS.photos ? 'Photos to read' : 'Add items')

/** The one line under the four ways in. */
export const REVIEW_NOTE = 'Photos are read for you and come back as cards to check, under Review.'

/**
 * Every line the first step shows, from today's limits (GET /api/limits/today; null while unknown or when it failed: the
 * buttons work without the counts). `full` marks a counter at its limit or lookups paused for everyone (shown as a warning).
 */
export function addLines(limits, now = new Date()) {
  return {
    enough: ENOUGH_HINT,
    photos: photosLine(limits, now),
    photosFull: atLimit(limits?.photos),
    barcode: BARCODE_HINT,
    lookups: lookupsLine(limits, now),
    lookupsFull: lookupsBlocked(limits, now),
    note: REVIEW_NOTE,
  }
}

/**
 * Which step the sheet is on after something happens. `ctx` is { barcode, count }: a barcode kept from the scan page, and how
 * many photos are picked.
 *  opened:   a kept barcode starts on the photo step (the one photo to take next); otherwise the four ways in
 *  picked:   photos were chosen or taken
 *  emptied:  the last photo was removed: back to the four ways in, unless a barcode is waiting for its photo
 *  dropped:  "Don't keep it" on the barcode: back to the four ways in if no photos are picked
 */
export function nextStep(event, { barcode = '', count = 0 } = {}) {
  if (event === 'picked') return STEPS.photos
  if (event === 'opened' || event === 'emptied') return barcode ? STEPS.photos : STEPS.choose
  if (event === 'dropped') return count > 0 ? STEPS.photos : STEPS.choose
  return STEPS.choose
}

/** Closing the sheet with photos picked (and not being uploaded) asks first, so a stray tap can't lose them. */
export const closeNeedsAsk = ({ count = 0, busy = false } = {}) => count > 0 && !busy

/**
 * What the "close and lose them?" question says. "Haven't been read" holds for photos still on the device and for photos uploaded
 * whose job request failed (they are on the server but not with the AI); "sent" would be untrue for the second.
 */
export function closeAsk(count) {
  const n = `${count} ${count === 1 ? 'photo' : 'photos'}`
  return { title: 'Close without reading them?', message: `The ${n} you picked haven't been read yet and would be dropped.`, confirm: 'Close and drop them', cancel: 'Keep them' }
}

/**
 * Whether the sheet closes after an upload: only when nothing is left in it. Photos that didn't upload (or whose stack had one
 * that didn't) stay, with the "didn't upload" message and Try again, as on the old page; closing would drop them unseen.
 */
export const closesAfterUpload = (left = 0) => left === 0

/**
 * Where Items goes after an upload: to Review (`/intake`) once every photo was sent, so the owner sees them being read and
 * opens each card from there (Ethan, 2026-12-09, after his check of batch U); nowhere while some are left in the sheet.
 */
export const afterUpload = (left = 0) => (closesAfterUpload(left) ? REVIEW_PATH : null)
export const REVIEW_PATH = '/intake'

// --- the old and the new addresses ---

/**
 * Where an old /intake address goes. /intake?barcode=<code> (the scan page's "Photograph the box", an old bookmark) is now the
 * Add items sheet on its photo step, carrying the barcode: Items with ?add=photos&barcode=. Anything else stays: /intake is the
 * Review page now, and /intake?saved=<n> still shows its "Saved n items" message there. Returns a location, or true to stay.
 */
export function legacyIntake(query = {}) {
  const raw = Array.isArray(query.barcode) ? query.barcode[0] : query.barcode
  const code = barcodeOf(raw)
  if (!code) return true
  return addAddress({ barcode: code })
}

/** The address that opens the sheet: Items with `add` in its query ('photos' when it carries a barcode). */
export function addAddress({ barcode = '' } = {}) {
  return { path: '/items', query: barcode ? { add: 'photos', barcode } : { add: '1' } }
}

/** A valid barcode out of a query value, or ''. */
export const barcodeOf = (raw) => (raw ? parseBarcode(raw).code || '' : '')

/**
 * What Items takes from its own address when it opens: whether to open the sheet and which barcode to keep. The caller then
 * takes both out of the address, so a reload or Back doesn't open it again.
 */
export function addRequest(query = {}) {
  const barcode = barcodeOf(Array.isArray(query.barcode) ? query.barcode[0] : query.barcode)
  const open = Boolean(query.add) || Boolean(barcode)
  return { open, barcode }
}
