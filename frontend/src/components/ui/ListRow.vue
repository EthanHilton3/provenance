<template>
  <!-- One row in a list card: a thumbnail (the `leading` slot: a Thumb, a round initial or a square icon), the name in bold, a
       grey line under it (the default slot), and a short note at the right. The whole row is one button that opens it (`open`),
       or a link when it has a `to`. Rows sit in a card with a hairline between them; on a laptop a row lights up under the
       pointer. 60 px tall at least (a 58 px thumbnail and its padding make it 74). -->
  <li class="list-row-item">
    <component :is="to ? RouterLink : 'button'" v-bind="to ? { to } : { type: 'button' }" class="list-row" @click="to ? undefined : emit('open')">
      <slot name="leading" />
      <span class="min-w-0 flex-1">
        <span class="block break-words text-[15px] font-semibold leading-snug">{{ title }}<slot name="tag" /></span>
        <span v-if="$slots.default" class="mt-0.5 block break-words text-[13px] leading-snug text-muted"><slot /></span>
      </span>
      <span v-if="note" class="shrink-0 self-center text-[13px] text-faint">{{ note }}</span>
    </component>
  </li>
</template>

<script setup>
import { RouterLink } from 'vue-router'

defineProps({
  title: { type: String, required: true },
  note: { type: String, default: '' },
  /** A page to go to, instead of an action. */
  to: { type: [String, Object], default: undefined },
})
const emit = defineEmits(['open'])
</script>

<style scoped>
.list-row { @apply flex min-h-[60px] w-full items-center gap-3 border-t border-line px-3.5 py-2 text-left text-text no-underline transition-colors; }
.list-row-item:first-child > .list-row { @apply border-t-0; }
@media (hover: hover) and (pointer: fine) {
  .list-row:hover { @apply bg-field; }
}
.list-row:focus-visible { @apply relative z-[1] outline-none ring-2 ring-inset ring-accent; }
</style>
