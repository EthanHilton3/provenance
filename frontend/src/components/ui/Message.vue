<template>
  <!-- A message in the page: info, a heads-up (warn), a problem that stops something (stop), or good news. Each kind has its
       own icon as well as its colour, so it is never told by colour alone. A problem is announced to a screen reader as an
       alert; the others are read where they sit unless `live` asks for more. An optional action (Try again) goes on the right. -->
  <div class="flex gap-2.5 rounded-xl px-[13px] py-[11px] text-sm leading-[1.45]" :class="look" :role="role">
    <Icon :name="shownIcon" :size="16" :stroke="2.2" class="mt-px" />
    <div class="min-w-0 flex-1 break-words"><slot /></div>
    <div v-if="$slots.action" class="shrink-0 self-start"><slot name="action" /></div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import Icon from './Icon.vue'

const props = defineProps({
  tone: { type: String, required: true }, // info, warn, stop or good
  /** Pick the icon when the default for the tone doesn't say it (copy for a duplicate, wifi-off for no connection). */
  icon: { type: String, default: undefined },
  /** alert is read out at once, status when the reader is next free. A stop message is an alert unless told otherwise. */
  live: { type: String, default: undefined }, // alert, status or none
})

const DEFAULT_ICON = { info: 'info', warn: 'alert', stop: 'stop', good: 'check' }
const shownIcon = computed(() => props.icon ?? DEFAULT_ICON[props.tone])
const role = computed(() => {
  const live = props.live ?? (props.tone === 'stop' ? 'alert' : 'none')
  return live === 'none' ? undefined : live
})
// Written out in full so Tailwind sees every class name.
const look = computed(() => ({
  info: 'bg-field text-text',
  warn: 'bg-warn/10 text-warn-text',
  stop: 'bg-warn/[0.16] text-warn-text shadow-[inset_0_0_0_1px_rgb(var(--warn)/0.45)]',
  good: 'bg-good/10 text-good',
})[props.tone])
</script>
