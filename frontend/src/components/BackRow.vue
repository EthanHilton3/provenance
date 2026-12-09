<template>
  <!-- The back row, on a page opened from a list (docs/VISUAL_DIRECTION.md sections 5.1 and 5.2): "‹ Parent name" at the left, the
       page's buttons (Edit, More ⋯) in the default slot at the right. 44 px, under the bar on a phone and above the title on a laptop.
       Back goes back in history when the entry before this one is this app's page, otherwise to the parent's address (lib/backRow.js);
       the link always has the parent's address so a middle-click or a long press still works. -->
  <div class="-mb-2 flex min-h-11 items-center justify-between gap-2" data-back-row>
    <a :href="href" class="btn btn-quiet btn-sm -ml-3 min-w-0 no-underline" data-back :aria-label="`Back to ${plan.name}`" @click="go">
      <Icon name="chevron-left" :size="18" /><span class="truncate">{{ plan.name }}</span>
    </a>
    <div class="flex shrink-0 items-center gap-1"><slot /></div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { backPlan, knownName } from '../lib/backRow'
import Icon from './ui/Icon.vue'

const props = defineProps({
  /** The parent's name ("Items", "Sets", the collection's own parent) and address. */
  name: { type: String, required: true },
  to: { type: String, required: true },
})
const router = useRouter()
const route = useRoute()
// The entry before this one is read again when the address changes (a collection inside a collection reuses this row).
const plan = computed(() => (route.fullPath, backPlan(typeof history !== 'undefined' ? history.state : null, { name: props.name, to: props.to }, knownName)))
const href = computed(() => router.resolve(props.to).href)

function go(e) {
  if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button > 0) return // the browser's own new tab
  e.preventDefault()
  if (plan.value.history) router.back()
  else router.push(props.to)
}
</script>
