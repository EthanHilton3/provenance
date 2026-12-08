<template>
  <div class="stack">
    <BackRow name="Items" to="/items">
      <Menu v-if="item && !editing && !loading" :items="MENU" :label="`Options for ${item.name}`" @select="onMenu" />
    </BackRow>

    <div v-if="loading" class="stack">
      <Skeleton variant="block" height="h-48" label="Loading this item" />
      <Skeleton variant="line" :count="3" label="Loading this item" aria-hidden="true" />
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

    <!-- Reading -->
    <template v-else-if="item && !editing">
      <Message v-if="notice" tone="info" live="status">{{ notice }}</Message>

      <header class="title">
        <p class="muted small">{{ categoryPath(item.category_id) }}</p>
        <h1 class="page-title" data-page-title>{{ item.name }}</h1>
      </header>

      <section class="card card-pad stack">
        <CategoryFields :category-id="item.category_id" :model-value="item.attributes || {}" @fields="learnLabels" />
        <!-- R1: prices carry the tag icon (and the saving line, in good); "From" and the thank-you row the gift icon. -->
        <DetailList v-if="basics.length">
          <template v-for="r in basics" :key="r.label || r.value">
            <li v-if="r.tone === 'good'" class="flex min-h-[52px] items-center gap-3 px-3.5 py-1 text-[15px] font-semibold text-good"
              data-saving>
              <Icon :name="r.icon" :size="16" />
              <span class="min-w-0 break-words py-2">{{ r.value }}</span>
            </li>
            <!-- G1 (board 1): "From" is a chip per giver; a group by its own name, with the group icon, opens its page. -->
            <DetailRow v-else-if="r.id === 'from'" read-only :label="r.label" :value="r.value" :icon="r.icon" data-from-row>
              <template #value>
                <span class="inline-flex flex-wrap items-center justify-end gap-1.5">
                  <RouterLink v-for="c in r.chips" :key="c.key" :to="c.to" class="from-chip" :data-from-chip="c.kind">
                    <Icon v-if="c.kind === 'group'" name="group" :size="16" class="shrink-0 text-muted" />{{ c.name }}
                  </RouterLink>
                  <span v-if="r.value" class="text-muted">{{ r.chips.length ? `· ${r.value}` : r.value }}</span>
                </span>
              </template>
            </DetailRow>
            <DetailRow v-else read-only :label="r.label" :value="r.value" :icon="r.icon" />
            <!-- CK2: "Needs a thank-you", under "From": it follows the occasion unless set for this one. Only a gift asks. -->
            <li v-if="r.id === 'from' && thanksChoice" class="flex min-h-[52px] items-center gap-3 px-3.5 py-1 text-[15px] font-medium text-text"
                data-needs-thanks>
              <Icon name="gift" :size="16" class="text-faint" />
              <span class="min-w-0 flex-1 py-2">
                <span id="needs-thanks" class="block">Needs a thank-you</span>
                <span class="mt-0.5 block break-words text-[13px] font-normal leading-snug text-muted">{{ thanksChoice.line }}</span>
              </span>
              <Switch :model-value="thanksChoice.on" labelledby="needs-thanks" :disabled="savingNeeds" @update:model-value="setNeeds" />
            </li>
          </template>
        </DetailList>
        <Message v-if="needsError" tone="stop">{{ needsError }}</Message>
        <p v-if="!basics.length && !Object.keys(item.attributes || {}).length" class="muted small">
          No details yet. Tap Edit to add some.
        </p>
        <!-- The shared release's works (F5): a box set lists every film in it, in order. -->
        <div v-if="works.length" class="in-box">
          <p class="label">{{ works.length > 1 ? `In this box · ${works.length} films` : workLabel }}</p>
          <ol v-if="works.length > 1" class="films">
            <li v-for="w in works" :key="w.id">{{ candidateLine(w) }}</li>
          </ol>
          <p v-else class="one">{{ candidateLine(works[0]) }}</p>
        </div>
      </section>

      <!-- G1 (board 1): the thank-yous, one row per person (Mark sent, or the date and Undo); a group's people fold under
           one row, "Aunts and Uncles · 4 of 6 sent". Each mark asks first in CK2's sheet, starting on Cancel, with Sent on. -->
      <section v-if="thankRowsHere.length" class="card grid" aria-labelledby="item-thanks-h" data-item-thanks>
        <h2 id="item-thanks-h" class="thanks-h m-0 flex min-h-[52px] items-center gap-2 px-4 text-[17px] font-semibold text-text">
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

      <!-- S15b: In sets and In collections (VISUAL_DIRECTION section 7, the item page's parts 7 and 8); U3 moves them. -->
      <ItemSets :item-id="props.id" :item-name="item.name" />
      <ItemCollections :item-id="props.id" :item-name="item.name" />

      <section class="stack">
        <h2>Photos <span v-if="photos.length" class="muted small">{{ photos.length }}</span></h2>
        <Message v-if="photoError" tone="stop" live="none">{{ photoError }}</Message>
        <ul v-if="photos.length" class="photos">
          <li v-for="p in photos" :key="p.id">
            <button class="ph" :data-photo-id="p.id" :aria-label="`Open photo ${photos.indexOf(p) + 1}`" @click="viewing = p">
              <img v-if="p.url" :src="p.url" alt="" loading="lazy" />
              <span v-else class="missing small">Missing</span>
            </button>
          </li>
        </ul>
        <p v-else-if="!uploads.state.list.length" class="muted small">No photos yet.</p>
        <PhotoPicker :disabled="uploads.busy()" @files="addPhotos" />
        <UploadList :list="uploads.state.list" @remove="uploads.remove" />
      </section>

      <div class="actions">
        <button class="btn btn-primary" @click="startEdit">Edit</button>
      </div>
    </template>

    <!-- Editing -->
    <form v-else-if="item && editing" class="stack" @submit.prevent="save()">
      <h1 class="page-title" data-page-title>Edit</h1>
      <div class="card card-pad">
        <ItemForm v-model:draft="draft" :errors="fieldErrors" :release="release" from edit :saved-givers="savedPicks" />
      </div>

      <ConflictPanel v-if="conflict" :base="base" :current="conflict" :draft="draft" :label-for="(k) => labels[k]"
        :busy="saving" @reload="useTheirs" @overwrite="save(conflict)" />
      <Message v-if="saveError" tone="stop">{{ saveError }}</Message>

      <div v-if="!conflict" class="actions sticky">
        <button type="button" class="btn btn-soft" :disabled="saving" @click="cancelEdit">Cancel</button>
        <button class="btn btn-primary" :disabled="saving || !draft.name.trim() || !draft.category_id || !!priceProblem(draft, release)">
          {{ saving ? 'Saving…' : 'Save' }}
        </button>
      </div>
    </form>

    <!-- G1: marking one giver's thank-you sent, or undoing it, as CK2: asks first, starting on Cancel, with Sent on. -->
    <ConfirmSheet v-model="asking" :title="says.title" :message="says.message" :confirm-label="says.confirm" start-on-cancel
                  :busy="marking" :error="markError" data-mark-sheet @confirm="confirmMark">
      <label v-if="askSent" class="form-row"><span>Sent on</span>
        <input v-model="sentOn" type="date" class="field" :max="todayIso()" required data-sent-on /></label>
    </ConfirmSheet>

    <ConfirmSheet :model-value="askDelete" confirm-label="Delete" :title="`Delete “${item?.name}”?`" :busy="deleting" :error="deleteError"
      @cancel="askDelete = false; deleteError = ''" @confirm="remove"
      danger :message="`The item and its ${photos.length} ${photos.length === 1 ? 'photo' : 'photos'} will be gone for good.`" />

    <ConfirmSheet :model-value="!!photoToDelete" title="Delete this photo?" confirm-label="Delete" :busy="deleting" :error="deleteError"
      :return-focus="photoFocusTarget"
      @cancel="photoToDelete = null; deleteError = ''" @confirm="removePhoto"
      danger message="It can't be brought back." />

    <Teleport to="body">
      <div v-if="viewing" class="viewer" role="dialog" aria-modal="true" aria-label="Photo" @click.self="viewing = null"
        @keydown.esc="viewing = null">
        <img :src="viewing.url" alt="" />
        <div class="viewer-bar">
          <button class="btn btn-soft" @click="photoToDelete = viewing; photoOpenerId = viewing.id; viewing = null">Delete photo</button>
          <button ref="closeBtn" class="btn btn-primary" @click="viewing = null">Close</button>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import Skeleton from '../components/ui/Skeleton.vue'
import Message from '../components/ui/Message.vue'
import BackRow from '../components/BackRow.vue'
import Icon from '../components/ui/Icon.vue'
import Menu from '../components/ui/Menu.vue'
import DetailList from '../components/ui/DetailList.vue'
import DetailRow from '../components/ui/DetailRow.vue'
import Switch from '../components/ui/Switch.vue'
import Button from '../components/ui/Button.vue'
import { computed, nextTick, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import CategoryFields from '../components/CategoryFields.vue'
import ConfirmSheet from '../components/ui/ConfirmSheet.vue'
import ConflictPanel from '../components/ConflictPanel.vue'
import ItemCollections from '../components/ItemCollections.vue'
import ItemForm from '../components/ItemForm.vue'
import ItemSets from '../components/ItemSets.vue'
import PhotoPicker from '../components/PhotoPicker.vue'
import UploadList from '../components/UploadList.vue'
import { ConflictError } from '../lib/api'
import { api } from '../lib/backend'
import { candidateLine } from '../lib/catalog'
import { categoryFields, categoryPath, cleanDraft, loadCategories } from '../lib/categories'
import { itemThanks, nextNeeded, todayIso } from '../lib/groupings'
import { itemThankRows, picksFromGivers, rowMarkSays, rowMarkedSays, rowsBody, sentWords } from '../lib/givers'
import { loadGroups } from '../lib/groups'
import { loadPeople } from '../lib/people'
import { buildPatch, detailRows, draftFrom, keepNames } from '../lib/item'
import { fullPriceNote, priceProblem } from '../lib/money'
import { forgetCover, setCover } from '../lib/photos'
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

async function load() {
  const id = props.id
  loading.value = true
  error.value = ''
  notFound.value = false
  try {
    const [it] = await Promise.all([api.getItem(id), loadCategories()])
    if (id !== props.id) return // another item was opened meanwhile: its own load shows it
    item.value = it
    await Promise.all([loadPhotos(), loadRelease(it.release_id)])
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

async function loadPhotos() {
  photoError.value = ''
  try {
    photos.value = await api.listPhotos(props.id)
    setCover(props.id, photos.value.find((p) => p.url)?.url ?? null)
  } catch (e) {
    photoError.value = `Could not load photos. ${e.message}`
  }
}
watch(() => props.id, load, { immediate: true })

const basics = computed(() => detailRows(item.value, release.value))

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

// Field labels for the conflict panel, from every category this item has been in during the edit.
const labels = ref({})
function learnLabels(fields) {
  for (const f of fields) labels.value[f.key] = f.label
}
const learnCategory = (id) => categoryFields(id).then(learnLabels).catch(() => {})

// ---- Editing, with optimistic locking: `base` is the item as loaded, and its version goes with the save.
const editing = ref(false)
const base = ref(null)
const draft = ref(null)
const saving = ref(false)
const saveError = ref('')
const fieldErrors = ref({})
const conflict = ref(null) // the current row after a 409
const savedPicks = computed(() => picksFromGivers(base.value?.givers))

function startEdit() {
  notice.value = ''
  base.value = item.value
  draft.value = draftFrom(item.value)
  conflict.value = null
  saveError.value = ''
  fieldErrors.value = {}
  editing.value = true
  learnCategory(item.value.category_id)
}
function cancelEdit() {
  editing.value = false
  conflict.value = null
}

/** Saves the draft. With `onto` (the current row after a 409) only your changed fields go, on their version. */
async function save(onto) {
  saveError.value = ''
  fieldErrors.value = {}
  // R1 review: a price that can't be saved holds the save (its field says why), so nothing is dropped silently.
  if (priceProblem(draft.value, release.value)) {
    saveError.value = 'Some details need fixing. See the messages next to the fields.'
    return
  }
  const patch = buildPatch(base.value, await cleanDraft(draft.value), onto || base.value)
  // After a 409 the item is the conflict's row (G1 review: it carries the givers now), so a save that doesn't send
  // givers shows theirs, not the ones this page loaded.
  const shown = onto ? keepNames(onto, item.value) : item.value
  if (!patch) {
    if (onto) item.value = shown
    editing.value = false
    conflict.value = null
    return
  }
  saving.value = true
  try {
    const { full_price: fp, ...row } = await api.updateItem(props.id, patch)
    item.value = keepNames(row, shown) // the save's row has no occasion name (nor givers, unless it sent them)
    if (fp && fp.msrp !== null && fp.msrp !== undefined && release.value) {
      release.value = { ...release.value, msrp: fp.msrp, msrp_currency: fp.msrp_currency }
    }
    editing.value = false
    conflict.value = null
    notice.value = ['Saved.', fullPriceNote(fp)].filter(Boolean).join(' ')
    window.scrollTo({ top: 0 })
  } catch (e) {
    if (e instanceof ConflictError) {
      // Someone saved after we loaded (or, on "save on top", saved again in between): show what they changed.
      // `base` stays the row you loaded, so "your changes" never include fields only they touched.
      conflict.value = e.current
      learnCategory(e.current.category_id)
      // The panel sits under a long form: bring it on screen, or on a phone the Save tap looks like it did nothing.
      await nextTick()
      document.querySelector('.conflict')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    } else if (e.status === 404) {
      notFound.value = true
      editing.value = false
    } else {
      saveError.value = e.message
      fieldErrors.value = e.fields || {}
      // G1 review: givers refused (someone was deleted or merged, or a group emptied, elsewhere). Nothing was saved, so
      // the page keeps its version; the picker's lists are read again so the next pick is from who is there now.
      if (e.status === 422 && e.body?.detail?.reason) { loadPeople({ fresh: true }); loadGroups({ fresh: true }) }
    }
  } finally {
    saving.value = false
  }
}

function useTheirs() {
  item.value = keepNames(conflict.value, item.value)
  conflict.value = null
  editing.value = false
  notice.value = 'Showing the latest saved version. Your edits were discarded.'
  window.scrollTo({ top: 0 })
}

// ---- Photos
const uploads = useUploads()
async function addPhotos(files) {
  uploads.add(files)
  await uploads.run(props.id)
  uploads.clearDone()
  await loadPhotos()
}

const viewing = ref(null)
const closeBtn = ref(null)
watch(viewing, async (v) => { if (v) { await nextTick(); closeBtn.value?.focus() } })

const photoToDelete = ref(null)
// The photo viewer's Delete button is gone by the time its confirm closes, so focus goes back to the photo's thumbnail (or the first one).
let photoOpenerId = null
const photoFocusTarget = () => document.querySelector(`[data-photo-id="${photoOpenerId}"]`) || document.querySelector('.photos .ph')
const askDelete = ref(false)

// The More menu on the back row (VISUAL_DIRECTION section 7, the item page): Edit, and Delete last under a line.
const MENU = [
  { id: 'edit', label: 'Edit', icon: 'pencil' },
  { id: 'delete', label: 'Delete', icon: 'trash', danger: true },
]
function onMenu(id) {
  if (id === 'edit') startEdit()
  else if (id === 'delete') askDelete.value = true
}
const deleting = ref(false)
const deleteError = ref('')

async function removePhoto() {
  deleting.value = true
  deleteError.value = ''
  try {
    await api.deletePhoto(photoToDelete.value.id)
    photoToDelete.value = null
    await loadPhotos()
  } catch (e) {
    deleteError.value = e.message
  } finally {
    deleting.value = false
  }
}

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
</script>

<style scoped>
.title { display: grid; gap: 4px; }
.title h1 { overflow-wrap: anywhere; }
h2 { display: flex; gap: 8px; align-items: baseline; }
/* G1: From's chips, as the collection chips (a link each); the thank-yous card's rows, as CK2's. */
.from-chip { @apply inline-flex min-h-[36px] max-w-full items-center gap-1.5 break-words rounded-full bg-chip px-3 py-1 text-sm font-medium text-text no-underline transition-colors; }
.from-chip:hover { @apply bg-raised; }
.from-chip:focus-visible { @apply outline-none ring-2 ring-inset ring-accent; }
/* The page's h2 rule lines things up on the baseline; this heading centres its icon and words in its 52 px. */
.thanks-h { align-items: center; }
.thanks-row { @apply flex min-h-[60px] w-full items-center gap-3 border-t border-line px-4 py-2 text-left text-text; }
.thanks-item:first-child > .thanks-row { @apply border-t-0; }
.thanks-row.inner { @apply pl-11; }
.thanks-head { @apply cursor-pointer border-x-0 border-b-0 bg-transparent; font: inherit; }
.chev { flex: none; color: rgb(var(--muted)); transition: transform 0.15s; }
.chev.open { transform: rotate(90deg); }
@media (prefers-reduced-motion: reduce) { .chev { transition: none; } }
.in-box { display: grid; gap: 4px; padding: 10px 0 0; border-top: 1px solid rgb(var(--line) / var(--pv-hairline-a)); }
.films { list-style: decimal; margin: 0; padding-left: 22px; display: grid; gap: 2px; }
.films li, .one { margin: 0; font-weight: 600; overflow-wrap: anywhere; }

.photos { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
.ph { display: block; width: 100%; aspect-ratio: 1; padding: 0; border: 0; border-radius: 10px; overflow: hidden; background: rgb(var(--chip)); cursor: zoom-in; }
.ph img { width: 100%; height: 100%; object-fit: cover; }
.missing { display: grid; place-items: center; height: 100%; color: rgb(var(--faint)); }

.actions { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.actions > .btn:only-child { grid-column: 1 / -1; }
.sticky {
  /* Above the phone's tab bar (which already clears the home indicator); on a laptop, above the home indicator itself. */
  position: sticky; bottom: var(--pv-nav-h); padding: 12px 0 calc(max(0px, env(safe-area-inset-bottom, 0px) - var(--pv-nav-h)) + 12px);
  background: linear-gradient(to top, rgb(var(--ground)) 70%, transparent);
}

.viewer {
  position: fixed; inset: 0; z-index: 60; display: grid; grid-template-rows: 1fr auto; gap: 12px;
  padding: calc(env(safe-area-inset-top) + 12px) 12px calc(env(safe-area-inset-bottom) + 12px);
  background: rgb(var(--pv-photo-scrim) / 0.92);
}
.viewer img { width: 100%; height: 100%; object-fit: contain; min-height: 0; }
.viewer-bar { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; max-width: 520px; width: 100%; margin: 0 auto; }
</style>
