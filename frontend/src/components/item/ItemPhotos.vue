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
              <img :key="shown.id" :src="shown.url" :alt="`Photo of ${name}`" class="pic" :style="turnStyle(deg)" data-frame-img :data-turn="deg" />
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

    <div class="flex flex-wrap items-center gap-2.5">
      <ul class="m-0 flex list-none flex-wrap gap-2.5 p-0" aria-label="Choose a photo">
        <li v-for="(p, i) in photos" :key="p.id">
          <button type="button" class="thumb-btn" :class="{ on: i === index }" :aria-pressed="i === index"
                  :aria-label="i === 0 ? `Main photo, 1 of ${photos.length}` : `Photo ${i + 1} of ${photos.length}`"
                  :data-photo-id="p.id" @click="emit('update:index', i)">
            <Thumb :src="p.url" :turn="p.turn || 0" :name="name" />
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
import { computed, ref } from 'vue'
import Button from '../ui/Button.vue'
import Icon from '../ui/Icon.vue'
import Thumb from '../ui/Thumb.vue'
import { frameTag } from '../../lib/itemPage'
import { turnStyle } from '../../lib/turn'

const props = defineProps({
  /** The item's name, for the photos' words and the no-photo tint. */
  name: { type: String, required: true },
  /** {id, url, turn}, the main one first. */
  photos: { type: Array, required: true },
  /** Which one the frame shows (v-model:index). */
  index: { type: Number, default: 0 },
  /** The view's own turn of each photo, in degrees, on top of the stored one. */
  viewTurns: { type: Object, default: () => ({}) },
  uploading: Boolean,
  makingMain: Boolean,
})
const emit = defineEmits(['update:index', 'turn', 'full', 'make-main', 'files'])

const photoBtn = ref(null)
const shown = computed(() => props.photos[props.index] ?? props.photos[0] ?? null)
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
@media (prefers-reduced-motion: reduce) { .pic, .add-slot { transition: none; } }
</style>
