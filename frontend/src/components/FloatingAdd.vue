<template>
  <!-- The floating + (docs/VISUAL_DIRECTION.md sections 4, 5.1 and 8): on Collections, Items, Sets and inside a collection, on a
       phone only. 56 px, radius 18, the accent, a soft shadow, 18 px from the right and 16 px above the tab bar. It slides away
       (200 ms ease-out) while you scroll down and comes back when you scroll up or stop; under reduced motion it stays put. The
       label names what it does ("New collection", "Add items"). It does what the labelled button beside the title does (a laptop
       shows that button instead). With `to` it is a link, otherwise a button that emits `click`. -->
  <component :is="to ? RouterLink : 'button'" v-bind="to ? { to } : { type: 'button' }" class="floating-add" :class="{ away: hidden }"
             :aria-label="label" :tabindex="hidden ? -1 : undefined" data-floating-add>
    <Icon name="plus" :size="28" :stroke="2.2" />
  </component>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { SETTLE_MS, plusHidden } from '../lib/floatingAdd'
import Icon from './ui/Icon.vue'

defineProps({
  label: { type: String, required: true },
  to: { type: [String, Object], default: undefined },
})

const hidden = ref(false)
let y = 0
let settle = null
const reduced = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches

function onScroll() {
  const now = Math.max(0, window.scrollY)
  hidden.value = plusHidden(hidden.value, y, now, { reduced: reduced() })
  y = now
  clearTimeout(settle)
  settle = setTimeout(() => { hidden.value = false }, SETTLE_MS) // stopped: it comes back
}
onMounted(() => {
  y = Math.max(0, window.scrollY)
  window.addEventListener('scroll', onScroll, { passive: true })
})
onBeforeUnmount(() => {
  window.removeEventListener('scroll', onScroll)
  clearTimeout(settle)
})
</script>

<style scoped>
.floating-add {
  position: fixed; z-index: 20; right: 18px; bottom: calc(var(--pv-nav-h) + 16px);
  display: flex; align-items: center; justify-content: center; width: 56px; height: 56px; border: 0; border-radius: 18px; padding: 0;
  background: rgb(var(--accent)); color: rgb(var(--on-accent)); cursor: pointer; text-decoration: none;
  box-shadow: 0 10px 24px rgb(var(--pv-photo-scrim) / 0.35);
  transition: transform 0.2s ease-out, opacity 0.2s ease-out;
  -webkit-tap-highlight-color: transparent;
}
.floating-add:active { transform: scale(0.96); }
/* Phone only. (The scoped display above would beat a utility class, so the laptop rule is written here.) */
@media (min-width: 1024px) { .floating-add { display: none; } }
/* Slid out of view: down past its own height and the tab bar, and not tappable. */
.floating-add.away { transform: translateY(calc(100% + var(--pv-nav-h) + 32px)); opacity: 0; pointer-events: none; }
</style>
