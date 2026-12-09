<template>
  <!-- A number you step up and down, starting at Any (null): Sets' "Have at least" and "Still need at most"
       (docs/VISUAL_DIRECTION.md section 7 "Sets"). Minus at its lowest number goes back to Any. 44 px buttons; the value
       is read out as it changes. -->
  <div class="flex items-center justify-between gap-3" role="group" :aria-labelledby="labelId" data-stepper>
    <span :id="labelId" class="text-sm font-semibold text-text/85">{{ label }}</span>
    <div class="flex items-center gap-1.5">
      <button type="button" class="step" :aria-label="`${label}: less`" :disabled="modelValue == null" data-step="down"
              @click="emit('update:modelValue', stepDown(modelValue, { min }))"><Icon name="minus" :size="18" :stroke="2.2" /></button>
      <output class="min-w-[3.25rem] text-center text-[15px] font-semibold tabular-nums" aria-live="polite" data-step-value>{{ stepWords(modelValue) }}</output>
      <button type="button" class="step" :aria-label="`${label}: more`" :disabled="modelValue != null && modelValue >= max" data-step="up"
              @click="emit('update:modelValue', stepUp(modelValue, { min, max }))"><Icon name="plus" :size="18" :stroke="2.2" /></button>
    </div>
  </div>
</template>

<script setup>
import { useId } from 'vue'
import Icon from './Icon.vue'
import { stepDown, stepUp, stepWords } from '../../lib/sets'

defineProps({
  /** A number, or null for Any. */
  modelValue: { type: Number, default: null },
  label: { type: String, required: true },
  /** The first number after Any. */
  min: { type: Number, default: 0 },
  max: { type: Number, default: 9999 },
})
const emit = defineEmits(['update:modelValue'])
const labelId = `stepper-${useId()}`
</script>

<style scoped>
.step { @apply flex h-11 w-11 items-center justify-center rounded-full bg-chip text-text transition-colors; }
.step:not(:disabled):hover { @apply bg-raised; }
.step:disabled { @apply cursor-default opacity-40; }
.step:focus-visible { @apply outline-none ring-2 ring-accent; }
</style>
