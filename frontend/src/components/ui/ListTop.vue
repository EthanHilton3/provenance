<template>
  <!-- The top of every list page (docs/VISUAL_DIRECTION.md section 6.1): the title in Fraunces with a lede, or a stat row for
       a collection or a set; the page's add button beside the title (the `action` slot: the laptop's labelled button; a phone has the floating + instead,
       which each page draws itself, so the button is hidden under 1024 px); the search field and the square filter button beside it, which carries an
       accent badge with how many filters are on; and one quiet line. Items puts its grouping switch in the `between` slot,
       and its Fold all and Open all buttons in the quiet line's `quiet-after` slot.
       The filter button opens Filter and sort (the `filter` slot): a pull-up sheet on a phone, a panel under the button from
       1024 px, with Reset at the left and "Show N ..." at the bottom. -->
  <header class="grid gap-4" data-list-top>
    <div class="flex items-start justify-between gap-3">
      <div class="min-w-0">
        <h1 class="page-title" data-page-title>{{ title }}</h1>
        <p v-if="lede && !stats" class="page-lede tabular-nums">{{ lede }}</p>
      </div>
      <div v-if="$slots.action" class="hidden shrink-0 pt-1 lg:block" data-title-action><slot name="action" /></div>
    </div>

    <dl v-if="stats" class="m-0 flex flex-wrap gap-x-6 gap-y-2" data-stat-row>
      <div v-for="s in stats" :key="s.label" class="flex flex-col-reverse">
        <dt class="text-[13px] text-muted">{{ s.label }}</dt>
        <dd class="m-0 font-display text-[26px] font-semibold leading-tight tabular-nums">{{ s.value }}</dd>
      </div>
    </dl>

    <!-- A line right under the stat row, before the search (a set's "In your collections: ..."). -->
    <slot name="after-stats" />

    <div class="relative flex items-center gap-2.5">
      <label class="relative min-w-0 flex-1">
        <span class="sr-only">{{ searchLabel }}</span>
        <Icon name="search" :size="18" class="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-faint" />
        <input :value="modelValue" type="search" :placeholder="searchLabel" autocomplete="off" enterkeyhint="search"
               class="h-11 w-full rounded-[14px] bg-field pl-10 pr-3 text-[15px] text-text ring-1 ring-inset ring-line/10 placeholder:text-faint focus:outline-none focus:ring-2 focus:ring-accent"
               @input="emit('update:modelValue', $event.target.value)" />
      </label>
      <div v-if="$slots.filter" ref="anchor" class="relative shrink-0">
        <button ref="filterButton" type="button" :aria-label="filterCount ? `${filterTitle}, ${filterCount} on` : filterTitle"
                :aria-expanded="open" aria-haspopup="dialog" data-filter-button
                class="relative flex h-11 w-11 items-center justify-center rounded-[14px] bg-field text-text ring-1 ring-inset ring-line/10 transition-colors hover:bg-raised"
                @click="open = !open">
          <Icon name="filter" :size="20" />
          <span v-if="filterCount" class="absolute -right-1 -top-1 flex h-[18px] min-w-[18px] items-center justify-center rounded-full bg-accent px-1 text-[11px] font-bold tabular-nums text-on-accent" aria-hidden="true">{{ filterCount }}</span>
        </button>
        <!-- From 1024 px: a panel under its button. -->
        <div v-if="open && wide" ref="panel" role="dialog" :aria-label="filterTitle" tabindex="-1"
             class="lit absolute right-0 top-full z-40 mt-2 w-[380px] rounded-[18px] p-4 outline-none filter-panel" @keydown.esc.stop="close">
          <p class="m-0 mb-3 font-display text-lg font-semibold">{{ filterTitle }}</p>
          <div class="space-y-3"><slot name="filter" /></div>
          <div class="mt-4 flex items-center gap-2">
            <Button variant="quiet" size="sm" @click="emit('reset')">Reset</Button>
            <Button class="flex-1" size="sm" @click="close">{{ showLabel }}</Button>
          </div>
        </div>
      </div>
    </div>

    <slot name="between" />

    <p v-if="quiet" class="m-0 text-[13px] text-muted" data-quiet-line>
      {{ quiet.lead }} <span class="font-semibold text-text">{{ quiet.value }}</span><template v-if="quiet.after"> · {{ quiet.after }}</template><template v-if="$slots['quiet-after']"> · <slot name="quiet-after" /></template>
    </p>

    <!-- Under 1024 px: a pull-up sheet. -->
    <Sheet v-if="$slots.filter" :model-value="open && !wide" :title="filterTitle" @update:model-value="open = $event">
      <slot name="filter" />
      <template #footer>
        <div class="flex items-center gap-2">
          <Button variant="quiet" @click="emit('reset')">Reset</Button>
          <Button class="flex-1" @click="close">{{ showLabel }}</Button>
        </div>
      </template>
    </Sheet>
  </header>
</template>

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import Button from './Button.vue'
import Icon from './Icon.vue'
import Sheet from './Sheet.vue'

defineProps({
  title: { type: String, required: true },
  /** 15 px muted under the title ("4 collections"); a page with `stats` has the stat row instead. */
  lede: { type: String, default: '' },
  /** [{ label, value }]: Collections inside · Things · Sets. */
  stats: { type: Array, default: null },
  modelValue: { type: String, default: '' },
  /** "Search collections", "Search Anime and manga". */
  searchLabel: { type: String, required: true },
  /** How many filters are on: the badge on the filter button. Sorting is not a filter. */
  filterCount: { type: Number, default: 0 },
  filterTitle: { type: String, default: 'Filter and sort' },
  /** The panel's button: "Show 4 collections". */
  showLabel: { type: String, default: 'Show' },
  /** The quiet line: { lead: 'Sorted by', value: 'recently changed', after?: 'Fold all' }. */
  quiet: { type: Object, default: null },
})
const emit = defineEmits(['update:modelValue', 'reset'])

const open = ref(false)
const wide = ref(false)
const anchor = ref(null)
const panel = ref(null)
const filterButton = ref(null)
let mq = null
const onMq = () => { wide.value = mq.matches }

function close() {
  open.value = false
}
function onDocPointer(e) {
  if (open.value && wide.value && anchor.value && !anchor.value.contains(e.target)) close()
}
watch([open, wide], async ([o, w], [wasOpen]) => {
  if (o && w) {
    await nextTick()
    panel.value?.focus({ preventScroll: true })
  } else if (!o && wasOpen && w) {
    filterButton.value?.focus({ preventScroll: true })
  }
})

onMounted(() => {
  if (typeof matchMedia === 'function') {
    mq = matchMedia('(min-width: 1024px)')
    onMq()
    mq.addEventListener?.('change', onMq)
  }
  document.addEventListener('pointerdown', onDocPointer, true)
})
onBeforeUnmount(() => {
  mq?.removeEventListener?.('change', onMq)
  document.removeEventListener('pointerdown', onDocPointer, true)
})
</script>

<style scoped>
.filter-panel { box-shadow: var(--pv-shadow-pop); }
</style>
