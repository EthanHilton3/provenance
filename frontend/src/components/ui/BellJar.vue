<!--
  The logo: a bell jar with a gem inside (docs/VISUAL_DIRECTION.md section 3). One SVG on a 64 grid, three tones, the
  lit part in the accent; every colour is a role, so it follows the scheme. The glint is left out at 32 px and under
  (the same drawing is the favicon). The glass is drawn in `raised`, which is faint on a light ground, so it gets a
  1 px edge in the ink colour on light (--pv-jar-edge in theme/schemes.css; 0 on dark, where it shows by itself).
-->
<script setup>
import { computed } from 'vue'

const props = defineProps({
  size: { type: Number, default: 24 },
  // Default: only from 48 px up. Pass true or false to force it.
  glint: { type: Boolean, default: undefined },
})
const showGlint = computed(() => props.glint ?? props.size >= 48)
</script>

<template>
  <svg viewBox="0 0 64 64" :width="size" :height="size" aria-hidden="true" focusable="false" class="shrink-0">
    <!-- knob -->
    <circle cx="32" cy="7" r="4" fill="none" stroke-width="3" class="stroke-accent" />
    <!-- glass -->
    <path d="M13 52 V31 a19 19 0 0 1 38 0 V52 Z" class="fill-raised" stroke-width="1" style="stroke: rgb(var(--line) / var(--pv-jar-edge))" />
    <!-- lit inside -->
    <path d="M18 50 V31.5 a14 14 0 0 1 28 0 V50 Z" class="fill-accent" />
    <!-- glint: 48 px and up only -->
    <rect v-if="showGlint" x="21.5" y="26" width="3.5" height="11" rx="1.75" opacity=".45" style="fill: rgb(var(--pv-photo-ink))" />
    <!-- the gem -->
    <path d="M25 37 H39 L42 41 L32 48.5 L22 41 Z" opacity=".85" class="fill-on-accent" />
    <!-- base -->
    <rect x="9" y="52" width="46" height="7" rx="3.5" class="fill-accent-deep" />
  </svg>
</template>
