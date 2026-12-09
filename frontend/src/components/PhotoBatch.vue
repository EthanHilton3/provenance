<!--
  The "Photos to read" step of the Add items sheet (U2; it was the upload half of the Add from photos page). Photos picked or taken
  are tiles, one per item. Photos of one item (front and back) can be stacked, 2 to 4 of them, so the AI reads them together and
  gives one card (P1): "+ Another photo of this item" after a camera shot, or select photos and tap "Same item". Nothing is
  stacked for you. P2: a barcode is read off each photo on this device as it is added (the scan page's decoder, no network, no
  AI); a stack takes the first code read off its photos and its tile says "Barcode read". The worker looks it up before the AI
  reads the photos, and a hit is offered on the card. The sheet owns the bottom action: this component exposes `bar` (the button's
  words and whether it can be pressed) and `start`. It says when it has no photos left (`emptied`), when the photos were sent
  (`uploaded`) and when "Don't keep it" is tapped on a barcode from the scan page (`drop-barcode`).
-->
<template>
  <div class="grid gap-4">
    <Message v-if="barcode" tone="info" live="status">
      Barcode {{ displayBarcode(barcode) }} isn't in the catalog. Take a photo of the front of the box (and the back, stacked,
      if you like); the barcode is kept with that item. <button type="button" class="btn btn-quiet btn-sm" :disabled="busy" @click="$emit('drop-barcode')">Don't keep it</button>
    </Message>

    <p v-if="mode === 'single' && uploads.state.list.length" class="m-0 text-[13px] leading-snug text-muted">Each photo is its own item. Front and back of one thing? Stack them. {{ ENOUGH_HINT }}</p>

    <div v-if="cameraStack && mode === 'single'" class="row next-shot">
      <label v-if="canAddTo(uploads.state.list, cameraStack)" class="btn btn-soft">
        + Another photo of this item
        <input class="sr-only" type="file" accept="image/*" capture="environment" :disabled="busy" @change="anotherShot" />
      </label>
      <span v-if="canAddTo(uploads.state.list, cameraStack)" class="muted small">{{ stackHint(stackSize(uploads.state.list, cameraStack)) }}</span>
      <span v-else class="muted small">That's {{ MAX_STACK }} photos, the most for one item.</span>
      <button type="button" class="btn btn-quiet" :disabled="busy" @click="cameraStack = null">Next item</button>
    </div>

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
    <p v-if="hasStacks" class="m-0 text-[13px] text-muted">Tap a stack to unstack it.</p>

    <div class="grid gap-2">
      <span v-if="uploads.state.list.length" class="label">Add more photos</span>
      <PhotoPicker :disabled="busy" :autofocus="!uploads.state.list.length" @files="onFiles" />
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

    <Message v-if="error" tone="stop">
      {{ error }}
      <template v-if="unqueued.length" #action>
        <button type="button" class="btn btn-quiet btn-sm" :disabled="busy" @click="queue">Try again</button>
      </template>
    </Message>
    <Message v-if="bar.problem" tone="stop">{{ bar.problem }}</Message>
  </div>
</template>

<script setup>
import Segmented from './ui/Segmented.vue'
import Message from './ui/Message.vue'
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import OccasionPicker from './OccasionPicker.vue'
import IntakeStacks from './IntakeStacks.vue'
import PhotoPicker from './PhotoPicker.vue'
import { api } from '../lib/backend'
import { displayBarcode } from '../lib/barcode'
import { ENOUGH_HINT, stackHint } from '../lib/hints'
import { batchBar, failedWords, releasePreviews } from '../lib/photoBatch'
import { loadOccasions } from '../lib/occasions'
import {
  MAX_STACK, canAddTo, stackSize, newStack, placeInStack, readyCodes, readingStacks, readyStacks, sameCodeStacks, stackCodes,
  stackTogether, stacksOf, unstack, followMerge,
} from '../lib/stacks'
import { useUploads } from '../lib/uploads'
import { BATCH_WAIT_MS, codeReader } from '../lib/photoCodes'
import { decodePhoto } from '../lib/scanner'

const props = defineProps({
  /** The photos the sheet's first step was given ({ files, source }): picked here on mount, as if chosen in this step. */
  initial: { type: Object, default: null },
  /** From /scan after a barcode miss: the one photo taken next keeps the code (intake_jobs.barcode). */
  barcode: { type: String, default: '' },
})
const emit = defineEmits(['emptied', 'uploaded', 'drop-barcode'])

const uploads = useUploads()
const barcode = computed(() => props.barcode)
const mode = ref('single')
const occasionId = ref('')
const busy = ref(false)
const error = ref('')
let finished = false // the photos were sent: the list emptying is not "the owner removed them all"

// --- stacks: photos of one item, sent together (P1) ---

const selected = ref([])      // stack ids picked for "Same item"
const stackError = ref('')
const cameraStack = ref(null) // the item the last camera shot started, for "+ Another photo of this item"
const hasStacks = computed(() => stacksOf(uploads.state.list).some((g) => g.length > 1))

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

// The bottom action's words and whether it can be pressed; the sheet draws the button and calls start().
const bar = computed(() => batchBar({ list: uploads.state.list, mode: mode.value, barcode: barcode.value, busy: busy.value, readingCodes: readingCodes.value }))

async function start() {
  if (bar.value.disabled) return
  error.value = ''
  busy.value = true
  selected.value = []
  cameraStack.value = null
  const failed = await uploads.run(null)
  if (failed) error.value = failedWords(failed)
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
    uploads.removeWhere((e) => sent.has(e.photo?.id))
    if (!uploads.state.list.length) finished = true
    emit('uploaded', created, uploads.state.list.length) // with what is left: the sheet stays open while any photo is
    if (barcode.value) emit('drop-barcode') // used: the next upload is an ordinary one
  } catch (e) {
    error.value = `${e.message} Your photos are uploaded; try again to send them to the AI.`
  } finally {
    busy.value = false
  }
}

// The owner removed the last photo: the sheet goes back to its four ways in.
watch(() => uploads.state.list.length, (n, was) => { if (was > 0 && n === 0 && !finished) emit('emptied') })

onMounted(() => {
  loadOccasions()
  if (props.initial?.files?.length) onFiles(props.initial.files, props.initial.source)
})
// Revoke the previews, keeping the entries: an upload still running when the page changes under the sheet goes on to make its jobs.
onBeforeUnmount(() => releasePreviews(uploads.state.list))

defineExpose({ bar, start })
</script>

<style scoped>
.next-shot, .stack-acts { flex-wrap: wrap; }
.next-shot .btn { flex: 1 1 200px; position: relative; }
.next-shot .btn:focus-within { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
</style>
