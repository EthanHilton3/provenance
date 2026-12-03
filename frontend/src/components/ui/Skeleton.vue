<template>
  <!-- Grey outlines the size of the real content, in place of "Loading...", so the page doesn't jump when the content
       arrives. A faint band of light passes over them while they wait; it stops under reduced motion and they simply stay
       grey. The shapes are hidden from a screen reader, which hears the one `label` instead ("Loading your items").
         line        one line of text (count: how many; the last is shorter)
         block       a box (height: a Tailwind height class, h-20 unless given)
         circle      a round avatar
         thumb-row   a list row: a 58 px thumbnail (radius 10) and two lines (Items, Sets)
         card        a card with a title, a bar and a line -->
  <div role="status" aria-busy="true" class="min-w-0" :class="list ? 'space-y-3' : ''" data-skeleton>
    <template v-for="i in count" :key="i">
      <div v-if="variant === 'line'" class="sk h-3.5 rounded-full" :class="i === count && count > 1 ? 'w-3/5' : 'w-full'" :style="lineGap(i)" aria-hidden="true" />
      <div v-else-if="variant === 'block'" class="sk rounded-card" :class="height" aria-hidden="true" />
      <div v-else-if="variant === 'circle'" class="sk h-10 w-10 rounded-full" aria-hidden="true" />
      <div v-else-if="variant === 'thumb-row'" class="flex min-h-[66px] items-center gap-3" aria-hidden="true">
        <div class="sk h-[58px] w-[58px] shrink-0 rounded-[10px]" />
        <div class="min-w-0 flex-1 space-y-2">
          <div class="sk h-3.5 w-1/2 rounded-full" />
          <div class="sk h-3 w-1/3 rounded-full" />
        </div>
      </div>
      <div v-else class="lit space-y-3 rounded-card p-4" aria-hidden="true">
        <div class="sk h-4 w-2/3 rounded-full" />
        <div class="sk h-1.5 w-full rounded-full" />
        <div class="sk h-3 w-2/5 rounded-full" />
      </div>
    </template>
    <span class="sr-only">{{ label }}</span>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  variant: { type: String, default: 'line' }, // line, block, circle, thumb-row or card
  /** How many to draw. */
  count: { type: Number, default: 1 },
  /** What a screen reader hears while it waits. */
  label: { type: String, default: 'Loading' },
  /** For a block: its height, as a class. */
  height: { type: String, default: 'h-20' },
})

const list = computed(() => props.count > 1 && props.variant !== 'line' && props.variant !== 'thumb-row')
const lineGap = (i) => (props.variant === 'line' && i > 1 ? { marginTop: '0.625rem' } : undefined)
</script>

<style scoped>
/* The outline is the raised surface; the light band is the line role at a low fade, so both follow the scheme. */
.sk {
  background-color: rgb(var(--raised) / 0.7);
  background-image: linear-gradient(90deg, transparent 0%, rgb(var(--line) / 0.06) 50%, transparent 100%);
  background-size: 200% 100%;
  background-repeat: no-repeat;
  animation: pv-shimmer 1.4s ease-in-out infinite;
}
</style>
