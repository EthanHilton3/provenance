<template>
  <!-- A set as a strip, one cell per piece in number order (docs/VISUAL_DIRECTION.md section 7, the item page's In sets):
       this thing's pieces solid in the accent, the other pieces I own the accent at 45%, the gaps dashed. The meaning is in
       the list's name for a screen reader (every cell says which it is), so colour is never the only signal. -->
  <ol class="strip m-0 flex list-none items-stretch p-0" :class="cells.length > 60 ? 'gap-px' : 'gap-[3px]'" :aria-label="label" data-strip>
    <li v-for="c in cells" :key="c.position" class="cell h-[14px] min-w-[2px] flex-1 rounded-[3px]" :class="c.state" :data-cell="c.state"
        :title="cellName(c)" :aria-label="cellName(c)" />
  </ol>
</template>

<script setup>
import { computed } from 'vue'
import { cellName, stripLabel } from '../lib/sets'

const props = defineProps({
  /** The set from the item page's reply: {name, have, total, cells: [{position, name, state}]}. */
  set: { type: Object, required: true },
})
const cells = computed(() => props.set.cells ?? [])
const label = computed(() => stripLabel(props.set))
</script>

<style scoped>
.cell.this { background: rgb(var(--accent)); }
.cell.owned { background: rgb(var(--accent) / 0.45); }
.cell.gap { border: 1.5px dashed rgb(var(--faint) / 0.7); }
</style>
