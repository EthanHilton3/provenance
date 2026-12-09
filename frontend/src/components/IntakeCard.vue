<!--
  The confirmation card for one photo of one item: the photo beside the AI's proposal, every value editable, unsure
  values marked, the follow-up questions on top. Save creates the item; Discard throws the card and photo away.
  A failed job opens the same card, blank, so the item can be added by hand with its photo.
  Unsaved edits are kept on this device until you save or discard (lib/intakeDrafts.js).
  S12: films, shows and books show their catalog match (CatalogMatch) and can add the release to the shared catalog;
  if a near-identical release is already there, saving asks whether to use it (DuplicatePrompt) instead.
  P1: a photo strip with every photo of the job (a stack of up to 4 the AI read together), the main one first and
  changeable ("Make main"), and "Add photo" for photos the AI does not read. All of them go onto the item on save.
  Plain controls on today's look, after VISUAL_DIRECTION §7 "The item page" (58 px thumbnails, the shown one ringed in
  accent, a dashed add slot, Make main); U5 restyles them.
  P2: a barcode read off the photos that the worker found in the shared catalog (job.barcode_hit) is offered the way
  the scan page treats a hit, except that it waits for "Use it" (Ethan, 2026-12-04: a barcode in a photo can be on
  something else in the picture; saving waits for Use it or Not this one). Once used, saving makes the item my copy of
  that release, its own format and edition go in, the edition stays a question, and a release with no film or book
  yet asks which one (Catalog match, nothing linked unless picked). The rest of the card is the AI's. "Not this one"
  drops the release and the barcode. A failed job with a hit opens the scan page's card (it uses the hit) instead of
  a blank one.
  R1: "Full price" beside "Price paid" when the item will have a shared release (a barcode hit, or sharing it): typed
  while the release has none, read-only when it has one. It fills the release's price on save, only if it has none;
  when the release kept its own, the saved note says so.
-->
<template>
  <div class="review">
    <div class="photo stack">
      <IntakePhoto :key="shown?.id || 'none'" :url="shown?.url || ''"
        :tag="photos.length > 1 ? `${shownIndex === 0 ? 'Main photo' : shown?.added ? 'Added photo' : 'Photo'} · ${shownIndex + 1} of ${photos.length}` : ''" />
      <ul class="strip" aria-label="Photos of this item">
        <li v-for="(p, i) in photos" :key="p.id">
          <button type="button" class="thumb" :class="{ on: p.id === shown?.id }" :aria-pressed="p.id === shown?.id"
            :aria-label="`${i === 0 ? 'Main photo' : `Photo ${i + 1}`}${p.added ? ', added' : ''}`" @click="shownId = p.id">
            <img v-if="p.url" :src="p.url" alt="" />
            <span v-else class="blank" aria-hidden="true">IMG</span>
            <span v-if="i === 0 && photos.length > 1" class="main-tag" aria-hidden="true">Main</span>
          </button>
        </li>
        <li v-if="canAddPhoto(added)">
          <label class="thumb add" :class="{ busy: adding }">
            <span aria-hidden="true">+</span><span class="add-text">{{ adding ? addingAt || 'Adding…' : 'Add photos' }}</span>
            <input class="sr-only" type="file" accept="image/*" multiple :disabled="locked || !!already" @change="addPhoto" />
          </label>
        </li>
      </ul>
      <div v-if="shown && shownIndex > 0 && !already" class="row strip-acts">
        <button type="button" class="btn btn-soft btn-sm" :disabled="locked" @click="mainId = shown.id">Make main</button>
        <button v-if="shown.added" type="button" class="btn btn-quiet btn-sm" :disabled="locked" @click="removeAdded(shown)">Remove</button>
      </div>
      <!-- V4a (section 6.4): the shown photo's Cut out switch; the main photo's starts on. Made after saving. -->
      <div v-if="shown && !already" class="cut-row" data-card-cut-out>
        <span class="min-w-0">
          <span id="card-cut-out" class="block text-[15px] font-semibold">Cut out</span>
          <span class="block text-[13px] leading-snug text-muted">Takes the background off this photo after saving.</span>
        </span>
        <Switch :model-value="shownCut" labelledby="card-cut-out" :disabled="locked" @update:model-value="setCut" />
      </div>
      <p v-if="!already" class="muted small">{{ canAddPhoto(added) ? ADDED_PHOTO_HINT : ADDED_FULL_HINT }}</p>
      <p v-if="added.length" class="muted small">Added photos are saved with the item.</p>
      <p v-if="photoError" class="field-error" role="alert">{{ photoError }}</p>
    </div>

    <div class="stack">
      <Message v-if="job.status === 'failed'" tone="warn">
        The AI couldn't read this photo<span v-if="job.error">: {{ job.error.replace(/\.\s*$/, '') }}</span>. Fill in what it is and save it with its photo.
      </Message>
      <p v-else-if="card" class="muted small">{{ sureness }}</p>
      <section v-if="offer || pending" class="card card-pad release" aria-label="Found by barcode">
        <p class="muted small">Found by barcode {{ displayBarcode((offer || pending).barcode) }}, read off the photo</p>
        <p class="title">{{ (offer || pending).release.title }}</p>
        <p v-if="(offer || pending).release.publisher" class="muted small">{{ (offer || pending).release.publisher }}</p>
        <div class="row offer-acts">
          <span class="muted small">{{ offer ? 'Saving makes this your copy of it.' : HIT_PENDING_HINT }}</span>
          <span class="spacer" />
          <button v-if="pending" type="button" class="btn btn-primary btn-sm" :disabled="!ready || locked || !!already" @click="useHit">Use it</button>
          <button type="button" class="btn btn-quiet btn-sm" :disabled="!ready || locked || !!already" @click="setDeclined(true)">Not this one</button>
        </div>
      </section>
      <Message v-else-if="hit && hitDeclined" tone="info" live="status">
        Not linked to the release found by barcode {{ displayBarcode(hit.barcode) }}, and the barcode isn't kept.
        <template #action><button type="button" class="btn btn-quiet btn-sm" :disabled="!ready || locked || !!already" @click="setDeclined(false)">Undo</button></template>
      </Message>
      <Message v-if="card && card.item_count > 1" tone="warn">
        The AI sees {{ card.item_count }} things in this photo. Saving makes one item; for a shelf, use "Many items".
      </Message>

      <!-- AO: my own items like this one; a question, never a block. -->
      <OwnedQuestion v-if="ready && !already && owned.asking.value" :matches="owned.matches.value" :format="ownedFormat"
        :nudge="owned.nudge.value" :busy="locked" :can-save="!!canSave" intake @another="saveAnother" @discard="asking = true" />

      <Skeleton v-if="!ready" variant="card" label="Preparing the card" />
      <template v-else>
        <FollowUps :ai-question="question" :questions="questions" @answer="onAnswer">
          <template v-if="reread.show" #after-question>
            <div class="reread" data-reread>
              <label class="btn btn-soft btn-sm reread-btn" :class="{ busy: !!rereading }">
                <Icon name="camera" :size="16" />{{ rereading || 'Add a photo and read again' }}
                <input class="sr-only" type="file" accept="image/*" :multiple="reread.room > 1" :disabled="locked || !!rereading" @change="readAgain" />
              </label>
              <p class="m-0 text-[13px] leading-snug text-muted">{{ rereadHint(reread.room) }}</p>
              <p v-if="rereadError" class="field-error" role="alert">{{ rereadError }}</p>
            </div>
          </template>
        </FollowUps>

        <fieldset class="card card-pad stack" :disabled="busy || !!already">
          <ItemForm :draft="draft" :errors="errors" :flags="flags" :release="cardRelease" from @update:draft="onDraft"
            @fields="fields = $event" />
          <OccasionPicker :model-value="draft.occasion_id" @update:model-value="onDraft({ ...draft, occasion_id: $event })" />
        </fieldset>
      </template>

      <CatalogMatch v-if="ready && offer && hitMatcherShown(kind, offer.release) && !already" :key="`hit-${kind}`"
        v-model="catalog" :query="query" :kind="kind" :linked-work="offer.release.work" :linked-works="offer.release.works" />
      <CatalogMatch v-else-if="ready && !offer && !pending && shareable(kind) && !already" :key="kind" v-model="catalog" :query="query" :kind="kind"
        :name="draft.name" :contents="boxContents" allow-share />

      <DuplicatePrompt v-if="similar" :similar="similar" :busy="locked" @use="useExisting" @different="notMine"
        @cancel="similar = null" />

      <Message v-if="unshared" tone="warn" live="status">
        {{ unshared }}
        <!-- R1 review: a full price goes on a shared release, so saving without one drops it; say so. -->
        <span v-if="typedFullPrice" class="block">The full price you typed isn't saved without a shared release.</span>
        <template #action>
          <button type="button" class="btn btn-soft btn-sm" :disabled="locked" @click="saveItem(null)">Save without sharing</button>
        </template>
      </Message>

      <Message v-if="already" tone="info" live="status">
        Already saved, from another tab or an earlier tap:
        <RouterLink v-for="it in already" :key="it.id" :to="`/items/${it.id}`" class="saved-link">{{ it.name }}</RouterLink>
      </Message>
      <Message v-else-if="error" tone="stop">{{ error }}</Message>

      <div v-if="!already && !similar" class="actions">
        <button type="button" class="btn btn-danger-quiet" :disabled="locked" @click="asking = true">Discard</button>
        <button type="button" class="btn btn-primary" :disabled="locked || !canSave" @click="save">{{ busy ? 'Saving…' : adding ? 'Adding photo…' : 'Save item' }}</button>
      </div>
      <button v-else-if="already" type="button" class="btn btn-primary btn-block" @click="$emit('finished', { saved: 0 })">Next</button>
    </div>

    <ConfirmSheet :model-value="asking" title="Discard this card?" confirm-label="Discard" :busy="locked" :error="discardError"
      @cancel="asking = false; discardError = ''" @confirm="discard"
      danger :message="(photos.length > 1 ? 'The photos are' : 'The photo is') + ' deleted and nothing is saved.'" />
  </div>
</template>

<script setup>
import Skeleton from './ui/Skeleton.vue'
import Message from './ui/Message.vue'
import Switch from './ui/Switch.vue'
import { computed, onMounted, ref, watch } from 'vue'
import CatalogMatch from './CatalogMatch.vue'
import ConfirmSheet from './ui/ConfirmSheet.vue'
import DuplicatePrompt from './DuplicatePrompt.vue'
import FollowUps from './FollowUps.vue'
import Icon from './ui/Icon.vue'
import IntakePhoto from './IntakePhoto.vue'
import ItemForm from './ItemForm.vue'
import OccasionPicker from './OccasionPicker.vue'
import OwnedQuestion from './OwnedQuestion.vue'
import { api } from '../lib/backend'
import { ADDED_FULL_HINT, ADDED_PHOTO_HINT } from '../lib/hints'
import { HIT_PENDING_HINT, categoryForKind, displayBarcode, editionQuestion, hitState, lookupToDraft, releaseFacts } from '../lib/barcode'
import { catalogKind, catalogQuery, choiceMessage, filmTitles, hitMatcherShown, hitPick, linkPickedWork, needsChoice, releaseBody,
  resolveRelease, shareable } from '../lib/catalog'
import { categories, categoryFields, cleanDraft, loadCategories } from '../lib/categories'
import { answer, cardToDraft, clearFlags, confirmItem, followUps, itemErrors } from '../lib/intake'
import { forgetDraft, loadDraft, saveDraft } from '../lib/intakeDrafts'
import { fullPriceNote, fullPriceOf, priceProblem } from '../lib/money'
import { candidateOf, pickedRefs, useOwnedCheck } from '../lib/owned'
import {
  addPlan, addedSays, canAddPhoto, cardLocked, cardPhotos, dropAddedPhotos, keepOnReread, keptMain, photoChoice, rereadHint, rereadLeftOut,
  rereadOffer, rereadWent, restoreAdded,
} from '../lib/stacks'
import { cutoutIds, cutoutOn } from '../lib/cutouts'

const props = defineProps({ job: { type: Object, required: true } })
const emit = defineEmits(['finished', 'reread'])

const card = computed(() => (props.job.status === 'needs_review' ? props.job.card : null))
const draft = ref(null)
const flags = ref({})
const question = ref('')
const fields = ref([])
const ready = ref(false)

// P2: the release a barcode read off the photos found. Ethan (2026-12-04): offered, and linked only once the owner taps
// "Use it"; "Not this one" drops it and the barcode (it was on something else in the photo). lib/barcode.js hitState.
const hit = computed(() => (props.job.barcode_hit?.release?.id ? props.job.barcode_hit : null))
const hitUsed = ref(false)
const hitDeclined = ref(false)
const hitNow = computed(() => hitState(hit.value, { used: hitUsed.value, declined: hitDeclined.value }))
const offer = computed(() => (hitNow.value === 'used' ? hit.value : null))       // the release the item is saved with
const pending = computed(() => (hitNow.value === 'pending' ? hit.value : null))  // offered, waiting for an answer
const barcode = computed(() => (hitNow.value === 'declined' ? null : props.job.barcode || null))

function setDeclined(value) {
  hitDeclined.value = value
  hitUsed.value = false   // Undo goes back to offered, not to used
  const { barcode: _, ...rest } = draft.value.attributes || {}
  onDraft({ ...draft.value, attributes: value || !props.job.barcode ? rest : { ...rest, barcode: props.job.barcode } })
}

/** "Use it": the item becomes a copy of that release, whose own format and edition win over the AI's reading. */
function useHit() {
  hitUsed.value = true
  hitDeclined.value = false
  ;({ draft: draft.value, flags: flags.value } = releaseFacts(draft.value, flags.value, hit.value.release, fields.value))
}

onMounted(async () => {
  const cats = await loadCategories().catch(() => null) // without them the card still works, just with no catalog match
  const kept = loadDraft(props.job.id)
  hitDeclined.value = !!kept?.hitDeclined
  // A failed job with a hit gets the scan page's card (the release's title, its category by kind) instead of a blank one.
  const fromHit = !card.value && hit.value && !kept?.draft
  // The AI read nothing on a failed job, so its card is the hit's and uses it (there is nothing else to choose between).
  hitUsed.value = !!kept?.hitUsed || !!fromHit
  const catId = kept?.draft?.category_id || card.value?.category_id
    || (fromHit ? categoryForKind(hit.value.hints?.kind, cats ? Object.values(cats.byId) : []) : '')
  fields.value = catId ? await categoryFields(catId).catch(() => []) : []
  if (kept?.photos) {   // photos added on this card earlier: their previews are gone after a reload, so they are signed again
    const ids = (kept.photos.added || []).map((p) => p.id).filter(Boolean)
    const answer = ids.length ? await api.signPhotos(ids).catch(() => null) : []
    added.value = restoreAdded(kept.photos.added, answer)
    mainId.value = keptMain(kept.photos.mainId, ids, added.value)
    cutPicks.value = kept.photos.cutouts && typeof kept.photos.cutouts === 'object' ? { ...kept.photos.cutouts } : {}
  }
  if (kept?.kind === 'single') {
    ({ draft: draft.value, flags: flags.value, question: question.value } = kept)
  } else {
    const made = fromHit
      ? { ...lookupToDraft(hit.value, fields.value, { categoryId: catId, occasionId: props.job.occasion_id || '' }), question: '' }
      : cardToDraft(card.value, fields.value, { occasionId: props.job.occasion_id || '' })
    draft.value = made.draft
    // The job's barcode (a scan miss, or read off the photos) goes on the item, unless it was declined.
    if (barcode.value) draft.value.attributes = { ...draft.value.attributes, barcode: props.job.barcode }
    flags.value = made.flags
    // A hit's own format and edition go in when the owner taps Use it (useHit), not before.
    question.value = made.question
  }
  ready.value = true
})

// --- the card's photos (P1) ---

const added = ref([])        // {id, url}: uploaded on this card, not read by the AI
const mainId = ref(null)     // null: the job's first photo
// V4a (section 6.4): each photo's Cut out switch as picked here (photo id -> on); unpicked, the main photo's is on.
const cutPicks = ref({})
const shownCut = computed(() => (shown.value ? cutoutOn(shown.value.id, shownIndex.value, cutPicks.value) : false))
function setCut(on) {
  if (shown.value) cutPicks.value = { ...cutPicks.value, [shown.value.id]: on }
}
const shownId = ref(null)
const adding = ref(false)
const photoError = ref('')
const photos = computed(() => cardPhotos(props.job.photos, added.value, mainId.value))
const shown = computed(() => photos.value.find((p) => p.id === shownId.value) || photos.value[0] || null)
const shownIndex = computed(() => photos.value.indexOf(shown.value))

// Several at once (Ethan's check of batch U, 2026-12-09), up to the card's 15: sent one after another, "Adding 2 of 5…".
const addingAt = ref('')
async function addPhoto(e) {
  const picked = [...(e.target.files || [])]
  e.target.value = ''
  const { take, over } = addPlan(picked.length, added.value.length)
  if (!take) return // the slot is gone at the cap; the server refuses a 16th too
  adding.value = true
  photoError.value = ''
  let failed = 0
  let lastError = ''
  const unseen = [] // HEIC and the like: the browser can't preview them, so the server's JPEG is signed instead
  try {
    for (const [n, file] of picked.slice(0, take).entries()) {
      addingAt.value = take > 1 ? `Adding ${n + 1} of ${take}…` : 'Adding…'
      try {
        const photo = await api.uploadIntakePhoto(file)
        const url = /^image\/(jpeg|png|webp|gif)$/.test(file.type) ? URL.createObjectURL(file) : null
        if (!url) unseen.push(photo.id)
        added.value = [...added.value, { id: photo.id, url }]
        shownId.value = photo.id
      } catch (err) {
        failed += 1
        lastError = err.message
      }
    }
    if (unseen.length) {
      const signed = await api.signPhotos(unseen).catch(() => [])
      const urls = new Map(signed.map((p) => [p.id, p.url]))
      added.value = added.value.map((p) => (urls.get(p.id) && !p.url ? { ...p, url: urls.get(p.id) } : p))
    }
    photoError.value = addedSays({ failed, over, lastError })
  } finally {
    adding.value = false
    addingAt.value = ''
  }
}

async function removeAdded(p) {
  photoError.value = ''
  try {
    await api.deleteUnattachedPhoto(p.id) // never one already saved onto an item (409)
  } catch (err) {
    if (err.status !== 404) {
      photoError.value = `Could not remove the photo. ${err.message}`
      return
    }
  }
  added.value = added.value.filter((x) => x.id !== p.id)
  if (mainId.value === p.id) mainId.value = null
  shownId.value = null
}

/**
 * Photos added here and never saved are deleted with the card (best effort; the job's own go with discard). Only
 * while unattached: one another tab saved onto an item is refused and kept.
 */
async function dropAdded() {
  await dropAddedPhotos(api, added.value.map((p) => p.id))
  added.value = []
}

watch([draft, flags, added, mainId, cutPicks, hitUsed, hitDeclined], () => {
  if (ready.value) {
    saveDraft(props.job.id, { kind: 'single', draft: draft.value, flags: flags.value, question: question.value,
      photos: { mainId: mainId.value, added: added.value.map((p) => ({ id: p.id })), cutouts: cutPicks.value }, hitUsed: hitUsed.value,
      hitDeclined: hitDeclined.value })
  }
}, { deep: true })

const sureness = computed(() => ({
  high: 'The AI is sure what this is. Check the details before saving.',
  medium: 'The AI is fairly sure. Check the marked values.',
  low: "The AI wasn't sure. Check everything, especially the marked values.",
}[card.value?.confidence] || ''))

// With a barcode hit, the edition is a one-tap question as on the scan page (the listing's edition words, then Standard).
const questions = computed(() => {
  if (!draft.value) return []
  const ed = offer.value ? editionQuestion(draft.value, fields.value, offer.value.hints) : null
  return [...(ed ? [ed] : []), ...followUps(draft.value, fields.value)]
})
// R1 review: a price that can't be saved (its field shows why) holds the save, so it is never dropped silently.
const canSave = computed(() => draft.value && draft.value.name.trim() && draft.value.category_id
  && hitNow.value !== 'pending' && !priceProblem(draft.value, cardRelease.value))
// Save and Discard wait for a photo being added (it would otherwise land after the save, on no item), and for one being sent
// to be read again.
const locked = computed(() => cardLocked({ busy: busy.value, adding: adding.value || !!rereading.value }))

// "Add a photo and read again" under the AI's question (Ethan's check of batch U, 2026-12-09): the new photos are uploaded,
// join the job after its own (up to 4 in all), and the AI reads the card again from all of them. The card keeps the photos
// added on it and forgets the old reading and the changes to it; the page shows "being read" until the new card is ready.
const reread = computed(() => rereadOffer({ mode: props.job.mode, status: props.job.status, question: question.value,
  photos: props.job.photos?.length || 0, saved: !!already.value }))
const rereading = ref('')
const rereadError = ref('')
async function readAgain(e) {
  const picked = [...(e.target.files || [])]
  e.target.value = ''
  const files = picked.slice(0, reread.value.room)
  if (!files.length || locked.value) return
  rereadError.value = ''
  const leftOut = rereadLeftOut(picked.length, reread.value.room) // said on the page, which shows the job being read
  const ids = []
  const keep = () => saveDraft(props.job.id, keepOnReread({ photos: { mainId: mainId.value, added: added.value.map((p) => ({ id: p.id })) },
    hitDeclined: hitDeclined.value }))
  try {
    for (const [n, file] of files.entries()) {
      rereading.value = files.length > 1 ? `Uploading ${n + 1} of ${files.length}…` : 'Uploading…'
      ids.push((await api.uploadIntakePhoto(file)).id)
    }
    rereading.value = 'Sending to the AI…'
    const job = await api.rereadIntakeJob(props.job.id, ids)
    keep()
    emit('reread', job, leftOut)
  } catch (err) {
    // The reply can be lost after the database took the photos (a dropped connection, a 5xx after the commit): ask how the
    // job is now. Sent to the AI after all: the same as success, so the new reading isn't hidden behind the old draft.
    const now = ids.length ? await api.getIntakeJob(props.job.id).catch(() => null) : null
    if (rereadWent(now, ids)) {
      keep()
      emit('reread', now, leftOut)
      return
    }
    await dropAddedPhotos(api, ids) // uploaded but not in the job: never left behind
    rereadError.value = `Could not read it again. ${err.message}`
  } finally {
    rereading.value = ''
  }
}

function onDraft(next) {
  flags.value = clearFlags(draft.value, next, flags.value)
  draft.value = next
}
const onAnswer = (key, value) => onDraft(answer(draft.value, key, value))

// --- the catalog match and the shared release (S12) ---

const kind = computed(() => (draft.value ? catalogKind(draft.value.category_id, categories.byId, card.value) : null))
const query = ref({})
// Rebuilt when the category changes, and for a game when the name does (it has no search box).
watch([kind, () => (kind.value === 'game' ? draft.value?.name : null), barcode], ([k]) => {
  query.value = catalogQuery({ card: card.value, draft: draft.value, kind: k, barcode: barcode.value,
    title: !card.value && offer.value ? offer.value.release.title : null })
})
const catalog = ref(null)       // {choice, parts, share, query, result, set, box} from CatalogMatch
const boxContents = computed(() => filmTitles(card.value?.bundle_contents))   // F7: the films printed on the box
const similar = ref(null)
const declined = ref([])
// R1: the release the item will be saved with, for the Full price field: the barcode hit's (with its price, if it has
// one), a new or chosen shared release when sharing (its price is only known after the save), or none.
const resolved = ref(null)   // the shared release a save resolved to (made, existing or chosen), once known
const cardRelease = computed(() => {
  if (offer.value) return offer.value.release
  if (shareable(kind.value) && catalog.value?.share) return resolved.value || { msrp: null, msrp_currency: null }
  return null
})
const typedFullPrice = computed(() => !!fullPriceOf(draft.value))
const unshared = ref('')

const busy = ref(false)
const error = ref('')
const errors = ref({})
const already = ref(null)

// AO: my own items like this one: the release a used barcode hit links, the barcode kept on the card, a picked film,
// or a close name in the category. The words read off the photo are only compared with my own items' names.
const owned = useOwnedCheck(api, () => candidateOf({ draft: draft.value, releaseId: offer.value?.release?.id || null,
  workRefs: pickedRefs(catalog.value), excludeJob: props.job.id }), { enabled: () => ready.value && !already.value })
const ownedFormat = computed(() => {
  const f = offer.value?.release?.format || draft.value?.attributes?.format
  return typeof f === 'string' ? f : ''
})

function saveAnother() {
  if (!canSave.value || locked.value) return   // the button is disabled then; the question stays (AO review)
  owned.anotherCopy()
  save()
}

async function save() {
  if (!canSave.value || locked.value) return
  // Asks again on Save for a match this card never showed (saved since, in another tab); one it showed doesn't.
  busy.value = true
  const go = await owned.beforeSave()
  busy.value = false
  if (!go) return
  if (offer.value) return saveOnHit()
  const c = catalog.value
  const sharing = shareable(kind.value) && c?.share
  if (sharing && needsChoice({ share: true, kind: kind.value, choice: c.choice, result: c.result, parts: c.parts, box: c.box })) {
    error.value = choiceMessage(c)
    return
  }
  if (!sharing) return saveItem(null)
  busy.value = true
  error.value = ''
  unshared.value = ''
  resolved.value = null
  try {
    const body = releaseBody(draft.value, { choice: c.choice, parts: c.parts, query: c.query, kind: kind.value, barcode: barcode.value,
      declined: declined.value, set: c.set, box: c.box })
    const r = await resolveRelease(api, body)
    if (r.release) resolved.value = r.release   // R1 review: an existing release's price shows read-only
    if (r.similar) similar.value = r.similar
    else if (r.message) unshared.value = r.message
    else return await saveItem(r.releaseId)
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

/** As the scan page saves a hit: link the picked work if the release has none (never stops the save), then my copy. */
async function saveOnHit() {
  busy.value = true
  error.value = ''
  let note = ''
  try {
    note = await linkPickedWork(api, offer.value.release, hitPick(kind.value, offer.value.release, catalog.value))
  } finally {
    busy.value = false
  }
  return saveItem(offer.value.release.id, note)
}

async function useExisting(id) {
  similar.value = null
  // R1 review: the chosen release's own full price, if it has one, shows read-only and yours is not sent.
  try {
    const got = await api.getRelease(id)
    resolved.value = { id: got.id, msrp: got.msrp ?? null, msrp_currency: got.msrp_currency ?? null }
  } catch { /* the save still goes; the server keeps a price the release has */ }
  saveItem(id)
}

function notMine() {
  declined.value = [...declined.value, ...similar.value.map((s) => s.id)]
  similar.value = null
  save()
}

async function saveItem(releaseId, note = '') {
  if (adding.value) return // every save path waits for the photo being added
  busy.value = true
  error.value = ''
  errors.value = {}
  try {
    if (priceProblem(draft.value, releaseId ? cardRelease.value : null)) { // its field says why
      error.value = 'Some details need fixing. See the messages next to the fields.'
      return
    }
    // A release that already shows its full price (read-only) is sent none; one typed for it says it was kept.
    const rel = releaseId ? cardRelease.value : null
    const priced = rel?.msrp !== null && rel?.msrp !== undefined
    const keptNote = priced && typedFullPrice.value ? fullPriceNote({ status: 'kept', ...rel }) : ''
    const item = confirmItem(await cleanDraft({ ...draft.value, release_id: releaseId, ...(priced ? { full_price: '' } : {}) }))
    const { items } = await api.confirmIntakeJob(props.job.id, [item], {
      ...photoChoice(props.job.photos, added.value, mainId.value), cutoutPhotoIds: cutoutIds(photos.value, cutPicks.value) })
    forgetDraft(props.job.id)
    emit('finished', { saved: items.length, items,
      note: [note, keptNote || fullPriceNote(items[0]?.full_price)].filter(Boolean).join(' ') })
  } catch (e) {
    if (e.status === 409 && e.body?.detail?.job?.status === 'done') {
      await dropAdded() // saved elsewhere: photos added here that it did not take are deleted, its own are kept
      forgetDraft(props.job.id)
      already.value = e.body.detail.job.items
    } else {
      errors.value = itemErrors(e.body)[0] || {}
      error.value = Object.keys(errors.value).length ? 'Some details need fixing. See the messages next to the fields.' : e.message
    }
  } finally {
    busy.value = false
  }
}

const asking = ref(false)
const discardError = ref('')
async function discard() {
  if (adding.value) return
  busy.value = true
  discardError.value = ''
  try {
    await api.discardIntakeJob(props.job.id)
    await dropAdded()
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
.review { display: grid; gap: 16px; }
fieldset { border: 0; margin: 0; min-width: 0; } /* the .card edge is its shadow (style.css) */
.actions { display: grid; grid-template-columns: 1fr 2fr; gap: 8px; }
.saved-link { display: block; margin-top: 4px; font-weight: 600; }
.photo { gap: 8px; align-content: start; }
.reread { display: grid; gap: 6px; justify-items: start; }
.reread-btn { position: relative; gap: 6px; }
.reread-btn:focus-within { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
.reread-btn.busy { opacity: 0.7; }
.release { display: grid; gap: 4px; }
.release .title { font-weight: 600; font-size: 1.05rem; overflow-wrap: anywhere; }
.offer-acts { flex-wrap: wrap; gap: 8px; }
.strip { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 8px; }
.thumb {
  position: relative; display: grid; place-items: center; width: 58px; height: 58px; padding: 0; overflow: hidden;
  border: 1px solid rgb(var(--line) / var(--pv-hairline-a)); border-radius: 10px; background: rgb(var(--chip)); color: rgb(var(--muted)); cursor: pointer;
}
.thumb img { width: 100%; height: 100%; object-fit: cover; }
.thumb.on { border-color: rgb(var(--accent)); box-shadow: 0 0 0 2px rgb(var(--accent)); }
.thumb:focus-visible, .thumb:focus-within { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
.blank { font-size: 11px; color: rgb(var(--faint)); }
.main-tag {
  position: absolute; left: 3px; bottom: 3px; padding: 0 5px; border-radius: 999px; background: rgb(var(--pv-photo-scrim) / 0.55);
  color: rgb(var(--pv-photo-ink)); font-size: 10px; font-weight: 600; line-height: 16px;
}
.thumb.add { width: auto; min-width: 58px; padding: 0 10px; grid-auto-flow: column; gap: 4px; border-style: dashed; font-size: 0.85rem; }
.thumb.add.busy { cursor: progress; opacity: 0.7; }
.strip-acts { flex-wrap: wrap; }
.cut-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
/* Side by side when there is room: the photo stays in view while you scroll the form. */
@media (min-width: 1024px) {
  .review { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); align-items: start; }
  .photo { position: sticky; top: 72px; }
}
</style>
