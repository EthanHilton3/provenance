<template>
  <!-- A surface lifted by a faint edge, not a border. `outline` rings it: accent for the one being edited, warn for a card
       that needs you. `as` picks the element (a list item, an article), so it stays the right kind of thing.
       `lift`: a card you open (a link) rises a little under a laptop's pointer, never on a phone's tap. -->
  <component :is="as" class="rounded-card" :class="[ringClass, padClass, { lift }]">
    <slot />
  </component>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  as: { type: String, default: 'div' },
  pad: { type: String, default: 'md' }, // none, sm, md or lg
  outline: { type: String, default: 'none' }, // none, accent or warn
  lift: Boolean,
})

const ringClass = computed(() => ({ none: 'lit', accent: 'lit lit-accent', warn: 'lit lit-warn' })[props.outline])
const padClass = computed(() => ({ none: '', sm: 'p-3', md: 'p-4', lg: 'p-5' })[props.pad])
</script>
