<template>
  <!-- The item page's photos (VISUAL_DIRECTION section 7, the item page parts 1 and 2).
       1. The frame (3b): radius 22, `card`, a hairline and a soft shadow; inside, 280 px high on a phone and 470 on a laptop,
          EVERY photo as a slide (V4b): a blurred copy of the photo far behind it (inset -20%, blur 48, saturate 1.3, at .55), the
          field colour washed over it, and the photo itself, contained in 84% by 88%, with a drop shadow. On a phone you swipe
          sideways (scroll snap); on a laptop two round arrow buttons at mid-height and the arrow keys. A tag at the top left
          ("Main photo · 1 of 8", "Photo 3 of 8"), and on a photo with a cutout the Cut out · As taken switch at the top right
          (for this view only, like Turn). Two round buttons at the bottom right: Turn (a quarter clockwise per tap, 200 ms, this
          view only; the page forgets it on leaving) and Full screen. Tapping the photo opens full screen too.
          Under the frame, dots (6 px, one per photo, the shown one accent and a touch larger, wrapping), then the cutout progress line.
       2. The thumbnails, 58 px, in a row that scrolls sideways and keeps the shown one in view, the shown one ringed in the
          accent, then a dashed add-photo slot. Tapping one slides the frame to it. With another than the main one shown, Make main.
       Each photo shows its stored turn (photos.turn); the view's own turn adds to it here and in full screen only. -->
  <section class="photos" aria-label="Photos" data-item-photos>
    <div class="frame" data-frame data-grow-target="item">
      <div class="area" :class="{ empty: !shown }">
        <template v-if="shown">
          <div ref="scroller" class="slides" data-slides @scroll.passive="onScroll">
            <div v-for="(p, i) in photos" :key="p.id" class="slide" role="group" aria-roledescription="slide"
                 :aria-label="frameTag(i, photos.length)" :data-slide="p.id">
              <template v-if="p.url">
                <div v-if="slideNear(i, index)" class="blur turn-box" aria-hidden="true">
                  <img :src="p.url" alt="" class="absolute object-cover" :style="turnStyle(degOf(p))" />
                </div>
                <div class="wash" aria-hidden="true" />
                <button type="button" class="photo-btn" :tabindex="i === index ? 0 : -1" :data-current="i === index ? '' : undefined"
                        :aria-label="`Open full screen: ${frameTag(i, photos.length)}`" data-frame-photo @click="openFull($event)">
                  <span class="photo-box turn-box">
                    <img :src="p.url" :alt="cutShown(p) ? '' : `Photo of ${name}`" class="pic cut-layer" :loading="slideNear(i, index) ? undefined : 'lazy'"
                         :class="{ faded: cutShown(p), instant: noFade.has(p.id) }" :style="turnStyle(degOf(p))" data-frame-img :data-turn="degOf(p)" />
                    <!-- V4a (section 6.4): once its cutout is made the photo cross-fades to it (250 ms), turned the same way. -->
                    <img v-if="showsCutout(p) && slideNear(i, index)" :src="p.cutout_url" :alt="cutShown(p) ? `Photo of ${name}, cut out` : ''"
                         class="pic cut-layer" :class="{ faded: !cutShown(p), instant: noFade.has(p.id) }" :style="turnStyle(degOf(p))"
                         data-frame-cutout @load="cutLoaded[p.id] = true" @error="cutLoaded[p.id] = false" />
                  </span>
                </button>
              </template>
              <Thumb v-else :name="name" :src="null" fill />
            </div>
          </div>
          <span class="photo-tag frame-tag" data-frame-tag>{{ tag }}</span>
          <!-- V4b: Cut out · As taken, on a photo with a cutout; this view only. -->
          <div v-if="version" class="view-switch" role="radiogroup" aria-label="Show this photo" data-view-switch>
            <button v-for="o in VIEW_SWITCH" :key="o.value" type="button" role="radio" :aria-checked="version === o.value"
                    :class="{ on: version === o.value }" :data-value="o.value" @click="chooseVersion(o.value)">{{ o.label }}</button>
          </div>
          <button v-if="photos.length > 1" type="button" class="round arrow prev" :disabled="!arrows.prev" aria-label="Previous photo" data-frame-prev
                  @click="step(-1)"><Icon name="chevron-left" :size="22" :stroke="2" /></button>
          <button v-if="photos.length > 1" type="button" class="round arrow next" :disabled="!arrows.next" aria-label="Next photo" data-frame-next
                  @click="step(1)"><Icon name="chevron-right" :size="22" :stroke="2" /></button>
          <div v-if="shown.url" class="buttons">
            <button type="button" class="round" :aria-label="`Turn this photo a quarter clockwise, for this view`" data-frame-turn @click="emit('turn', shown.id)">
              <Icon name="turn" :size="20" />
            </button>
            <button type="button" class="round" aria-label="Full screen" data-frame-full @click="openFull($event)">
              <Icon name="expand" :size="20" />
            </button>
          </div>
        </template>
        <Thumb v-else :name="name" :src="null" fill />
      </div>
    </div>

    <!-- V4b: the dots, one per photo (the tag says which); they only show where you are. -->
    <div v-if="dots.length" class="dots" aria-hidden="true" data-dots>
      <span v-for="d in dots" :key="d.index" class="dot" :class="{ on: d.current }" :data-dot="d.index" />
    </div>

    <!-- V4a (section 6.4): the cutout progress line, while any photo waits or is being cut out; a failed one says so,
         with Try again. -->
    <div v-if="progress" class="grid gap-2" data-cutout-progress>
      <template v-if="progress.text">
        <div class="cut-bar" role="progressbar" :aria-valuenow="progress.done" aria-valuemin="0" :aria-valuemax="progress.total"
             :aria-valuetext="progress.text" aria-label="Cutouts">
          <div class="cut-fill" :style="{ width: `${Math.round(progress.fraction * 100)}%` }" />
        </div>
        <p class="m-0 text-[13px] leading-snug text-muted tabular-nums" aria-live="polite" data-cutout-line>{{ progress.text }}</p>
      </template>
      <div v-if="progress.failed.length" class="flex flex-wrap items-center gap-2" data-cutout-failed>
        <p class="m-0 text-[13px] leading-snug text-muted">{{ failedSays(progress.failed.length) }}</p>
        <Button variant="soft" size="sm" :busy="retrying" data-cutout-retry @click="emit('retry', progress.failed)">Try again</Button>
      </div>
    </div>

    <div class="flex min-w-0 items-center gap-2.5">
      <ul ref="row" class="thumbs m-0 min-w-0 list-none p-0" aria-label="Choose a photo" data-thumb-row>
        <li v-for="(p, i) in photos" :key="p.id">
          <button type="button" class="thumb-btn" :class="[{ on: i === index }, thumbMark(p)]" :aria-pressed="i === index"
                  :aria-label="`${i === 0 ? `Main photo, 1 of ${photos.length}` : `Photo ${i + 1} of ${photos.length}`}${markWords(p)}`"
                  :data-photo-id="p.id" :data-cut-mark="thumbMark(p) || undefined" @click="emit('update:index', i)">
            <Thumb :src="p.url" :turn="p.turn || 0" :name="name" />
            <span v-if="thumbMark(p) === 'waiting'" class="wait-dot" aria-hidden="true" />
          </button>
        </li>
        <li>
          <label class="add-slot" :class="{ busy: uploading }" data-add-photo>
            <Icon name="plus" :size="22" :stroke="2" />
            <span class="sr-only">Add photos</span>
            <input class="sr-only" type="file" accept="image/*" multiple :disabled="uploading" @change="pick" />
          </label>
        </li>
      </ul>
      <Button v-if="index > 0 && shown" variant="soft" size="sm" class="shrink-0" :busy="makingMain" data-make-main @click="emit('make-main', shown.id)">Make main</Button>
    </div>
  </section>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import Button from '../ui/Button.vue'
import Icon from '../ui/Icon.vue'
import Thumb from '../ui/Thumb.vue'
import { failedSays, showsCutout, thumbMark } from '../../lib/cutouts'
import { frameTag, stepIndex } from '../../lib/itemPage'
import { motionWanted } from '../../lib/motion'
import {
  VIEW_SWITCH, arrowKey, arrowState, dotsFor, keepInView, keysMove, slideIndexAt, slideLeft, slideNear, slideVersion,
} from '../../lib/slides'
import { turnStyle } from '../../lib/turn'

const props = defineProps({
  /** The item's name, for the photos' words and the no-photo tint. */
  name: { type: String, required: true },
  /** {id, url, turn, cutout_wanted, cutout_status, cutout_url}, the main one first. */
  photos: { type: Array, required: true },
  /** Which one the frame shows (v-model:index). */
  index: { type: Number, default: 0 },
  /** The view's own turn of each photo, in degrees, on top of the stored one. */
  viewTurns: { type: Object, default: () => ({}) },
  uploading: Boolean,
  makingMain: Boolean,
  /** V4a: the cutout progress line (lib/cutouts.js cutoutProgress), or null. */
  progress: { type: Object, default: null },
  retrying: Boolean,
})
const emit = defineEmits(['update:index', 'turn', 'full', 'make-main', 'files', 'retry'])

const scroller = ref(null)
const row = ref(null)
const shown = computed(() => props.photos[props.index] ?? props.photos[0] ?? null)

// V4a: the frame shows a photo's cutout once it has loaded, cross-fading from the photo. A cutout already made when the
// page first saw it shows without the fade (only an arrival is marked).
const cutLoaded = reactive({})
const noFade = reactive(new Set())
let firstSeen = false
watch(() => props.photos, (list) => {
  if (firstSeen || !list.length) return
  firstSeen = true
  for (const p of list) if (showsCutout(p)) noFade.add(p.id)
}, { immediate: true })

// V4b: Cut out · As taken, for this view only (forgotten on leaving the page, like Turn): the photos put on As taken.
const asTaken = reactive(new Set())
const version = computed(() => (shown.value ? slideVersion(shown.value, asTaken) : null))
const cutShown = (p) => Boolean(showsCutout(p) && cutLoaded[p.id] && slideVersion(p, asTaken) === 'cut')
function chooseVersion(v) {
  if (!shown.value) return
  if (v === 'taken') asTaken.add(shown.value.id)
  else asTaken.delete(shown.value.id)
}

const markWords = (p) => ({ working: ', being cut out', waiting: ', waiting to be cut out' }[thumbMark(p)] || '')
const tag = computed(() => frameTag(props.index, props.photos.length))
const deg = computed(() => (shown.value ? (shown.value.turn || 0) + (props.viewTurns[shown.value.id] || 0) : 0))
const degOf = (p) => (p.turn || 0) + (props.viewTurns[p.id] || 0)
const arrows = computed(() => arrowState(props.index, props.photos.length))
const dots = computed(() => dotsFor(props.photos.length, props.index))

function openFull(e) { emit('full', e.currentTarget) }
function step(dir) { emit('update:index', stepIndex(props.index, props.photos.length, dir)) }
function pick(e) {
  const files = [...(e.target.files || [])]
  e.target.value = '' // the same file again still fires
  if (files.length) emit('files', files)
}

// ---- The slides: a sideways scroll with snapping. A swipe sets the index; a change of index (a thumbnail, an arrow, a key,
// Make main) slides the frame there. While it slides on its own, the scroll isn't read back as a swipe.
let lockTo = null
let lockTimer = null
function onScroll() {
  const el = scroller.value
  if (!el) return
  if (lastWidth && el.clientWidth !== lastWidth) { onSlidesResize(); return } // fix 5: a re-snap after a width change isn't a swipe
  const i = slideIndexAt(el.scrollLeft, el.clientWidth, props.photos.length)
  if (lockTo !== null) {
    if (i === lockTo) { lockTo = null; clearTimeout(lockTimer) }
    return
  }
  if (i !== props.index) emit('update:index', i)
}
function goTo(i, smooth = true) {
  const el = scroller.value
  if (!el || !el.clientWidth) return
  const left = slideLeft(i, el.clientWidth)
  if (Math.abs(el.scrollLeft - left) < 1) return
  lockTo = i
  clearTimeout(lockTimer)
  lockTimer = setTimeout(() => { lockTo = null }, 800)
  el.scrollTo({ left, behavior: smooth && motionWanted() ? 'smooth' : 'auto' })
}
// The thumbnail row follows the shown photo.
function followThumb(smooth = true) {
  const el = row.value
  const li = el?.querySelector(`[data-photo-id="${shown.value?.id}"]`)?.closest('li')
  if (!el || !li) return
  const to = keepInView(el.scrollLeft, el.clientWidth, li.offsetLeft, li.offsetWidth, 8)
  if (to !== el.scrollLeft) el.scrollTo({ left: to, behavior: smooth && motionWanted() ? 'smooth' : 'auto' })
}
watch(() => props.index, async (i) => {
  await nextTick()
  goTo(i)
  followThumb()
})
watch(() => props.photos.length, async () => {
  await nextTick()
  goTo(props.index, false)
  followThumb(false)
})
const onResize = () => goTo(props.index, false)
// V4 check, fix 5: when the slides' own width changes (a sheet opening hides the page's scrollbar, a turn of the phone),
// the scroll is put back on the shown photo at once, and the scroll that causes is not read as a swipe.
let lastWidth = 0
let sizeWatch = null
function onSlidesResize() {
  const w = scroller.value?.clientWidth ?? 0
  if (!w || w === lastWidth) return
  const had = lastWidth
  lastWidth = w
  if (had) goTo(props.index, false)
}
// The slides come and go with the photos (none yet, then one added): watch whichever is there.
watch(scroller, (el) => {
  sizeWatch?.disconnect()
  sizeWatch = null
  lastWidth = el?.clientWidth ?? 0
  if (el && typeof ResizeObserver === 'function') { sizeWatch = new ResizeObserver(onSlidesResize); sizeWatch.observe(el) }
})

// ---- The arrow keys move the slides, unless something else is using them (typing, a switch, a dialog).
function onKey(e) {
  const t = e.target
  const typing = Boolean(t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.closest?.('[role="radiogroup"],[role="slider"],[role="menu"]')))
  const dialogOpen = Boolean(document.querySelector('[role="dialog"],[role="alertdialog"]'))
  if (!keysMove({ key: e.key, ctrl: e.ctrlKey, meta: e.metaKey, alt: e.altKey, typing, dialogOpen, count: props.photos.length })) return
  e.preventDefault()
  step(arrowKey(e.key))
}
onMounted(async () => {
  document.addEventListener('keydown', onKey)
  window.addEventListener('resize', onResize)
  await nextTick()
  goTo(props.index, false)
  followThumb(false)
})
onBeforeUnmount(() => {
  sizeWatch?.disconnect()
  document.removeEventListener('keydown', onKey)
  window.removeEventListener('resize', onResize)
  clearTimeout(lockTimer)
})
defineExpose({ focusPhoto: () => scroller.value?.querySelector('[data-current]')?.focus({ preventScroll: true }) })
</script>

<style scoped>
.frame {
  border-radius: 22px; background: rgb(var(--card)); border: 1px solid rgb(var(--line) / var(--pv-hairline-a));
  box-shadow: 0 10px 28px rgb(var(--pv-photo-scrim) / 0.18); overflow: hidden;
}
.photos { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; min-width: 0; }
.area { position: relative; height: 280px; isolation: isolate; overflow: hidden; }
@media (min-width: 1024px) { .area { height: 470px; } }
/* V4b: the slides, side by side; a swipe snaps to the next one. Hidden scrollbar: the dots and the tag say where you are. */
.slides { position: absolute; inset: 0; display: flex; overflow-x: auto; overflow-y: hidden; scroll-snap-type: x mandatory; scrollbar-width: none; overscroll-behavior-x: contain; }
.slides::-webkit-scrollbar { display: none; }
.slide { position: relative; flex: 0 0 100%; height: 100%; overflow: hidden; isolation: isolate; scroll-snap-align: start; scroll-snap-stop: always; }
.blur { position: absolute; inset: -20%; filter: blur(48px) saturate(1.3); opacity: 0.55; }
.wash { position: absolute; inset: 0; background: linear-gradient(to bottom, rgb(var(--field) / 0.1), rgb(var(--field) / 0.55)); }
.photo-btn { position: absolute; inset: 0; display: block; padding: 0; border: 0; background: none; cursor: zoom-in; }
.photo-btn:focus-visible { outline: 2px solid rgb(var(--accent)); outline-offset: -4px; border-radius: 20px; }
/* At most 84% wide and 88% high: the photo is contained in this box, and its drop shadow follows the photo's own edge. */
.photo-box { position: absolute; left: 8%; top: 6%; width: 84%; height: 88%; filter: drop-shadow(0 10px 14px rgb(var(--pv-photo-scrim) / 0.35)); }
.pic { position: absolute; max-width: none; object-fit: contain; transition: transform 0.2s ease-out, width 0.2s ease-out, height 0.2s ease-out; }
/* V4a: the photo and its cutout, one over the other; the arrival cross-fades (250 ms). */
.pic.cut-layer { transition: transform 0.2s ease-out, width 0.2s ease-out, height 0.2s ease-out, opacity 0.25s ease-out; }
.pic.cut-layer.instant { transition: transform 0.2s ease-out, width 0.2s ease-out, height 0.2s ease-out; }
.pic.faded { opacity: 0; }
/* V4b: Cut out · As taken, top right: two 28 px segments, white on the photo scrim at 55%. */
.view-switch {
  position: absolute; right: 12px; top: 12px; z-index: 2; display: inline-flex; padding: 2px; border-radius: 999px;
  background: rgb(var(--pv-photo-scrim) / 0.55); color: rgb(var(--pv-photo-ink));
}
.view-switch button {
  position: relative; height: 28px; padding: 0 10px; border: 0; border-radius: 999px; background: none; color: inherit;
  font-size: 12px; font-weight: 500; cursor: pointer; transition: background-color 0.15s ease-out;
}
.view-switch button::after { content: ''; position: absolute; inset: -8px -2px; }
.view-switch button.on { background: rgb(var(--pv-photo-ink) / 0.28); font-weight: 600; }
.view-switch button:focus-visible { outline: 2px solid rgb(var(--pv-photo-ink)); outline-offset: 1px; }
/* V4b: the arrows, a laptop's (a phone swipes): round, 44 px, mid-height, faded to 30% at the first and last photo. */
.round.arrow { display: none; position: absolute; top: 50%; z-index: 2; margin-top: -22px; }
.arrow.prev { left: 10px; }
.arrow.next { right: 10px; }
.arrow:disabled { opacity: 0.3; cursor: default; }
@media (min-width: 1024px) { .round.arrow { display: inline-flex; } }
/* V4b: the dots, 6 px, one per photo, wrapping; the shown one accent and a touch larger. */
.dots { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; min-height: 8px; align-items: center; }
.dot { width: 6px; height: 6px; border-radius: 999px; background: rgb(var(--text) / 0.25); transition: transform 0.15s ease-out, background-color 0.15s ease-out; }
.dot.on { background: rgb(var(--accent)); transform: scale(1.4); }
/* The progress line: 4 px, accent on chip. */
.cut-bar { height: 4px; border-radius: 999px; background: rgb(var(--chip)); overflow: hidden; }
.cut-fill { height: 100%; border-radius: 999px; background: rgb(var(--accent)); transition: width 0.25s ease-out; }
/* A thumbnail being cut out pulses (opacity 1 to .6, 1.2 s); a waiting one carries a small faint dot. */
.thumb-btn { position: relative; }
.thumb-btn.working { animation: pv-cut-pulse 1.2s ease-in-out infinite alternate; }
@keyframes pv-cut-pulse { from { opacity: 1; } to { opacity: 0.6; } }
.wait-dot {
  position: absolute; right: 4px; bottom: 4px; width: 8px; height: 8px; border-radius: 999px;
  background: rgb(var(--faint)); box-shadow: 0 0 0 2px rgb(var(--ground));
}
.frame-tag {
  position: absolute; left: 12px; top: 12px; z-index: 2; display: inline-flex; height: 24px; max-width: calc(100% - 24px); align-items: center;
  border-radius: 999px; padding: 0 10px; font-size: 11px; font-weight: 600; pointer-events: none;
}
.photo-tag { background: rgb(var(--pv-photo-scrim) / 0.55); color: rgb(var(--pv-photo-ink)); }
.buttons { position: absolute; right: 8px; bottom: 8px; z-index: 2; display: flex; gap: 4px; }
.round {
  display: inline-flex; width: 44px; height: 44px; align-items: center; justify-content: center; border: 0; border-radius: 999px;
  background: rgb(var(--pv-photo-scrim) / 0.55); color: rgb(var(--pv-photo-ink)); cursor: pointer;
}
.round:focus-visible { outline: 2px solid rgb(var(--pv-photo-ink)); outline-offset: 2px; }
/* V4b: the thumbnails scroll sideways (and keep the shown one in view); room round them for the ring. */
/* V4 check, fix 3: positioned, so the add slot's hidden file input (absolute) stays inside the row's scroll box instead of
   widening the page on a phone; no scrollbar (a swipe, the wheel and the keys still scroll it; the ring says which is shown). */
.thumbs { position: relative; display: flex; flex: 1; gap: 10px; overflow-x: auto; padding: 6px; margin: -6px; scrollbar-width: none; }
.thumbs::-webkit-scrollbar { display: none; }
.add-slot { position: relative; }
.thumbs > li { flex: none; }
.thumb-btn { display: block; padding: 0; border: 0; background: none; border-radius: 10px; cursor: pointer; }
.thumb-btn.on { box-shadow: 0 0 0 2px rgb(var(--ground)), 0 0 0 4px rgb(var(--accent)); }
.thumb-btn:focus-visible { outline: 2px solid rgb(var(--accent)); outline-offset: 4px; }
.add-slot {
  display: flex; width: 58px; height: 58px; align-items: center; justify-content: center; border-radius: 10px; cursor: pointer;
  border: 1.5px dashed rgb(var(--faint) / 0.7); color: rgb(var(--muted)); transition: background-color 0.15s;
}
.add-slot:hover { background: rgb(var(--field)); }
.add-slot:focus-within { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
.add-slot.busy { opacity: 0.5; cursor: progress; }
@media (prefers-reduced-motion: reduce) { .pic, .pic.cut-layer, .add-slot, .cut-fill, .dot, .view-switch button { transition: none; } .thumb-btn.working { animation: none; } }
</style>
