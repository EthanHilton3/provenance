<template>
  <!-- A range from 0% to 100% with two handles: Sets' "Done" (docs/VISUAL_DIRECTION.md section 7 "Sets"). Two real range
       inputs on one track, so each handle works with a finger, a mouse and the arrow keys; the handles never cross. The
       chosen part of the track is accent. Where the handles meet, the one that can still move is on top (topHandle). -->
  <div class="grid gap-2" role="group" :aria-labelledby="labelId" data-range>
    <div class="flex items-baseline justify-between gap-3">
      <span :id="labelId" class="text-sm font-semibold text-text/85">{{ label }}</span>
      <span class="text-[13px] text-muted tabular-nums" aria-hidden="true" data-range-words>{{ rangeWords(modelValue) }}</span>
    </div>
    <div class="range relative h-11">
      <div class="track absolute inset-x-[11px] top-1/2 h-[5px] -translate-y-1/2 rounded-full" aria-hidden="true">
        <div class="absolute inset-y-0 rounded-full bg-accent" :style="{ left: `${modelValue[0]}%`, right: `${100 - modelValue[1]}%` }" />
      </div>
      <input type="range" min="0" max="100" :step="step" :value="modelValue[0]" :aria-label="`${label}: from`"
             :aria-valuetext="`${modelValue[0]}%`" data-handle="lo" :class="{ 'on-top': topHandle(modelValue) === 'lo' }"
             @input="move('lo', $event)" />
      <input type="range" min="0" max="100" :step="step" :value="modelValue[1]" :aria-label="`${label}: to`"
             :aria-valuetext="`${modelValue[1]}%`" data-handle="hi" @input="move('hi', $event)" />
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
})
const emit = defineEmits(['update:modelValue'])
const labelId = `range-${useId()}`

function move(which, e) {
  const next = moveHandle(props.modelValue, which, e.target.value)
  e.target.value = which === 'lo' ? next[0] : next[1]   // a handle pushed past the other stays at it
  emit('update:modelValue', next)
}
</script>

<style scoped>
.track { background: rgb(var(--chip)); }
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
