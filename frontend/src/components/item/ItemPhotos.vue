<template>
  <!-- The item page's photos (VISUAL_DIRECTION section 7, the item page parts 1 and 2).
       1. The frame (3b): radius 22, `card`, a hairline and a soft shadow; inside, 280 px high on a phone and 470 on a laptop,
          a blurred copy of the photo far behind it (inset -20%, blur 48, saturate 1.3, at .55), the field colour washed over
          it, and the photo itself, contained in 84% by 88%, with a drop shadow. A tag at the top left ("Main photo · 1 of 2"),
          and two round buttons at the bottom right: Turn (a quarter clockwise per tap, 200 ms, this view only; the page
          forgets it on leaving) and Full screen. Tapping the photo opens full screen too.
       2. The thumbnails, 58 px, the shown one ringed in the accent, then a dashed add-photo slot. With another than the main
          one shown, Make main.
       Each photo shows its stored turn (photos.turn); the view's own turn adds to it here and in full screen only. -->
  <section class="grid gap-3" aria-label="Photos" data-item-photos>
    <div class="frame" data-frame>
      <div class="area" :class="{ empty: !shown }">
        <template v-if="shown?.url">
          <div class="blur turn-box" aria-hidden="true">
            <img :key="`b${shown.id}`" :src="shown.url" alt="" class="absolute object-cover" :style="turnStyle(deg)" />
          </div>
          <div class="wash" aria-hidden="true" />
          <button ref="photoBtn" type="button" class="photo-btn" :aria-label="`Open full screen: ${tag}`" data-frame-photo @click="openFull($event)">
            <span class="photo-box turn-box">
              <img :key="shown.id" :src="shown.url" :alt="cutShown ? '' : `Photo of ${name}`" class="pic cut-layer"
                   :class="{ faded: cutShown, instant: noFade.has(shown.id) }" :style="turnStyle(deg)" data-frame-img :data-turn="deg" />
              <!-- V4a (section 6.4): once its cutout is made the photo cross-fades to it (250 ms), turned the same way. -->
              <img v-if="showsCutout(shown)" :key="`c${shown.id}`" :src="shown.cutout_url" :alt="cutShown ? `Photo of ${name}, cut out` : ''"
                   class="pic cut-layer" :class="{ faded: !cutShown, instant: noFade.has(shown.id) }" :style="turnStyle(deg)"
                   data-frame-cutout @load="cutLoaded[shown.id] = true" @error="cutLoaded[shown.id] = false" />
            </span>
          </button>
          <span class="photo-tag frame-tag" data-frame-tag>{{ tag }}</span>
          <div class="buttons">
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

    <div class="flex flex-wrap items-center gap-2.5">
      <ul class="m-0 flex list-none flex-wrap gap-2.5 p-0" aria-label="Choose a photo">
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
      <Button v-if="index > 0 && shown" variant="soft" size="sm" :busy="makingMain" data-make-main @click="emit('make-main', shown.id)">Make main</Button>
    </div>
  </section>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import Button from '../ui/Button.vue'
import Icon from '../ui/Icon.vue'
import Thumb from '../ui/Thumb.vue'
import { failedSays, showsCutout, thumbMark } from '../../lib/cutouts'
import { frameTag } from '../../lib/itemPage'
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

const photoBtn = ref(null)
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
const cutShown = computed(() => Boolean(shown.value && showsCutout(shown.value) && cutLoaded[shown.value.id]))
const markWords = (p) => ({ working: ', being cut out', waiting: ', waiting to be cut out' }[thumbMark(p)] || '')
const tag = computed(() => frameTag(props.index, props.photos.length))
const deg = computed(() => (shown.value ? (shown.value.turn || 0) + (props.viewTurns[shown.value.id] || 0) : 0))

function openFull(e) { emit('full', e.currentTarget) }
function pick(e) {
  const files = [...(e.target.files || [])]
  e.target.value = '' // the same file again still fires
  if (files.length) emit('files', files)
}
defineExpose({ focusPhoto: () => photoBtn.value?.focus({ preventScroll: true }) })
</script>

<style scoped>
.frame {
  border-radius: 22px; background: rgb(var(--card)); border: 1px solid rgb(var(--line) / var(--pv-hairline-a));
  box-shadow: 0 10px 28px rgb(var(--pv-photo-scrim) / 0.18); overflow: hidden;
}
.area { position: relative; height: 280px; isolation: isolate; overflow: hidden; }
@media (min-width: 1024px) { .area { height: 470px; } }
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
  position: absolute; left: 12px; top: 12px; display: inline-flex; height: 24px; max-width: calc(100% - 24px); align-items: center;
  border-radius: 999px; padding: 0 10px; font-size: 11px; font-weight: 600; pointer-events: none;
}
.photo-tag { background: rgb(var(--pv-photo-scrim) / 0.55); color: rgb(var(--pv-photo-ink)); }
.buttons { position: absolute; right: 8px; bottom: 8px; display: flex; gap: 4px; }
.round {
  display: inline-flex; width: 44px; height: 44px; align-items: center; justify-content: center; border: 0; border-radius: 999px;
  background: rgb(var(--pv-photo-scrim) / 0.55); color: rgb(var(--pv-photo-ink)); cursor: pointer;
}
.round:focus-visible { outline: 2px solid rgb(var(--pv-photo-ink)); outline-offset: 2px; }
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
@media (prefers-reduced-motion: reduce) { .pic, .pic.cut-layer, .add-slot, .cut-fill { transition: none; } .thumb-btn.working { animation: none; } }
</style>
