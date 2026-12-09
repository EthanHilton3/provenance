<template>
  <!-- The item page [9], one for every list (VISUAL_DIRECTION section 7): the back row ("‹ where you came from", Edit, More ⋯
       with Delete), then 1 the photo frame (3b) with Turn and Full screen, 2 the thumbnails with an add-photo slot and Make
       main, 5 the title and subline, 6 the details in two columns, the thank-yous card (G1), 7 In sets and 8 In collections.
       On a laptop two columns: the frame and thumbnails 420 px at the left, parts 5 to 8 at the right. Edit is a pull-up
       sheet (a panel at the right on a laptop); full screen is its own view. -->
  <div class="stack">
    <!-- V4b (section 7): the item's tint washes the top of the page, 560 px high and as wide as the page, clear by 72%. -->
    <div v-if="item && !notFound" class="item-wash" :style="{ '--wash': tintWash(item.name) }" aria-hidden="true" data-item-wash />
    <BackRow name="Items" to="/items">
      <template v-if="item && !loading">
        <Button variant="soft" size="sm" data-edit @click="openEdit"><Icon name="pencil" :size="16" />Edit</Button>
        <Menu :items="MENU" :label="`More for ${item.name}`" @select="onMenu" />
      </template>
    </BackRow>

    <div v-if="loading" class="item-page">
      <!-- V4 check, fix 1: opened from a tile, the frame is drawn at once from the tile's own picture (the grow's target),
           and the page's own frame replaces it when the item arrives. -->
      <div v-if="standIn" class="stand-in" data-grow-target="item" data-stand-in aria-label="Loading this item" role="img">
        <div class="absolute inset-0" :class="[TINTS[tintFor(standIn.name || '')], standIn.pic.cutout ? 'opacity-[.2]' : 'opacity-[.35]']" />
        <span class="stand-box turn-box" :class="{ cut: standIn.pic.cutout }">
          <img :src="standIn.pic.url" alt="" class="absolute object-contain" :class="coverTurnStyle(standIn.pic.turn) ? '' : 'inset-0 h-full w-full'"
               :style="coverTurnStyle(standIn.pic.turn)" decoding="async" />
        </span>
      </div>
      <Skeleton v-else variant="block" height="h-[280px] lg:h-[470px]" label="Loading this item" />
      <Skeleton variant="line" :count="4" label="Loading this item" aria-hidden="true" />
    </div>

    <section v-else-if="notFound" class="card card-pad stack">
      <h1 class="page-title" data-page-title>Item not found</h1>
      <p class="muted">It may have been deleted on another device.</p>
      <RouterLink to="/items" class="btn btn-soft">Back to Items</RouterLink>
    </section>

    <Message v-else-if="error" tone="stop">
      {{ error }}
      <template #action><button class="btn btn-quiet btn-sm" @click="load">Try again</button></template>
    </Message>

    <div v-else-if="item" class="item-page">
      <!-- 1 and 2: the photos -->
      <div class="left">
        <ItemPhotos :key="id" ref="photosEl" v-model:index="shownIndex" :name="item.name" :photos="photos" :view-turns="viewTurns"
                    :uploading="uploads.busy()" :making-main="makingMain" :progress="progress" :retrying="retrying"
                    @turn="turnView" @full="openFull" @make-main="makeMain" @files="addPhotos" @retry="retryCutouts" />
        <Message v-if="photoError" tone="stop" live="none">{{ photoError }}</Message>
        <UploadList :list="uploads.state.list" @remove="uploads.remove" />
      </div>

      <div class="right grid content-start gap-5">
        <Message v-if="notice" tone="info" live="status">{{ notice }}</Message>

        <!-- 5: the title and subline -->
        <header class="grid gap-1">
          <h1 class="m-0 break-words font-display text-[24px] font-semibold leading-tight lg:text-[36px] lg:leading-[1.08]" data-page-title>{{ item.name }}</h1>
          <p class="m-0 text-[15px] text-muted" data-subline>{{ subline }}</p>
        </header>

        <!-- 6: every recorded field, in two columns (label 12 px muted, value 15 px 600). Prices carry the tag icon, and when
             both are known the saving line in good; "From" (chips, a group by its name with the group icon) and the thank-you
             row carry the gift icon. A box set lists what is in it. -->
        <section aria-label="Details" data-details>
          <dl v-if="cells.length" class="details m-0">
            <template v-for="c in cells" :key="c.key">
              <div v-if="c.kind === 'saving'" class="cell wide" data-saving>
                <dt class="sr-only">Saving</dt>
                <dd class="m-0 flex items-center gap-1.5 text-[15px] font-semibold text-good"><Icon name="tag" :size="16" />{{ c.value }}</dd>
              </div>
              <!-- G1 (board 1): "From" is a chip per giver; a group by its own name, with the group icon, opens its page. -->
              <div v-else-if="c.kind === 'from'" class="cell wide" data-from-row>
                <dt class="dlabel"><Icon name="gift" :size="14" />From</dt>
                <dd class="m-0 flex flex-wrap items-center gap-1.5 text-[15px] font-semibold">
                  <RouterLink v-for="ch in c.chips" :key="ch.key" :to="ch.to" class="from-chip" :data-from-chip="ch.kind">
                    <Icon v-if="ch.kind === 'group'" name="group" :size="16" class="shrink-0 text-muted" />{{ ch.name }}
                  </RouterLink>
                  <span v-if="c.value" class="font-normal text-muted">{{ c.chips.length ? `· ${c.value}` : c.value }}</span>
                </dd>
              </div>
              <!-- CK2: "Needs a thank-you", under "From": it follows the occasion unless set for this one. Only a gift asks. -->
              <!-- Review: a dt and a dd like every other cell, and a row of its own (the cell's grid would put the switch under the words). -->
              <div v-else-if="c.kind === 'thanks'" class="cell wide thanks-cell" data-needs-thanks>
                <dt class="min-w-0 flex-1">
                  <span id="needs-thanks" class="dlabel !text-text !text-[15px] !font-semibold"><Icon name="gift" :size="16" />Needs a thank-you</span>
                  <span class="mt-0.5 block break-words text-[13px] leading-snug text-muted">{{ thanksChoice.line }}</span>
                </dt>
                <dd class="m-0 shrink-0"><Switch :model-value="thanksChoice.on" labelledby="needs-thanks" :disabled="savingNeeds" @update:model-value="setNeeds" /></dd>
              </div>
              <div v-else class="cell" :class="{ wide: c.wide }" :data-cell="c.key">
                <dt class="dlabel"><Icon v-if="c.icon" :name="c.icon" :size="14" />{{ c.label }}</dt>
                <dd class="m-0 whitespace-pre-wrap break-words text-[15px] font-semibold text-text">{{ c.value }}</dd>
              </div>
            </template>
          </dl>
          <p v-else class="muted small m-0">No details yet. Tap Edit to add some.</p>
          <Message v-if="needsError" tone="stop" class="mt-3">{{ needsError }}</Message>
          <!-- The shared release's works (F5): a box set lists every film in it, in order. -->
          <div v-if="works.length" class="in-box" data-in-box>
            <p class="dlabel">{{ works.length > 1 ? `In this box · ${works.length} films` : workLabel }}</p>
            <ol v-if="works.length > 1" class="films">
              <li v-for="w in works" :key="w.id">{{ candidateLine(w) }}</li>
            </ol>
            <p v-else class="one">{{ candidateLine(works[0]) }}</p>
          </div>
        </section>

        <!-- G1 (board 1): the thank-yous, one row per person (Mark sent, or the date and Undo); a group's people fold under
             one row, "Aunts and Uncles · 4 of 6 sent". Each mark asks first in CK2's sheet, starting on Cancel, with Sent on. -->
        <section v-if="thankRowsHere.length" class="card grid" aria-labelledby="item-thanks-h" data-item-thanks>
          <h2 id="item-thanks-h" class="m-0 flex min-h-[52px] items-center gap-2 px-4 text-[17px] font-semibold text-text">
            <Icon name="gift" :size="18" class="text-accent" />Thank-yous
          </h2>
          <ul class="m-0 list-none border-t border-line p-0" aria-label="Thank-yous">
            <li v-for="row in thankRowsHere" :key="row.kind === 'group' ? `g:${row.id}` : row.giver.person" class="thanks-item">
              <template v-if="row.kind === 'person'">
                <div class="thanks-row" data-thanks-person>
                  <span class="min-w-0 flex-1">
                    <span class="block break-words text-[15px] font-semibold leading-snug">{{ row.giver.name }}</span>
                    <span class="mt-0.5 block text-[13px] leading-snug text-muted">{{ sentWords(row.giver) }}</span>
                  </span>
                  <Button v-if="!row.giver.sent" variant="soft" size="sm" class="shrink-0" :aria-label="`Mark ${row.giver.name}’s thank-you sent`" data-mark @click="askMark(row.giver, true)">Mark sent</Button>
                  <Button v-else variant="quiet" size="sm" class="shrink-0" :aria-label="`Undo ${row.giver.name}’s thank-you`" data-undo @click="askMark(row.giver, false)">Undo</Button>
                </div>
              </template>
              <template v-else>
                <button type="button" class="thanks-row thanks-head" :aria-expanded="openGroups.has(row.id)" :aria-controls="`thanks-g-${row.id}`" data-thanks-group @click="toggleGroup(row.id)">
                  <Icon name="chevron-right" :size="18" class="chev" :class="{ open: openGroups.has(row.id) }" />
                  <Icon name="group" :size="18" class="shrink-0 text-muted" />
                  <span class="min-w-0 flex-1 break-words text-[15px] font-semibold leading-snug">{{ row.name }} <span class="text-[13px] font-normal text-muted tabular-nums">· {{ row.sent }} of {{ row.total }} sent</span></span>
                </button>
                <ul v-show="openGroups.has(row.id)" :id="`thanks-g-${row.id}`" class="m-0 list-none p-0" :aria-label="row.line">
                  <li v-for="g in row.givers" :key="g.person">
                    <div class="thanks-row inner" data-thanks-person>
                      <span class="min-w-0 flex-1">
                        <span class="block break-words text-[15px] font-semibold leading-snug">{{ g.name }}</span>
                        <span class="mt-0.5 block text-[13px] leading-snug text-muted">{{ sentWords(g) }}</span>
                      </span>
                      <Button v-if="!g.sent" variant="soft" size="sm" class="shrink-0" :aria-label="`Mark ${g.name}’s thank-you sent`" data-mark @click="askMark(g, true)">Mark sent</Button>
                      <Button v-else variant="quiet" size="sm" class="shrink-0" :aria-label="`Undo ${g.name}’s thank-you`" data-undo @click="askMark(g, false)">Undo</Button>
                    </div>
                  </li>
                </ul>
              </template>
            </li>
          </ul>
          <Message v-if="markNote" tone="good" live="status" class="m-3">{{ markNote }}</Message>
        </section>

        <!-- 7 and 8: In sets and In collections (S15b's components, moved here). -->
        <ItemSets :item-id="props.id" :item-name="item.name" />
        <ItemCollections :item-id="props.id" :item-name="item.name" />
      </div>
    </div>

    <PhotoViewer v-model="viewing" v-model:index="shownIndex" :photos="photos" :view-turns="viewTurns" :return-focus="viewerReturn" @turn="turnView" />

    <EditItemSheet v-if="item" v-model="editing" :item="item" :release="release" :photos="photos" @saved="onSaved"
                   @photos-changed="onPhotosChanged" @notice="(n) => { notice = n; scrollTop() }" @not-found="notFound = true" />

    <!-- G1: marking one giver's thank-you sent, or undoing it, as CK2: asks first, starting on Cancel, with Sent on. -->
    <ConfirmSheet v-model="asking" :title="says.title" :message="says.message" :confirm-label="says.confirm" start-on-cancel
                  :busy="marking" :error="markError" data-mark-sheet @confirm="confirmMark">
      <label v-if="askSent" class="form-row"><span>Sent on</span>
        <input v-model="sentOn" type="date" class="field" :max="todayIso()" required data-sent-on /></label>
    </ConfirmSheet>

    <!-- Delete, from More: the danger sheet, starting on Cancel. -->
    <ConfirmSheet :model-value="askDelete" confirm-label="Delete" :title="`Delete “${item?.name}”?`" :busy="deleting" :error="deleteError"
      @cancel="askDelete = false; deleteError = ''" @confirm="remove"
      danger :message="deleteSays(photos.length)" />
  </div>
</template>

<script setup>
import Skeleton from '../components/ui/Skeleton.vue'
import Message from '../components/ui/Message.vue'
import BackRow from '../components/BackRow.vue'
import Icon from '../components/ui/Icon.vue'
import Menu from '../components/ui/Menu.vue'
import Switch from '../components/ui/Switch.vue'
import Button from '../components/ui/Button.vue'
import { computed, nextTick, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import ConfirmSheet from '../components/ui/ConfirmSheet.vue'
import EditItemSheet from '../components/item/EditItemSheet.vue'
import ItemPhotos from '../components/item/ItemPhotos.vue'
import PhotoViewer from '../components/item/PhotoViewer.vue'
import ItemCollections from '../components/ItemCollections.vue'
import ItemSets from '../components/ItemSets.vue'
import UploadList from '../components/UploadList.vue'
import { ConflictError } from '../lib/api'
import { api } from '../lib/backend'
import { candidateLine } from '../lib/catalog'
import { POLL_MS, cutoutProgress, cutoutSignature, mergePhotos, shouldPoll, stampSigned } from '../lib/cutouts'
import { categoryFields, categoryPath, loadCategories } from '../lib/categories'
import { attributeRows } from '../lib/fields'
import { itemThanks, nextNeeded, todayIso } from '../lib/groupings'
import { itemThankRows, rowMarkSays, rowMarkedSays, rowsBody, sentWords } from '../lib/givers'
import { ITEM_MENU, detailCells, deleteSays, itemSubline } from '../lib/itemPage'
import { detailRows, keepNames } from '../lib/item'
import { forgetCover, setCover } from '../lib/photos'
import { TINT_CLASSES as TINTS, tintFor, tintWash } from '../lib/thumb'
import { coverTurnStyle } from '../lib/turn'
import { standInPicture, takeHandoff } from '../lib/growHandoff'
import { useUploads } from '../lib/uploads'

const props = defineProps({ id: { type: String, required: true } })
const router = useRouter()

const item = ref(null)
const photos = ref([])
const loading = ref(true)
const error = ref('')
const notFound = ref(false)
const notice = ref('')
const photoError = ref('')
// V4 check, fix 1: the tapped tile's picture, drawn as the frame while the item loads ({ name, pic }), or null.
const standIn = ref(null)

async function load() {
  const id = props.id
  loading.value = true
  error.value = ''
  notFound.value = false
  const h = takeHandoff('item', id)
  standIn.value = standInPicture(h) ? { name: h.name, pic: standInPicture(h) } : null
  try {
    const [it] = await Promise.all([api.getItem(id), loadCategories()])
    if (id !== props.id) return // another item was opened meanwhile: its own load shows it
    item.value = it
    await Promise.all([loadPhotos(), loadRelease(it.release_id), loadFields(it.category_id)])
  } catch (e) {
    if (id !== props.id) return
    if (e.status === 404) notFound.value = true
    else error.value = e.message
  } finally {
    if (id === props.id) loading.value = false
  }
}
// The release's works, read once with the item: one film, or a box set's films in order. Nothing shows if it fails.
// R1: and its full price (`release`: {msrp, msrp_currency}), for the price rows and the edit form's Full price.
const works = ref([])
const release = ref(null)
async function loadRelease(releaseId) {
  const id = props.id
  works.value = []
  release.value = null
  if (!releaseId) return
  try {
    const got = await api.getRelease(releaseId)
    if (id !== props.id) return // a late answer for an item no longer open is dropped
    works.value = got.works || []
    release.value = { id: got.id, msrp: got.msrp ?? null, msrp_currency: got.msrp_currency ?? null }
  } catch { /* the item still shows; the catalog line and the full price are extra */ }
}
const WORK_LABEL = { movie: 'Film', tv: 'Show', book: 'Book', game: 'Game' }
const workLabel = computed(() => WORK_LABEL[works.value[0]?.kind] || 'In the shared catalog')

// The category's fields, for their labels and order in the details.
const fields = ref([])
let fieldsFor = null
async function loadFields(categoryId) {
  fieldsFor = categoryId
  let got = []
  try { got = await categoryFields(categoryId) } catch { /* the values still show, by their keys */ }
  if (fieldsFor === categoryId) fields.value = got
}

async function loadPhotos() {
  const id = props.id
  const seq = ++photosSeq
  photoError.value = ''
  try {
    const got = await api.listPhotos(id)
    if (id !== props.id) return // review: a late list for an item no longer open is dropped, not shown or cached as this one's
    if (seq !== photosSeq) return // V4a review fix 7: a newer ask answers instead
    noteMove(got, id)
    photos.value = stampSigned(got)
    const main = got.find((p) => p.url)
    setCover(id, main?.url ?? null, main?.turn ?? 0, main)
    if (shownIndex.value >= photos.value.length) shownIndex.value = 0
    schedulePoll()
  } catch (e) {
    if (id !== props.id) return
    photoError.value = `Could not load photos. ${e.message}`
  }
}

// ---- V4a (section 6.4): the cutout progress line. While a photo with Cut out on waits or is being cut out, the page asks
// again every few seconds (keeping the signed URLs it shows, so nothing reloads), never while the tab is hidden, and stops
// once none wait. "Waiting for the cutout worker" after two minutes with no change, from the server's times or, if later,
// the last change this page saw.
const now = ref(Date.now())
const seenMove = ref(0)
let lastSig = ''
let pollTimer = null
// Each ask for the photos gets a number; an answer that comes back after a newer ask began is dropped (V4a review fix 7:
// a slow poll would otherwise bring back a photo deleted meanwhile).
let photosSeq = 0
let sigFor = null
const progress = computed(() => cutoutProgress(photos.value, { now: now.value, seenMove: seenMove.value }))
function noteMove(list, id) {
  if (sigFor !== id) { sigFor = id; lastSig = ''; seenMove.value = 0 } // another item: its own clock
  const sig = cutoutSignature(list)
  if (lastSig && sig !== lastSig) seenMove.value = Date.now()
  lastSig = sig
}
function stopPolling() {
  clearTimeout(pollTimer)
  pollTimer = null
}
function schedulePoll() {
  stopPolling()
  now.value = Date.now()
  if (!shouldPoll(photos.value) || document.visibilityState === 'hidden') return
  pollTimer = setTimeout(pollPhotos, POLL_MS)
}
async function pollPhotos() {
  pollTimer = null
  const id = props.id
  const seq = ++photosSeq
  try {
    const got = await api.listPhotos(id)
    if (id !== props.id || seq !== photosSeq) return // a newer ask answers (and schedules the next round)
    noteMove(got, id)
    photos.value = mergePhotos(photos.value, got)
  } catch { /* asked again on the next round */ }
  if (id === props.id && seq === photosSeq) schedulePoll()
}
function onVisibility() {
  if (document.visibilityState === 'hidden') stopPolling()
  else if (shouldPoll(photos.value)) pollPhotos()
}
document.addEventListener('visibilitychange', onVisibility)
onBeforeUnmount(stopPolling)
onBeforeUnmount(() => document.removeEventListener('visibilitychange', onVisibility))

const retrying = ref(false)
async function retryCutouts(ids) {
  if (retrying.value) return
  retrying.value = true
  photoError.value = ''
  try {
    for (const pid of ids) {
      try { await api.retryCutout(pid) } catch (e) { if (e.status !== 404 && e.status !== 409) throw e }
    }
    await loadPhotos()
  } catch (e) {
    photoError.value = `Couldn't try the cutout again. ${e.message}`
  } finally {
    retrying.value = false
  }
}

const subline = computed(() => itemSubline(item.value, categoryPath))
const cells = computed(() => detailCells(
  attributeRows(fields.value, item.value?.attributes || {}), detailRows(item.value, release.value), Boolean(thanksChoice.value)))

// ---- 1 to 3: which photo shows, the view's own turn (forgotten on leaving the page), full screen and Make main.
const shownIndex = ref(0)
const viewTurns = reactive({})   // photo id -> degrees on top of its stored turn, a running count (each tap turns on)
const viewing = ref(false)
let viewerOpener = null
function resetView() {
  shownIndex.value = 0
  for (const k of Object.keys(viewTurns)) delete viewTurns[k]
  viewing.value = false
}
function turnView(photoId) { viewTurns[photoId] = (viewTurns[photoId] || 0) + 90 }
function openFull(opener) {
  viewerOpener = opener ?? null
  viewing.value = true
}
// Back to the button that opened it; if the photos changed under it, the frame's photo.
const photosEl = ref(null)
const viewerReturn = () => (viewerOpener?.isConnected ? viewerOpener : document.querySelector('[data-frame-photo][data-current]'))

const makingMain = ref(false)
async function makeMain(photoId) {
  if (makingMain.value) return
  const id = props.id
  makingMain.value = true
  photoError.value = ''
  try {
    await api.makeMainPhoto(photoId)
    // Review: the photo you are looking at now (you may have picked another while it saved) stays shown after the reorder.
    const looking = photos.value[shownIndex.value]?.id
    await loadPhotos()
    if (id !== props.id) return
    const keep = looking ?? photoId
    shownIndex.value = Math.max(0, photos.value.findIndex((p) => p.id === keep))
    if (keep !== photoId) return
    // Make main goes once the shown photo is the main one: focus moves to its thumbnail, not lost to the page.
    await nextTick()
    document.querySelector(`[data-item-photos] [data-photo-id="${photoId}"]`)?.focus({ preventScroll: true })
  } catch (e) {
    if (e.status === 404) await loadPhotos()
    photoError.value = e.status === 404 ? "That photo isn't there any more." : `Couldn't make it the main photo. ${e.message}`
  } finally {
    makingMain.value = false
  }
}

// Adding photos: the dashed slot after the thumbnails.
const uploads = useUploads()
async function addPhotos(files) {
  uploads.add(files)
  await uploads.run(props.id)
  uploads.clearDone()
  await loadPhotos()
}

// ---- Edit (the sheet saves; the page shows what it saved)
const editing = ref(false)
function openEdit() {
  notice.value = '' // an earlier "Saved." or "Your edits were discarded." is not about this edit
  editing.value = true
}
function onSaved({ item: saved, fullPrice: fp }) {
  item.value = saved
  if (fp && fp.msrp !== null && fp.msrp !== undefined && release.value) {
    release.value = { ...release.value, msrp: fp.msrp, msrp_currency: fp.msrp_currency }
  }
  if (saved.category_id !== fieldsFor) loadFields(saved.category_id)
}
async function onPhotosChanged() {
  const shownId = photos.value[shownIndex.value]?.id
  for (const k of Object.keys(viewTurns)) delete viewTurns[k] // the stored turns changed: the view starts from them
  await loadPhotos()
  shownIndex.value = Math.max(0, photos.value.findIndex((p) => p.id === shownId))
}
const scrollTop = () => window.scrollTo({ top: 0 })

// ---- CK2: "Needs a thank-you". A flip saves at once, through the item's version check; one that matches the occasion
// goes back to following it.
const thanksChoice = computed(() => itemThanks(item.value))
const savingNeeds = ref(false)
const needsError = ref('')
async function setNeeds(on) {
  if (savingNeeds.value || !item.value) return
  savingNeeds.value = true
  needsError.value = ''
  notice.value = ''
  try {
    const { full_price: _fp, ...row } = await api.updateItem(props.id, { version: item.value.version, thank_you_needed: nextNeeded(item.value, on) })
    item.value = keepNames(row, item.value)
    // G1: which givers' thank-yous are still to send follows the switch (the server's rule), so they're read again.
    try { item.value = await api.getItem(props.id) } catch { /* the switch is saved; the rows catch up on the next visit */ }
  } catch (e) {
    if (e instanceof ConflictError) {
      // Review: the conflict's row has no occasion or giver names (nor the occasion's switch), so the item is read
      // again with them: after a merge elsewhere the line and the next flip follow the occasion it has now.
      try {
        item.value = await api.getItem(props.id)
      } catch {
        item.value = keepNames(e.current, item.value)
      }
      needsError.value = 'This was changed somewhere else since this page opened, so nothing was saved. It shows as it is now.'
    } else if (e.status === 404) {
      notFound.value = true
    } else {
      needsError.value = e.message
    }
  } finally {
    savingNeeds.value = false
  }
}

// ---- G1: the thank-yous card, a row per giver. A mark is one call with this item's version; the item is read again.
const thankRowsHere = computed(() => itemThankRows(item.value?.givers))
const openGroups = reactive(new Set())
const toggleGroup = (id) => (openGroups.has(id) ? openGroups.delete(id) : openGroups.add(id))
const asking = ref(false)
const askSent = ref(true)
const askRow = ref(null)
const sentOn = ref('')
const marking = ref(false)
const markError = ref('')
const markNote = ref('')
const says = computed(() => (askRow.value ? rowMarkSays([askRow.value], askSent.value) : { title: '', message: '', confirm: 'Mark sent' }))

function askMark(g, sent) {
  askRow.value = {
    id: item.value.id, name: item.value.name, version: item.value.version, person: g.person, person_name: g.name,
    sent_on: g.sent_on, wants: Boolean(thanksChoice.value?.on),
  }
  askSent.value = sent
  sentOn.value = todayIso()
  markError.value = ''
  markNote.value = ''
  asking.value = true
}

async function confirmMark() {
  if (marking.value || !askRow.value) return
  if (askSent.value && !sentOn.value) { markError.value = 'Pick the day it was sent.'; return }
  marking.value = true
  markError.value = ''
  const r = askRow.value
  try {
    await api.markThankYous(rowsBody([r]), askSent.value, askSent.value ? sentOn.value : null)
    asking.value = false
    item.value = await api.getItem(props.id)
    markNote.value = rowMarkedSays([r], askSent.value)
  } catch (e) {
    if (e.status === 409 || e.status === 404) {
      // Changed elsewhere since this page opened: nothing was saved. The item is read again, as it is now.
      asking.value = false
      try { item.value = await api.getItem(props.id) } catch (err) { if (err.status === 404) notFound.value = true }
      needsError.value = e.message
    } else {
      markError.value = e.message
    }
  } finally {
    marking.value = false
  }
}

// ---- More ⋯ on the back row (VISUAL_DIRECTION section 7, the item page): Edit first (it is also its own button; Ethan,
// 2026-12-09), then Delete.
const MENU = ITEM_MENU
const askDelete = ref(false)
function onMenu(id) {
  if (id === 'edit') openEdit()
  else if (id === 'delete') askDelete.value = true
}
const deleting = ref(false)
const deleteError = ref('')

async function remove() {
  deleting.value = true
  deleteError.value = ''
  try {
    await api.deleteItem(props.id)
    forgetCover(props.id)
    askDelete.value = false
    router.replace('/items')
  } catch (e) {
    if (e.status === 404) return router.replace('/items')
    deleteError.value = e.message
  } finally {
    deleting.value = false
  }
}

// Review: another item opened (Back or Forward from item to item) closes Edit and the confirms, which hold the old
// item's draft and would save or delete onto the new one.
function closeSheets() {
  stopPolling()          // the next item's photos decide whether to ask again
  lastSig = ''
  seenMove.value = 0
  editing.value = false
  askDelete.value = false
  deleteError.value = ''
  asking.value = false
  notice.value = ''
}

// Last, so everything it touches is declared: a new id starts the view afresh and reads the item.
watch(() => props.id, () => { closeSheets(); resetView(); load() }, { immediate: true })
</script>

<style scoped>
.item-page { display: grid; grid-template-columns: minmax(0, 1fr); gap: 20px; }
.left { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; min-width: 0; }
/* V4 check, fix 1: the stand-in frame, drawn from the tapped tile's picture while the item loads: the frame's size, radius and
   card, the picture contained in 84% by 88% over its tint (a cutout with the frame's drop shadow). */
.stand-in {
  position: relative; height: 280px; overflow: hidden; border-radius: 22px; background: rgb(var(--card));
  border: 1px solid rgb(var(--line) / var(--pv-hairline-a)); box-shadow: 0 10px 28px rgb(var(--pv-photo-scrim) / 0.18);
}
.stand-box { position: absolute; left: 8%; top: 6%; width: 84%; height: 88%; }
.stand-box.cut { filter: drop-shadow(0 10px 14px rgb(var(--pv-photo-scrim) / 0.35)); }
/* The colour wash: a radial gradient of the item's tint at 45%, fading to nothing by 72%, behind the top of the page. It hangs
   from the page body (style.css makes that its containing block while it is here) and sits behind everything. */
.item-wash {
  position: absolute; inset: 0 0 auto 0; z-index: -1; height: 560px; pointer-events: none;
  background: radial-gradient(ellipse at 50% 0%, var(--wash) 0%, transparent 72%);
}
/* A laptop: the frame and thumbnails 420 px at the left, the rest at the right. */
@media (min-width: 1024px) {
  .item-page { grid-template-columns: 420px minmax(0, 1fr); gap: 36px; align-items: start; }
  .left { position: sticky; top: 24px; }
  .stand-in { height: 470px; }
}
/* Two columns of details: the label 12 px muted, the value 15 px 600. Long ones take the whole line. */
.details { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 14px 16px; }
.cell { min-width: 0; display: grid; gap: 2px; align-content: start; }
.cell.wide { grid-column: 1 / -1; }
.cell.thanks-cell { display: flex; align-items: center; gap: 12px; }
.dlabel { display: flex; align-items: center; gap: 5px; margin: 0; font-size: 12px; line-height: 1.3; color: rgb(var(--muted)); }
/* G1: From's chips, as the collection chips (a link each). */
.from-chip { @apply inline-flex min-h-[36px] max-w-full items-center gap-1.5 break-words rounded-full bg-chip px-3 py-1 text-sm font-medium text-text no-underline transition-colors; }
.from-chip:hover { @apply bg-raised; }
.from-chip:focus-visible { @apply outline-none ring-2 ring-inset ring-accent; }
.thanks-row { @apply flex min-h-[60px] w-full items-center gap-3 border-t border-line px-4 py-2 text-left text-text; }
.thanks-item:first-child > .thanks-row { @apply border-t-0; }
.thanks-row.inner { @apply pl-11; }
.thanks-head { @apply cursor-pointer border-x-0 border-b-0 bg-transparent; font: inherit; }
.chev { flex: none; color: rgb(var(--muted)); transition: transform 0.15s; }
.chev.open { transform: rotate(90deg); }
@media (prefers-reduced-motion: reduce) { .chev { transition: none; } }
.in-box { display: grid; gap: 4px; margin-top: 14px; padding: 12px 0 0; border-top: 1px solid rgb(var(--line) / var(--pv-hairline-a)); }
.films { list-style: decimal; margin: 0; padding-left: 22px; display: grid; gap: 2px; font-size: 15px; }
.films li, .one { margin: 0; font-weight: 600; overflow-wrap: anywhere; }
</style>
