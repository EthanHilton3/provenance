<template>
  <!-- One detail: an icon, its name, its value at the right and a chevron. Tapping the line opens its editor right under it
       (the default slot); tapping again closes it. The button says whether it is open (aria-expanded) and what it opens
       (aria-controls). An empty value shows the placeholder in the quietest grey ("Add"), so a missing detail still invites a tap.
       `readOnly` is the same line with nothing to open (the item page's recorded fields); the value slot can hold a link. -->
  <li v-if="readOnly" class="flex min-h-[52px] items-center gap-3 px-3.5 py-1 text-[15px] font-medium text-text">
    <Icon v-if="icon" :name="icon" :size="16" class="text-faint" />
    <span class="max-w-[45%] shrink-0 break-words">{{ label }}</span>
    <span class="ml-auto min-w-0 whitespace-pre-wrap break-words py-2 text-right font-normal"
          :class="accent ? 'font-semibold text-accent' : value || $slots.value ? 'text-muted' : 'text-faint'">
      <slot name="value">{{ value || '—' }}</slot>
    </span>
  </li>
  <li v-else>
    <button type="button" class="flex min-h-[52px] w-full items-center gap-3 px-3.5 text-left text-[15px] font-medium text-text"
            :aria-expanded="isOpen" :aria-controls="isOpen ? panelId : undefined" :disabled="disabled" @click="toggle">
      <Icon v-if="icon" :name="icon" :size="16" class="text-faint" />
      <span class="shrink-0">{{ label }}</span>
      <span class="ml-auto min-w-0 truncate text-right font-normal"
            :class="isOpen || accent ? 'font-semibold text-accent' : value ? 'text-muted' : 'text-faint'">{{ value || placeholder }}</span>
      <Icon :name="isOpen ? 'chevron-up' : 'chevron-right'" :size="16" class="text-faint" />
    </button>
    <div v-if="isOpen" :id="panelId" role="group" :aria-label="label" class="flex flex-col gap-2.5 pb-4 pr-3.5 pt-0.5"
         :class="wide ? 'pl-3.5' : 'pl-[42px]'">
      <slot />
    </div>
  </li>
</template>

<script setup>
import { computed, ref } from 'vue'
import Icon from './Icon.vue'

const props = defineProps({
  label: { type: String, required: true },
  value: { type: String, default: '' },
  /** What shows when there is no value. */
  placeholder: { type: String, default: 'Add' },
  icon: { type: String, default: undefined },
  /** The value is the point of it: drawn in the accent even when closed. */
  accent: Boolean,
  disabled: Boolean,
  /** v-model:open, so a screen can open one line and close the others. Without it the row keeps its own state. */
  open: { type: Boolean, default: undefined },
  /** A line that only shows its value: no button, no chevron. */
  readOnly: Boolean,
  /** The open editor takes the line's whole width, not indented under the name. */
  wide: Boolean,
})
const emit = defineEmits(['update:open'])

const uid = Math.random().toString(36).slice(2, 8)
const panelId = `detail-${uid}`
// Controlled when the screen passes `open`, on its own when it doesn't.
const own = ref(false)
const isOpen = computed(() => props.open ?? own.value)

function toggle() {
  const next = !isOpen.value
  own.value = next
  emit('update:open', next)
}
</script>
