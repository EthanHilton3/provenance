<template>
  <!-- Full screen (VISUAL_DIRECTION section 7, the item page part 3): the photo on black, as large as the screen allows
       (object-fit: contain), "2 of 5" at the top, Turn (this view only: the page's own turn, forgotten on leaving the page)
       and a close button. Arrow keys or a swipe move between the item's photos; Escape or a swipe down closes it; pinch or a
       double tap zooms on a phone (a drag then moves the zoomed photo). A real dialog: focus moves in, Tab stays inside, and
       focus goes back to what opened it. Under reduced motion nothing animates. The pure rules are lib/itemPage.js. -->
  <Teleport to="body">
    <div v-if="modelValue && photo" ref="root" class="viewer" role="dialog" aria-modal="true" :aria-label="`Photo ${count}`"
         tabindex="-1" data-viewer @keydown="onKey">
      <div class="bar">
        <button type="button" class="round" :aria-label="`Turn photo ${index + 1} a quarter clockwise`" data-viewer-turn @click="emit('turn', photo.id)">
          <Icon name="turn" :size="20" />
        </button>
        <p class="count tabular-nums" aria-live="polite" data-viewer-count>{{ count }}</p>
        <button ref="closeBtn" type="button" class="round" aria-label="Close full screen" data-viewer-close @click="close">
          <Icon name="close" :size="20" :stroke="2.2" />
        </button>
      </div>

      <div ref="stage" class="stage" @pointerdown="down" @pointermove="move" @pointerup="up" @pointercancel="cancel" @wheel.prevent="wheel">
        <div class="zoom" :class="{ live: dragging }" :style="{ transform: `translate(${pan.x}px, ${pan.y + pull}px) scale(${scale})` }">
          <div class="turn-box absolute inset-0">
            <img :key="photo.id" :src="photo.url" :alt="`Photo ${index + 1} of ${photos.length}`" class="pic" :style="turnStyle(deg)" draggable="false" />
          </div>
        </div>
      </div>

      <button v-if="index > 0" type="button" class="round side left" aria-label="Previous photo" data-viewer-prev @click="go(-1)">
        <Icon name="chevron-left" :size="22" />
      </button>
      <button v-if="index < photos.length - 1" type="button" class="round side right" aria-label="Next photo" data-viewer-next @click="go(1)">
        <Icon name="chevron-right" :size="22" />
      </button>
    </div>
  </Teleport>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, reactive, ref, watch } from 'vue'
import Icon from '../ui/Icon.vue'
import { FOCUSABLE, nextFocusIndex } from '../../lib/sheet'
import { clampPan, clampZoom, doubleTapZoom, stepIndex, swipeAction, viewerCount, viewerKey } from '../../lib/itemPage'
import { turnStyle } from '../../lib/turn'

const props = defineProps({
  modelValue: Boolean,
  /** The item's photos ({id, url, turn}), the main one first. */
  photos: { type: Array, required: true },
  /** Which one shows (v-model:index). */
  index: { type: Number, default: 0 },
  /** The page's view turn of each photo, in degrees on top of its stored turn (a running count, so each tap turns on). */
  viewTurns: { type: Object, default: () => ({}) },
  /** Where focus goes when it closes, if not what opened it. */
  returnFocus: { type: Function, default: undefined },
})
const emit = defineEmits(['update:modelValue', 'update:index', 'turn'])

const root = ref(null)
const closeBtn = ref(null)
const stage = ref(null)
const photo = computed(() => props.photos[props.index] ?? null)
const count = computed(() => viewerCount(props.index, props.photos.length))
const deg = computed(() => (photo.value ? (photo.value.turn || 0) + (props.viewTurns[photo.value.id] || 0) : 0))

// ---- zoom and pan ----
const scale = ref(1)
const pan = reactive({ x: 0, y: 0 })
const pull = ref(0)          // a swipe down, while it is being dragged
const dragging = ref(false)
function resetZoom() { scale.value = 1; pan.x = 0; pan.y = 0; pull.value = 0 }
watch(() => props.index, resetZoom)

function go(dir) {
  const next = stepIndex(props.index, props.photos.length, dir)
  if (next !== props.index) emit('update:index', next)
}
function close() { emit('update:modelValue', false) }

function onKey(e) {
  if (e.key === 'Tab') return trap(e)
  const action = viewerKey(e.key)
  if (!action) return
  e.preventDefault()
  e.stopPropagation()
  if (action === 'close') close()
  else go(action === 'next' ? 1 : -1)
}
function trap(e) {
  const list = [...(root.value?.querySelectorAll(FOCUSABLE) ?? [])]
  if (!list.length) { e.preventDefault(); return }
  const at = list.indexOf(document.activeElement)
  e.preventDefault()
  list[nextFocusIndex(at, list.length, e.shiftKey)]?.focus()
}

// Pointers: one finger swipes (or moves a zoomed photo), two pinch; a quick second tap in the same place zooms.
const pointers = new Map()
let start = null      // { x, y, panX, panY }
let pinch = null      // { dist, scale }
let lastTap = { t: 0, x: 0, y: 0 }
const box = () => stage.value?.getBoundingClientRect() ?? { width: 0, height: 0 }
const distance = () => { const [a, b] = [...pointers.values()]; return Math.hypot(a.x - b.x, a.y - b.y) }

function down(e) {
  if (e.target.closest('button')) return
  pointers.set(e.pointerId, { x: e.clientX, y: e.clientY })
  try { stage.value?.setPointerCapture?.(e.pointerId) } catch { /* a pointer already gone */ }
  if (pointers.size === 2) { pinch = { dist: distance(), scale: scale.value }; start = null }
  else if (pointers.size === 1) start = { x: e.clientX, y: e.clientY, panX: pan.x, panY: pan.y }
  dragging.value = true
}
function move(e) {
  if (!pointers.has(e.pointerId)) return
  pointers.set(e.pointerId, { x: e.clientX, y: e.clientY })
  if (pinch && pointers.size === 2) {
    scale.value = clampZoom(pinch.scale * (distance() / (pinch.dist || 1)))
    Object.assign(pan, clampPan(pan.x, pan.y, scale.value, box().width, box().height))
  } else if (start && pointers.size === 1) {
    const dx = e.clientX - start.x
    const dy = e.clientY - start.y
    if (scale.value > 1.01) Object.assign(pan, clampPan(start.panX + dx, start.panY + dy, scale.value, box().width, box().height))
    else pull.value = Math.max(0, dy)
  }
}
function up(e) {
  if (!pointers.has(e.pointerId)) return
  pointers.delete(e.pointerId)
  if (pinch) { if (pointers.size < 2) pinch = null; if (!pointers.size) settle(); return }
  if (start && !pointers.size) {
    const dx = e.clientX - start.x
    const dy = e.clientY - start.y
    if (Math.hypot(dx, dy) < 10) tapped(e)
    else if (scale.value <= 1.01) {
      const action = swipeAction(dx, dy)
      if (action === 'close') { settle(); return close() }
      if (action) go(action === 'next' ? 1 : -1)
    }
  }
  settle()
}
function cancel(e) { pointers.delete(e.pointerId); if (!pointers.size) { pinch = null; settle() } }
function settle() { start = null; dragging.value = false; pull.value = 0; if (scale.value <= 1.01) resetZoom() }
function tapped(e) {
  const now = e.timeStamp
  if (now - lastTap.t < 300 && Math.hypot(e.clientX - lastTap.x, e.clientY - lastTap.y) < 30) {
    scale.value = doubleTapZoom(scale.value)
    pan.x = 0; pan.y = 0
    lastTap = { t: 0, x: 0, y: 0 }
  } else lastTap = { t: now, x: e.clientX, y: e.clientY }
}
function wheel(e) {
  if (!e.ctrlKey) return // a trackpad pinch arrives as a wheel with ctrl held
  scale.value = clampZoom(scale.value * (e.deltaY < 0 ? 1.1 : 0.9))
  Object.assign(pan, clampPan(pan.x, pan.y, scale.value, box().width, box().height))
}

// ---- open and close: focus in, the page behind still, focus back ----
let before = null
let savedOverflow = ''
watch(() => props.modelValue, async (open, was) => {
  if (open && !was) {
    before = document.activeElement instanceof HTMLElement ? document.activeElement : null
    savedOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    resetZoom()
    await nextTick()
    closeBtn.value?.focus({ preventScroll: true })
  } else if (!open && was) restore()
}, { immediate: true })
function restore() {
  document.body.style.overflow = savedOverflow
  const target = props.returnFocus?.() ?? before
  before = null
  void nextTick(() => { if (target?.isConnected) target.focus({ preventScroll: true }) })
}
onBeforeUnmount(() => { if (props.modelValue) restore() })
</script>

<style scoped>
.viewer {
  position: fixed; inset: 0; z-index: 70; background: rgb(var(--pv-photo-scrim)); color: rgb(var(--pv-photo-ink));
  outline: none; touch-action: none; overscroll-behavior: contain;
}
.bar {
  position: absolute; inset: 0 0 auto; z-index: 2; display: flex; align-items: center; justify-content: space-between; gap: 12px;
  padding: calc(env(safe-area-inset-top, 0px) + 10px) 12px 10px;
  background: linear-gradient(to bottom, rgb(var(--pv-photo-scrim) / 0.6), transparent);
}
.count { margin: 0; font-size: 15px; font-weight: 600; }
.round {
  display: inline-flex; width: 44px; height: 44px; flex: none; align-items: center; justify-content: center; border: 0; border-radius: 999px;
  background: rgb(var(--pv-photo-scrim) / 0.55); color: rgb(var(--pv-photo-ink)); cursor: pointer;
}
.round:focus-visible { outline: 2px solid rgb(var(--pv-photo-ink)); outline-offset: 2px; }
.side { position: absolute; top: 50%; z-index: 2; transform: translateY(-50%); }
.side.left { left: 12px; }
.side.right { right: 12px; }
.stage {
  position: absolute; inset: 0; overflow: hidden;
  padding: calc(env(safe-area-inset-top, 0px) + 64px) 0 calc(env(safe-area-inset-bottom, 0px) + 16px);
}
.zoom { position: relative; width: 100%; height: 100%; transition: transform 0.2s ease-out; }
.zoom.live { transition: none; }
.pic {
  position: absolute; max-width: none; object-fit: contain; user-select: none; -webkit-user-drag: none;
  transition: transform 0.2s ease-out, width 0.2s ease-out, height 0.2s ease-out;
}
@media (min-width: 1024px) {
  .stage { padding: 72px 72px 24px; }
}
@media (prefers-reduced-motion: reduce) {
  .zoom, .pic { transition: none; }
}
</style>
