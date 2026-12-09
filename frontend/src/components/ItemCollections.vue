<template>
  <!-- In collections (docs/VISUAL_DIRECTION.md section 7, the item page part 8): a chip per collection this thing is in, with
       its full path when nested (Anime and manga › Manga › **Trigun**, the leaf in bold), and "Add to a collection". Each chip
       has a quiet "Remove from this collection" (its close button, added 2026-12-04), which asks first in a sheet that starts
       on Cancel and takes the thing out of that collection only. A component of its own because U3 rebuilds the item page
       and moves it. -->
  <section class="stack" aria-labelledby="in-collections-h" data-in-collections>
    <h2 id="in-collections-h">In collections <span v-if="inside.length" class="muted small">{{ inside.length }}</span></h2>
    <Skeleton v-if="loading && !inside.length" variant="line" :count="1" label="Loading collections" />
    <Message v-else-if="error" tone="warn">
      The collections couldn't be loaded. {{ error }}
      <template #action><Button variant="quiet" size="sm" @click="load">Try again</Button></template>
    </Message>
    <template v-else>
      <p v-if="!inside.length" class="muted small m-0" data-no-collections>Not in any collection yet.</p>
      <ul v-else class="m-0 flex list-none flex-wrap gap-2 p-0" aria-label="Collections">
        <li v-for="c in inside" :key="c.id" class="coll-chip min-w-0 max-w-full">
          <RouterLink :to="`/collections/${c.id}`" class="coll-link" :aria-label="chipWords(c)" data-collection-chip>
            <template v-for="(p, i) in chipParts(c).path" :key="i"><span class="path" aria-hidden="true">{{ p }}</span><Icon name="chevron-right" :size="14" class="sep" /></template>
            <span class="leaf" aria-hidden="true">{{ c.name }}</span>
          </RouterLink>
          <button type="button" class="coll-remove" :aria-label="`${REMOVE_FROM_COLLECTION}: ${chipWords(c)}`" :title="REMOVE_FROM_COLLECTION"
                  data-remove-from-collection @click="askRemove(c)"><Icon name="close" :size="16" /></button>
        </li>
      </ul>
      <Button variant="soft" size="sm" class="justify-self-start" data-add-to-collection @click="open">
        <Icon name="plus" :size="18" :stroke="2.2" />Add to a collection
      </Button>
    </template>

    <Sheet v-model="adding" title="Add to a collection" :dismissible="!busy" :description="`Put ${itemName} in a collection.`">
      <Skeleton v-if="choicesLoading" variant="thumb-row" :count="2" label="Loading your collections" />
      <p v-else-if="!choices.length && !sheetError" class="m-0 text-[15px] text-muted" data-no-choices>
        {{ everything ? `${itemName} is in every collection you have.` : 'You have no collections yet. Make one on the Collections page.' }}
      </p>
      <ul v-else class="lit m-0 list-none overflow-hidden rounded-card p-0" aria-label="Your collections">
        <ListRow v-for="c in choices" :key="c.id" :title="c.label" :note="saving === c.id ? 'Adding…' : ''" data-pick-collection @open="add(c)" />
      </ul>
      <Message v-if="sheetError" tone="stop">{{ sheetError }}</Message>
    </Sheet>

    <ConfirmSheet v-model="removing" :title="leaving ? removeFromTitle(leaving, itemName) : ''" :message="REMOVE_FROM_SAYS"
                  confirm-label="Remove" danger :busy="removeBusy" :error="removeError" @confirm="remove" />
  </section>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import Button from './ui/Button.vue'
import ConfirmSheet from './ui/ConfirmSheet.vue'
import Icon from './ui/Icon.vue'
import ListRow from './ui/ListRow.vue'
import Message from './ui/Message.vue'
import Sheet from './ui/Sheet.vue'
import Skeleton from './ui/Skeleton.vue'
import { api } from '../lib/backend'
import { REMOVE_FROM_COLLECTION, REMOVE_FROM_SAYS, chipParts, chipWords, collectionsToAdd, removeFromTitle } from '../lib/sets'

const props = defineProps({
  itemId: { type: String, required: true },
  itemName: { type: String, default: 'this thing' },
})

const inside = ref([])
const loading = ref(false)
const error = ref('')

async function load() {
  const id = props.itemId
  loading.value = true
  error.value = ''
  try {
    const out = await api.itemCollections(id)
    if (id === props.itemId) inside.value = out
  } catch (e) {
    if (id === props.itemId) error.value = e.message
  } finally {
    if (id === props.itemId) loading.value = false
  }
}
watch(() => props.itemId, () => { inside.value = []; load() }, { immediate: true })

const adding = ref(false)
const choices = ref([])
const everything = ref(false)
const choicesLoading = ref(false)
const saving = ref(null)
const sheetError = ref('')
const busy = computed(() => saving.value !== null)

async function open() {
  adding.value = true
  sheetError.value = ''
  choicesLoading.value = true
  try {
    const all = await api.listCollections({ scope: 'all' })
    choices.value = collectionsToAdd(all, inside.value)
    everything.value = all.length > 0 && !choices.value.length
  } catch (e) {
    sheetError.value = e.message
  } finally {
    choicesLoading.value = false
  }
}

async function add(c) {
  saving.value = c.id
  sheetError.value = ''
  try {
    await api.addToCollection(c.id, [props.itemId])
    adding.value = false
    await load()
  } catch (e) {
    sheetError.value = e.message
  } finally {
    saving.value = null
  }
}

// ---- Remove from this collection: this thing leaves that one collection, through remove_collection_items() ----
const removing = ref(false)
const leaving = ref(null)
const removeBusy = ref(false)
const removeError = ref('')
function askRemove(c) {
  leaving.value = c
  removeError.value = ''
  removing.value = true
}
async function remove() {
  removeBusy.value = true
  removeError.value = ''
  try {
    await api.removeFromCollection(leaving.value.id, [props.itemId])
    removing.value = false
    await load()
  } catch (e) {
    removeError.value = e.message
  } finally {
    removeBusy.value = false
  }
}
</script>

<style scoped>
.coll-chip { @apply inline-flex max-w-full items-stretch rounded-full bg-chip; }
.coll-link { @apply inline-flex min-h-[44px] min-w-0 max-w-full flex-wrap items-center gap-x-1 rounded-l-full py-1.5 pl-4 pr-1 text-sm text-text no-underline transition-colors; }
.coll-link:hover { @apply bg-raised; }
.coll-link:focus-visible { @apply outline-none ring-2 ring-inset ring-accent; }
/* The quiet way out: the chip's own close button, 44 px wide, muted until hovered. */
.coll-remove { @apply inline-flex min-h-[44px] w-11 shrink-0 items-center justify-center rounded-r-full border-0 bg-transparent text-muted transition-colors; cursor: pointer; }
.coll-remove:hover { @apply bg-raised text-text; }
.coll-remove:focus-visible { @apply outline-none ring-2 ring-inset ring-accent; }
.path { @apply text-muted; }
.sep { @apply shrink-0 text-faint; }
.leaf { @apply font-semibold; }
</style>
