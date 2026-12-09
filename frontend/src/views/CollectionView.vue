<template>
  <!-- A collection (docs/VISUAL_DIRECTION.md section 7, "A collection"): the back row (BackRow: "‹ Collections" or the parent's name,
       and More: Rename, Change the cover photos, Move, Share by link, Delete); then CollectionBody: the title and the stat row
       (Collections inside · Things · Sets, every level below), the Show switch (By collection · Everything inside, CK3), the list
       top with Filter and sort (Arrange by, Order); By collection shows the collections directly inside it as tiles, then its
       own things as plain tiles, with no grouping by set and no pieces it lacks. Add, beside the title on a laptop (the floating
       + on a phone), opens the menu (Add things to this collection, New collection inside); two deep, the second is gone and Add goes
       straight to adding things. -->
  <div class="grid gap-5">
    <BackRow :name="backName" :to="backTo">
      <Menu v-if="data" :items="MORE" :label="`Options for ${c.name}`" @select="onMore" />
    </BackRow>

    <!-- V4 (section 7): the cover band, under the back row; the collection tile that opened this page grew into it. -->
    <CoverBand v-if="data && c" :key="c.id" :collection="c" />
    <!-- V4 check, fix 1: opened from a tile, the band is drawn at once from the tile's pictures (the grow's target). -->
    <CoverBand v-else-if="standIn && loading" :key="'stand-in'" :collection="standIn" data-stand-in />

    <div v-if="loading && !data" class="grid gap-4">
      <Skeleton variant="line" :count="2" label="Loading this collection" />
      <div class="grid grid-cols-2 gap-[10px] lg:grid-cols-5 lg:gap-4" aria-hidden="true">
        <Skeleton v-for="n in 4" :key="n" variant="block" height="aspect-[4/5]" label="" />
      </div>
    </div>

    <section v-else-if="notFound" class="card card-pad grid gap-3">
      <h1 class="page-title" data-page-title>Collection not found</h1>
      <p class="text-muted">It may have been deleted, or moved into a collection that was.</p>
      <Button variant="soft" to="/">Back to Collections</Button>
    </section>

    <Message v-else-if="error && !data" tone="stop">
      {{ error }}
      <template #action><Button variant="quiet" size="sm" @click="load">Try again</Button></template>
    </Message>

    <CollectionBody v-else-if="data" v-model:query="query" :title="c.name" :stats="statRow(c)" :search-label="`Search ${c.name}`"
                    :store-key="viewKey(c.id)" :children="data.children" :child-to="(k) => `/collections/${k.id}`" :things="data.things"
                    :thing-to="(t) => `/items/${t.id}`" :category-of="(t) => categories.byId[t.category_id]?.name"
                    :inside="inside" :inside-loading="insideLoading" :inside-error="insideError" @need-inside="loadInside">
      <template #action>
        <Button v-if="menu.length > 1" aria-haspopup="dialog" data-add @click="adding = true">Add<Icon name="chevron-down" :size="18" /></Button>
        <Button v-else aria-label="Add things to this collection" data-add @click="openAddThings">Add</Button>
      </template>
      <template #notices>
        <Message v-if="notice" tone="good" live="status">{{ notice }}</Message>
        <Message v-if="error" tone="stop">{{ error }}</Message>
      </template>
      <template #empty>
        <section class="card card-pad grid justify-items-center gap-3 px-5 py-8 text-center">
          <Icon name="box" :size="48" :stroke="1" class="text-faint" />
          <h2 class="font-display text-xl text-text">Nothing in here yet</h2>
          <p class="max-w-[38ch] text-muted">Add things you already have{{ canHoldCollections(c) ? ', or make a collection inside it' : '' }}.</p>
          <Button @click="openAddThings">Add things</Button>
        </section>
      </template>
    </CollectionBody>

    <!-- The phone's floating +: what the labelled Add beside the title does (the menu, or straight to adding things). -->
    <FloatingAdd v-if="data" label="Add to this collection" data-fab-add @click="menu.length > 1 ? (adding = true) : openAddThings()" />

    <!-- Add: the menu -->
    <Sheet v-model="adding" title="Add to this collection">
      <ul class="m-0 grid list-none gap-1 p-0">
        <li v-for="m in menu" :key="m.id">
          <button type="button" class="flex min-h-[60px] w-full items-center gap-3 rounded-xl px-2 text-left text-[15px] font-semibold text-text hover:bg-field"
                  :data-add-choice="m.id" @click="chooseAdd(m.id)">
            <span class="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-chip text-text"><TabIcon :name="m.icon" badge badge-fill="fill-chip" /></span>
            {{ m.label }}
          </button>
        </li>
      </ul>
    </Sheet>

    <!-- Add things -->
    <Sheet v-model="addingThings" title="Add things" :dismissible="!busy">
      <TickList v-model="picked" :items="myThings" :locked="ownIds" :loading="myThingsLoading" :line="(t) => categoryPath(t.category_id)" />
      <p v-if="myThingsMore" class="m-0 text-[13px] text-muted" data-more-things>{{ moreThings() }}</p>
      <Message v-if="sheetError" tone="stop">{{ sheetError }}</Message>
      <template #footer><Button block :busy="busy" :disabled="!picked.length" data-add-things @click="addThings">{{ addLabel(picked.length) }}</Button></template>
    </Sheet>

    <NewCollectionSheet v-model="creating" :parent-id="c?.id ?? null" @made="afterMade" />

    <!-- Rename -->
    <Sheet v-model="renaming" title="Rename" :dismissible="!busy">
      <label class="form-row"><span>Name</span>
        <input v-model="newName" class="field" maxlength="120" data-autofocus autocomplete="off" @keydown.enter.prevent="rename" /></label>
      <Message v-if="sheetError" tone="stop">{{ sheetError }}</Message>
      <template #footer><Button block :busy="busy" :disabled="!newName.trim()" @click="rename">Save</Button></template>
    </Sheet>

    <!-- Change the cover photos (section 7 "A collection", board 1): Upload a photo · Choose things. An uploaded photo fills
         the tile while it is set (CK3); Choose things is the tick list over everything inside (its collections too), each row
         saying where the thing is, up to four in the order picked, and shows again once the photo is removed. -->
    <Sheet v-model="coverOpen" title="Change the cover photos" :dismissible="!busy">
      <Segmented v-model="coverWay" :options="COVER_WAYS" label="Cover" data-cover-way />
      <template v-if="coverWay === 'photo'">
        <p class="m-0 text-[15px] leading-snug text-muted">One photo of your own, the whole shelf say, fills the tile in place of the things. It stays private, like your other photos, unless you share the collection.</p>
        <div v-if="coverPreview || c?.cover_url" class="w-[168px]" data-cover-preview>
          <Tile :name="c.name" :meta="collectionMeta(c)" :src="coverPreview || c.cover_url" />
        </div>
        <label class="btn btn-soft cover-pick">
          <Icon name="photos" :size="20" />{{ coverPreview || c?.cover_url ? 'Choose another photo' : 'Choose a photo' }}
          <input class="sr-only" type="file" :accept="COVER_ACCEPT" :disabled="busy" data-cover-file @change="pickCover" />
        </label>
      </template>
      <template v-else>
        <p class="m-0 text-[15px] leading-snug text-muted">Choose up to four things from anywhere inside it, in the order they show. With none chosen, the newest four show.</p>
        <Message v-if="c?.has_cover" tone="info" data-cover-note>Your uploaded photo shows while it is set. Remove it to show these.</Message>
        <TickList v-model="coverPicks" :items="inside ?? []" :loading="insideLoading" :max="MAX_COVERS" :picture="tilePicture"
                  :line="(t) => placeLine(t.places, c?.name)" label="Cover things" search-label="Search everything inside"
                  empty-text="Nothing in here yet. Add things, and the newest four show on the cover." data-cover-list />
      </template>
      <Message v-if="sheetError" tone="stop">{{ sheetError }}</Message>
      <template #footer>
        <div v-if="coverWay === 'photo'" class="flex flex-col gap-2.5">
          <Button block :busy="busy" :disabled="!coverFile" data-use-photo @click="uploadCover">Use this photo</Button>
          <Button v-if="c?.has_cover && !coverFile" variant="danger-quiet" block :disabled="busy" data-remove-photo @click="removeCover">Remove the photo</Button>
        </div>
        <Button v-else block :busy="busy" :disabled="insideLoading || !inside?.length" data-save-covers @click="saveCovers">{{ coverLabel(coverPicks.length) }}</Button>
      </template>
    </Sheet>

    <!-- Move -->
    <Sheet v-model="moving" title="Move" :dismissible="!busy" :description="`Where should “${c?.name}” go?`">
      <Skeleton v-if="moveLoading" variant="line" :count="2" label="Loading your collections" />
      <p v-else-if="!moveTo.length && !sheetError" class="m-0 text-[15px] text-muted">There's nowhere else it can go: collections nest at most two deep, and this one {{ c?.subcollections ? 'has collections inside it' : 'would be too deep anywhere else' }}.</p>
      <label v-else-if="moveTo.length" class="form-row"><span>Inside</span>
        <select v-model="moveTarget" class="field">
          <option v-for="o in moveTo" :key="o.id ?? 'top'" :value="o.id">{{ o.label }}</option>
        </select></label>
      <Message v-if="sheetError" tone="stop">{{ sheetError }}</Message>
      <template #footer><Button block :busy="busy" :disabled="moveLoading || !moveTo.length" @click="move">Move it</Button></template>
    </Sheet>

    <!-- Share by link -->
    <Sheet v-model="sharing" title="Share by link" :dismissible="!busy">
      <p class="m-0 text-[15px] leading-normal text-muted">{{ SHARE_SAYS }}</p>
      <template v-if="link">
        <label class="form-row"><span>The link</span>
          <input ref="linkField" :value="link" class="field" readonly @focus="$event.target.select()" /></label>
        <Message v-if="copied" tone="good" live="status">Link copied.</Message>
        <Message v-else-if="copyFailed" tone="info" live="status">Your browser didn't let us copy it: select the link above and copy it.</Message>
      </template>
      <Message v-if="sheetError" tone="stop">{{ sheetError }}</Message>
      <template #footer>
        <div class="flex flex-col gap-2.5">
          <Button v-if="!link" block :busy="busy" data-make-link @click="makeLink">Make the link and copy it</Button>
          <template v-else>
            <Button block @click="copy"><Icon name="copy" :size="18" />Copy link</Button>
            <Button variant="danger-quiet" block :busy="busy" data-stop-sharing @click="stopSharing">Stop sharing</Button>
          </template>
        </div>
      </template>
    </Sheet>

    <ConfirmSheet v-model="deleting" :title="`Delete “${c?.name}”?`" :message="deleteMessage(c)" confirm-label="Delete" danger
                  :busy="busy" :error="sheetError" @confirm="remove" />
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import Button from '../components/ui/Button.vue'
import ConfirmSheet from '../components/ui/ConfirmSheet.vue'
import Icon from '../components/ui/Icon.vue'
import Menu from '../components/ui/Menu.vue'
import Message from '../components/ui/Message.vue'
import Segmented from '../components/ui/Segmented.vue'
import Sheet from '../components/ui/Sheet.vue'
import Skeleton from '../components/ui/Skeleton.vue'
import TabIcon from '../components/ui/TabIcon.vue'
import TickList from '../components/ui/TickList.vue'
import Tile from '../components/ui/Tile.vue'
import BackRow from '../components/BackRow.vue'
import CollectionBody from '../components/CollectionBody.vue'
import CoverBand from '../components/CoverBand.vue'
import { standInCollection, takeHandoff } from '../lib/growHandoff'
import { forget, recall, remember } from '../lib/pageCache'
import FloatingAdd from '../components/FloatingAdd.vue'
import NewCollectionSheet from '../components/NewCollectionSheet.vue'
import { api } from '../lib/backend'
import { categories, categoryPath, loadCategories } from '../lib/categories'
import { tilePicture } from '../lib/cutouts'
import {
  COVER_ACCEPT, COVER_WAYS, MAX_COVERS, SHARE_SAYS, addLabel, addMenu, allItems, canHoldCollections, collectionMeta, coverLabel,
  deleteMessage, latestOnly, moreThings, moveChoices, placeLine, plural, shareLink, statRow, viewKey,
} from '../lib/collections'

const props = defineProps({ id: { type: String, required: true } })
const router = useRouter()

const MORE = [
  { id: 'rename', label: 'Rename', icon: 'pencil' },
  { id: 'covers', label: 'Change the cover photos', icon: 'photos' },
  { id: 'move', label: 'Move', icon: 'swap' },
  { id: 'share', label: 'Share by link', icon: 'share' },
  { id: 'delete', label: 'Delete', icon: 'trash', danger: true },
]

const data = ref(null)
const loading = ref(false)
const notFound = ref(false)
const error = ref('')
const notice = ref('')
const query = ref('')

const c = computed(() => data.value?.collection ?? null)
const parent = computed(() => data.value?.path?.at(-1) ?? null)
const backTo = computed(() => (parent.value ? `/collections/${parent.value.id}` : '/'))
const backName = computed(() => parent.value?.name ?? 'Collections')
const menu = computed(() => addMenu(c.value))
const ownIds = computed(() => (data.value?.things ?? []).map((t) => t.id))
const link = computed(() => (data.value?.share?.token ? shareLink(data.value.share.token) : ''))

async function load() {
  const id = props.id
  loading.value = true
  error.value = ''
  try {
    const [out] = await Promise.all([api.getCollection(id), loadCategories().catch(() => null)])
    if (id !== props.id) return // another collection was opened meanwhile: its own load shows it
    data.value = remember(`collection:${id}`, out)
    inside.value = null            // Everything inside (and the cover sheet) read it again when they need it
    insideError.value = ''
    notFound.value = false
  } catch (e) {
    if (id !== props.id) return
    if (e.status === 404) { notFound.value = true; data.value = null; forget(`collection:${id}`) } else error.value = e.message
  } finally {
    if (id === props.id) loading.value = false
  }
}
// V4 check, fix 2: a collection seen in this visit shows what it showed last at once (so Back finds its tile), then asks again.
// Fix 1: one opened from a tile draws its band from the tile's pictures while it loads.
const standIn = ref(null)
watch(() => props.id, (id) => {
  data.value = recall(`collection:${id}`) ?? null
  standIn.value = data.value ? null : standInCollection(takeHandoff('collection', id))
  query.value = ''; notice.value = ''; load()
}, { immediate: true })

// ---- the sheets ----
const busy = ref(false)
const sheetError = ref('')
const adding = ref(false)
const addingThings = ref(false)
const creating = ref(false)
const renaming = ref(false)
const coverOpen = ref(false)
const moving = ref(false)
const sharing = ref(false)
const deleting = ref(false)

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
const say = (words) => { notice.value = words }

function chooseAdd(id) {
  adding.value = false
  if (id === 'things') openAddThings()
  else creating.value = true
}

const picked = ref([])
const myThings = ref([])
const myThingsLoading = ref(false)
const myThingsMore = ref(false)
async function openAddThings() {
  picked.value = []
  sheetError.value = ''
  addingThings.value = true
  myThingsLoading.value = true
  try {
    const page = await allItems(api)
    myThings.value = page.items
    myThingsMore.value = page.more
  } catch (e) {
    sheetError.value = e.message
  } finally {
    myThingsLoading.value = false
  }
}
const addThings = () => run(async () => {
  const out = await api.addToCollection(c.value.id, picked.value)
  addingThings.value = false
  say(`Added ${plural(out.added, 'thing')}.`)
  await load()
})

function afterMade(newId) {
  router.push(`/collections/${newId}`)
}

const newName = ref('')
const coverPicks = ref([])
const coverWay = ref('things')
const coverFile = ref(null)
const coverPreview = ref('')
// Everything inside, once each with where it is: Everything inside shows it, and the cover sheet picks from it.
const inside = ref(null)
const insideLoading = ref(false)
const insideError = ref('')
// Two reads can overlap (the cover sheet opening while Everything inside loads, or a change reloading it): only the
// latest one fills the list or ends the loading state (review 5).
const insideLoads = latestOnly()
async function loadInside() {
  const ticket = insideLoads.next()
  insideLoading.value = true
  insideError.value = ''
  const id = c.value.id
  try {
    const things = (await api.collectionInside(id)).things
    if (insideLoads.isLatest(ticket) && c.value?.id === id) inside.value = things
  } catch (e) {
    if (insideLoads.isLatest(ticket)) insideError.value = e.message
  } finally {
    if (insideLoads.isLatest(ticket)) insideLoading.value = false
  }
}
const moveTo = ref([])
const moveTarget = ref(null)
const moveLoading = ref(false)
const copied = ref(false)
const copyFailed = ref(false)
const linkField = ref(null)

async function onMore(id) {
  sheetError.value = ''
  notice.value = ''
  if (id === 'rename') { newName.value = c.value.name; renaming.value = true }
  else if (id === 'covers') {
    coverPicks.value = []
    clearCoverFile()
    coverWay.value = c.value.has_cover ? 'photo' : 'things'
    inside.value = null            // fresh, so the picks match what is saved
    coverOpen.value = true
    await loadInside()
    if (insideError.value) sheetError.value = insideError.value
    else if (inside.value) coverPicks.value = inside.value.filter((t) => t.cover_rank).sort((a, b) => a.cover_rank - b.cover_rank).map((t) => t.id)
  } else if (id === 'move') {
    moveTo.value = []           // never the last time's choices (or another collection's) while these load
    moveTarget.value = null
    moving.value = true
    moveLoading.value = true
    try {
      moveTo.value = moveChoices(await api.listCollections({ scope: 'all' }), c.value)
      moveTarget.value = moveTo.value[0]?.id ?? null
    } catch (e) {
      sheetError.value = e.message
    } finally {
      moveLoading.value = false
    }
  } else if (id === 'share') { copied.value = false; copyFailed.value = false; sharing.value = true }
  else if (id === 'delete') deleting.value = true
}

const rename = () => run(async () => {
  if (!newName.value.trim()) return
  await api.renameCollection(c.value.id, newName.value.trim())
  renaming.value = false
  await load()
})
const saveCovers = () => run(async () => {
  await api.setCollectionCovers(c.value.id, coverPicks.value)
  coverOpen.value = false
  say(coverPicks.value.length ? 'Cover changed.' : 'The newest four show on the cover.')
  await load()
})
function clearCoverFile() {
  if (coverPreview.value) URL.revokeObjectURL(coverPreview.value)
  coverFile.value = null
  coverPreview.value = ''
}
watch(coverOpen, (open) => { if (!open) clearCoverFile() })
onBeforeUnmount(clearCoverFile)
function pickCover(e) {
  const file = e.target.files?.[0]
  e.target.value = ''              // so choosing the same file again still fires
  if (!file) return
  clearCoverFile()
  sheetError.value = ''
  coverFile.value = file
  coverPreview.value = URL.createObjectURL(file)
}
const uploadCover = () => run(async () => {
  await api.uploadCollectionCover(c.value.id, coverFile.value)
  coverOpen.value = false
  say('Cover photo set.')
  await load()
})
const removeCover = () => run(async () => {
  await api.removeCollectionCover(c.value.id)
  coverOpen.value = false
  say('Cover photo removed: the chosen things show again.')
  await load()
})
const move = () => run(async () => {
  await api.moveCollection(c.value.id, moveTarget.value)
  moving.value = false
  const where = moveTo.value.find((o) => o.id === moveTarget.value)
  say(moveTarget.value ? `Moved into ${where?.label}.` : 'Moved to the top level.')
  await load()
})

async function copy() {
  copied.value = false
  copyFailed.value = false
  try {
    await navigator.clipboard.writeText(link.value)
    copied.value = true
  } catch {
    copyFailed.value = true
    await nextTick()
    linkField.value?.select()
  }
}
const makeLink = () => run(async () => {
  const out = await api.shareCollection(c.value.id)
  data.value = { ...data.value, share: { token: out.token } }
  await nextTick()
  await copy()
})
const stopSharing = () => run(async () => {
  await api.stopSharingCollection(c.value.id)
  data.value = { ...data.value, share: null }
  sharing.value = false
  say('Sharing stopped: the old link no longer works.')
})
const remove = () => run(async () => {
  await api.deleteCollection(c.value.id)
  deleting.value = false
  router.replace(backTo.value)
})
</script>

<style scoped>
.cover-pick { position: relative; }
.cover-pick:focus-within { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
</style>
