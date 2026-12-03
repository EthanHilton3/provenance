<template>
  <!-- A status in words, with an icon where the status can be good or bad, so nothing is told by colour alone: good has a
       check, warn a warning triangle. Neutral and accent have none unless asked. -->
  <span class="inline-flex min-h-[26px] items-center gap-[5px] rounded-full px-2.5 text-xs font-semibold" :class="look">
    <Icon v-if="shownIcon" :name="shownIcon" :size="12" :stroke="2.5" />
    <slot />
  </span>
</template>

<script setup>
import { computed } from 'vue'
import Icon from './Icon.vue'

const props = defineProps({
  tone: { type: String, required: true }, // good, warn, neutral or accent
  /** Overrides the icon the tone brings: check for good, a warning triangle for warn, none for the others. */
  icon: { type: String, default: undefined }, // an icon name, or 'none'
})

const DEFAULT_ICON = { good: 'check', warn: 'alert' }
const shownIcon = computed(() => (props.icon === 'none' ? null : props.icon ?? DEFAULT_ICON[props.tone] ?? null))
const look = computed(() => ({
  good: 'bg-good/[0.13] text-good',
  warn: 'bg-warn/[0.14] text-warn-text',
  neutral: 'bg-chip text-muted',
  accent: 'bg-accent/15 text-accent',
})[props.tone])
</script>
