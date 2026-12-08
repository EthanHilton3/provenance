<!--
  The confirmation grid for one group photo: one row per item the AI found, quick to scan on a phone. Tick the rows
  to keep, fix a name inline, answer "sealed?" with one tap, open a row for every field (category included), remove
  rows, add what the AI missed, then save the selected rows together. Each saved item gets the photo.

  Category: from the item's kind (lib/intake.js KIND_CATEGORY), changeable per row; a box set has none until you
  choose. Volume numbers, editions and sealed are always marked as guesses: the tested models miss them often.
-->
<template>
  <div class="grid-review">
    <IntakePhoto :url="job.photo?.url || ''" class="photo" />

    <div class="stack">
      <Message v-if="job.status === 'failed'" tone="warn">
        The AI couldn't read this photo<span v-if="job.error">: {{ job.error.replace(/\.\s*$/, '') }}</span>. Add the items by hand; each gets the photo.
      </Message>
      <div v-else class="summary">
        <p><strong>{{ found }} {{ found === 1 ? 'item' : 'items' }} found.</strong> Untick anything you don't want to save.</p>
        <p v-if="unidentified" class="muted small">
          The AI also saw {{ unidentified }} {{ unidentified === 1 ? 'thing' : 'things' }} it couldn't identify. Add
          {{ unidentified === 1 ? 'it' : 'them' }} with "Add an item the AI missed".
        </p>
        <p v-if="notes" class="muted small">AI note: {{ notes }}</p>
      </div>

      <OccasionPicker v-model="occasionId" label="All from an occasion" none-label="No occasion" :disabled="busy || !!already" />

      <div v-if="rows.length" class="row tools">
        <button type="button" class="btn btn-quiet btn-sm" @click="selectAll(true)">Select all</button>
        <button type="button" class="btn btn-quiet btn-sm" @click="selectAll(false)">None</button>
        <span class="spacer" />
        <span class="muted small">{{ selectedCount }} selected</span>
      </div>

      <Skeleton v-if="!ready" variant="card" label="Preparing the list" />
      <ul v-else class="rows">
        <li v-for="r in rows" :key="r.key" class="r card" :class="{ off: !r.selected, open: r.open, err: rowErrors[r.key] }">
          <label class="pick">
            <input v-model="r.selected" type="checkbox" :aria-label="`Save ${r.draft.name || 'this item'}`" :disabled="busy" />
          </label>
          <div class="main">
            <input v-if="!r.open" class="input name" :class="{ flagged: r.flags.name }" :value="r.draft.name" maxlength="300" placeholder="Name"
              aria-label="Name" :disabled="busy" @input="onRow(r, { ...r.draft, name: $event.target.value })" />
            <div class="meta">
              <button type="button" class="cat" :class="{ missing: !r.draft.category_id }" @click="r.open = true">
                {{ r.draft.category_id ? categoryPath(r.draft.category_id) : 'Pick a category' }}
              </button>
              <button v-for="n in notesFor(r)" :key="n" type="button" class="flag-note as-btn" @click="r.open = true">{{ n }}</button>
              <Chip v-if="owned[r.key]?.length" mode="action" tone="accent" data-owned-mark :aria-expanded="ownedOpen === r.key"
                @click="ownedOpen = ownedOpen === r.key ? null : r.key"><Icon name="box" :size="14" :stroke="2.2" />You have this</Chip>
            </div>
            <OwnedQuestion v-if="ownedOpen === r.key && owned[r.key]?.length" :matches="owned[r.key]" :format="formatOf(r)"
              :nudge="ownedNudge" :busy="busy" another-label="Keep it in the list" row @another="keepRow(r)" @leave="leaveRow(r)" />
            <div v-if="r.draft.sealed === null && !r.open" class="sealed" role="group" :aria-labelledby="`sealed-${r.key}`">
              <span :id="`sealed-${r.key}`" class="small muted">Sealed?</span>
              <Chip mode="action" @click="onRow(r, { ...r.draft, sealed: true })">Sealed</Chip>
              <Chip mode="action" @click="onRow(r, { ...r.draft, sealed: false })">Opened</Chip>
            </div>
            <p v-if="r.source" class="where small muted">
              {{ r.source.position }}<template v-if="r.source.text_read_on_item"> · read “{{ r.source.text_read_on_item }}”</template>
            </p>
            <p v-if="rowErrors[r.key]" class="field-error" role="alert">{{ Object.values(rowErrors[r.key])[0] }}</p>
            <div v-if="r.open" class="editor">
              <ItemForm :draft="r.draft" :flags="r.flags" :errors="rowErrors[r.key] || {}" @update:draft="onRow(r, $event)" />
              <button type="button" class="btn btn-soft btn-block" @click="r.open = false">Done</button>
            </div>
          </div>
          <div class="side">
            <button v-if="!r.open" type="button" class="btn btn-quiet btn-sm" :aria-label="`Edit ${r.draft.name || 'this item'}`" @click="r.open = true">Edit</button>
            <button type="button" class="btn btn-quiet btn-sm" :aria-label="`Remove ${r.draft.name || 'this item'}`" :disabled="busy" @click="remove(r)"><Icon name="close" :size="18" /></button>
          </div>
        </li>
      </ul>

      <button type="button" class="btn btn-soft btn-block" :disabled="busy || !!already" @click="addMissed">+ Add an item the AI missed</button>

      <Message v-if="ownedNote && !already" tone="info" icon="box" live="status">{{ ownedNote }}</Message>
      <Message v-if="already" tone="info" live="status">
        Already saved, from another tab or an earlier tap:
        <RouterLink v-for="it in already" :key="it.id" :to="`/items/${it.id}`" class="saved-link">{{ it.name }}</RouterLink>
      </Message>
      <Message v-else-if="error" tone="stop">{{ error }}</Message>
    </div>

    <div class="save-bar">
      <template v-if="!already">
        <button type="button" class="btn btn-danger-quiet" :disabled="busy" @click="asking = true">Discard</button>
        <button type="button" class="btn btn-primary" :disabled="busy || !readyCount" @click="save">
          {{ busy ? 'Saving…' : readyCount ? `Save ${readyCount} ${readyCount === 1 ? 'item' : 'items'}` : 'Nothing to save' }}
        </button>
        <p v-if="blocked" class="small hint">{{ blocked }}</p>
      </template>
      <button v-else type="button" class="btn btn-primary next" @click="$emit('finished', { saved: 0 })">Next</button>
    </div>

    <ConfirmSheet :model-value="asking" title="Discard this photo?" confirm-label="Discard" :busy="busy" :error="discardError"
      @cancel="asking = false; discardError = ''" @confirm="discard"
      danger message="The photo and the whole list are deleted. Nothing is saved." />
  </div>
</template>

<script setup>
import Chip from './ui/Chip.vue'
import Skeleton from './ui/Skeleton.vue'
import Message from './ui/Message.vue'
import Icon from './ui/Icon.vue'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import ConfirmSheet from './ui/ConfirmSheet.vue'
import IntakePhoto from './IntakePhoto.vue'
import ItemForm from './ItemForm.vue'
import OccasionPicker from './OccasionPicker.vue'
import OwnedQuestion from './OwnedQuestion.vue'
import { api } from '../lib/backend'
import { categories, categoryFields, categoryPath, cleanDraft, loadCategories } from '../lib/categories'
import { categoryIdForKind, clearFlags, confirmItem, foundToDraft, itemErrors, noteFor, readyRows } from '../lib/intake'
import { forgetDraft, loadDraft, saveDraft } from '../lib/intakeDrafts'
import { emptyDraft } from '../lib/item'
import { candidateOf, checkRows, checkRowsCached, unseen } from '../lib/owned'

const props = defineProps({ job: { type: Object, required: true } })
const emit = defineEmits(['finished'])

const scene = computed(() => (props.job.status === 'needs_review' ? props.job.card : null))
const found = computed(() => scene.value?.items?.length ?? 0)
const unidentified = computed(() => scene.value?.visible_but_unidentifiable ?? 0)
const notes = computed(() => scene.value?.notes || '')

const rows = ref([])
const occasionId = ref(props.job.occasion_id || '')
const ready = ref(false)
let seq = 0

const fieldsOf = (id) => (id ? categoryFields(id).catch(() => []) : Promise.resolve([]))

onMounted(async () => {
  await loadCategories().catch(() => {})
  const kept = loadDraft(props.job.id)
  if (kept?.kind === 'group') {
    rows.value = kept.rows
    occasionId.value = kept.occasionId ?? occasionId.value
    seq = Math.max(0, ...rows.value.map((r) => r.key))
  } else {
    const all = Object.values(categories.byId)
    rows.value = await Promise.all((scene.value?.items || []).map(async (it) => {
      const catId = categoryIdForKind(it.kind, all)
      const { draft, flags } = foundToDraft(it, catId, await fieldsOf(catId))
      return { key: ++seq, source: it, draft, flags, selected: true, open: false }
    }))
  }
  ready.value = true
})

watch([rows, occasionId], () => {
  if (ready.value) saveDraft(props.job.id, { kind: 'group', rows: rows.value, occasionId: occasionId.value })
}, { deep: true })

const notesFor = (r) => [...new Set(Object.keys(r.flags).map(noteFor))]

async function onRow(r, next) {
  const before = r.draft
  r.flags = clearFlags(before, next, r.flags)
  r.draft = next
  // A new category: put the AI's details into that category's fields, keeping everything else you edited.
  if (next.category_id !== before.category_id && r.source) {
    const remade = foundToDraft(r.source, next.category_id, await fieldsOf(next.category_id))
    if (r.draft.category_id !== next.category_id) return // changed again while loading
    r.draft = { ...r.draft, attributes: remade.draft.attributes }
    const kept = Object.fromEntries(Object.entries(r.flags).filter(([k]) => !k.startsWith('attributes.')))
    r.flags = { ...kept, ...Object.fromEntries(Object.entries(remade.flags).filter(([k]) => k.startsWith('attributes.'))) }
  }
}

const selectAll = (on) => { for (const r of rows.value) r.selected = on }
const remove = (r) => { rows.value = rows.value.filter((x) => x !== r) }
function addMissed() {
  rows.value.push({ key: ++seq, source: null, draft: emptyDraft(''), flags: {}, selected: true, open: true })
}

const selectedCount = computed(() => rows.value.filter((r) => r.selected).length)
const readyCount = computed(() => readyRows(rows.value).length)
const blocked = computed(() => {
  const n = rows.value.filter((r) => r.selected && !r.draft.category_id).length
  const m = rows.value.filter((r) => r.selected && !r.draft.name.trim()).length
  const parts = [n && `${n} need a category`, m && `${m} need a name`].filter(Boolean)
  return parts.length ? `${parts.join(', ')}; ${n + m === 1 ? 'it is' : 'they are'} left out until fixed.` : ''
})

const busy = ref(false)
const error = ref('')
const rowErrors = ref({})
const already = ref(null)

// --- AO: Already own it? Each row is checked against my own items; a match marks the row "You have this" and the
// row stays selected. Tapping the mark asks; nothing is unticked, merged or skipped for me.
const owned = ref({})          // row key -> my matching items, strongest first
const ownedOpen = ref(null)    // the row whose question is open
const ownedNudge = ref(0)      // when Save last asked (ms)
const ownedNote = ref('')      // what Save found, above the save bar
const seenByRow = new Map()    // row key -> item ids shown for that row
let ownedSeq = 0
let ownedTimer = null
// The row's own job is left out: a row saved earlier from this photo isn't "something you have" (AO review).
const rowCandidate = (r) => candidateOf({ draft: r.draft, excludeJob: props.job.id })
const ownedCache = new Map()   // a row's candidate (JSON) -> its matches, so an edit sends only that row
const formatOf = (r) => (typeof r.draft.attributes?.format === 'string' ? r.draft.attributes.format : '')

function noteSeen(found) {
  for (const [key, ms] of Object.entries(found)) {
    const seen = seenByRow.get(Number(key)) || new Set()
    for (const m of ms) seen.add(m.item_id)
    seenByRow.set(Number(key), seen)
  }
}

async function checkOwnedRows() {
  const my = ++ownedSeq
  try {
    const found = await checkRowsCached(ownedCache, rows.value, rowCandidate, (some) => checkRows(api, some, rowCandidate))
    if (my !== ownedSeq) return
    noteSeen(found)
    owned.value = found
  } catch { /* advisory: no marks, and saving still works */ }
}

watch(() => (ready.value && !already.value ? JSON.stringify(rows.value.map((r) => [r.key, rowCandidate(r)])) : null), (key, before) => {
  clearTimeout(ownedTimer)
  if (key === null) return
  if (before === null || before === undefined) checkOwnedRows()
  else ownedTimer = setTimeout(checkOwnedRows, 600)
}, { immediate: true })
onBeforeUnmount(() => { clearTimeout(ownedTimer); ownedSeq++ })   // no late answer for a grid that is gone

function keepRow(r) {      // Keep it in the list: it stays selected and is saved with the others
  r.selected = true
  ownedOpen.value = null
}
function leaveRow(r) {     // Leave this one out: unticked, as the tick box would
  r.selected = false
  ownedOpen.value = null
}

/**
 * The check again on Save (two tabs): rows where something of mine turned up that this list never showed are opened
 * and the save waits for one more tap. Rows already marked save as they are. A failed check never stops the save.
 */
let ownedSaveSeq = 0
async function ownedBeforeSave(chosen) {
  clearTimeout(ownedTimer)
  ownedSeq++                         // a live check still on its way is dropped
  const my = ++ownedSaveSeq          // its own sequence: a live check can't turn it into a "go" (AO review)
  const shown = new Map([...seenByRow].map(([k, v]) => [k, new Set(v)]))
  let found
  try {
    found = await checkRows(api, chosen, rowCandidate)   // always asks the server: the cache may be stale
  } catch {
    return true
  }
  if (my !== ownedSaveSeq) return false
  for (const r of chosen) ownedCache.set(JSON.stringify(rowCandidate(r)), found[r.key] || [])
  const fresh = chosen.filter((r) => unseen(found[r.key], shown.get(r.key) || new Set()).length)
  noteSeen(found)
  owned.value = { ...owned.value, ...found }
  if (!fresh.length) return true
  ownedOpen.value = fresh[0].key
  ownedNudge.value = Date.now()
  ownedNote.value = fresh.length === 1
    ? 'Since this list opened, one of these turned up among your things. Check the marked row, then save again.'
    : `Since this list opened, ${fresh.length} of these turned up among your things. Check the marked rows, then save again.`
  return false
}

async function save() {
  const chosen = readyRows(rows.value)
  if (!chosen.length || busy.value) return
  busy.value = true
  error.value = ''
  ownedNote.value = ''
  rowErrors.value = {}
  if (!(await ownedBeforeSave(chosen))) {
    busy.value = false
    return
  }
  try {
    const items = await Promise.all(chosen.map(async (r) => confirmItem({ ...(await cleanDraft(r.draft)), occasion_id: occasionId.value })))
    const out = await api.confirmIntakeJob(props.job.id, items)
    forgetDraft(props.job.id)
    emit('finished', { saved: out.items.length, items: out.items })
  } catch (e) {
    if (e.status === 409 && e.body?.detail?.job?.status === 'done') {
      forgetDraft(props.job.id)
      already.value = e.body.detail.job.items
      return
    }
    const byIndex = itemErrors(e.body)
    rowErrors.value = Object.fromEntries(Object.entries(byIndex).map(([i, errs]) => [chosen[i].key, errs]))
    for (const r of chosen) if (rowErrors.value[r.key]) r.open = true
    error.value = Object.keys(byIndex).length ? 'Some rows need fixing; they are open above.' : e.message
  } finally {
    busy.value = false
  }
}

const asking = ref(false)
const discardError = ref('')
async function discard() {
  busy.value = true
  discardError.value = ''
  try {
    await api.discardIntakeJob(props.job.id)
    forgetDraft(props.job.id)
    asking.value = false
    emit('finished', { saved: 0 })
  } catch (e) {
    discardError.value = e.message
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.grid-review { display: grid; gap: 16px; padding-bottom: 72px; }
.summary { display: grid; gap: 4px; }
.tools { margin: -8px 0; }
.rows { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
.r { display: grid; grid-template-columns: 36px minmax(0, 1fr) auto; gap: 4px 8px; padding: 8px 8px 8px 4px; align-items: start; }
.r.off { opacity: 0.55; }
.r.off.open { opacity: 1; }
.r.err { border-color: rgb(var(--warn)); }
.pick { display: grid; place-items: center; min-height: var(--tap); cursor: pointer; }
.pick input { width: 22px; height: 22px; accent-color: rgb(var(--accent)); margin: 0; }
.main { display: grid; gap: 6px; min-width: 0; }
.name { font-weight: 600; }
.meta { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.cat {
  min-height: 32px; padding: 2px 10px; border-radius: 8px; border: 1px solid rgb(var(--line) / var(--pv-hairline-a)); background: rgb(var(--chip));
  color: rgb(var(--text)); font: 500 0.85rem var(--pv-font-ui); cursor: pointer; text-align: left;
}
.cat.missing { border: 1px dashed rgb(var(--warn)); color: rgb(var(--warn-text)); background: rgb(var(--warn) / 0.1); }
.as-btn { cursor: pointer; font-family: var(--pv-font-ui); min-height: 32px; }
.sealed { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.where { overflow-wrap: anywhere; }
.side { display: grid; gap: 2px; }
.editor { display: grid; gap: 12px; padding-top: 8px; border-top: 1px dashed rgb(var(--line) / var(--pv-hairline-a)); }
.saved-link { display: block; margin-top: 4px; font-weight: 600; }
/* The save bar sits above the tab bar (which clears the iPhone home indicator) and beside the laptop's rail. */
.save-bar {
  position: fixed; left: var(--pv-rail-w); right: 0; bottom: var(--pv-nav-h); z-index: 20;
  display: grid; grid-template-columns: 1fr 2fr; gap: 8px;
  padding: 10px var(--pv-col-edge) calc(max(0px, env(safe-area-inset-bottom, 0px) - var(--pv-nav-h)) + 10px);
  background: rgb(var(--ground) / 0.92); backdrop-filter: blur(10px); border-top: 1px solid rgb(var(--line) / var(--pv-hairline-a));
}
.save-bar .hint { grid-column: 1 / -1; color: rgb(var(--muted)); }
.save-bar .next { grid-column: 1 / -1; }
@media (min-width: 1024px) {
  .grid-review { grid-template-columns: minmax(0, 5fr) minmax(0, 6fr); align-items: start; }
  .photo { position: sticky; top: 72px; }
}
</style>
