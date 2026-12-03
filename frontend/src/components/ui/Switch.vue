<template>
  <!-- An on/off switch: a real button with role="switch", named by the label beside it (labelledby), so a screen reader hears
       "Sealed, switch, on". The knob slides; with motion off it just moves. -->
  <button type="button" role="switch" :aria-checked="modelValue" :aria-labelledby="labelledby" :disabled="disabled"
          class="relative h-[30px] w-[52px] shrink-0 rounded-full transition-colors duration-150 disabled:opacity-50"
          :class="modelValue ? 'bg-accent' : 'bg-raised ring-1 ring-inset ring-line/10'"
          @click="emit('update:modelValue', !modelValue)">
    <span class="absolute top-[3px] h-6 w-6 rounded-full transition-all duration-150"
          :class="modelValue ? 'left-[25px] bg-on-accent' : 'left-[3px] bg-text'" aria-hidden="true" />
  </button>
</template>

<script setup>
defineProps({ modelValue: Boolean, labelledby: { type: String, required: true }, disabled: Boolean })
const emit = defineEmits(['update:modelValue'])
</script>
