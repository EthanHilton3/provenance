<template>
  <!-- The tick list (docs/VISUAL_DIRECTION.md section 7, New collection's "Pick things", and Add things): a searchable list of
       my things, a row per thing with its 58 px thumbnail and a tick. The choice is an array of ids in the order they were
       ticked (the cover photos' order); `max` caps it, and then the unticked rows wait until one is taken out (with `max` 1 it
       is one choice: a tap on another row moves the tick). `locked` ids
       are shown ticked and can't be changed ("Already in this collection"). The count goes in the sheet's action, which the
       parent draws ("Make it · 3 things"). Thumbnails are asked for as their rows scroll into view. V4c: a thumbnail shows the
       thing's cutout, framed, when its main photo has one, as its tile does. -->
  <div class="grid gap-3" data-tick-list>
    <label class="relative block">
      <span class="sr-only">{{ searchLabel }}</span>
      <Icon name="search" :size="18" class="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-faint" />
      <input v-model="query" type="search" :placeholder="searchLabel" autocomplete="off" enterkeyhint="search"
             class="h-11 w-full rounded-[14px] bg-field pl-10 pr-3 text-[15px] text-text ring-1 ring-inset ring-line/10 placeholder:text-faint focus:outline-none focus:ring-2 focus:ring-accent" />
    </label>

    <Skeleton v-if="loading" variant="thumb-row" :count="3" label="Loading your things" />
    <p v-else-if="!items.length" class="m-0 text-[15px] text-muted">{{ emptyText }}</p>
    <p v-else-if="!shown.length" class="m-0 text-[15px] text-muted">Nothing called “{{ query.trim() }}”.</p>

    <ul v-else class="lit m-0 list-none overflow-hidden rounded-card p-0" :aria-label="label">
      <li v-for="t in shown" :key="t.id" v-visible="() => picture || wantCover(t.id)" class="tick-row-item">
        <label class="tick-row" :class="{ off: isOff(t.id) }">
          <Thumb v-bind="picture ? picture(t) : coverPicture(t.id)" :name="t.name" />
          <span class="min-w-0 flex-1">
            <span class="block break-words text-[15px] font-semibold leading-snug">{{ t.name }}</span>
            <span v-if="lineFor(t)" class="mt-0.5 block break-words text-[13px] leading-snug text-muted">{{ lineFor(t) }}</span>
          </span>
          <input type="checkbox" class="sr-only" :checked="isTicked(t.id)" :disabled="isOff(t.id)" @change="tap(t.id)" />
          <span class="tick" :class="{ on: isTicked(t.id) }" aria-hidden="true"><Icon v-if="isTicked(t.id)" name="check" :size="16" :stroke="2.6" /></span>
        </label>
      </li>
    </ul>
    <p v-if="max !== Infinity && max > 1 && modelValue.length >= max" class="m-0 text-[13px] text-muted" aria-live="polite">{{ max }} picked: take one out to pick another.</p>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import Icon from './Icon.vue'
import Skeleton from './Skeleton.vue'
import Thumb from './Thumb.vue'
import { coverPicture, wantCover } from '../../lib/photos'
import { matches, toggleTick } from '../../lib/collections'
import { vVisible } from '../../lib/visible'

const props = defineProps({
  /** [{ id, name, ... }]: my things. */
  items: { type: Array, required: true },
  /** The ticked ids, in the order they were ticked. */
  modelValue: { type: Array, required: true },
  /** Ids shown ticked that can't be changed. */
  locked: { type: Array, default: () => [] },
  max: { type: Number, default: Infinity },
  loading: Boolean,
  label: { type: String, default: 'Your things' },
  searchLabel: { type: String, default: 'Search your things' },
  emptyText: { type: String, default: 'Nothing catalogued yet.' },
  /** The grey line under a thing's name. */
  line: { type: Function, default: null },
  /**
   * A thing's picture, when the list already has it: { src, turn, cutout, cutoutFraming, framing } (lib/cutouts.js tilePicture).
   * Without it, each is asked for as its row scrolls into view (lib/photos.js coverPicture).
   */
  picture: { type: Function, default: null },
})
const emit = defineEmits(['update:modelValue'])

const query = ref('')
const lockedSet = computed(() => new Set(props.locked))
const shown = computed(() => props.items.filter((t) => matches(t.name, query.value)))
const isTicked = (id) => lockedSet.value.has(id) || props.modelValue.includes(id)
const isOff = (id) => lockedSet.value.has(id) || (props.max > 1 && !props.modelValue.includes(id) && props.modelValue.length >= props.max)
const lineFor = (t) => (lockedSet.value.has(t.id) ? 'Already in this collection' : props.line?.(t) ?? '')

function tap(id) {
  if (lockedSet.value.has(id)) return
  emit('update:modelValue', toggleTick(props.modelValue, id, props.max))
}
</script>

<style scoped>
.tick-row { @apply flex min-h-[74px] w-full cursor-pointer items-center gap-3 border-t border-line px-3.5 py-2 text-text transition-colors; }
.tick-row-item:first-child > .tick-row { @apply border-t-0; }
.tick-row.off { @apply cursor-default; }
.tick-row.off:not(:has(.tick.on)) { @apply opacity-50; }
@media (hover: hover) and (pointer: fine) {
  .tick-row:not(.off):hover { @apply bg-field; }
}
.tick-row:has(input:focus-visible) { @apply relative z-[1] ring-2 ring-inset ring-accent; }
.tick { @apply flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-on-accent ring-2 ring-inset ring-line/25 transition-colors; }
.tick.on { @apply bg-accent ring-0; }
</style>
