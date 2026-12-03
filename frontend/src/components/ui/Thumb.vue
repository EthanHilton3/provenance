<template>
  <!-- A thumbnail: 58 px and a square by default (4:3 for a photo's shape), radius 10, a hairline ring over the picture and the
       scheme's thumbnail shadow (VISUAL_DIRECTION section 2.3). With no photo, or one that fails to load, it shows the name in
       Fraunces on a tint made from the scheme's roles (the same name always gets the same tint). The name is nearly always
       printed beside it, so the picture is decorative unless `decorative` is off. `fill` makes it fill its box (a tile). -->
  <div class="relative shrink-0 overflow-hidden rounded-thumb" :class="fill ? 'absolute inset-0' : ''" :style="box" :data-tint="tint">
    <img v-if="src && !failed" :src="src" :alt="decorative ? '' : `Photo of ${name}`" loading="lazy" decoding="async"
         class="absolute inset-0 h-full w-full object-cover" @error="failed = true" />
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
import { THUMB_SIZE, nameSize, thumbHeight, tintFor } from '../../lib/thumb'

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
})

const tint = computed(() => tintFor(props.name))
const box = computed(() => (props.fill ? {} : {
  width: `${props.size}px`, height: `${thumbHeight(props.size, props.ratio)}px`, boxShadow: 'var(--pv-shadow-thumb)',
}))

// Six tints, each from roles, so they change with the scheme. Written out so Tailwind sees every class. Order matters: tintFor picks by index.
const TINTS = [
  'bg-gradient-to-br from-raised to-field',
  'bg-gradient-to-br from-mark-body to-field',
  'bg-gradient-to-br from-chip to-mark-body',
  'bg-gradient-to-br from-accent-deep/35 to-field',
  'bg-gradient-to-br from-good/20 to-field',
  'bg-gradient-to-br from-warn/25 to-field',
]

const failed = ref(false)
watch(() => props.src, () => { failed.value = false })
</script>
