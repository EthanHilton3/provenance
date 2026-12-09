<!--
  Add by barcode: scan with the camera, type the number, or pick a photo of the barcode. Every code passes the
  check digit here and again on the server before anything is looked up.

  Found: the confirmation card appears at once, with no AI call. It is made of the S10 card's parts (the one-tap
  questions, the item form, the occasion picker) and the edition is always a question, never pre-filled. Saving makes
  my private item linked to the shared release; the card then clears for the next scan.
  Not found, or the catalog can't be asked right now: photograph the box (AI intake) or add it by hand, keeping the
  barcode either way.
  S12: a film, show or book release shows its work. A release with no work yet searches the catalog (CatalogMatch)
  and, if you pick a match, saving links it; the first link wins and nobody can change it afterwards.
-->
<template>
  <div class="stack">
    <div class="row">
      <RouterLink to="/" class="btn btn-quiet btn-sm back" aria-label="Back to Items"><Icon name="chevron-left" :size="18" />Back</RouterLink>
    </div>
    <h1 class="page-title">{{ phase === 'found' ? 'Check the card' : 'Scan a barcode' }}</h1>

    <Message v-if="saved" tone="info" live="status">
      Saved <RouterLink :to="`/items/${saved.id}`">{{ saved.name }}</RouterLink>. Scan the next one.
      <span v-if="saved.note" class="block">{{ saved.note }}</span>
    </Message>

    <!-- finding the code -->
    <section v-if="phase !== 'found'" class="card card-pad stack">
      <BarcodeScanner :disabled="phase === 'looking'" @code="lookup" />

      <form class="typed" @submit.prevent="lookup(typed)">
        <label class="form-row">
          <span>Or type the number under the barcode</span>
          <input v-model="typed" class="input" inputmode="numeric" autocomplete="off" enterkeyhint="search"
            maxlength="20" placeholder="e.g. 883929704736" :disabled="phase === 'looking'" aria-describedby="code-error" />
        </label>
        <button class="btn btn-soft" :disabled="phase === 'looking' || !typed.trim()">Look up</button>
      </form>

      <label class="btn btn-soft btn-block photo">
        <Icon name="photos" :size="20" />
        {{ reading ? 'Reading the photo…' : 'Pick a photo of the barcode' }}
        <input class="sr-only" type="file" accept="image/*" :disabled="phase === 'looking' || reading" @change="fromPhoto" />
      </label>

      <Message v-if="codeError" tone="stop" id="code-error">{{ codeError }}</Message>
      <p v-if="phase === 'looking'" class="muted" aria-busy="true">Looking up {{ shown }}…</p>
    </section>

    <!-- nothing in the catalog (or it can't be asked) -->
    <section v-if="phase === 'miss'" class="card card-pad stack" aria-live="polite">
      <p><strong>{{ missText(result) }}</strong> Barcode {{ shown }} is kept either way.</p>
      <!-- AO: a code the catalog doesn't know can still be on something of mine (kept with it); asked before the two ways on. -->
      <OwnedQuestion v-if="missMatches.length" :matches="missMatches" another-label="" />
      <div class="two">
        <RouterLink :to="{ path: '/intake', query: { barcode: result.barcode } }" class="btn btn-primary">Photograph the box</RouterLink>
        <RouterLink :to="{ path: '/items/new', query: { barcode: result.barcode } }" class="btn btn-soft">Add by hand</RouterLink>
      </div>
      <p class="muted small">The AI reads the box and fills in the card for you to check.</p>
    </section>

    <!-- found: the confirmation card -->
    <template v-if="phase === 'found'">
      <section class="card card-pad release">
        <p class="muted small">{{ result.source === 'upcitemdb' ? 'Found by barcode and added to the shared catalog' : 'Found by barcode in the shared catalog' }}</p>
        <p class="title">{{ result.release.title }}</p>
        <p class="muted small">Barcode {{ shown }}<span v-if="result.release.publisher"> · {{ result.release.publisher }}</span></p>
      </section>

      <!-- AO: asked right after the scan, so it helps in a store too. -->
      <OwnedQuestion v-if="owned.asking.value" :matches="owned.matches.value" :format="result.release.format || ''"
        :nudge="owned.nudge.value" :busy="busy" :can-save="!!canSave" @another="saveAnother" />

      <Skeleton v-if="!ready" variant="card" label="Preparing the card" />
      <template v-else>
        <FollowUps :questions="questions" @answer="onAnswer" />
        <fieldset class="card card-pad stack" :disabled="busy">
          <ItemForm :draft="draft" :errors="errors" :flags="flags" :release="result.release" @update:draft="onDraft"
            @fields="fields = $event" />
          <OccasionPicker :model-value="draft.occasion_id" @update:model-value="onDraft({ ...draft, occasion_id: $event })" />
        </fieldset>
        <CatalogMatch v-if="searchable(kind) || result.release.work" v-model="catalog" :query="query" :kind="kind" scan
          :linked-work="result.release.work" :linked-works="result.release.works" />
        <Message v-if="error" tone="stop">{{ error }}</Message>
        <div class="two">
          <button type="button" class="btn btn-soft" :disabled="busy" @click="reset">Scan another</button>
          <button type="button" class="btn btn-primary" :disabled="busy || !canSave" @click="save">{{ busy ? 'Saving…' : 'Save item' }}</button>
        </div>
      </template>
    </template>
  </div>
</template>

<script setup>
import Skeleton from '../components/ui/Skeleton.vue'
import Message from '../components/ui/Message.vue'
import Icon from '../components/ui/Icon.vue'
import { computed, ref } from 'vue'
import BarcodeScanner from '../components/BarcodeScanner.vue'
import CatalogMatch from '../components/CatalogMatch.vue'
import FollowUps from '../components/FollowUps.vue'
import ItemForm from '../components/ItemForm.vue'
import OccasionPicker from '../components/OccasionPicker.vue'
import OwnedQuestion from '../components/OwnedQuestion.vue'
import { api } from '../lib/backend'
import { categoryForKind, displayBarcode, editionQuestion, lookupToDraft, missText, parseBarcode } from '../lib/barcode'
import { isbnOf, linkPickedWork, searchable } from '../lib/catalog'
import { categoryFields, cleanDraft, loadCategories } from '../lib/categories'
import { answer, clearFlags, confirmItem, followUps } from '../lib/intake'
import { fullPriceNote, priceProblem } from '../lib/money'
import { loadOccasions } from '../lib/occasions'
import { candidateOf, checkOne, pickedRefs, useOwnedCheck } from '../lib/owned'
import { decodePhoto } from '../lib/scanner'

const phase = ref('scan') // scan | looking | found | miss
const typed = ref('')
const codeError = ref('')
const reading = ref(false)
const result = ref(null)
const saved = ref(null)
const missMatches = ref([])   // AO: my items with a code the catalog didn't know
const shown = computed(() => (result.value ? displayBarcode(result.value.barcode) : typed.value.trim()))

loadOccasions()

async function lookup(input) {
  codeError.value = ''
  const parsed = typeof input === 'string' ? parseBarcode(input) : input
  if (parsed.error) {
    codeError.value = parsed.error
    return
  }
  typed.value = displayBarcode(parsed.code)
  result.value = null
  missMatches.value = []
  phase.value = 'looking'
  try {
    const r = await api.lookupBarcode(parsed.code)
    result.value = r
    if (r.status === 'found') await openCard(r)
    else {
      phase.value = 'miss'
      const mine = await checkOne(api, { barcode: r.barcode }).catch(() => [])   // advisory
      // Not a later scan's (result.value is Vue's proxy of r, so compare the code, not the object).
      if (phase.value === 'miss' && result.value?.barcode === r.barcode) missMatches.value = mine
    }
  } catch (e) {
    phase.value = 'scan'
    codeError.value = e.message
  }
}

async function fromPhoto(e) {
  const file = e.target.files?.[0]
  e.target.value = ''
  if (!file) return
  codeError.value = ''
  reading.value = true
  try {
    const hit = await decodePhoto(file)
    if (hit) await lookup(hit)
    else codeError.value = "No barcode found in that photo. Try a closer, sharper one, or type the number."
  } catch {
    codeError.value = "That photo couldn't be opened here. Try a JPEG or PNG, or type the number."
  } finally {
    reading.value = false
  }
}

// --- the card ---

const draft = ref(null)
const flags = ref({})
const fields = ref([])
const ready = ref(false)
const catalog = ref(null)
// The listing's kind -> the catalog's: a disc listing may be a film or a show.
const kind = computed(() => ({ movie: 'screen', book: 'book', game: 'game' }[result.value?.hints?.kind] || null))
const query = computed(() => ({ title: result.value?.release?.title || '', kind: kind.value, year: null,
  isbn: kind.value === 'book' ? isbnOf(result.value?.barcode) : null }))

async function openCard(r) {
  saved.value = null
  ready.value = false
  phase.value = 'found'
  const cats = await loadCategories().catch(() => null)
  const categoryId = categoryForKind(r.hints?.kind, cats ? Object.values(cats.byId) : [])
  fields.value = categoryId ? await categoryFields(categoryId).catch(() => []) : []
  ;({ draft: draft.value, flags: flags.value } = lookupToDraft(r, fields.value, { categoryId }))
  ready.value = true
}

const questions = computed(() => {
  if (!draft.value) return []
  const ed = editionQuestion(draft.value, fields.value, result.value?.hints)
  return [...(ed ? [ed] : []), ...followUps(draft.value, fields.value)]
})
// R1 review: a price that can't be saved (its field shows why) holds the save.
const canSave = computed(() => draft.value && draft.value.name.trim() && draft.value.category_id
  && !priceProblem(draft.value, result.value?.release))

function onDraft(next) {
  flags.value = clearFlags(draft.value, next, flags.value)
  draft.value = next
}
const onAnswer = (key, value) => onDraft(answer(draft.value, key, value))

const busy = ref(false)
const error = ref('')
const errors = ref({})

// AO: my own items like this one (the same release or barcode, the same film, a close name), asked, never a block.
const owned = useOwnedCheck(api, () => candidateOf({ draft: draft.value, releaseId: result.value?.release?.id,
  barcode: result.value?.barcode, workRefs: pickedRefs(catalog.value) }), { enabled: () => phase.value === 'found' && ready.value })

function saveAnother() {
  if (!canSave.value || busy.value) return   // the button is disabled then; the question stays (AO review)
  owned.anotherCopy()
  save()
}

async function save() {
  if (!canSave.value || busy.value) return
  busy.value = true
  error.value = ''
  errors.value = {}
  // Asks again on Save for a match this card never showed (saved since, in another tab); one it showed doesn't.
  if (!(await owned.beforeSave())) {
    busy.value = false
    return
  }
  try {
    const note = await linkWork()
    // R1: a release that already shows its full price (read-only) is sent none.
    const priced = result.value.release?.msrp !== null && result.value.release?.msrp !== undefined
    const item = await api.createItem(confirmItem(await cleanDraft({ ...draft.value, ...(priced ? { full_price: '' } : {}) })))
    saved.value = { id: item.id, name: item.name, note: [note, fullPriceNote(item.full_price)].filter(Boolean).join(' ') }
    reset({ keepSaved: true })
  } catch (e) {
    error.value = e.message
    errors.value = e.fields || {}
  } finally {
    busy.value = false
  }
}

/** Links the release to the picked work (or a set's ticked films), if it has none. A failure doesn't stop the save. */
const linkWork = () => linkPickedWork(api, result.value.release, catalog.value)

function reset({ keepSaved = false } = {}) {
  if (!keepSaved) saved.value = null
  owned.reset()
  missMatches.value = []
  phase.value = 'scan'
  result.value = null
  draft.value = null
  catalog.value = null
  typed.value = ''
  codeError.value = ''
  error.value = ''
}
</script>

<style scoped>
.back { margin-left: -18px; }
fieldset { border: 0; margin: 0; min-width: 0; } /* the .card edge is its shadow (style.css) */
.typed { display: grid; grid-template-columns: 1fr auto; gap: 8px; align-items: end; }
.photo { position: relative; }
.photo:focus-within { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.release { display: grid; gap: 4px; }
.release .title { font-weight: 600; font-size: 1.05rem; overflow-wrap: anywhere; }
.block { display: block; margin-top: 4px; }
</style>
