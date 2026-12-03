<template>
  <!-- One chip. `mode` says what it is, and sets the accessibility to match:
         single  one of a set (role radio, checked when selected); wrap a set in role="radiogroup"
         multi   on or off (aria-pressed); wrap a set in role="group"
         add     "+ Rating": a dashed ghost that adds a detail
         action  a plain tap (remove this, add this name)
         static  not tappable, just a label (a span)
       A tappable chip is always at least 44px tall; a static or `compact` one can be smaller. -->
  <span v-if="mode === 'static'" :class="[base, compact ? 'min-h-[34px] px-3 text-[13px]' : 'min-h-[34px] px-3 text-sm', look]">
    <slot />
  </span>
  <button v-else type="button" :class="[base, compact ? 'min-h-[36px] px-3 text-[13px]' : 'min-h-11 px-4 text-sm', look, 'select-none']"
          v-bind="stateAttrs">
    <slot />
  </button>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  mode: { type: String, default: 'action' }, // single, multi, add, action or static
  selected: Boolean,
  /** A dashed outline, for a shortcut that fills something in. */
  dashed: Boolean,
  /** The value is the point of it, so it is drawn in the accent. */
  tone: { type: String, default: 'default' }, // default or accent
  /** Smaller, for a row of display chips or a list of removable filters. Still tappable, but give it room. */
  compact: Boolean,
})

const base = 'inline-flex max-w-full items-center justify-center gap-1.5 rounded-full text-center font-medium transition-colors duration-100 break-words'

const look = computed(() => {
  if (props.mode === 'add') return 'bg-transparent text-faint shadow-[inset_0_0_0_1px_rgb(var(--line)/0.14)] hover:bg-line/5 hover:text-muted'
  if (props.selected) return props.dashed
    ? 'bg-accent/10 text-accent border border-dashed border-accent font-semibold'
    : 'bg-accent text-on-accent font-semibold hover:bg-accent-hi'
  const tone = props.tone === 'accent' ? 'text-accent' : 'text-text'
  const dashed = props.dashed ? 'border border-dashed border-line' : ''
  return `bg-chip ${tone} ${dashed} ${props.mode === 'static' ? '' : 'hover:bg-raised'}`
})

// The state a screen reader needs, set from `selected` so a screen can't forget it.
const stateAttrs = computed(() => {
  if (props.mode === 'single') return { role: 'radio', 'aria-checked': props.selected }
  if (props.mode === 'multi') return { 'aria-pressed': props.selected }
  return {}
})
</script>
