<template>
  <!-- The one button. Four looks: primary (the thing to do), soft (a second choice), quiet (the way out) and danger (only
       the deletes), plus danger-quiet for a delete that is not the main thing. `busy` shows a spinner, keeps the words and
       disables it, so a second tap can't send twice. With `to` it is a link to a page and looks the same. Everything else
       (click, aria-label, data-*) passes straight through. -->
  <component :is="to ? RouterLink : 'button'" v-bind="to ? { to } : { type, disabled: disabled || busy }" class="btn"
             :class="[LOOK[variant], { 'btn-sm': size === 'sm', 'btn-block': block }]" :aria-busy="busy || undefined">
    <Icon v-if="busy" name="spinner" :size="14" :stroke="2.8" class="animate-spin motion-reduce:animate-none" />
    <slot />
  </component>
</template>

<script setup>
import { RouterLink } from 'vue-router'
import Icon from './Icon.vue'

// Written out in full so Tailwind sees every class name (it can't see one built from a variable).
const LOOK = { primary: 'btn-primary', soft: 'btn-soft', quiet: 'btn-quiet', danger: 'btn-danger', 'danger-quiet': 'btn-danger-quiet' }

defineProps({
  variant: { type: String, default: 'primary' }, // primary, soft, quiet, danger or danger-quiet
  /** md is 46px tall; sm is 44px with tighter sides, for a row of buttons or a small bar. Both reach 44px. */
  size: { type: String, default: 'md' },
  block: Boolean,
  busy: Boolean,
  disabled: Boolean,
  type: { type: String, default: 'button' },
  /** A page to go to, instead of an action. */
  to: { type: [String, Object], default: undefined },
})
</script>
