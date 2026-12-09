<template>
  <!-- Collections (docs/VISUAL_DIRECTION.md section 7, "Collections, the home tab"): the title and "N collections", the list
       top (search, Filter and sort with the three sorts, the quiet line), and the top-level collections as mosaic tiles.
       New collection is the labelled button beside the title on a laptop; a phone has the floating + (U1). -->
  <div class="grid gap-5">
    <ListTop v-model="query" title="Collections" :lede="lede" search-label="Search collections" :show-label="showLabel"
             :quiet="{ lead: 'Sorted by', value: sortWords(COLLECTION_SORTS, sort) }" @reset="sort = 'changed'">
      <template #action>
        <Button data-new-collection @click="creating = true"><Icon name="plus" :size="18" :stroke="2.2" />New collection</Button>
      </template>
      <template #filter>
        <div class="form-row">
          <span id="sort-label">Sort</span>
          <Segmented v-model="sort" :options="COLLECTION_SORTS" labelledby="sort-label" />
        </div>
      </template>
    </ListTop>

    <Message v-if="error" tone="stop">
      {{ error }}
      <template #action><Button variant="quiet" size="sm" @click="load">Try again</Button></template>
    </Message>

    <div v-if="loading && !list.length" class="grid grid-cols-2 gap-[10px] lg:grid-cols-5 lg:gap-4">
      <Skeleton v-for="n in 4" :key="n" variant="block" height="aspect-[4/5]" label="Loading your collections" />
    </div>

    <section v-else-if="!list.length && !error" class="card card-pad grid justify-items-center gap-3 px-5 py-8 text-center">
      <TabIcon name="collections" :size="48" class="text-faint" />
      <h2 class="font-display text-xl text-text">No collections yet</h2>
      <p class="max-w-[38ch] text-muted">Group your things however you like: a shelf, a series, everything from one trip. A collection can hold collections, two deep.</p>
      <Button @click="creating = true">New collection</Button>
    </section>

    <p v-else-if="!shown.length && query" class="m-0 text-[15px] text-muted">No collection called “{{ query.trim() }}”.</p>

    <TileGrid v-else label="Collections">
      <li v-for="c in shown" :key="c.id">
        <Tile :to="`/collections/${c.id}`" :name="c.name" :meta="collectionMeta(c)" v-bind="collectionPicture(c)" grid />
      </li>
    </TileGrid>

    <FloatingAdd label="New collection" data-fab-new-collection @click="creating = true" />

    <NewCollectionSheet v-model="creating" @made="(id) => router.push(`/collections/${id}`)" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import Button from '../components/ui/Button.vue'
import Icon from '../components/ui/Icon.vue'
import ListTop from '../components/ui/ListTop.vue'
import Message from '../components/ui/Message.vue'
import Segmented from '../components/ui/Segmented.vue'
import Skeleton from '../components/ui/Skeleton.vue'
import TabIcon from '../components/ui/TabIcon.vue'
import Tile from '../components/ui/Tile.vue'
import TileGrid from '../components/ui/TileGrid.vue'
import FloatingAdd from '../components/FloatingAdd.vue'
import NewCollectionSheet from '../components/NewCollectionSheet.vue'
import { api } from '../lib/backend'
import { recall, remember } from '../lib/pageCache'
import { COLLECTION_SORTS, collectionMeta, collectionPicture, matches, plural, sortCollections, sortWords } from '../lib/collections'

const router = useRouter()
// V4 check, fix 2: what this page showed last in this visit draws at once (Back finds its tile), then it asks again.
const list = ref(recall('collections') ?? [])
const loading = ref(false)
const error = ref('')
const query = ref('')
const sort = ref('changed')
const creating = ref(false)

const lede = computed(() => (list.value.length ? plural(list.value.length, 'collection') : ''))
const shown = computed(() => sortCollections(list.value.filter((c) => matches(c.name, query.value)), sort.value))
const showLabel = computed(() => `Show ${plural(shown.value.length, 'collection')}`)

async function load() {
  loading.value = true
  error.value = ''
  try {
    list.value = remember('collections', await api.listCollections())
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
onMounted(load)
</script>
