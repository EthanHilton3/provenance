// U2: the Add items sheet (lib/addItems.js), the "Photos to read" step's rules (lib/photoBatch.js), the Review line's words and the
// Review page's rows (lib/review.js, lib/intake.js jobRow), and the wiring read from the source: the sheet behind Items' +, the
// Review line, no intake cards, no upload controls on the Review page, the old addresses.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  REVIEW_NOTE, STEPS, addAddress, addLines, addRequest, barcodeOf, afterUpload, closeAsk, closeNeedsAsk, closesAfterUpload, legacyIntake, nextStep, sheetTitle,
} from './addItems.js'
import { batchBar, batchProblem, failedWords, releasePreviews } from './photoBatch.js'
import { POLL_MS, READING_POLL_MS, clearReview, forgetReview, noteJobs, readingCount, readingDelay, refreshReview, review, reviewLine } from './review.js'
import { jobRow } from './intake.js'
import { ENOUGH_HINT, BARCODE_HINT } from './hints.js'
import { newStack, stackTogether, stacksOf, unstack, countText } from './stacks.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const template = (...p) => read(...p).split(/<script|<style/)[0].replace(/<!--[\s\S]*?-->/g, '')

const GOOD = '9780306406157' // a valid EAN-13
const entry = (key, stack, status = 'waiting') => ({ key, stack, status })

// ---- the sheet's lines and counts ----

test('the sheet is "Add items", then "Photos to read"', () => {
  assert.equal(sheetTitle(STEPS.choose), 'Add items')
  assert.equal(sheetTitle(STEPS.photos), 'Photos to read')
  assert.equal(sheetTitle(undefined), 'Add items')
})

test('the first step says what the spec says, with today\'s counts', () => {
  const limits = { photos: { used: 150, limit: 200, next_at: null }, barcode_lookups: { used: 10, limit: 20, next_at: null, paused_until: null } }
  const l = addLines(limits, new Date(2026, 11, 7, 10, 0))
  assert.equal(l.enough, 'Front and back is enough to identify it. Add detail photos later, on the card.')
  assert.equal(l.enough, ENOUGH_HINT)
  assert.equal(l.photos, 'Photos read today: 150 of 200')
  assert.equal(l.barcode, 'Most exact, if it has one.')
  assert.equal(l.barcode, BARCODE_HINT)
  assert.equal(l.lookups, 'Barcode lookups today: 10 of 20')
  assert.equal(l.note, 'Photos are read for you and come back as cards to check, under Review.')
  assert.equal(l.note, REVIEW_NOTE)
  assert.equal(l.photosFull, false)
  assert.equal(l.lookupsFull, false)
})

test('at the limit the lines say when one more is allowed and turn to a warning; the buttons still work', () => {
  const now = new Date(2026, 11, 7, 10, 0)
  const next_at = new Date(2026, 11, 7, 15, 15).toISOString()
  const full = addLines({ photos: { used: 200, limit: 200, next_at }, barcode_lookups: { used: 20, limit: 20, next_at } }, now)
  assert.equal(full.photos, 'Photos read today: 200 of 200. More from 3:15 pm')
  assert.equal(full.lookups, 'Barcode lookups today: 20 of 20. More from 3:15 pm')
  assert.equal(full.photosFull, true)
  assert.equal(full.lookupsFull, true)
  const paused = addLines({ photos: { used: 1, limit: 200 }, barcode_lookups: { used: 3, limit: 20, paused_until: new Date(2026, 11, 7, 10, 30).toISOString() } }, now)
  assert.equal(paused.lookups, 'Barcode lookups are paused for everyone until 10:30 am')
  assert.equal(paused.lookupsFull, true)
})

test('with no counts (not loaded, or the ask failed) the other lines stay and the counts are left out', () => {
  const l = addLines(null)
  assert.equal(l.photos, '')
  assert.equal(l.lookups, '')
  assert.equal(l.photosFull, false)
  assert.equal(l.enough, ENOUGH_HINT)
  assert.equal(l.note, REVIEW_NOTE)
})

// ---- the step change ----

test('a sheet opens on the four ways in, or on the photo step when a barcode waits for its photo', () => {
  assert.equal(nextStep('opened'), 'choose')
  assert.equal(nextStep('opened', { barcode: GOOD }), 'photos')
})

test('picking or taking photos moves to the photo step; removing the last one moves back, unless a barcode waits', () => {
  assert.equal(nextStep('picked'), 'photos')
  assert.equal(nextStep('picked', { barcode: GOOD }), 'photos')
  assert.equal(nextStep('emptied'), 'choose')
  assert.equal(nextStep('emptied', { barcode: GOOD }), 'photos')
})

test('"Don\'t keep it" goes back to the four ways in when nothing is picked, and stays when photos are', () => {
  assert.equal(nextStep('dropped', { count: 0 }), 'choose')
  assert.equal(nextStep('dropped', { count: 2 }), 'photos')
})

test('closing with photos picked asks first; with none, or while uploading, it does not', () => {
  assert.equal(closeNeedsAsk({ count: 3 }), true)
  assert.equal(closeNeedsAsk({ count: 1, busy: false }), true)
  assert.equal(closeNeedsAsk({ count: 0 }), false)
  assert.equal(closeNeedsAsk({ count: 3, busy: true }), false, 'the sheet cannot be closed at all while uploading')
  assert.equal(closeNeedsAsk(), false)
  assert.match(closeAsk(1).message, /The 1 photo you picked/)
  assert.match(closeAsk(3).message, /The 3 photos you picked/)
  assert.equal(closeAsk(2).cancel, 'Keep them')
})

// ---- the old and the new addresses ----

test('the old /intake?barcode=<code> becomes the sheet on its photo step, carrying the code; /intake and ?saved= stay', () => {
  assert.deepEqual(legacyIntake({ barcode: GOOD }), { path: '/items', query: { add: 'photos', barcode: GOOD } })
  assert.deepEqual(legacyIntake({ barcode: [GOOD, '1'] }), { path: '/items', query: { add: 'photos', barcode: GOOD } })
  assert.equal(legacyIntake({}), true)
  assert.equal(legacyIntake({ saved: '2', note: 'x' }), true, 'Saved 2 items is shown on the Review page')
  assert.equal(legacyIntake({ barcode: '123' }), true, 'a code that fails its check digit is no code')
  assert.equal(legacyIntake({ barcode: GOOD, saved: '2' }) === true, false)
  assert.equal(legacyIntake(undefined), true)
})

test('Items opens the sheet for ?add and for a good ?barcode, and keeps only a valid code', () => {
  assert.deepEqual(addRequest({}), { open: false, barcode: '' })
  assert.deepEqual(addRequest({ add: '1' }), { open: true, barcode: '' })
  assert.deepEqual(addRequest({ add: 'photos', barcode: GOOD }), { open: true, barcode: GOOD })
  assert.deepEqual(addRequest({ barcode: GOOD }), { open: true, barcode: GOOD })
  assert.deepEqual(addRequest({ add: 'photos', barcode: 'abc' }), { open: true, barcode: '' })
  assert.equal(barcodeOf('978-0-306-40615-7'), GOOD)
  assert.equal(barcodeOf(''), '')
  assert.deepEqual(addAddress(), { path: '/items', query: { add: '1' } })
  assert.deepEqual(addAddress({ barcode: GOOD }), { path: '/items', query: { add: 'photos', barcode: GOOD } })
})

test('the router sends /intake through legacyIntake, and the scan page links to the sheet', () => {
  assert.match(read('router.js'), /path: '\/intake', name: 'intake'[^\n]*beforeEnter: \(to\) => legacyIntake\(to\.query\)/)
  assert.match(read('views', 'ScanView.vue'), /:to="addAddress\(\{ barcode: result\.barcode \}\)"[^>]*>Photograph the box/)
  assert.doesNotMatch(read('views', 'ScanView.vue'), /path: '\/intake'/)
})

// ---- the photo step's bottom action ----

test('Upload and read N: the words, and when it can be pressed', () => {
  const none = batchBar({ list: [] })
  assert.equal(none.label, 'Choose photos first')
  assert.equal(none.disabled, true)
  const two = [entry(1, 'a'), entry(2, 'b')]
  assert.equal(batchBar({ list: two }).label, 'Upload and read 2 photos')
  assert.equal(batchBar({ list: two }).disabled, false)
  assert.equal(batchBar({ list: [entry(1, 'a')] }).label, 'Upload and read 1 photo')
  const stack = [entry(1, 'a'), entry(2, 'a'), entry(3, 'b')]
  assert.equal(batchBar({ list: stack }).label, `Upload and read ${countText(stack)}`)
  assert.equal(batchBar({ list: stack }).label, 'Upload and read 2 items (3 photos)')
  assert.equal(batchBar({ list: two, busy: true }).label, 'Uploading…')
  assert.equal(batchBar({ list: two, busy: true }).disabled, true)
  assert.equal(batchBar({ list: two, busy: true, readingCodes: true }).label, 'Reading barcodes…')
  assert.equal(batchBar({ list: two, busy: true }).busy, true)
})

test('what stops an upload: a kept barcode goes with one item; a stack is for "One item"', () => {
  const two = [entry(1, 'a'), entry(2, 'b')]
  const one = [entry(1, 'a')]
  assert.match(batchBar({ list: two, barcode: GOOD }).problem, /One item goes with a barcode\. Stack or remove the others, or tap "Don't keep it"\./)
  assert.equal(batchBar({ list: two, barcode: GOOD }).disabled, true)
  assert.equal(batchBar({ list: one, barcode: GOOD }).disabled, false, 'one item with its barcode is fine')
  assert.equal(batchBar({ list: [entry(1, 'a'), entry(2, 'a')], barcode: GOOD }).disabled, false, 'a stack of one item too')
  const stacked = [entry(1, 'a'), entry(2, 'a')]
  assert.match(batchBar({ list: stacked, mode: 'group' }).problem, /Only photos of one item stack/)
  assert.equal(batchBar({ list: stacked, mode: 'group' }).disabled, true)
  assert.equal(batchBar({ list: two, mode: 'group' }).disabled, false, 'a shelf photo goes on its own')
  assert.equal(batchProblem({}), '')
  assert.equal(failedWords(1), "1 photo didn't upload. Fix or remove it, then try again.")
  assert.equal(failedWords(3), "3 photos didn't upload. Fix or remove them, then try again.")
})

test('stacking through the sheet: Same item stacks, a stack is one tile with a count, a tap unstacks, up to 4', () => {
  // The steps PhotoBatch takes: each picked photo is its own item; "Same item" stacks the selected; tapping a stack unstacks it.
  const s1 = newStack(); const s2 = newStack(); const s3 = newStack(); const s4 = newStack(); const s5 = newStack()
  let list = [entry(1, s1), entry(2, s2), entry(3, s3)]
  assert.equal(stacksOf(list).length, 3)
  const out = stackTogether(list, [s1, s3])
  list = out.list
  assert.equal(stacksOf(list).length, 2)
  assert.deepEqual(stacksOf(list).map((g) => g.map((e) => e.key)), [[1, 3], [2]])
  assert.equal(batchBar({ list }).label, 'Upload and read 2 items (3 photos)')
  list = unstack(list, out.into)
  assert.equal(stacksOf(list).length, 3, 'tap a stack: three items again')
  const five = [entry(1, s1), entry(2, s2), entry(3, s3), entry(4, s4), entry(5, s5)]
  assert.match(stackTogether(five, [s1, s2, s3, s4, s5]).error, /up to 4 photos/)
})

test('PhotoBatch keeps P1 and P2: camera follow-up, hint, select and Same item, unstack, remove, the mode, the occasion, the barcode', () => {
  const t = template('components', 'PhotoBatch.vue')
  assert.match(t, /\+ Another photo of this item/)
  assert.match(t, /Next item/)
  assert.match(t, /\{\{ stackHint\(stackSize\(uploads\.state\.list, cameraStack\)\) \}\}/)
  assert.match(t, /Same item\{\{ selected\.length > 1/)
  assert.match(t, /Tap a stack to unstack it\./)
  assert.match(t, /Each photo is its own item\. Front and back of one thing\? Stack them\. \{\{ ENOUGH_HINT \}\}/)
  assert.match(t, /<Segmented v-model="mode"[^>]*:options="\[\{ value: 'single', label: 'One item' \}, \{ value: 'group', label: 'Many items' \}\]"/)
  assert.match(t, /A shelf, stack or display: one list per photo to tick through\. Slower \(about 30 s\) and about 3¢ a photo\./)
  assert.match(t, /<OccasionPicker v-model="occasionId"[^>]*label="All from an occasion"/)
  assert.match(t, /Don't keep it/)
  assert.match(t, /<IntakeStacks\b/)
  const s = read('components', 'PhotoBatch.vue')
  assert.match(s, /defineExpose\(\{ bar, start \}\)/)
  assert.match(s, /emit\('uploaded', created, uploads\.state\.list\.length\)[^\n]*\n\s*if \(barcode\.value\) emit\('drop-barcode'\)/, 'the sheet closes before the barcode is dropped')
  assert.match(s, /onBeforeUnmount\(\(\) => releasePreviews\(uploads\.state\.list\)\)/, 'previews are revoked when the sheet closes')
  assert.match(s, /if \(was > 0 && n === 0 && !finished\) emit\('emptied'\)/)
})

// ---- the sheet's wiring ----

test('the sheet: Take a photo first and large, Choose photos, Scan a barcode to /scan, Type it in to /items/new, the Review note', () => {
  const t = template('components', 'AddItemsSheet.vue')
  const at = (s) => t.indexOf(s)
  assert.ok(at('<span>Take a photo</span>') > 0)
  assert.ok(at('<span>Take a photo</span>') < at('Choose photos') && at('Choose photos') < at('Scan a barcode') && at('Scan a barcode') < at('Type it in') && at('Type it in') < at('lines.note'))
  assert.match(t, /type="file" accept="image\/\*" capture="environment"/)
  assert.match(t, /type="file" accept="image\/\*" multiple/)
  assert.match(t, /<Button variant="soft" block to="\/scan"/)
  assert.match(t, /<Button variant="soft" block to="\/items\/new"[^>]*>Type it in<\/Button>/)
  assert.match(t, /<Sheet :model-value="modelValue" :title="sheetTitle\(step\)" :dismissible="!batchBusy"/)
  const s = read('components', 'AddItemsSheet.vue')
  assert.match(s, /min-height: 64px/, 'Take a photo is large')
  // Upload and read N is the sheet's bottom action
  assert.match(t, /<template v-if="step === 'photos'" #footer>\s*<Button block[^>]*data-add-upload[^>]*@click="batch\?\.start\(\)"/)
})

test('closing the sheet with photos picked asks first, and the question starts on Cancel', () => {
  const t = template('components', 'AddItemsSheet.vue')
  assert.match(t, /<ConfirmSheet v-model="asking"[^>]*start-on-cancel/)
  const s = read('components', 'AddItemsSheet.vue')
  assert.match(s, /if \(closeNeedsAsk\(\{ count: bar\.value\?\.count \?\? 0, busy: batchBusy\.value \}\)\) asking\.value = true\s*\n\s*else close\(\)/)
  assert.match(s, /@update:model-value="onSheet"/)
  assert.match(read('components', 'ui', 'ConfirmSheet.vue'), /const onCancel = computed\(\(\) => props\.danger \|\| props\.startOnCancel\)/)
})

test('Items: the + and the button beside the title open the sheet; the Review line sits under the lede; the two intake cards are gone', () => {
  const t = template('views', 'ItemsView.vue')
  assert.match(t, /<Button data-add @click="openAdd">Add items<\/Button>/)
  assert.match(t, /<template #after-stats><ReviewLine :waiting="review\.count" :reading="review\.reading" \/><\/template>/)
  assert.match(t, /<FloatingAdd label="Add items"[^>]*@click="openAdd"/)
  assert.match(t, /<AddItemsSheet v-model="adding" :barcode="keptBarcode" :limits="limits"/)
  assert.doesNotMatch(t, /class="intake card"/)
  assert.doesNotMatch(t, /Add from photos/)
  assert.doesNotMatch(t, /to="\/intake"/)
  // ListTop draws #after-stats between the stats and the search
  const top = template('components', 'ui', 'ListTop.vue')
  assert.ok(top.indexOf('name="after-stats"') < top.indexOf('type="search"'))
  const s = read('views', 'ItemsView.vue')
  assert.match(s, /import \{ addRequest, afterUpload \} from '\.\.\/lib\/addItems'/)
  assert.match(s, /router\.replace\(\{ query: rest \}\)/, 'the address is cleaned as the sheet opens')
  assert.match(s, /forgetReview\(\)\s*\n\s*refreshReview\(\)/, 'after the upload the line is asked again at once')
})

test('the Review line: 44 px, the accent at 16% over the card, a dot, the words and "Review" underlined, to the Review page', () => {
  const t = template('components', 'ReviewLine.vue')
  assert.match(t, /<RouterLink v-if="words" to="\/intake" class="review-line"/)
  assert.match(t, /<span class="words">\{\{ words \}\}<\/span>\s*<span class="go">Review<\/span>/)
  const s = read('components', 'ReviewLine.vue')
  assert.match(s, /min-height: 44px/)
  assert.match(s, /linear-gradient\(rgb\(var\(--accent\) \/ 0\.16\), rgb\(var\(--accent\) \/ 0\.16\)\), rgb\(var\(--card\)\)/)
  assert.match(s, /\.go \{[^}]*text-decoration: underline/)
  assert.match(s, /prefers-reduced-motion: reduce\) \{ \.dot\.reading \{ animation: none; \}/)
})

// ---- the Review line's words ----

test('the Review line: waiting, being read, both, and nothing', () => {
  assert.equal(reviewLine(2, 0), '2 photos waiting for you')
  assert.equal(reviewLine(1, 0), '1 photo waiting for you')
  assert.equal(reviewLine(0, 1), '1 photo being read')
  assert.equal(reviewLine(0, 3), '3 photos being read')
  assert.equal(reviewLine(2, 1), '2 photos waiting for you · 1 being read')
  assert.equal(reviewLine(0, 0), '')
  assert.equal(reviewLine(), '')
})

test('queued and processing count as being read; failed counts as waiting for you; done and discarded count as nothing', () => {
  const jobs = ['needs_review', 'failed', 'queued', 'processing', 'processing', 'done', 'discarded'].map((status, i) => ({ id: `j${i}`, status }))
  assert.equal(readingCount(jobs), 3)
  assert.equal(readingCount([]), 0)
  assert.equal(readingCount(undefined), 0)
  noteJobs(jobs)
  assert.equal(review.count, 2)
  assert.equal(review.reading, 3)
  assert.equal(reviewLine(review.count, review.reading), '2 photos waiting for you · 3 being read')
  clearReview()
  assert.equal(review.reading, 0)
  noteJobs([{ status: 'failed' }])
  assert.equal(reviewLine(review.count, review.reading), '1 photo waiting for you')
  clearReview()
})

test('the rail keeps its notice on photos waiting for you only', () => {
  assert.match(template('components', 'SideRail.vue'), /<section v-if="review\.count > 0"/)
})

// ---- the Review page ----

test('a Review row says where the photo stands, in words and a chip', () => {
  assert.deepEqual(jobRow({ status: 'needs_review', card: { name: 'Blue Box' } }), { title: 'Blue Box', detail: '', chip: { tone: 'accent', label: 'Ready' } })
  assert.equal(jobRow({ status: 'needs_review' }).title, 'Ready to check')
  assert.equal(jobRow({ status: 'needs_review', mode: 'group', card: { items: [1, 2, 3] } }).title, '3 found on the shelf')
  const failed = jobRow({ status: 'failed', error: 'The model said no' })
  assert.equal(failed.title, "Couldn't read this photo")
  assert.equal(failed.detail, 'The model said no')
  assert.equal(failed.chip.tone, 'warn')
  assert.equal(jobRow({ status: 'failed' }).detail, 'The AI could not read this photo')
  assert.equal(jobRow({ status: 'processing' }).title, 'Reading the photo…')
  assert.equal(jobRow({ status: 'queued' }).title, 'Waiting for the AI')
  assert.equal(jobRow({ status: 'queued', error: 'busy' }).detail, 'Trying again soon. busy')
  assert.equal(jobRow({ status: 'queued' }).chip.label, 'Being read')
})

test('the Review page: title Review, back to Items, rows with Review, Try again, Add by hand and Discard, no upload controls', () => {
  const t = template('views', 'IntakeView.vue')
  assert.match(t, /<BackRow name="Items" to="\/items" \/>/)
  assert.match(t, /<h1 class="page-title" data-page-title>Review<\/h1>/)
  for (const bit of ['>Review</Button>', '>Try again</Button>', '>Add by hand</Button>', '>Discard</Button>']) assert.ok(t.includes(bit), bit)
  assert.match(t, /<Thumb\b/)
  assert.match(t, /<StatusChip\b/)
  assert.match(t, /<ConfirmSheet :model-value="!!toDiscard" title="Discard this photo\?"[^>]*danger/)
  // no upload controls: the picker, the stacks, the mode and the occasion live in the sheet
  assert.doesNotMatch(t, /PhotoPicker|IntakeStacks|Segmented|OccasionPicker|type="file"|Upload and read/)
  assert.match(t, /Nothing is waiting for you/)
  assert.match(t, /data-review-add @click="router\.push\(addAddress\(\)\)">Add items</)
  assert.match(t, /Saved \{\{ route\.query\.saved \}\}/)
  // the polling rules are unchanged
  const s = read('views', 'IntakeView.vue')
  assert.match(s, /if \(stopped \|\| document\.hidden \|\| !hasPending\(jobs\.value\)\) return/)
  assert.match(s, /delay = nextDelay\(delay, changed\)/)
  assert.match(read('lib', 'shell.js'), /intake: \{ title: 'Review', tab: 'items' \}/)
})

test('a review card keeps its back row "‹ Review"', () => {
  assert.match(template('views', 'ReviewView.vue'), /<BackRow name="Review" to="\/intake">/)
})

// ---- found in the walk ----

test('the sheet reads its starting step even when Items mounts with it already open (the scan page\'s address)', () => {
  // Walk: /scan -> Photograph the box opened Items with the sheet open from the first render, so the watcher never fired and the
  // sheet showed the four ways in instead of the photo step carrying the barcode.
  assert.match(read('components', 'AddItemsSheet.vue'), /step\.value = nextStep\('opened', \{ barcode: props\.barcode \}\)[\s\S]*\}, \{ immediate: true \}\)/)
})

test('a sheet that opens on the photo step with an empty list puts focus on the camera, not on "Don\'t keep it"', () => {
  assert.match(read('components', 'PhotoPicker.vue'), /:data-autofocus="autofocus \? '' : undefined"/)
  assert.match(read('components', 'PhotoBatch.vue'), /<PhotoPicker :disabled="busy" :autofocus="!uploads\.state\.list\.length"/)
})

// ---- the review (/code-review high) ----

test('some photos didn\'t upload: the sheet stays open with them and their message; it closes only when nothing is left', () => {
  // Review: start() set "1 photo didn't upload", queue() sent the rest and the sheet closed at once, dropping the failed photo unseen.
  assert.equal(closesAfterUpload(0), true)
  assert.equal(closesAfterUpload(), true)
  assert.equal(closesAfterUpload(1), false)
  assert.equal(closesAfterUpload(3), false)
  const s = read('components', 'AddItemsSheet.vue')
  assert.match(s, /function onUploaded\(created, left = 0\) \{\s*\n\s*emit\('uploaded', created, left\)\s*\n\s*if \(closesAfterUpload\(left\)\) close\(\)/)
  assert.match(read('components', 'PhotoBatch.vue'), /emit\('uploaded', created, uploads\.state\.list\.length\)/)
})

test('leaving the page while uploading revokes the previews but keeps the list, so the upload still makes its jobs', () => {
  // Review: unmount emptied the list, so queue() found nothing ready and the photos uploaded with no job.
  const revoked = []
  const list = [{ key: 1, preview: 'blob:a', status: 'uploading' }, { key: 2, preview: null, status: 'waiting' }, { key: 3, preview: 'blob:c', status: 'done', photo: { id: 'p' } }]
  releasePreviews(list, (u) => revoked.push(u))
  assert.deepEqual(revoked, ['blob:a', 'blob:c'])
  assert.equal(list.length, 3, 'the entries stay')
  assert.ok(list.every((e) => e.preview === null))
  releasePreviews(list, (u) => revoked.push(u))
  assert.equal(revoked.length, 2, 'never revoked twice')
  assert.doesNotMatch(read('components', 'PhotoBatch.vue'), /removeWhere\(\(\) => true\)/)
})

test('a barcode kept from the scan page goes when the sheet closes, so the next + is an ordinary one', () => {
  assert.match(read('views', 'ItemsView.vue'), /watch\(adding, \(open\) => \{ if \(!open\) keptBarcode\.value = '' \}\)/)
})

test('an upload while an ask is in flight: that answer is followed by a fresh one', async () => {
  clearReview()
  const answers = [[{ status: 'needs_review' }], [{ status: 'needs_review' }, { status: 'queued' }]]
  let asked = 0
  let release
  const gate = new Promise((r) => { release = r })
  const fetchJobs = async () => {
    const n = asked++
    if (n === 0) await gate // the first ask is slow, and was sent before the upload
    return answers[n]
  }
  const first = refreshReview(fetchJobs)
  forgetReview() // the upload finished meanwhile
  await refreshReview(fetchJobs) // skipped: one is in flight
  release()
  await first
  assert.equal(asked, 2, 'asked again after the stale answer')
  assert.equal(review.reading, 1, 'the new photo is in the line')
  // without a forget in between, one ask is one ask
  clearReview()
  asked = 1
  await refreshReview(fetchJobs)
  assert.equal(asked, 2)
  clearReview()
})

test('Items\' reading poll: 5 s, slowing to the rail\'s 15 s while nothing changes, back to 5 s on a change; one timer, gone with the page', () => {
  assert.equal(READING_POLL_MS, 5000)
  assert.equal(readingDelay(0, false), 5000)
  assert.equal(readingDelay(5000, false), 7500)
  assert.equal(readingDelay(7500, false), 11250)
  assert.equal(readingDelay(11250, false), POLL_MS)
  assert.equal(readingDelay(POLL_MS, false), POLL_MS)
  assert.equal(readingDelay(POLL_MS, true), 5000)
  const s = read('views', 'ItemsView.vue')
  assert.doesNotMatch(s, /setInterval/)
  assert.match(s, /function pollReading\(changed = true\) \{\s*\n\s*clearTimeout\(readingTimer\)/)
  assert.match(s, /if \(left \|\| !\(review\.reading > 0\) \|\| document\.hidden\)/)
  assert.match(s, /onBeforeUnmount\(\(\) => \{ left = true; clearTimeout\(readingTimer\)/)
  assert.match(s, /watch\(\(\) => review\.reading, \(\) => pollReading\(\)\)/, 'the watcher passes no value as "changed"')
})

test('the Review line\'s dot pulses whenever something is being read, as its comment says', () => {
  assert.match(template('components', 'ReviewLine.vue'), /:class="\{ reading: reading > 0 \}"/)
})

test('the close question says the photos haven\'t been read, true also for ones uploaded whose job request failed', () => {
  assert.equal(closeAsk(2).message, "The 2 photos you picked haven't been read yet and would be dropped.")
  assert.doesNotMatch(closeAsk(1).message, /sent/)
})

test('an old /intake?barcode= followed while already on Review goes to the sheet too (beforeEnter skips a query change)', () => {
  const s = read('views', 'IntakeView.vue')
  assert.match(s, /onBeforeRouteUpdate\(\(to\) => legacyIntake\(to\.query\)\)/)
  assert.deepEqual(legacyIntake({ barcode: GOOD }), { path: '/items', query: { add: 'photos', barcode: GOOD } })
})

test('Try again on a failed photo tells the rail and Items at once, as Discard does', () => {
  assert.match(read('views', 'IntakeView.vue'), /merge\(\[await api\.retryIntakeJob\(j\.id\)\]\)\s*\n\s*noteJobs\(jobs\.value\)/)
})

test('a step change puts focus back in the sheet (the control that had it is gone)', () => {
  const s = read('components', 'AddItemsSheet.vue')
  assert.match(s, /watch\(step, async \(\) => \{\s*\n\s*await nextTick\(\)/)
  assert.match(s, /if \(!panel \|\| panel\.contains\(document\.activeElement\)\) return/)
  assert.match(s, /\(panel\.querySelector\('\[data-autofocus\]'\) \?\? panel\)\.focus\(/)
})

// ---- Ethan's check of batch U (2026-12-09) ----

test('"Upload and read" opens Review once every photo is sent; with some left in the sheet Items stays', () => {
  assert.equal(afterUpload(0), '/intake')
  assert.equal(afterUpload(), '/intake')
  assert.equal(afterUpload(2), null)
  const v = read('views', 'ItemsView.vue')
  assert.match(v, /@uploaded="onUploaded"/)
  assert.match(v, /function onUploaded\(created, left = 0\) \{[\s\S]*?const to = afterUpload\(left\)\s*\n\s*if \(to\) router\.push\(to\)/)
})
