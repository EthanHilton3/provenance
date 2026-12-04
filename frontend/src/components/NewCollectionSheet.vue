<template>
  <!-- New collection (docs/VISUAL_DIRECTION.md section 7, "Collections"): Name; Inside (Nothing, or a collection that is not
       already two deep); Pick things, the tick list; "Make it · N things". From a collection's Add menu it opens with Inside
       set to that collection. One call makes it with its things, so it is never half made. -->
  <Sheet :model-value="modelValue" title="New collection" :dismissible="!saving" @update:model-value="emit('update:modelValue', $event)">
    <label class="form-row">
      <span>Name</span>
      <input v-model="name" class="field" maxlength="120" placeholder="e.g. Anime and manga" data-autofocus autocomplete="off" @keydown.enter.prevent="make" />
    </label>
    <label class="form-row">
      <span>Inside</span>
      <select v-model="inside" class="field" :disabled="choicesLoading">
        <option v-for="c in choices" :key="c.id ?? 'top'" :value="c.id">{{ c.label }}</option>
      </select>
    </label>
    <div class="form-row">
      <span id="pick-things">Pick things</span>
      <TickList v-model="picked" :items="things" :loading="thingsLoading" label="Pick things" :line="line"
                empty-text="Nothing catalogued yet. You can add things to it later." aria-labelledby="pick-things" />
      <p v-if="more" class="m-0 text-[13px] text-muted">Showing your newest 1,000 things; add the rest from the collection's page.</p>
    </div>
    <Message v-if="error" tone="stop">{{ error }}</Message>
    <template #footer>
      <Button block :busy="saving" :disabled="!name.trim()" data-make @click="make">{{ makeLabel(picked.length) }}</Button>
    </template>
  </Sheet>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import Button from './ui/Button.vue'
import Message from './ui/Message.vue'
import Sheet from './ui/Sheet.vue'
import TickList from './ui/TickList.vue'
import { api } from '../lib/backend'
import { categoryPath, loadCategories } from '../lib/categories'
import { allItems, insideChoices, makeLabel } from '../lib/collections'

const props = defineProps({
  modelValue: Boolean,
  /** Inside, to start with: the collection whose Add menu opened it. */
  parentId: { type: String, default: null },
})
const emit = defineEmits(['update:modelValue', 'made'])

const name = ref('')
const inside = ref(null)
const picked = ref([])
const saving = ref(false)
const error = ref('')
const all = ref([])
const choicesLoading = ref(false)
const things = ref([])
const thingsLoading = ref(false)
const more = ref(false)

const choices = computed(() => insideChoices(all.value))
const line = (t) => categoryPath(t.category_id)

async function load() {
  choicesLoading.value = true
  thingsLoading.value = true
  try {
    all.value = await api.listCollections({ scope: 'all' })
  } catch (e) {
    error.value = e.message
  } finally {
    choicesLoading.value = false
  }
  try {
    const [page] = await Promise.all([allItems(api), loadCategories()])
    things.value = page.items
    more.value = page.more
  } catch (e) {
    error.value = e.message
  } finally {
    thingsLoading.value = false
  }
}

watch(() => props.modelValue, (open) => {
  if (!open) return
  name.value = ''
  inside.value = props.parentId
  picked.value = []
  error.value = ''
  load()
}, { immediate: true })

async function make() {
  if (!name.value.trim() || saving.value) return
  saving.value = true
  error.value = ''
  try {
    const out = await api.createCollection({ name: name.value.trim(), parentId: inside.value, itemIds: picked.value })
    emit('made', out.id)
    emit('update:modelValue', false)
  } catch (e) {
    error.value = e.message
  } finally {
    saving.value = false
  }
}
</script>
