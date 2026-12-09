/**
 * The rules of the "Photos to read" step (the upload logic that lived in IntakeView until U2): what the bottom button says,
 * when it can be pressed, and what is said when it can't. Stacks, codes and uploads keep their own modules (stacks.js,
 * photoCodes.js, uploads.js); this is only the part that was a pile of conditions in a template.
 */
import { countText, stacksOf } from './stacks.js'

/**
 * The state the bottom action needs. `list` is the upload queue's entries; `mode` 'single' or 'group'; `barcode` a code kept
 * from the scan page; `busy` while uploading or reading codes; `readingCodes` while waiting on the last photos' codes.
 */
export function batchBar({ list = [], mode = 'single', barcode = '', busy = false, readingCodes = false } = {}) {
  const items = stacksOf(list).length
  const hasStacks = stacksOf(list).some((g) => g.length > 1)
  const problem = batchProblem({ mode, barcode, items, hasStacks })
  const label = busy ? (readingCodes ? 'Reading barcodes…' : 'Uploading…')
    : list.length ? `Upload and read ${countText(list)}` : 'Choose photos first'
  return { label, busy, disabled: busy || !list.length || Boolean(problem), problem, count: list.length, items, hasStacks }
}

/** What stops an upload besides having nothing to send, in words; '' when nothing does. */
export function batchProblem({ mode = 'single', barcode = '', items = 0, hasStacks = false } = {}) {
  if (barcode && items > 1) return 'One item goes with a barcode. Stack or remove the others, or tap "Don\'t keep it".'
  if (mode === 'group' && hasStacks) return 'Only photos of one item stack. Unstack them, or choose "One item".'
  return ''
}

/** What is said when some photos did not upload. */
export const failedWords = (n) => `${n} ${n === 1 ? 'photo' : 'photos'} didn't upload. Fix or remove ${n === 1 ? 'it' : 'them'}, then try again.`

/**
 * When the step goes away (the sheet closes, or the page changes under it): revoke the previews' object URLs but keep the entries.
 * An upload still running (the page was left with Back while "Uploading…") goes on with the same list and still makes its jobs;
 * emptying the list here would leave its photos uploaded with no job. `revoke` is for a test.
 */
export function releasePreviews(list = [], revoke = (url) => URL.revokeObjectURL(url)) {
  for (const e of list) {
    if (e.preview) revoke(e.preview)
    e.preview = null
  }
}
