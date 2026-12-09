<template>
  <!-- Fill this piece (a set's page, from a missing tile): the tick list of my things, one choice (a tap on another thing
       moves the tick). "Fill piece 4" puts it in by hand. It opens only from a missing tile, so the piece is empty; taking
       a hand-filled thing back out is on the item page's In sets ("Take it out of this set"). Written through the API
       under RLS: only my things, only a set on my tab. -->
  <Sheet :model-value="modelValue" :title="FILL_TITLE" :description="piece ? fillLine(piece) : ''" :dismissible="!busy"
         @update:model-value="emit('update:modelValue', $event)">
    <TickList v-model="pick" :items="things" :loading="loading" :max="1" label="Your things" :line="line"
              empty-text="Nothing catalogued yet." />
    <p v-if="more" class="m-0 text-[13px] text-muted">{{ moreThings() }}</p>
    <Message v-if="error" tone="stop">{{ error }}</Message>
    <template #footer>
      <Button block :busy="busy" :disabled="!pick.length" data-fill-use @click="save(pick[0])">{{ piece ? fillLabel(piece) : 'Fill' }}</Button>
    </template>
  </Sheet>
</template>

<script setup>
import { ref, watch } from 'vue'
import Button from './ui/Button.vue'
import Message from './ui/Message.vue'
import Sheet from './ui/Sheet.vue'
import TickList from './ui/TickList.vue'
import { api } from '../lib/backend'
import { categoryPath, loadCategories } from '../lib/categories'
import { allItems, moreThings } from '../lib/collections'
import { FILL_TITLE, fillLabel, fillLine } from '../lib/sets'

const props = defineProps({
  modelValue: Boolean,
  setId: { type: String, required: true },
  /** {position, name}: the piece being filled. */
  piece: { type: Object, default: null },
})
const emit = defineEmits(['update:modelValue', 'done'])

const pick = ref([])
const things = ref([])
const loading = ref(false)
const more = ref(false)
const busy = ref(false)
const error = ref('')
const line = (t) => categoryPath(t.category_id)

watch(() => props.modelValue, async (isOpen) => {
  if (!isOpen) return
  pick.value = []
  error.value = ''
  loading.value = true
  try {
    const [page] = await Promise.all([allItems(api), loadCategories().catch(() => null)])
    things.value = page.items
    more.value = page.more
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})

async function save(itemId) {
  busy.value = true
  error.value = ''
  try {
    await api.fillPiece(props.setId, props.piece.position, itemId)
    emit('update:modelValue', false)
    emit('done')
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}
</script>
