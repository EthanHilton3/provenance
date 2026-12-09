<!--
  The Add items sheet (docs/VISUAL_DIRECTION.md section 7 "Items"; U2): behind Items' + on a phone and its "Add items" button on a
  laptop. Step one, "Add items": Take a photo (primary, large) with "Front and back is enough..." and today's photo count; Choose
  photos (the library, several at once); Scan a barcode ("Most exact, if it has one." and today's lookups); Type it in. Under them
  one line: where the photos go. Photos picked or taken (or a barcode kept from the scan page) are step two in the same sheet,
  "Photos to read" (PhotoBatch), with "Upload and read N" at the bottom. After the upload the sheet closes and Items opens
  Review, where the photos are being read (Ethan, 2026-12-09). Closing with photos picked asks first (the question starts on Cancel), so a stray tap can't lose them.
  The rules are in lib/addItems.js.
-->
<template>
  <Sheet :model-value="modelValue" :title="sheetTitle(step)" :dismissible="!batchBusy" @update:model-value="onSheet">
    <div v-if="step === 'choose'" ref="content" class="grid gap-5" data-add-step="choose">
      <div class="grid gap-2">
        <label class="take" data-add-take>
          <Icon name="camera" :size="26" />
          <span>Take a photo</span>
          <input class="sr-only" type="file" accept="image/*" capture="environment" data-autofocus @change="pick($event, 'camera')" />
        </label>
        <p class="m-0 text-[13px] leading-snug text-muted">{{ lines.enough }}</p>
        <p v-if="lines.photos" class="limit" :class="{ full: lines.photosFull }" data-photos-line>{{ lines.photos }}</p>
      </div>

      <label class="btn btn-soft btn-block choose" data-add-choose>
        <Icon name="photos" :size="20" />
        Choose photos
        <input class="sr-only" type="file" accept="image/*" multiple @change="pick($event, 'library')" />
      </label>

      <div class="grid gap-2">
        <Button variant="soft" block to="/scan" data-add-scan><Icon name="barcode" :size="20" />Scan a barcode</Button>
        <p class="m-0 text-[13px] leading-snug text-muted">{{ lines.barcode }}</p>
        <p v-if="lines.lookups" class="limit" :class="{ full: lines.lookupsFull }" data-lookups-line>{{ lines.lookups }}</p>
      </div>

      <Button variant="soft" block to="/items/new" data-add-type>Type it in</Button>

      <p class="m-0 text-[13px] leading-snug text-muted">{{ lines.note }}</p>
    </div>

    <PhotoBatch v-else ref="batch" :initial="initial" :barcode="barcode" data-add-step="photos"
      @emptied="step = nextStep('emptied', { barcode })" @uploaded="onUploaded" @drop-barcode="onDrop" />

    <template v-if="step === 'photos'" #footer>
      <Button block :busy="batchBusy" :disabled="!bar || bar.disabled" data-add-upload @click="batch?.start()">{{ bar?.label ?? 'Choose photos first' }}</Button>
    </template>
  </Sheet>

  <ConfirmSheet v-model="asking" :title="ask.title" :message="ask.message" :confirm-label="ask.confirm" :cancel-label="ask.cancel" start-on-cancel
    @confirm="asking = false; close()" />
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import Button from './ui/Button.vue'
import ConfirmSheet from './ui/ConfirmSheet.vue'
import Icon from './ui/Icon.vue'
import Sheet from './ui/Sheet.vue'
import PhotoBatch from './PhotoBatch.vue'
import { addLines, closeAsk, closeNeedsAsk, closesAfterUpload, nextStep, sheetTitle } from '../lib/addItems'

const props = defineProps({
  modelValue: Boolean,
  /** A barcode kept from the scan page (it isn't in the catalog): the sheet opens on its photo step. */
  barcode: { type: String, default: '' },
  /** Today's counts against the daily limits (GET /api/limits/today), or null while unknown. */
  limits: { type: Object, default: null },
})
const emit = defineEmits(['update:modelValue', 'drop-barcode', 'uploaded'])

const step = ref('choose')
const initial = ref(null)       // the photos the first step was given, picked up by PhotoBatch when it appears
const batch = ref(null)
const asking = ref(false)
const lines = computed(() => addLines(props.limits))
const bar = computed(() => batch.value?.bar ?? null)
const batchBusy = computed(() => Boolean(bar.value?.busy))
const ask = computed(() => closeAsk(bar.value?.count ?? 0))

// Each time it opens it starts over: the four ways in, or the photo step when a barcode waits for its photo.
watch(() => props.modelValue, (open) => {
  if (!open) return
  step.value = nextStep('opened', { barcode: props.barcode })
  initial.value = null
  asking.value = false
}, { immediate: true }) // Items can mount with it already open (the scan page's address)

function pick(e, source) {
  const files = [...(e.target.files || [])]
  e.target.value = '' // so choosing the same file again still fires
  if (!files.length) return
  initial.value = { files, source }
  step.value = nextStep('picked')
}

function close() {
  emit('update:modelValue', false)
}

/** Escape, the close button, a tap outside and a swipe all come here: with photos picked, ask before they are dropped. */
function onSheet(open) {
  if (open) return emit('update:modelValue', true)
  if (closeNeedsAsk({ count: bar.value?.count ?? 0, busy: batchBusy.value })) asking.value = true
  else close()
}

/** Some photos sent: Items asks for the counts. The sheet closes only when nothing is left in it; photos that didn't upload stay,
 *  with their message and Try again. */
function onUploaded(created, left = 0) {
  emit('uploaded', created, left)
  if (closesAfterUpload(left)) close()
}

// A step change swaps the sheet's content, and the control that had focus (Take a photo, a tile's remove) goes with it, dropping
// focus to the page behind. Put it back in the sheet: on the step's own first choice (data-autofocus) or on the sheet itself.
const content = ref(null)
watch(step, async () => {
  await nextTick()
  const el = step.value === 'choose' ? content.value : batch.value?.$el
  const panel = el?.closest?.('[role="dialog"]')
  if (!panel || panel.contains(document.activeElement)) return
  ;(panel.querySelector('[data-autofocus]') ?? panel).focus({ preventScroll: true })
})

function onDrop() {
  if (!props.modelValue) return
  emit('drop-barcode')
  step.value = nextStep('dropped', { count: bar.value?.count ?? 0 })
}
</script>

<style scoped>
/* Take a photo: the primary way in, large. A label around the camera input, so a tap opens the camera (a laptop's file picker). */
.take {
  display: flex; min-height: 64px; width: 100%; cursor: pointer; align-items: center; justify-content: center; gap: 10px;
  border-radius: 16px; background: rgb(var(--accent)); color: rgb(var(--on-accent)); font: 600 17px var(--pv-font-ui);
  box-shadow: var(--pv-btn-glint); transition: transform 0.1s; -webkit-tap-highlight-color: transparent;
}
.take:hover { background: rgb(var(--accent-hi)); }
.take:active { transform: scale(0.98); }
.take:focus-within { outline: 2px solid rgb(var(--text)); outline-offset: 2px; }
.choose { position: relative; }
.choose:focus-within { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
.limit { margin: 0; font-size: 13px; line-height: 1.35; color: rgb(var(--muted)); font-variant-numeric: tabular-nums; }
.limit.full { color: rgb(var(--warn-text)); }
</style>
