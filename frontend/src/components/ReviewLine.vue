<template>
  <!-- The Review line at the top of Items (docs/VISUAL_DIRECTION.md section 7 "Items"): a 44 px row on the accent at 16% over the card,
       a dot, how many photos wait ("2 photos waiting for you"; while the AI is still reading some, "1 photo being read"), and
       "Review", underlined. It opens the Review page. The dot pulses only while something is still being read, and not under
       reduced motion. -->
  <RouterLink v-if="words" to="/intake" class="review-line" data-review-line>
    <span class="dot" :class="{ reading: waiting === 0 }" aria-hidden="true" />
    <span class="words">{{ words }}</span>
    <span class="go">Review</span>
  </RouterLink>
</template>

<script setup>
import { computed } from 'vue'
import { reviewLine } from '../lib/review'

const props = defineProps({
  /** Photos waiting for you (cards to check, or failed), and photos the AI is still reading. */
  waiting: { type: Number, default: 0 },
  reading: { type: Number, default: 0 },
})
const words = computed(() => reviewLine(props.waiting, props.reading))
</script>

<style scoped>
.review-line {
  display: flex; min-height: 44px; align-items: center; gap: 10px; padding: 0 14px; border-radius: 14px; color: rgb(var(--text)); text-decoration: none;
  /* The accent at 16% over the card: the colour is laid over the card's, so it reads as a tint of the card in both schemes. */
  background: linear-gradient(rgb(var(--accent) / 0.16), rgb(var(--accent) / 0.16)), rgb(var(--card));
  font-size: 15px; -webkit-tap-highlight-color: transparent;
}
.review-line:focus-visible { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
.dot { width: 8px; height: 8px; flex: none; border-radius: 50%; background: rgb(var(--accent)); }
.dot.reading { animation: pulse 1.2s ease-in-out infinite; }
.words { flex: 1; min-width: 0; font-weight: 600; }
.go { flex: none; font-weight: 600; text-decoration: underline; text-underline-offset: 3px; }
@keyframes pulse { 50% { opacity: 0.3; } }
@media (prefers-reduced-motion: reduce) { .dot.reading { animation: none; } }
</style>
