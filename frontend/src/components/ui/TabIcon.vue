<template>
  <!-- The three tab icons, one real object each (docs/VISUAL_DIRECTION.md section 4), in Continuity's TabIcon recipe:
       24 grid, 1.8 stroke, round caps and joins. Resting: lines in the current colour. Active: the same lines (the tab
       turns them the accent) plus a faint 30% fill on the shapes that take one, never a solid fill. `badge` adds the
       plus badge the collection's + menu uses on the box and the cabinet. Decorative: the word is always beside it. -->
  <svg :width="size" :height="size" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
       stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false" :data-tab-icon="name" :data-active="active || undefined">
    <template v-if="name === 'collections'">
      <path d="M5 21V9a7 7 0 0 1 14 0v12z" v-bind="fill" />
      <path d="M5 14h14" />
      <path d="M10.4 9.6h3.2l.8 1.6-2.4 2.3-2.4-2.3z" />
      <rect x="7.6" y="16.4" width="2.6" height="4.6" rx=".5" />
      <circle cx="15" cy="18.6" r="1.9" />
      <path d="M4 21h16" />
    </template>
    <template v-else-if="name === 'items'">
      <rect x="3" y="5" width="18" height="4.5" rx="1.2" v-bind="fill" />
      <path d="M4.5 9.5V19a1.5 1.5 0 0 0 1.5 1.5h12a1.5 1.5 0 0 0 1.5-1.5V9.5" v-bind="fill" />
      <rect x="9" y="12.5" width="6" height="3.5" rx=".8" />
    </template>
    <template v-else>
      <rect x="4.5" y="3.5" width="15" height="18.5" rx="2" v-bind="fill" />
      <rect x="9" y="2" width="6" height="3.2" rx="1" />
      <path d="M7.5 9.5l1.3 1.3 2.4-2.4M13.2 9.8h3.8M7.5 14l1.3 1.3 2.4-2.4M13.2 14.3h3.8M13.2 18.7h3.8" />
      <rect x="7.6" y="17.2" width="3" height="3" rx=".6" />
    </template>
    <template v-if="badge && name !== 'sets'">
      <!-- A circle in the button's own background, so the icon's lines stop at its edge. -->
      <circle cx="19" cy="5" r="4.6" stroke="none" :class="badgeFill" />
      <path d="M19 2.9v4.2M16.9 5h4.2" stroke-width="2" />
    </template>
  </svg>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  name: { type: String, default: 'collections' }, // collections, items or sets
  active: Boolean,
  size: { type: Number, default: 24 },
  badge: Boolean,
  // The colour of what the badge sits on (a Tailwind fill class), so the lines stop at its edge.
  badgeFill: { type: String, default: 'fill-card' },
})

// Written out so Tailwind sees the default: fill-card.
const fill = computed(() => (props.active ? { fill: 'currentColor', 'fill-opacity': 0.3 } : {}))
</script>
