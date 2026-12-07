<template>
  <!-- Sets (docs/VISUAL_DIRECTION.md section 7 "Sets"): the title and "N sets", the list top (search, Filter and sort, the
       quiet line "All sets · sorted by closest to done", the default since 2026-12-04), and the set tiles (a mosaic, "8 of 13 ·
       62%", the bar). Filter and sort: Show, Done (a range with two handles and ticks at 0, 25, 50, 75 and 100%, which
       the handles don't snap to), Have at least and Still need at most (steppers from Any),
       Sort by. A sheet on a phone, a panel under its button from 1024 px, Reset at the left and "Show N sets" at the
       bottom. New set is the labelled button beside the title on a laptop; a phone has the floating + (U1). -->
  <div class="grid gap-5">
    <ListTop v-model="query" title="Sets" :lede="lede" search-label="Search sets" :filter-count="filterCount(f)"
             :show-label="showLabel(shown.length)" :quiet="quietLine(f)" @reset="reset">
      <template #action>
        <Button data-new-set @click="creating = true"><Icon name="plus" :size="18" :stroke="2.2" />New set</Button>
      </template>
      <template #filter>
        <div class="form-row">
          <span id="show-label">Show</span>
          <Segmented v-model="f.show" :options="SHOWS" labelledby="show-label" class="show-choice" />
        </div>
        <RangeSlider v-model="f.done" label="Done" :step="1" :ticks="DONE_TICKS" />
        <Stepper v-model="f.haveAtLeast" label="Have at least" :min="1" :max="maxPieces" />
        <Stepper v-model="f.needAtMost" label="Still need at most" :min="0" :max="maxPieces" />
        <div class="form-row">
          <span id="sort-label">Sort by</span>
          <select v-model="f.sort" class="field" aria-labelledby="sort-label" data-sort>
            <option v-for="o in SET_SORTS" :key="o.value" :value="o.value">{{ o.label }}</option>
          </select>
        </div>
      </template>
    </ListTop>

    <Message v-if="error" tone="stop">
      {{ error }}
      <template #action><Button variant="quiet" size="sm" @click="load">Try again</Button></template>
    </Message>

    <div v-if="loading && !list.length" class="grid grid-cols-2 gap-[10px] lg:grid-cols-5 lg:gap-4">
      <Skeleton v-for="n in 4" :key="n" variant="block" height="aspect-[4/5]" label="Loading your sets" />
    </div>

    <section v-else-if="!list.length && !error" class="card card-pad grid justify-items-center gap-3 px-5 py-8 text-center">
      <TabIcon name="sets" :size="48" class="text-faint" />
      <h2 class="font-display text-xl text-text">No sets yet</h2>
      <p class="max-w-[40ch] text-muted">A set is a checklist: every film in a series, every volume of a manga. Find a ready-made one, or make your own, and see what you have and what's missing.</p>
      <Button @click="creating = true">New set</Button>
    </section>

    <div v-else-if="!shown.length && !error" class="flex flex-wrap items-center gap-3" data-nothing-shown>
      <p class="m-0 text-[15px] text-muted">{{ nothingShown(f, query) }}</p>
      <Button v-if="!query.trim()" variant="quiet" size="sm" @click="showAll">Show all sets</Button>
    </div>

    <TileGrid v-else label="Sets">
      <li v-for="s in shown" :key="s.id">
        <Tile :to="`/sets/${s.id}`" :name="s.name" :meta="setTileMeta(s)" :progress="setProgress(s)" :mosaic="s.mosaic?.length ? s.mosaic : null" />
      </li>
    </TileGrid>

    <FloatingAdd label="New set" data-fab-new-set @click="creating = true" />

    <NewSetSheet v-model="creating" @done="onDone" />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import Button from '../components/ui/Button.vue'
import Icon from '../components/ui/Icon.vue'
import ListTop from '../components/ui/ListTop.vue'
import Message from '../components/ui/Message.vue'
import RangeSlider from '../components/ui/RangeSlider.vue'
import Segmented from '../components/ui/Segmented.vue'
import Skeleton from '../components/ui/Skeleton.vue'
import Stepper from '../components/ui/Stepper.vue'
import TabIcon from '../components/ui/TabIcon.vue'
import Tile from '../components/ui/Tile.vue'
import TileGrid from '../components/ui/TileGrid.vue'
import FloatingAdd from '../components/FloatingAdd.vue'
import NewSetSheet from '../components/NewSetSheet.vue'
import { api } from '../lib/backend'
import { plural } from '../lib/collections'
import {
  DONE_TICKS, SET_SORTS, SHOWS, defaultFilters, filterCount, filterSets, filtersAfterAdd, nothingShown, quietLine, setProgress, setTileMeta, showLabel,
  sortSets,
} from '../lib/sets'

const list = ref([])
const loading = ref(false)
const error = ref('')
const query = ref('')
const creating = ref(false)
const f = reactive(defaultFilters())

const lede = computed(() => (list.value.length ? plural(list.value.length, 'set') : ''))
const shown = computed(() => sortSets(filterSets(list.value, f, query.value), f.sort))
const maxPieces = computed(() => Math.max(1, ...list.value.map((s) => s.total ?? 0)))

function reset() {
  Object.assign(f, defaultFilters())
}
function showAll() {
  Object.assign(f, filtersAfterAdd(f))
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    list.value = await api.listSets()
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

// A set added or made shows on the tab at once, whatever the search and filters (a new set has nothing yet, and the
// filters may hide it): the search clears and every filter goes to All, so the new tile is there to see.
async function onDone() {
  await load()
  query.value = ''
  showAll()
}

onMounted(load)
</script>

<style scoped>
/* Four choices in a row: smaller words so they fit a phone's sheet. */
.show-choice :deep(.tab) { font-size: 13px; padding: 0 4px; }
</style>
