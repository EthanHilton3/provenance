<template>
  <!-- A range from 0% to 100% with two handles: Sets' "Done" (docs/VISUAL_DIRECTION.md section 7 "Sets"). Two real range
       inputs on one track, so each handle works with a finger, a mouse and the arrow keys; the handles never cross. The
       chosen part of the track is accent. Where the handles meet, the one that can still move is on top (topHandle).
       `ticks` (added 2026-12-04) marks those points on the track and labels them under it ("0%", "25%", ...); the handles
       still stop anywhere, not only on a tick. -->
  <div class="grid gap-2" role="group" :aria-labelledby="labelId" data-range>
    <div class="flex items-baseline justify-between gap-3">
      <span :id="labelId" class="text-sm font-semibold text-text/85">{{ label }}</span>
      <span class="text-[13px] text-muted tabular-nums" aria-hidden="true" data-range-words>{{ rangeWords(modelValue) }}</span>
    </div>
    <div class="range relative h-11">
      <div class="track absolute inset-x-[11px] top-1/2 h-[5px] -translate-y-1/2 rounded-full" aria-hidden="true">
        <div class="absolute inset-y-0 rounded-full bg-accent" :style="{ left: `${modelValue[0]}%`, right: `${100 - modelValue[1]}%` }" />
        <span v-for="t in ticks" :key="t" class="tick-mark absolute top-1/2 h-[11px] w-px -translate-x-1/2 -translate-y-1/2" :style="{ left: `${t}%` }" />
      </div>
      <input type="range" min="0" max="100" :step="step" :value="modelValue[0]" :aria-label="`${label}: from`"
             :aria-valuetext="`${modelValue[0]}%`" data-handle="lo" :class="{ 'on-top': topHandle(modelValue) === 'lo' }"
             @input="move('lo', $event)" />
      <input type="range" min="0" max="100" :step="step" :value="modelValue[1]" :aria-label="`${label}: to`"
             :aria-valuetext="`${modelValue[1]}%`" data-handle="hi" @input="move('hi', $event)" />
    </div>
    <div v-if="ticks.length" class="relative -mt-1 h-4 text-[11px] leading-none text-muted tabular-nums" aria-hidden="true" data-range-ticks>
      <span v-for="(t, i) in ticks" :key="t" class="absolute top-0" :style="tickPlace(t, i)">{{ t }}%</span>
    </div>
  </div>
</template>

<script setup>
import { useId } from 'vue'
import { moveHandle, rangeWords, topHandle } from '../../lib/sets'

const props = defineProps({
  /** [from, to], each 0 to 100. */
  modelValue: { type: Array, required: true },
  label: { type: String, required: true },
  step: { type: Number, default: 5 },
  /** Points (0 to 100) to mark and label under the track. */
  ticks: { type: Array, default: () => [] },
})
const emit = defineEmits(['update:modelValue'])
const labelId = `range-${useId()}`

// A label sits under its mark (the track runs 11 px in from each side, a handle's radius); the first and the last line up
// with the track's ends so they never stick out of the sheet.
function tickPlace(t, i) {
  const at = `calc(11px + (100% - 22px) * ${t / 100})`
  if (i === 0 && t === 0) return { left: '0' }
  if (i === props.ticks.length - 1 && t === 100) return { right: '0' }
  return { left: at, transform: 'translateX(-50%)' }
}

function move(which, e) {
  const next = moveHandle(props.modelValue, which, e.target.value)
  e.target.value = which === 'lo' ? next[0] : next[1]   // a handle pushed past the other stays at it
  emit('update:modelValue', next)
}
</script>

<style scoped>
.track { background: rgb(var(--chip)); }
.tick-mark { background: rgb(var(--faint) / 0.7); }
.range input { @apply pointer-events-none absolute inset-0 m-0 h-full w-full appearance-none bg-transparent; }
.range input.on-top { z-index: 1; }
.range input::-webkit-slider-runnable-track { background: transparent; }
.range input::-moz-range-track { background: transparent; }
.range input::-webkit-slider-thumb {
  @apply pointer-events-auto h-[22px] w-[22px] cursor-pointer appearance-none rounded-full border-0 bg-accent;
  box-shadow: 0 0 0 3px rgb(var(--card)), 0 1px 4px rgb(var(--pv-photo-scrim) / 0.3);
}
.range input::-moz-range-thumb {
  @apply pointer-events-auto h-[22px] w-[22px] cursor-pointer rounded-full border-0 bg-accent;
  box-shadow: 0 0 0 3px rgb(var(--card)), 0 1px 4px rgb(var(--pv-photo-scrim) / 0.3);
}
.range input:focus-visible { @apply outline-none; }
.range input:focus-visible::-webkit-slider-thumb { box-shadow: 0 0 0 3px rgb(var(--card)), 0 0 0 5px rgb(var(--accent)); }
.range input:focus-visible::-moz-range-thumb { box-shadow: 0 0 0 3px rgb(var(--card)), 0 0 0 5px rgb(var(--accent)); }
</style>
