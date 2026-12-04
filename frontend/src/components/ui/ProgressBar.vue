<template>
  <!-- How far along something is: the bar fills from empty when it appears, and when the value changes it fills from where it
       was to the new one. The motion is a CSS transition, so reduced motion stops it and the bar simply shows its value.
       8px tall. The label names it for a screen reader; `valueText` says it in words
       ("2 of 5 photos"). -->
  <div class="bar" :class="{ glow }" role="progressbar" :aria-label="label" :aria-valuenow="shown" aria-valuemin="0"
       :aria-valuemax="max" :aria-valuetext="valueText">
    <span class="bar-fill" :class="{ muted: tone === 'muted', first }" :style="{ width: `${percent(drawn, 0, max)}%` }" />
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { motionWanted, percent } from '../../lib/motion'

const props = defineProps({
  value: { type: Number, required: true },
  max: { type: Number, default: 100 },
  label: { type: String, required: true },
  valueText: { type: String, default: undefined },
  /** A soft light around the bar, for something that has just finished. */
  glow: Boolean,
  /** muted is grey: set aside. */
  tone: { type: String, default: 'accent' }, // accent or muted
})

// Kept inside 0 to max, so the width and what a screen reader hears agree. Not a number reads as nothing yet.
const shown = computed(() => (Number.isFinite(props.value) ? Math.min(props.max, Math.max(0, props.value)) : 0))

// What is drawn starts empty and takes the value a frame later, so the transition has somewhere to come from. A screen
// reader gets the value itself from the first moment.
const fills = motionWanted() && typeof requestAnimationFrame === 'function'
const drawn = ref(fills ? 0 : shown.value)
let frame = 0
onMounted(() => {
  if (fills) frame = requestAnimationFrame(() => { frame = requestAnimationFrame(() => { drawn.value = shown.value }) })
})
// The 600 ms fill is for the first fill from empty; a later change is a quick 150 ms (03 section 1.7).
const first = ref(true)
watch(shown, (v) => { first.value = false; drawn.value = v })
onBeforeUnmount(() => { if (frame) cancelAnimationFrame(frame) })
</script>

<style scoped>
/* The track, 8px, clipped to its rounded ends. */
.bar { height: 8px; overflow: hidden; border-radius: 999px; background: rgb(var(--line) / 0.1); transition: box-shadow 0.4s ease-out; }
/* On the track, not the fill: the track clips to its rounded ends, so a shadow cast by the fill would never show. */
.bar.glow { box-shadow: 0 0 12px rgb(var(--accent) / 0.6); }
.bar > .bar-fill { display: block; height: 100%; border-radius: 999px; background: rgb(var(--accent)); transition: width 0.15s ease-out; }
.bar > .bar-fill.first { transition-duration: 0.6s; }
.bar > .bar-fill.muted { background: rgb(var(--faint)); }
</style>
