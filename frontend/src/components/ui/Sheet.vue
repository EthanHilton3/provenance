<template>
  <!-- A pull-up sheet: a panel that slides up over the page, in thumb reach. It is a real dialog:
         - focus moves into it when it opens (to the element marked data-autofocus, else the first thing in the content), Tab
           stays inside it, and focus goes back to what opened it when it closes;
         - Escape closes only the top sheet when several are open (a confirm over an edit sheet), and so does a tap outside it
           or a swipe down on its handle (unless `dismissible` is off, which a sheet in the middle of saving turns off);
         - the page behind doesn't scroll, and a screen reader is told it is modal.
       The header is VISUAL_DIRECTION section 5.1's: Cancel at the left, the title centred (`header="bar"`); `header="plain"` is
       Continuity's, the title at the left and a round close button. The `leading` slot replaces Cancel (a Back button for a
       sheet with pages), `trailing` goes at the right (a Save that must stay in reach). `closeWith="escape"` leaves only Escape.
       A swipe-down is only on the handle and header, never the content, so scrolling a long sheet can't close it; and a parent
       that doesn't close it (it asks first: "Discard changes?") sees it spring back.
       From 1024px wide (a laptop) it is a centred dialog instead, at most 560px wide, with no handle and no swipe.
       `variant="panel"` is the Edit sheet: from 1024px a panel at the right edge, full height, beside the page (section 5.2).
       Motion stops under reduced motion (the one rule in style.css, and the transitions here). -->
  <Teleport to="body">
    <Transition name="sheet">
      <div v-if="modelValue" class="sheet-root fixed inset-0 z-50 flex items-end justify-center lg:p-8"
           :class="panelVariant ? 'lg:items-stretch lg:justify-end lg:p-4' : 'lg:items-center'" :data-variant="variant">
        <div class="sheet-scrim absolute inset-0 lg:backdrop-blur-[3px]" aria-hidden="true" @click="outsideTap" />
        <section ref="panel" :role="role" aria-modal="true" :aria-labelledby="titleId" :aria-describedby="description ? descId : undefined"
                 tabindex="-1" class="sheet-panel lit relative flex max-h-[calc(100dvh-2.5rem)] w-full max-w-2xl flex-col rounded-t-sheet outline-none"
                 :class="panelVariant ? 'lg:h-full lg:max-h-none lg:max-w-[480px] lg:rounded-sheet' : 'sheet-dialog lg:max-w-[560px] lg:rounded-sheet'"
                 :style="{ transform: dragY > 0 ? `translateY(${dragY}px)` : undefined, transition: dragging ? 'none' : undefined }"
                 @keydown="onKeydown">
          <div class="shrink-0 touch-none select-none" @pointerdown="dragStart" @pointermove="dragMove" @pointerup="dragEnd" @pointercancel="dragCancel">
            <span class="mx-auto mt-2.5 block h-[5px] w-10 rounded-full bg-raised lg:hidden" aria-hidden="true" />
            <header v-if="header === 'bar'" class="grid min-h-12 grid-cols-[1fr_auto_1fr] items-center gap-2 px-3 pb-1 pt-1 lg:px-4 lg:pt-3">
              <div class="flex items-center justify-start">
                <slot name="leading">
                  <button v-if="canClose" type="button" data-sheet-close class="btn btn-quiet btn-sm" @click="requestClose">{{ closeLabel }}</button>
                </slot>
              </div>
              <h2 :id="titleId" class="m-0 min-w-0 max-w-[60vw] break-words text-center" :class="titleClass ?? 'font-display text-xl font-semibold'">{{ title }}</h2>
              <div class="flex items-center justify-end"><slot name="trailing" /></div>
            </header>
            <header v-else class="flex items-center gap-2 px-4 pb-1 pt-2 lg:px-5 lg:pt-4">
              <slot name="leading" />
              <h2 :id="titleId" class="m-0 min-w-0 flex-1 break-words" :class="titleClass ?? 'font-display text-xl font-semibold'">{{ title }}</h2>
              <slot name="trailing" />
              <button v-if="canClose && showClose" type="button" data-sheet-close aria-label="Close"
                      class="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-chip text-text transition-colors hover:bg-raised" @click="requestClose">
                <Icon name="close" :size="18" :stroke="2.2" />
              </button>
            </header>
          </div>
          <p v-if="description" :id="descId" class="m-0 px-4 pb-2 text-[15px] leading-snug text-muted" :class="header === 'bar' ? 'text-center' : ''">{{ description }}</p>
          <div class="min-h-0 flex-1 space-y-3 overflow-y-auto overscroll-contain px-4 pt-1"
               :class="$slots.footer ? 'pb-3' : 'sheet-pad'">
            <slot />
          </div>
          <footer v-if="$slots.footer" class="sheet-pad shrink-0 px-4 pt-1"><slot name="footer" /></footer>
        </section>
      </div>
    </Transition>
  </Teleport>
</template>

<script>
// Shared by every sheet on the page: the ones that are open, newest last. Escape closes only the top one (a confirm on
// top of a sheet), and the page behind is locked from the first one opening to the last one closing.
const stack = []
let savedOverflow = ''
</script>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { FOCUSABLE, canRestoreFocus, nextFocusIndex, shouldDismiss } from '../../lib/sheet'
import Icon from './Icon.vue'

const props = defineProps({
  modelValue: Boolean,
  title: { type: String, required: true },
  /** A line under the title, read out with it. */
  description: { type: String, default: '' },
  /** alertdialog for a question that needs an answer (ConfirmSheet), dialog for everything else. */
  role: { type: String, default: 'dialog' },
  /** False while something is saving: no Escape, no outside tap, no swipe, no close button. */
  dismissible: { type: Boolean, default: true },
  /** 'escape': only Escape closes it (no close button, outside tap or swipe). */
  closeWith: { type: String, default: 'any' },
  /** The title's look, in place of the serif heading. */
  titleClass: { type: String, default: undefined },
  /** 'bar': Cancel at the left, the title centred (the spec). 'plain': the title at the left and a round close button. */
  header: { type: String, default: 'bar' },
  /** The word on the bar's left button. */
  closeLabel: { type: String, default: 'Cancel' },
  /** Plain header only: false leaves out the round close button (a confirm already has its Cancel). */
  showClose: { type: Boolean, default: true },
  /** Where focus goes when it closes, if not the thing that opened it (an opener that goes away). A function returning an element. */
  returnFocus: { type: Function, default: undefined },
  /** 'sheet' becomes a centred dialog from 1024px; 'panel' becomes a panel at the right edge (Edit). */
  variant: { type: String, default: 'sheet' },
})
const emit = defineEmits(['update:modelValue', 'close'])

const uid = Math.random().toString(36).slice(2, 8)
const titleId = `sheet-title-${uid}`
const descId = `sheet-desc-${uid}`
const panel = ref(null)
const me = Symbol('sheet')
const dragY = ref(0)
const dragging = ref(false)
const panelVariant = computed(() => props.variant === 'panel')
const canClose = computed(() => props.dismissible && props.closeWith === 'any')

function requestClose() {
  if (!props.dismissible) return
  emit('update:modelValue', false)
  emit('close')
}
function outsideTap() {
  if (props.closeWith === 'any') requestClose()
}

// --- Open and close: focus, Escape and the page behind ---

let before = null

function focusables() {
  const root = panel.value
  if (!root) return []
  return [...root.querySelectorAll(FOCUSABLE)].filter((el) => el.offsetParent !== null || el === document.activeElement)
}

function focusFirst() {
  const root = panel.value
  if (!root) return
  // The sheet names its own first choice (data-autofocus); else the first thing in the content, not the close button.
  const chosen = root.querySelector('[data-autofocus]')
    ?? focusables().find((el) => !el.hasAttribute('data-sheet-close'))
  ;(chosen ?? root).focus({ preventScroll: true })
}

function onDocKey(e) {
  if (e.key !== 'Escape' || e.defaultPrevented || stack[stack.length - 1] !== me) return
  if (!props.dismissible) return
  e.preventDefault()
  requestClose()
}

function onKeydown(e) {
  if (e.key !== 'Tab') return
  const list = focusables()
  if (!list.length) { e.preventDefault(); panel.value?.focus(); return }
  const at = list.indexOf(document.activeElement)
  const atEdge = e.shiftKey ? at <= 0 : at === list.length - 1 || at < 0
  if (!atEdge) return // the browser's own order inside the sheet is right
  e.preventDefault()
  list[nextFocusIndex(at, list.length, e.shiftKey)]?.focus()
}

function opened() {
  before = document.activeElement instanceof HTMLElement ? document.activeElement : null
  if (!stack.length) { savedOverflow = document.body.style.overflow; document.body.style.overflow = 'hidden' } // the page behind stays put
  stack.push(me)
  document.addEventListener('keydown', onDocKey)
  dragY.value = 0
  dragging.value = false // a sheet closed mid-drag (Escape) must not reopen still following the pointer
  void nextTick(focusFirst)
}
function closed() {
  dragging.value = false
  const at = stack.indexOf(me)
  if (at >= 0) stack.splice(at, 1)
  if (!stack.length) document.body.style.overflow = savedOverflow
  document.removeEventListener('keydown', onDocKey)
  // Back to what opened it (or what the parent says: an opener that is going away names another), once the page has redrawn, and
  // only if it is still on the page and not inside a sheet that is closing too.
  const target = props.returnFocus?.() ?? before
  before = null
  void nextTick(() => { if (canRestoreFocus(target)) target.focus({ preventScroll: true }) })
}

watch(() => props.modelValue, (open, was) => {
  if (open && !was) opened()
  else if (!open && was) closed()
}, { immediate: true })
// A button that was focused and then disabled (a saving sheet) drops focus to the page; when it is usable again, focus comes back in.
watch(() => props.dismissible, (can) => {
  if (can && props.modelValue && !panel.value?.contains(document.activeElement)) void nextTick(focusFirst)
})
onBeforeUnmount(() => { if (props.modelValue) closed() })

// --- Swipe down on the handle ---

let startY = 0
let startAt = 0

const laptop = () => typeof matchMedia === 'function' && matchMedia('(min-width: 1024px)').matches

function dragStart(e) {
  if (!canClose.value || e.target.closest('button')) return // the buttons keep their own tap
  if (laptop()) return // a dialog or a panel doesn't swipe away
  startY = e.clientY
  startAt = e.timeStamp
  dragging.value = true
  try { e.currentTarget.setPointerCapture?.(e.pointerId) } catch { /* a pointer that is already gone: the drag still works without capture */ }
}
function dragMove(e) {
  if (dragging.value) dragY.value = Math.max(0, e.clientY - startY)
}
async function dragEnd(e) {
  if (!dragging.value) return
  dragging.value = false
  if (shouldDismiss(e.clientY - startY, e.timeStamp - startAt)) {
    dragY.value = panel.value?.offsetHeight ?? window.innerHeight // slides the rest of the way out as it closes
    requestClose()
    // A parent that asks first ("Discard changes?") leaves it open: it comes back rather than hang off the screen.
    await nextTick()
    if (props.modelValue) dragY.value = 0
  } else dragY.value = 0
}
function dragCancel() {
  dragging.value = false
  dragY.value = 0
}
</script>

<style scoped>
.sheet-pad { padding-bottom: max(1.25rem, env(safe-area-inset-bottom)); }
.sheet-scrim { background: var(--pv-scrim); }
.sheet-panel { transition: transform 0.2s ease-out; }
.sheet-enter-active, .sheet-leave-active { transition: opacity 0.25s ease; }
.sheet-enter-from, .sheet-leave-to { opacity: 0; }
.sheet-enter-active .sheet-panel { transition: transform 0.25s ease-out; }
.sheet-leave-active .sheet-panel { transition: transform 0.25s ease-in; }
.sheet-enter-from .sheet-panel, .sheet-leave-to .sheet-panel { transform: translateY(100%); }
/* On a laptop the dialog fades in and rises a few pixels, instead of sliding up the whole screen; a panel slides in from its edge. */
@media (min-width: 1024px) {
  .sheet-dialog { max-height: min(836px, calc(100dvh - 4rem)); }
  .sheet-enter-active .sheet-panel, .sheet-leave-active .sheet-panel { transition: transform 0.2s ease-out; }
  .sheet-enter-from .sheet-panel, .sheet-leave-to .sheet-panel { transform: translateY(12px) scale(0.98); }
  .sheet-root[data-variant='panel'].sheet-enter-from .sheet-panel, .sheet-root[data-variant='panel'].sheet-leave-to .sheet-panel { transform: translateX(32px); }
}
@media (prefers-reduced-motion: reduce) {
  .sheet-panel, .sheet-enter-active, .sheet-leave-active, .sheet-enter-active .sheet-panel, .sheet-leave-active .sheet-panel { transition: none; }
}
</style>
