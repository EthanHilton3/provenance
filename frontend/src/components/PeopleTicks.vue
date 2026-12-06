<template>
  <!-- G1: a searchable list of people with a tick each (docs/VISUAL_DIRECTION.md section 7 "Items", boards 2 and 5): who is in
       a new group, Who's in it, and Who was in it for this gift. The choice is an array of person ids in the order they were
       ticked. `keep` is the fewest that may stay ticked (a group has someone in it), so the last tick can't be taken off. -->
  <div class="grid gap-2" data-people-ticks>
    <label v-if="searchable" class="relative block">
      <span class="sr-only">{{ searchLabel }}</span>
      <Icon name="search" :size="18" class="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-faint" />
      <input v-model="query" type="search" :placeholder="searchLabel" autocomplete="off" enterkeyhint="search"
             class="h-11 w-full rounded-[14px] bg-field pl-10 pr-3 text-[15px] text-text ring-1 ring-inset ring-line/10 placeholder:text-faint focus:outline-none focus:ring-2 focus:ring-accent" />
    </label>
    <p v-if="!people.length" class="m-0 text-[15px] text-muted">{{ emptyText }}</p>
    <p v-else-if="!shown.length" class="m-0 text-[15px] text-muted">No one called “{{ query.trim() }}”.</p>
    <ul v-else class="lit m-0 list-none overflow-hidden rounded-card p-0" :aria-label="label">
      <li v-for="p in shown" :key="p.id" class="person-item">
        <label class="person-row" :class="{ off: isOff(p.id) }">
          <span class="min-w-0 flex-1">
            <span class="block break-words text-[15px] font-semibold leading-snug">{{ p.name }}</span>
            <span v-if="p.line" class="mt-0.5 block break-words text-[13px] leading-snug text-muted">{{ p.line }}</span>
          </span>
          <input type="checkbox" class="sr-only" :checked="modelValue.includes(p.id)" :disabled="isOff(p.id)" data-person-tick @change="tap(p.id)" />
          <span class="tick" :class="{ on: modelValue.includes(p.id) }" aria-hidden="true"><Icon v-if="modelValue.includes(p.id)" name="check" :size="16" :stroke="2.6" /></span>
        </label>
      </li>
    </ul>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import Icon from './ui/Icon.vue'
import { matches } from '../lib/collections'

const props = defineProps({
  /** [{id, name, line?}] */
  people: { type: Array, required: true },
  modelValue: { type: Array, required: true },
  keep: { type: Number, default: 0 },
  searchable: { type: Boolean, default: true },
  label: { type: String, default: 'People' },
  searchLabel: { type: String, default: 'Find a person' },
  emptyText: { type: String, default: 'No people yet.' },
})
const emit = defineEmits(['update:modelValue'])
const query = ref('')
const shown = computed(() => props.people.filter((p) => matches(p.name, query.value)))
const isOff = (id) => props.modelValue.includes(id) && props.modelValue.length <= props.keep
function tap(id) {
  if (isOff(id)) return
  emit('update:modelValue', props.modelValue.includes(id) ? props.modelValue.filter((x) => x !== id) : [...props.modelValue, id])
}
</script>

<style scoped>
/* The tick list's rows (TickList.vue), without a photo: a person has none. */
.person-row { @apply flex min-h-[56px] w-full cursor-pointer items-center gap-3 border-t border-line px-3.5 py-2 text-text transition-colors; }
.person-item:first-child > .person-row { @apply border-t-0; }
.person-row.off { @apply cursor-default; }
@media (hover: hover) and (pointer: fine) {
  .person-row:not(.off):hover { @apply bg-field; }
}
.person-row:has(input:focus-visible) { @apply relative z-[1] ring-2 ring-inset ring-accent; }
.tick { @apply flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-on-accent ring-2 ring-inset ring-line/25 transition-colors; }
.tick.on { @apply bg-accent ring-0; }
</style>
