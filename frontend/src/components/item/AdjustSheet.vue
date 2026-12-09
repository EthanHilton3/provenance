<template>
  <!-- Adjust (VISUAL_DIRECTION section 6.4, V4b): in Edit, a photo's framing. A sheet showing the photo in a 4:5 tile frame (a real
       Tile, so what you set is what every tile draws), a Cut out · As taken switch on a photo with a cutout (which version is
       being framed; each keeps its own zoom and position), pinch and drag on a phone, drag and a zoom slider (100% to 300%) on a
       laptop, Reset and Done. The framing is saved with Edit's Save, as numbers on the photo (never a new file). Closing the
       sheet any other way leaves the framing as it was. -->
  <Sheet :model-value="modelValue" title="Adjust" description="Drag to move it. The tile shows what every list will show." @update:model-value="onSheet">
    <div class="grid justify-items-center gap-4" data-adjust>
      <Segmented v-if="hasCutout" v-model="version" :options="VERSIONS" label="Which version to frame" class="w-full max-w-[280px]" data-adjust-version />
      <div ref="stage" class="stage" data-adjust-stage tabindex="0" role="group" :aria-label="`Framing of ${name}. Drag to move, pinch or scroll to zoom, arrow keys nudge.`"
           @pointerdown="down" @pointermove="move" @pointerup="up" @pointercancel="up" @lostpointercapture="up" @wheel.prevent="wheel" @keydown="key">
        <Tile :name="name" :src="photo?.url ?? null" :turn="turn" :cutout="version === 'cutout' ? photo?.cutout_url ?? null : null"
              :cutout-framing="frames.cutout" :framing="frames.taken" />
      </div>
      <!-- A laptop's zoom slider; a phone pinches. -->
      <label class="zoom hidden lg:grid" data-adjust-zoom>
        <span class="flex items-center justify-between text-[13px] text-muted"><span>Zoom</span><span class="tabular-nums text-text">{{ zoomPercent(current.zoom) }}</span></span>
        <input type="range" :min="100" :max="300" :step="1" :value="Math.round(current.zoom * 100)" aria-label="Zoom" data-adjust-slider
               @input="(e) => set(zoomTo(current, Number(e.target.value) / 100, version))" />
      </label>
    </div>
    <template #footer>
      <div class="grid grid-cols-2 gap-2.5">
        <Button variant="soft" block :disabled="isDefaultFraming(frames[version])" data-adjust-reset @click="reset">Reset</Button>
        <Button block data-adjust-done @click="done">Done</Button>
      </div>
    </template>
  </Sheet>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import Button from '../ui/Button.vue'
import Segmented from '../ui/Segmented.vue'
import Sheet from '../ui/Sheet.vue'
import Tile from '../ui/Tile.vue'
import {
  clampFraming, dragFraming, isDefaultFraming, pinchFraming, zoomPercent, zoomTo,
} from '../../lib/cutouts'

const props = defineProps({
  modelValue: Boolean,
  /** The photo: { id, url, cutout_url, cutout_status }. */
  photo: { type: Object, default: null },
  name: { type: String, default: '' },
  /** The turn Edit has for it now (0, 90, 180, 270). */
  turn: { type: Number, default: 0 },
  /** Its framings as Edit has them: { cutout, taken }, each { zoom, x, y } or null. */
  framings: { type: Object, default: () => ({ cutout: null, taken: null }) },
  /** Whether Edit's Cut out switch is on for it (it starts on the cutout then). */
  cutoutOn: Boolean,
})
const emit = defineEmits(['update:modelValue', 'done'])

const VERSIONS = [{ value: 'cutout', label: 'Cut out' }, { value: 'taken', label: 'As taken' }]
const hasCutout = computed(() => Boolean(props.photo?.cutout_url && props.photo.cutout_status === 'done'))
const version = ref('taken')
const frames = reactive({ cutout: null, taken: null })
// The fingers down on the stage. Cleared whenever the sheet opens or closes, so a gesture cut off by closing can't make the
// next one-finger drag look like a pinch.
const pointers = new Map()
let start = null
const current = computed(() => clampFraming(frames[version.value], version.value))

watch(() => props.modelValue, (open) => {
  pointers.clear()
  start = null
  if (!open) return
  frames.cutout = props.framings?.cutout ?? null
  frames.taken = props.framings?.taken ?? null
  version.value = hasCutout.value && props.cutoutOn ? 'cutout' : 'taken'
}, { immediate: true })

function set(f) { frames[version.value] = f }
function reset() { frames[version.value] = null }
function done() {
  emit('done', { id: props.photo?.id, framings: { cutout: frames.cutout, taken: frames.taken } })
  emit('update:modelValue', false)
}
// Closed any other way (the close button, Escape, a swipe down): the framing stays as it was.
function onSheet(open) { if (!open) emit('update:modelValue', false) }

// ---- Gestures: one finger drags, two pinch (and drag), the wheel zooms, the arrow keys nudge.
const stage = ref(null)
function begin() {
  start = { f: current.value, pts: [...pointers.values()].map((p) => ({ ...p })) }
}
const size = () => {
  const r = stage.value.getBoundingClientRect()
  return { w: r.width, h: r.height }
}
function down(e) {
  stage.value.setPointerCapture?.(e.pointerId)
  pointers.set(e.pointerId, { x: e.clientX, y: e.clientY })
  begin()
}
function move(e) {
  if (!pointers.has(e.pointerId) || !start) return
  pointers.set(e.pointerId, { x: e.clientX, y: e.clientY })
  const pts = [...pointers.values()]
  const { w, h } = size()
  if (pts.length >= 2 && start.pts.length >= 2) {
    const gap = (a) => Math.hypot(a[0].x - a[1].x, a[0].y - a[1].y)
    const mid = (a) => ({ x: (a[0].x + a[1].x) / 2, y: (a[0].y + a[1].y) / 2 })
    const g0 = gap(start.pts)
    const m0 = mid(start.pts)
    const m1 = mid(pts)
    set(pinchFraming(start.f, g0 > 0 ? gap(pts) / g0 : 1, m1.x - m0.x, m1.y - m0.y, w, h, version.value))
  } else if (pts.length === 1 && start.pts.length === 1) {
    set(dragFraming(start.f, pts[0].x - start.pts[0].x, pts[0].y - start.pts[0].y, w, h, version.value))
  }
}
function up(e) {
  pointers.delete(e.pointerId)
  begin()
}
function wheel(e) {
  set(zoomTo(current.value, current.value.zoom * Math.exp(-e.deltaY / 400), version.value))
}
const NUDGE = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }
function key(e) {
  if (NUDGE[e.key]) {
    e.preventDefault()
    const step = e.shiftKey ? 0.1 : 0.02
    const f = current.value
    set(clampFraming({ ...f, x: f.x + NUDGE[e.key][0] * step, y: f.y + NUDGE[e.key][1] * step }, version.value))
  } else if (e.key === '+' || e.key === '=') {
    e.preventDefault()
    set(zoomTo(current.value, current.value.zoom + 0.1, version.value))
  } else if (e.key === '-') {
    e.preventDefault()
    set(zoomTo(current.value, current.value.zoom - 0.1, version.value))
  }
}
</script>

<style scoped>
/* The 4:5 tile frame, 280 px wide at most; fingers drag it, so the page doesn't scroll under them. */
.stage { width: min(100%, 280px); touch-action: none; cursor: grab; user-select: none; border-radius: 16px; }
.stage:active { cursor: grabbing; }
/* A preview, not a button: it doesn't lift under the pointer. */
.stage :deep(.tile) { transform: none !important; }
.stage:focus-visible { outline: 2px solid rgb(var(--accent)); outline-offset: 3px; }
.zoom { width: min(100%, 280px); gap: 6px; }
.zoom input { width: 100%; accent-color: rgb(var(--accent)); }
</style>
