<template>
  <!-- A thumbnail: 58 px and a square by default (4:3 for a photo's shape), radius 10, a hairline ring over the picture and the
       scheme's thumbnail shadow (VISUAL_DIRECTION section 2.3). With no photo, or one that fails to load, it shows the name in
       Fraunces on a tint made from the scheme's roles (the same name always gets the same tint). The name is nearly always
       printed beside it, so the picture is decorative unless `decorative` is off. `fill` makes it fill its box (a tile).
       `turn` (U3) is the photo's stored turn (0, 90, 180 or 270): it is drawn turned and still fills the square.
       V4c (sections 6.2 and 6.4): it takes the same picture as a Tile (`v-bind="tilePicture(t)"` or `coverPicture(id)`): a thing
       whose main photo has a cutout shows the cutout, framed by its saved numbers, over its tint at 20% with a drop shadow; a
       photo as taken is framed by its own. With no name over it, the cutout's default box is even on every side
       (THUMB_CUTOUT_BOX). A cutout that fails to load falls back to the photo as taken. Item photo strips pass only `src`. -->
  <div class="turn-box shrink-0 overflow-hidden rounded-thumb" :class="[fill ? 'absolute inset-0' : 'relative', { 'bg-field': shows === 'cutout' }]"
       :style="box" :data-tint="tint" :data-thumb="shows">
    <template v-if="shows === 'cutout'">
      <div class="absolute inset-0 opacity-[.2]" :class="TINTS[tint]" aria-hidden="true" />
      <div class="absolute inset-0" :style="framingStyle(cutoutFraming)" data-thumb-cutout>
        <div class="cut-box turn-box absolute" :style="BOX">
          <img :src="cutout" :alt="decorative ? '' : `Photo of ${name}`" loading="lazy" decoding="async" class="absolute object-contain"
               :class="turned ? '' : 'inset-0 h-full w-full'" :style="turned" :data-turn="turn || undefined" @error="cutFailed = true" />
        </div>
      </div>
    </template>
    <div v-else-if="shows === 'photo'" class="absolute inset-0" :style="framingStyle(framing)">
      <div class="turn-box absolute inset-0">
        <img :src="src" :alt="decorative ? '' : `Photo of ${name}`" loading="lazy" decoding="async"
             class="absolute object-cover" :class="turned ? '' : 'inset-0 h-full w-full'" :style="turned" :data-turn="turn || undefined"
             @error="failed = true" />
      </div>
    </div>
    <div v-else class="absolute inset-0 flex items-end p-1" :class="TINTS[tint]">
      <span v-if="fill || size >= 40" class="font-display font-semibold leading-[1.05] text-text/95 [overflow-wrap:anywhere]"
            :style="fill ? undefined : { fontSize: `${nameSize(size)}px` }">{{ name }}</span>
    </div>
    <!-- The ring sits over the picture, so a bright photo still has an edge. -->
    <span class="pointer-events-none absolute inset-0 rounded-[inherit] shadow-[inset_0_0_0_1px_rgb(var(--line)/0.14)]" aria-hidden="true" />
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { THUMB_SIZE, TINT_CLASSES, nameSize, thumbHeight, tintFor } from '../../lib/thumb'
import { coverTurnStyle } from '../../lib/turn'
import { framingStyle, thumbCutoutBoxStyle, tileVersion } from '../../lib/cutouts'

const props = defineProps({
  src: { type: String, default: null },
  name: { type: String, required: true },
  /** Width in px; the height follows the ratio. 58 is the spec's size; 30 is a folded group's. */
  size: { type: Number, default: THUMB_SIZE },
  /** 'square' or '4:3'. */
  ratio: { type: String, default: 'square' },
  decorative: { type: Boolean, default: true },
  /** Fills its box (a tile's picture), with no shadow of its own. */
  fill: Boolean,
  /** The photo's stored turn, clockwise: 0, 90, 180 or 270 (U3). A cutout is drawn with the same turn. */
  turn: { type: Number, default: 0 },
  /** V4c: the main photo's cutout (a signed URL), shown instead of the photo while it loads fine. */
  cutout: { type: String, default: null },
  /** V4c: the cutout's saved framing ({zoom, x, y}); null is the default (inside THUMB_CUTOUT_BOX). */
  cutoutFraming: { type: Object, default: null },
  /** V4c: the photo-as-taken's saved framing ({zoom, x, y}); null is the default (cover). */
  framing: { type: Object, default: null },
})
const turned = computed(() => coverTurnStyle(props.turn))

const tint = computed(() => tintFor(props.name))
const box = computed(() => (props.fill ? {} : {
  width: `${props.size}px`, height: `${thumbHeight(props.size, props.ratio)}px`, boxShadow: 'var(--pv-shadow-thumb)',
}))

const TINTS = TINT_CLASSES
const BOX = thumbCutoutBoxStyle()

const failed = ref(false)
watch(() => props.src, () => { failed.value = false })
const cutFailed = ref(false)
watch(() => props.cutout, () => { cutFailed.value = false })
// Which version shows: the cutout, else the photo as taken, else the tint with the name (as a Tile decides).
const shows = computed(() => tileVersion({ src: props.src, cutout: props.cutout, cutoutFailed: cutFailed.value, photoFailed: failed.value }))
</script>

<style scoped>
/* V4c: a cutout's shadow follows the object's own edge, as on a tile (section 6.2), scaled down for the smaller picture. */
.cut-box { filter: drop-shadow(0 3px 4px rgb(var(--pv-photo-scrim) / 0.35)); }
</style>
