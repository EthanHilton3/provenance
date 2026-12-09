<template>
  <form class="stack" @submit.prevent="save">
    <BackRow name="Items" to="/items" />
    <h1 class="page-title" data-page-title>Add an item</h1>
    <Message v-if="barcode" tone="info">Barcode {{ displayBarcode(barcode) }} is saved with this item.</Message>

    <Message v-if="loadError" tone="stop">{{ loadError }}</Message>

    <!-- AO: asked once the name and category are set, or at once for a barcode kept from a scan (above the form,
         where you are typing), and again on Save. -->
    <OwnedQuestion v-if="!created && owned.asking.value" :matches="owned.matches.value" :format="ownedFormat"
      :nudge="owned.nudge.value" :busy="busy" :can-save="!!canSave" @another="saveAnother" />

    <fieldset class="card card-pad stack" :disabled="!!created">
      <ItemForm v-model:draft="draft" :errors="fieldErrors" from />
    </fieldset>

    <section class="card card-pad stack">
      <div class="row">
        <h2>Photos</h2>
        <span class="muted small">optional</span>
      </div>
      <PhotoPicker :disabled="uploads.busy()" @files="addFiles" />
      <UploadList :list="uploads.state.list" cutouts @remove="uploads.remove" />
      <p v-if="uploads.state.list.length" class="muted small m-0">Cut out takes the background off after you save. The first photo is the main one.</p>
    </section>

    <Message v-if="error" tone="stop">{{ error }}</Message>

    <template v-if="created && failed">
      <Message tone="warn">
        "{{ created.name }}" is saved, but {{ failed }} {{ failed === 1 ? 'photo' : 'photos' }} didn't upload.
        Try again, or open the item and add them later.
      </Message>
      <div class="actions">
        <RouterLink :to="`/items/${created.id}`" class="btn btn-soft">Open item</RouterLink>
        <button type="button" class="btn btn-primary" :disabled="uploads.busy()" @click="uploadPhotos">Retry upload</button>
      </div>
    </template>
    <button v-else class="btn btn-primary btn-block" :disabled="busy || !canSave">
      {{ busy ? (created ? 'Uploading photos…' : 'Saving…') : 'Save item' }}
    </button>
  </form>
</template>

<script setup>
import Message from '../components/ui/Message.vue'
import BackRow from '../components/BackRow.vue'
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ItemForm from '../components/ItemForm.vue'
import OwnedQuestion from '../components/OwnedQuestion.vue'
import PhotoPicker from '../components/PhotoPicker.vue'
import UploadList from '../components/UploadList.vue'
import { api } from '../lib/backend'
import { displayBarcode, parseBarcode } from '../lib/barcode'
import { cleanDraft, loadCategories } from '../lib/categories'
import { newCutoutPick } from '../lib/cutouts'
import { createBody, emptyDraft } from '../lib/item'
import { canAsk, candidateOf, useOwnedCheck } from '../lib/owned'
import { forgetCover } from '../lib/photos'
import { useUploads } from '../lib/uploads'

const router = useRouter()
// From a barcode the catalog didn't know (/scan): kept on the item until S12 makes shared releases from it.
const barcode = parseBarcode(useRoute().query.barcode || '').code || ''
const draft = ref({ ...emptyDraft(), attributes: barcode ? { barcode } : {} })
const uploads = useUploads()
const busy = ref(false)
const error = ref('')
const fieldErrors = ref({})
const loadError = ref('')
const created = ref(null)
const failed = ref(0)

onMounted(() => loadCategories().catch((e) => { loadError.value = `Could not load categories. ${e.message}` }))

const canSave = computed(() => draft.value.name.trim() && draft.value.category_id)

// V4a (section 6.4): each photo's Cut out switch, on for the form's first photo (the item's main one), off for the rest.
function addFiles(files) {
  const before = uploads.state.list.length
  uploads.add(files, (i) => ({ cutout: newCutoutPick(before + i) }))
}

// AO: my own items like this one (a close name in the category, or the barcode kept from a scan miss: a barcode alone
// is enough to ask, AO review).
const ownedCandidate = () => candidateOf({ draft: draft.value })
const owned = useOwnedCheck(api, ownedCandidate, { enabled: () => canAsk(ownedCandidate()) && !created.value })
const ownedFormat = computed(() => (typeof draft.value.attributes?.format === 'string' ? draft.value.attributes.format : ''))

function saveAnother() {
  if (!canSave.value || busy.value) return   // the button is disabled then; the question stays (AO review)
  owned.anotherCopy()
  save()
}

async function save() {
  if (!canSave.value || busy.value) return
  error.value = ''
  fieldErrors.value = {}
  busy.value = true
  // Asks again on Save for a match this card never showed (saved since, in another tab); one it showed doesn't.
  if (!(await owned.beforeSave())) {
    busy.value = false
    return
  }
  try {
    // The item first: photos are uploaded to an item, so it has to exist.
    created.value = await api.createItem(createBody(await cleanDraft(draft.value)))
  } catch (e) {
    error.value = e.message
    fieldErrors.value = e.fields || {}
    busy.value = false
    return
  }
  await uploadPhotos()
}

async function uploadPhotos() {
  busy.value = true
  failed.value = await uploads.run(created.value.id)
  forgetCover(created.value.id)
  busy.value = false
  if (!failed.value) router.replace(`/items/${created.value.id}`)
}
</script>

<style scoped>
fieldset { border: 0; margin: 0; min-width: 0; } /* the .card edge is its shadow (style.css) */
.actions { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
</style>
