<!--
  Add from photos: pick or take photos, say whether each shows one item or many, optionally one occasion for the
  whole batch, upload. Photos of one item (front and back) can be stacked, 2 to 4 of them, so the AI reads them
  together and gives one card (P1): "+ Another photo of this item" after a camera shot, or select photos and tap
  "Same item". Nothing is stacked for you. P2: a barcode is read off each photo on this device as it is added (the scan
  page's decoder, no network, no AI); a stack takes the first code read off its photos and its tile says "Barcode
  read". The worker looks it up before the AI reads the photos, and a hit is offered on the card. Below, every photo still waiting on the AI or on you, from this visit or an earlier one (the
  jobs live on the server, so you can leave and come back). The list polls only while the AI still has work, slows
  down while nothing changes, and pauses while the tab is hidden.
-->
<template>
  <div class="stack">
    <div class="row">
      <RouterLink to="/" class="btn btn-quiet btn-sm back" aria-label="Back to my things"><Icon name="chevron-left" :size="18" />Back</RouterLink>
    </div>
    <h1 class="page-title">Add from photos</h1>

    <Message v-if="barcode" tone="info" live="status">
      Barcode {{ displayBarcode(barcode) }} isn't in the catalog. Take a photo of the front of the box (and the back, stacked,
      if you like); the barcode is kept with that item. <button type="button" class="btn btn-quiet btn-sm" :disabled="busy" @click="dropBarcode">Don't keep it</button>
    </Message>

    <Message v-if="route.query.saved" tone="info" live="status">
      Saved {{ route.query.saved }} {{ route.query.saved === '1' ? 'item' : 'items' }}. <RouterLink to="/">See my things</RouterLink>
      <span v-if="route.query.note" class="saved-note">{{ route.query.note }}</span>
    </Message>

    <section class="card card-pad stack">
      <p v-if="mode === 'single'" class="muted small explain">Each photo is its own item. Front and back of one thing? Stack them. {{ ENOUGH_HINT }}</p>
      <PhotoPicker :disabled="busy" @files="onFiles" />

      <div v-if="cameraStack && mode === 'single'" class="row next-shot">
        <label v-if="canAddTo(uploads.state.list, cameraStack)" class="btn btn-soft">
          + Another photo of this item
          <input class="sr-only" type="file" accept="image/*" capture="environment" :disabled="busy" @change="anotherShot" />
        </label>
        <span v-if="canAddTo(uploads.state.list, cameraStack)" class="muted small">{{ stackHint(stackSize(uploads.state.list, cameraStack)) }}</span>
        <span v-else class="muted small">That's {{ MAX_STACK }} photos, the most for one item.</span>
        <button type="button" class="btn btn-quiet" :disabled="busy" @click="cameraStack = null">Next item</button>
      </div>

      <div class="form-row">
        <span id="mode-label" class="label">Each photo shows</span>
        <Segmented v-model="mode" labelledby="mode-label" :disabled="busy || !!barcode"
          :options="[{ value: 'single', label: 'One item' }, { value: 'group', label: 'Many items' }]" />
        <span class="muted small">{{ mode === 'single'
          ? 'One card per photo, or per stack. Best for a single thing, front on.'
          : 'A shelf, stack or display: one list per photo to tick through. Slower (about 30 s) and about 3¢ a photo.' }}</span>
      </div>

      <OccasionPicker v-model="occasionId" label="All from an occasion" none-label="No occasion" :disabled="busy" />

      <IntakeStacks :list="uploads.state.list" :selected="selected" :can-stack="mode === 'single'" :disabled="busy"
        :codes="carried" :same="sameCode" :reading="stillReading" @toggle="toggle" @unstack="doUnstack" @remove="removeStack" />
      <div v-if="mode === 'single' && (selected.length || stackError)" class="row stack-acts">
        <button v-if="selected.length" type="button" class="btn btn-soft" :disabled="busy || selected.length < 2" @click="sameItem">
          Same item{{ selected.length > 1 ? ` (${selected.length})` : '' }}
        </button>
        <button v-if="selected.length" type="button" class="btn btn-quiet btn-sm" :disabled="busy" @click="selected = []">Clear</button>
        <span v-if="selected.length === 1 && !stackError" class="muted small">Select another photo of the same thing.</span>
        <span v-if="stackError" class="field-error" role="alert">{{ stackError }}</span>
      </div>
      <p v-if="hasStacks" class="muted small">Tap a stack to unstack it.</p>

      <Message v-if="error" tone="stop">
        {{ error }}
        <template v-if="unqueued.length" #action>
          <button type="button" class="btn btn-quiet btn-sm" :disabled="busy" @click="queue">Try again</button>
        </template>
      </Message>

      <Message v-if="barcode && itemCount > 1" tone="stop">One item goes with a barcode. Stack or remove the others, or tap "Don't keep it".</Message>
      <Message v-if="mode === 'group' && hasStacks" tone="stop">Only photos of one item stack. Unstack them, or choose "One item".</Message>
      <button type="button" class="btn btn-primary btn-block" :disabled="busy || !toSend || (!!barcode && itemCount > 1) || (mode === 'group' && hasStacks)" @click="start">
        {{ busy ? (readingCodes ? 'Reading barcodes…' : 'Uploading…') : toSend ? `Upload and read ${countText(uploads.state.list)}` : 'Choose photos first' }}
      </button>
    </section>

    <section class="stack" aria-labelledby="jobs-title">
      <div class="row">
        <h2 id="jobs-title">Waiting for you</h2>
        <span class="spacer" />
        <span v-if="polling" class="muted small" aria-live="polite">Checking…</span>
      </div>
      <Message v-if="loadError" tone="stop">
        {{ loadError }}
        <template #action><button class="btn btn-quiet btn-sm" @click="refresh">Try again</button></template>
      </Message>
      <p v-else-if="loaded && !jobs.length" class="muted">Nothing waiting. Photos you upload show up here until you save or discard them.</p>

      <ul class="jobs">
        <li v-for="j in jobs" :key="j.id" class="job card" :class="j.status">
          <img v-if="urlFor(j)" :src="urlFor(j)" alt="" class="thumb" @error="dropUrl(j)" />
          <span v-else class="thumb blank" aria-hidden="true">IMG</span>
          <div class="body">
            <p class="what">
              <StatusChip v-if="j.mode === 'group'" tone="neutral">Many items</StatusChip>
              <StatusChip v-if="stackLabel(j)" tone="neutral">{{ stackLabel(j) }}</StatusChip>
              <StatusChip v-if="j.occasion_id && occasionName(j.occasion_id)" tone="neutral">{{ occasionName(j.occasion_id) }}</StatusChip>
            </p>
            <p class="status small" :class="{ err: j.status === 'failed' }">
              <span v-if="j.status === 'queued' || j.status === 'processing'" class="dot" aria-hidden="true" />
              {{ statusText(j) }}
            </p>
            <div class="acts">
              <RouterLink v-if="j.status === 'needs_review'" :to="`/intake/${j.id}`" class="btn btn-primary btn-sm">Review</RouterLink>
              <template v-if="j.status === 'failed'">
                <button type="button" class="btn btn-soft btn-sm" :disabled="acting === j.id" @click="retry(j)">Try again</button>
                <RouterLink :to="`/intake/${j.id}`" class="btn btn-soft btn-sm">Add by hand</RouterLink>
              </template>
              <button v-if="j.status !== 'processing'" type="button" class="btn btn-danger-quiet btn-sm" :disabled="acting === j.id"
                @click="toDiscard = j">Discard</button>
            </div>
            <p v-if="actionError[j.id]" class="field-error" role="alert">{{ actionError[j.id] }}</p>
          </div>
        </li>
      </ul>
    </section>

    <ConfirmSheet :model-value="!!toDiscard" title="Discard this photo?" confirm-label="Discard" :busy="!!acting" :error="discardError"
      @cancel="toDiscard = null; discardError = ''" @confirm="discard"
      danger message="The photo and anything the AI found in it will be deleted. Nothing is saved to your things." />
  </div>
</template>

<script setup>
import StatusChip from '../components/ui/StatusChip.vue'
import Segmented from '../components/ui/Segmented.vue'
import Message from '../components/ui/Message.vue'
import Icon from '../components/ui/Icon.vue'
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ConfirmSheet from '../components/ui/ConfirmSheet.vue'
import OccasionPicker from '../components/OccasionPicker.vue'
import IntakeStacks from '../components/IntakeStacks.vue'
import PhotoPicker from '../components/PhotoPicker.vue'
import { api } from '../lib/backend'
import { displayBarcode, parseBarcode } from '../lib/barcode'
import { ENOUGH_HINT, stackHint } from '../lib/hints'
import { hasPending, jobsKey, nextDelay, statusText } from '../lib/intake'
import { forgetDraft, loadDraft } from '../lib/intakeDrafts'
import { loadOccasions, occasionName } from '../lib/occasions'
import {
  MAX_STACK, addedIds, canAddTo, stackSize, countText, dropAddedPhotos, followMerge, newStack, placeInStack, readyCodes,
  readingStacks, readyStacks, sameCodeStacks, stackCodes, stackLabel, stackTogether, stacksOf, unstack,
} from '../lib/stacks'
import { useUploads } from '../lib/uploads'
import { BATCH_WAIT_MS, codeReader } from '../lib/photoCodes'
import { decodePhoto } from '../lib/scanner'

const route = useRoute()
const router = useRouter()
// From /scan after a barcode miss: the one photo taken next keeps the code (intake_jobs.barcode).
const barcode = ref(parseBarcode(route.query.barcode || '').code || '')
function dropBarcode() {
  barcode.value = ''
  router.replace({ query: { ...route.query, barcode: undefined } })
}
const uploads = useUploads()
const mode = ref('single')
const occasionId = ref('')
const busy = ref(false)
const error = ref('')

// --- stacks: photos of one item, sent together (P1) ---

const selected = ref([])      // stack ids picked for "Same item"
const stackError = ref('')
const cameraStack = ref(null) // the item the last camera shot started, for "+ Another photo of this item"
const hasStacks = computed(() => stacksOf(uploads.state.list).some((g) => g.length > 1))
const itemCount = computed(() => stacksOf(uploads.state.list).length)

// --- barcodes read off the photos (P2): entry key -> 'reading' | {code, kind} | null ---

const codes = reactive({})
const reader = codeReader(decodePhoto, codes)
// stack id -> the code it carries: none in "Many items" mode, none while a scanned barcode is kept
const carried = computed(() => stackCodes(uploads.state.list, codes, { mode: mode.value, scanned: barcode.value }))
const codeOpts = computed(() => ({ mode: mode.value, scanned: barcode.value }))
const sameCode = computed(() => sameCodeStacks(uploads.state.list, codes, codeOpts.value))
const stillReading = computed(() => readingStacks(uploads.state.list, codes, codeOpts.value))
const readingCodes = ref(false) // upload is waiting for the last photos' codes
const readAll = (entries) => entries.forEach((e) => reader.read(e.key, e.file))

function onFiles(files, source) {
  stackError.value = ''
  const stacks = files.map(() => newStack())
  uploads.add(files, (i) => ({ stack: stacks[i] }))
  readAll(uploads.state.list.slice(-files.length))
  cameraStack.value = source === 'camera' ? stacks[0] : null
}

function anotherShot(e) {
  const files = [...(e.target.files || [])]
  e.target.value = ''
  if (!files.length || !cameraStack.value) return
  if (!uploads.state.list.some((x) => x.stack === cameraStack.value)) { // removed meanwhile: never a stray item
    cameraStack.value = null
    return
  }
  if (!canAddTo(uploads.state.list, cameraStack.value)) return
  uploads.add(files.slice(0, 1), { stack: cameraStack.value })
  // Right after the stack's last photo, so the order is the order shot.
  const list = [...uploads.state.list]
  const shot = list.pop()
  readAll([shot])
  uploads.state.list = placeInStack(list, shot)
}

function toggle(stack) {
  stackError.value = ''
  selected.value = selected.value.includes(stack) ? selected.value.filter((s) => s !== stack) : [...selected.value, stack]
}

function sameItem() {
  const out = stackTogether(uploads.state.list, selected.value)
  if (out.error) {
    stackError.value = out.error
    return
  }
  uploads.state.list = out.list
  // The merged stacks take one id (the earliest in the list); the camera's item follows it.
  cameraStack.value = followMerge(cameraStack.value, selected.value, out.into)
  selected.value = []
  stackError.value = ''
}

function doUnstack(stack) {
  uploads.state.list = unstack(uploads.state.list, stack)
  if (cameraStack.value === stack) cameraStack.value = null
}

function removeStack(stack) {
  uploads.removeWhere((e) => e.stack === stack && (e.status === 'waiting' || e.status === 'error'))
  selected.value = selected.value.filter((s) => s !== stack)
  if (cameraStack.value === stack) cameraStack.value = null
}

// Photos uploaded but not yet in a job (the job request failed) stay in the list: "Try again" sends them again.
const unqueued = computed(() => readyStacks(uploads.state.list))
const toSend = computed(() => uploads.state.list.length)

async function start() {
  error.value = ''
  busy.value = true
  selected.value = []
  cameraStack.value = null
  const failed = await uploads.run(null)
  if (failed) error.value = `${failed} ${failed === 1 ? 'photo' : 'photos'} didn't upload. Fix or remove ${failed === 1 ? 'it' : 'them'}, then try again.`
  await queue()
  busy.value = false
}

async function queue() {
  if (!unqueued.value.length) return
  busy.value = true
  // Every photo's code is read before the jobs are made, waiting BATCH_WAIT_MS at most; an unread one sends none.
  readingCodes.value = true
  await reader.settled(BATCH_WAIT_MS)
  readingCodes.value = false
  const stacks = unqueued.value
  // One code per stack, in the same order; a scanned barcode (scan miss) goes instead, with the one item.
  const stackBarcodes = barcode.value ? null : readyCodes(uploads.state.list, codes, { mode: mode.value })
  try {
    const created = await api.createIntakeStacks(stacks, mode.value, occasionId.value || null, barcode.value || null, stackBarcodes)
    const sent = new Set(stacks.flat())
    if (barcode.value) dropBarcode() // used: the next upload is an ordinary one
    uploads.removeWhere((e) => sent.has(e.photo?.id))
    merge(created)
    schedule(true)
  } catch (e) {
    error.value = `${e.message} Your photos are uploaded; try again to send them to the AI.`
  } finally {
    busy.value = false
  }
}

// --- the list of open jobs, polled politely ---

const jobs = ref([])
const loaded = ref(false)
const loadError = ref('')
const polling = ref(false)
let timer = null
let delay = 0
let stopped = false

// Signed URLs change on every poll; keep the first one for each photo so thumbnails don't reload.
const urls = reactive({})
const urlFor = (j) => (j.photo ? urls[j.photo.id] : null)
const dropUrl = (j) => { if (j.photo) urls[j.photo.id] = null }
function keepUrls(list) {
  for (const j of list) if (j.photo && !(j.photo.id in urls)) urls[j.photo.id] = j.photo.url
}

function merge(fresh) {
  keepUrls(fresh)
  const byId = new Map(jobs.value.map((j) => [j.id, j]))
  for (const j of fresh) byId.set(j.id, j)
  jobs.value = [...byId.values()].filter((j) => !['done', 'discarded'].includes(j.status))
    .sort((a, b) => b.created_at.localeCompare(a.created_at))
}

async function refresh() {
  const before = jobsKey(jobs.value)
  polling.value = true
  try {
    const list = await api.listIntakeJobs({ open: true, limit: 100 })
    keepUrls(list)
    jobs.value = list
    loadError.value = ''
    loaded.value = true
  } catch (e) {
    loadError.value = `Could not load your photos. ${e.message}`
  } finally {
    polling.value = false
  }
  return jobsKey(jobs.value) !== before
}

function schedule(changed) {
  clearTimeout(timer)
  timer = null
  if (stopped || document.hidden || !hasPending(jobs.value)) return
  delay = nextDelay(delay, changed)
  timer = setTimeout(async () => schedule(await refresh()), delay)
}

function onVisible() {
  if (!document.hidden) refresh().then(() => schedule(true))
  else clearTimeout(timer)
}

onMounted(async () => {
  loadOccasions()
  await refresh()
  schedule(true)
  document.addEventListener('visibilitychange', onVisible)
})
onBeforeUnmount(() => {
  stopped = true
  clearTimeout(timer)
  document.removeEventListener('visibilitychange', onVisible)
})

// --- per-job actions ---

const acting = ref(null)
const actionError = reactive({})
const toDiscard = ref(null)
const discardError = ref('')

async function retry(j) {
  acting.value = j.id
  delete actionError[j.id]
  try {
    merge([await api.retryIntakeJob(j.id)])
    schedule(true)
  } catch (e) {
    actionError[j.id] = e.message
  } finally {
    acting.value = null
  }
}

async function discard() {
  const j = toDiscard.value
  acting.value = j.id
  discardError.value = ''
  try {
    await api.discardIntakeJob(j.id)
    await dropAddedPhotos(api, addedIds(loadDraft(j.id))) // photos added on its card and never saved
    forgetDraft(j.id)
    jobs.value = jobs.value.filter((x) => x.id !== j.id)
    toDiscard.value = null
  } catch (e) {
    discardError.value = e.message
  } finally {
    acting.value = null
  }
}
</script>

<style scoped>
.back { margin-left: -18px; }
.saved-note { display: block; margin-top: 4px; }
.explain { margin: 0; }
.next-shot, .stack-acts { flex-wrap: wrap; }
.next-shot .btn { flex: 1 1 200px; position: relative; }
.next-shot .btn:focus-within { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
.jobs { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
.job { display: flex; gap: 12px; padding: 10px; align-items: flex-start; }
.job.needs_review { border-color: rgb(var(--accent)); }
.job.failed { border-color: rgb(var(--warn)); }
.thumb { width: 64px; height: 64px; flex: none; border-radius: 8px; object-fit: cover; background: rgb(var(--chip)); }
.blank { display: grid; place-items: center; font-size: 11px; color: rgb(var(--faint)); }
.body { flex: 1; min-width: 0; display: grid; gap: 6px; }
.what { display: flex; flex-wrap: wrap; gap: 6px; }
.what:empty { display: none; }
.status { color: rgb(var(--text)); overflow-wrap: anywhere; }
.status.err { color: rgb(var(--warn-text)); }
.dot { display: inline-block; width: 8px; height: 8px; margin-right: 4px; border-radius: 50%; background: rgb(var(--accent)); animation: pulse 1.2s ease-in-out infinite; }
@keyframes pulse { 50% { opacity: 0.3; } }
.acts { display: flex; flex-wrap: wrap; gap: 6px; }
.acts .btn-danger-quiet { margin-left: auto; }
</style>
