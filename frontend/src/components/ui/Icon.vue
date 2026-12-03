<template>
  <!-- A decorative icon in the current text colour. The words beside it carry the meaning, so it is hidden from screen readers. -->
  <svg :width="size" :height="size" viewBox="0 0 24 24" :fill="dots ? 'currentColor' : 'none'" :stroke="dots ? 'none' : 'currentColor'"
       :stroke-width="stroke" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false" class="shrink-0">
    <path :d="d" />
  </svg>
</template>

<script setup>
import { computed } from 'vue'
import { ICONS, MORE_DOTS } from './icons'

const props = defineProps({
  name: { type: String, required: true }, // a key of ICONS, or 'more'
  size: { type: Number, default: 16 },
  stroke: { type: Number, default: 1.8 },
})
const dots = computed(() => props.name === 'more')
const d = computed(() => (dots.value ? MORE_DOTS : ICONS[props.name] ?? ''))
</script>
