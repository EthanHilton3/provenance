<template>
  <!-- A set's page (docs/VISUAL_DIRECTION.md section 7, "A set"): the back row ("‹ Sets" and More: Rename and Delete for my own
       set, Remove from my sets for a ready-made one); the title and the stat row (Have · Still need · Done); a line "In your
       collections: Trigun" when its pieces are in any; the list top ("Search this set", "In number order"); then the tiles in
       number order: a piece I have is an item tile (a box holding several pieces is one tile with all its numbers), a piece
       I'm missing is a missing tile in its place, and a missing tile opens "Fill this piece". This page and the Sets list are
       the only places gaps appear. No add button. -->
  <div class="grid gap-5">
    <div class="-mb-2 flex min-h-11 items-center justify-between gap-2" data-back-row>
      <RouterLink to="/sets" class="btn btn-quiet btn-sm -ml-3 min-w-0" data-back>
        <Icon name="chevron-left" :size="18" /><span class="truncate">Sets</span>
      </RouterLink>
      <Menu v-if="data" :items="setMenu(s)" :label="`Options for ${s.name}`" @select="onMore" />
    </div>

    <div v-if="loading && !data" class="grid gap-4">
      <Skeleton variant="line" :count="2" label="Loading this set" />
      <div class="grid grid-cols-2 gap-[10px] lg:grid-cols-5 lg:gap-4" aria-hidden="true">
        <Skeleton v-for="n in 4" :key="n" variant="block" height="aspect-[4/5]" label="" />
      </div>
    </div>

    <section v-else-if="notFound" class="card card-pad grid gap-3">
      <h1 class="page-title">Set not found</h1>
      <p class="text-muted">It may have been deleted, or taken off your Sets tab.</p>
      <Button variant="soft" to="/sets">Back to Sets</Button>
    </section>

    <Message v-else-if="error && !data" tone="stop">
      {{ error }}
      <template #action><Button variant="quiet" size="sm" @click="load">Try again</Button></template>
    </Message>

    <template v-else-if="data">
      <ListTop v-model="query" :title="s.name" :stats="setStats(s)" search-label="Search this set" :quiet="SET_QUIET">
        <!-- Right after the stat row, before the search and "In number order" (section 7, "A set"). -->
        <template #after-stats>
          <p v-if="data.collections.length" class="m-0 text-[15px] text-muted" data-in-your-collections>
            In your collections:
            <template v-for="(c, i) in data.collections" :key="c.id"><template v-if="i">, </template><RouterLink :to="`/collections/${c.id}`" class="font-semibold text-text">{{ c.name }}</RouterLink></template>
          </p>
        </template>
      </ListTop>

      <Message v-if="notice" tone="good" live="status">{{ notice }}</Message>
      <Message v-if="error" tone="stop">{{ error }}</Message>

      <TileGrid v-if="tiles.length" :label="`Pieces of ${s.name}`">
        <li v-for="t in tiles" :key="t.key">
          <Tile v-if="t.kind === 'thing'" :to="`/items/${t.thing.id}`" :name="t.thing.name" :meta="thingTileMeta(t)" :src="t.thing.photo_url" />
          <Tile v-else missing action :number="t.position" :name="t.name" :aria-label="missingLabel(t)" data-missing-tile @click="startFill(t.piece)" />
        </li>
      </TileGrid>
      <p v-else-if="query.trim()" class="m-0 text-[15px] text-muted">{{ noPieces(query) }}</p>
    </template>

    <FillPieceSheet v-model="filling" :set-id="id" :piece="fillPiece" @done="afterFill" />

    <!-- Rename (my own set) -->
    <Sheet v-model="renaming" title="Rename" :dismissible="!busy">
      <label class="form-row"><span>Name</span>
        <input v-model="newName" class="field" maxlength="120" data-autofocus autocomplete="off" @keydown.enter.prevent="rename" /></label>
      <Message v-if="sheetError" tone="stop">{{ sheetError }}</Message>
      <template #footer><Button block :busy="busy" :disabled="!newName.trim()" @click="rename">Save</Button></template>
    </Sheet>

    <ConfirmSheet v-model="deleting" :title="`Delete “${s?.name}”?`" :message="deleteSetMessage(s)" confirm-label="Delete" danger
                  :busy="busy" :error="sheetError" @confirm="remove" />
    <ConfirmSheet v-model="removing" :title="`Remove “${s?.name}” from your sets?`" :message="removeSetMessage" confirm-label="Remove" danger
                  :busy="busy" :error="sheetError" @confirm="takeOff" />
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import Button from '../components/ui/Button.vue'
import ConfirmSheet from '../components/ui/ConfirmSheet.vue'
import Icon from '../components/ui/Icon.vue'
import ListTop from '../components/ui/ListTop.vue'
import Menu from '../components/ui/Menu.vue'
import Message from '../components/ui/Message.vue'
import Sheet from '../components/ui/Sheet.vue'
import Skeleton from '../components/ui/Skeleton.vue'
import Tile from '../components/ui/Tile.vue'
import TileGrid from '../components/ui/TileGrid.vue'
import FillPieceSheet from '../components/FillPieceSheet.vue'
import { api } from '../lib/backend'
import {
  SET_QUIET, deleteSetMessage, filterPieces, missingLabel, noPieces, pieceTiles, removeSetMessage, setMenu, setStats, thingTileMeta,
} from '../lib/sets'

const props = defineProps({ id: { type: String, required: true } })
const router = useRouter()

const data = ref(null)
const loading = ref(false)
const notFound = ref(false)
const error = ref('')
const notice = ref('')
const query = ref('')

const s = computed(() => data.value?.set ?? null)
const tiles = computed(() => pieceTiles(filterPieces(data.value?.pieces ?? [], query.value)))

async function load() {
  const id = props.id
  loading.value = true
  error.value = ''
  try {
    const out = await api.getSet(id)
    if (id !== props.id) return   // another set was opened meanwhile: its own load shows it
    data.value = out
    notFound.value = false
  } catch (e) {
    if (id !== props.id) return
    if (e.status === 404) { notFound.value = true; data.value = null } else error.value = e.message
  } finally {
    if (id === props.id) loading.value = false
  }
}
watch(() => props.id, () => { data.value = null; query.value = ''; notice.value = ''; load() }, { immediate: true })

// ---- Fill this piece ----
const filling = ref(false)
const fillPiece = ref(null)
function startFill(piece) {
  notice.value = ''
  fillPiece.value = piece
  filling.value = true
}
async function afterFill() {
  notice.value = 'Filled.'
  await load()
}

// ---- More ----
const busy = ref(false)
const sheetError = ref('')
const renaming = ref(false)
const deleting = ref(false)
const removing = ref(false)
const newName = ref('')

async function run(work, done) {
  busy.value = true
  sheetError.value = ''
  try {
    await work()
    done?.()
  } catch (e) {
    sheetError.value = e.message
  } finally {
    busy.value = false
  }
}
function onMore(id) {
  sheetError.value = ''
  notice.value = ''
  if (id === 'rename') { newName.value = s.value.name; renaming.value = true }
  else if (id === 'delete') deleting.value = true
  else if (id === 'remove') removing.value = true
}
const rename = () => run(async () => {
  if (!newName.value.trim()) return
  await api.renameSet(props.id, newName.value.trim())
  renaming.value = false
  await load()
})
const remove = () => run(async () => {
  await api.deleteSet(props.id)
  deleting.value = false
  router.replace('/sets')
})
const takeOff = () => run(async () => {
  await api.removeSetFromMine(props.id)
  removing.value = false
  router.replace('/sets')
})
</script>
