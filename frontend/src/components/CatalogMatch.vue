<!--
  Which film, show or book this is (S12). Searches the catalog once when it opens (TMDB for films and shows, Open
  Library for books) and again when you edit the title and search. A strong match is preselected and labelled; a weak
  one is listed with nothing chosen, so nothing is linked unless you pick it. "None of these" is always there.
  Games have no catalog yet and other categories never get here.

  F5: a box set is offered as one choice (a TMDB collection: "Whole set · 3 films, 2001 to 2003"), first, never
  preselected. Picking it lists its films; untick any that are not in the box. Saving links every ticked film to the
  one release.

  F7: the films are right from what is printed on the box (`contents`, the card's bundle_contents without extras).
  Picking a collection ticks only the films the box lists (lib/catalog.js matchParts; none matched, or no list at
  all as on the scan page: nothing ticked, and the scan page says a photo of the back ticks them). A box of films with no collection, or with "None of
  these" picked, shows Films in this box (BoxFilms): each film the box lists looked up alone. A box of films never
  preselects a single film, and never shares a work named after the set.

  With `allowShare`, a box to add the release to the shared catalog, saying what is shared and what stays private, and
  (when no catalog entry will be linked) the title the new shared work takes. `name` is the item's name, used when
  there is no search title. A game's title follows the query, since it has no search box.
  v-model: {choice: a candidate's ref | 'none' | null, parts: a set's ticked film refs, share, query: {title, year}, result,
  set: a box of films (F7), box: Films in this box's {refs, open, loading} while it is shown, else null}.
-->
<template>
  <section class="card card-pad stack catalog" aria-label="Catalog match">
    <p class="label">{{ heading }}</p>

    <template v-if="linkedSet">
      <p class="linked">In the shared catalog as a set of {{ linkedWorks.length }} films:</p>
      <ol class="films linked-films">
        <li v-for="w in linkedWorks" :key="w.id || w.catalog_ref">{{ candidateLine(w) }}</li>
      </ol>
    </template>
    <p v-else-if="linkedWork" class="linked">
      In the shared catalog as <strong>{{ candidateLine(linkedWork) }}</strong>.
    </p>

    <template v-else-if="searchable(kind)">
      <Skeleton v-if="loading" variant="block" height="h-14" :count="2" :label="`Searching ${kind === 'book' ? 'Open Library' : 'TMDB'}`" />
      <Message v-else-if="result?.status === 'unavailable'" tone="warn">{{ result.message }}</Message>
      <fieldset v-else-if="result && !(boxMode && !hasCollection)" class="choices">
        <legend class="sr-only">Pick the matching title</legend>
        <template v-for="(c, i) in result.candidates" :key="c.ref">
          <label class="choice">
            <input v-model="choice" type="radio" :name="`work-${uid}`" :value="c.ref" />
            <span class="text">
              <span class="title">{{ candidateLine(c) }}</span>
              <span class="muted small">{{ [KIND_LABEL[c.kind] || 'Book', c.detail, SOURCE_LABEL[c.source]].filter(Boolean).join(' · ') }}</span>
            </span>
            <StatusChip v-if="i === 0 && result.strength === 'strong'" tone="accent">Best match</StatusChip>
          </label>
          <fieldset v-if="c.parts && choice === c.ref" class="set-films">
            <legend class="small">Films in this box ({{ parts.length }} of {{ c.parts.length }} ticked)</legend>
            <label v-for="p in c.parts" :key="p.ref" class="film">
              <input v-model="parts" type="checkbox" :value="p.ref" />
              <span>{{ candidateLine(p) }}</span>
            </label>
            <div class="set-actions">
              <button type="button" class="btn btn-quiet btn-sm" @click="parts = c.parts.map((p) => p.ref)">Tick all</button>
              <button type="button" class="btn btn-quiet btn-sm" @click="parts = []">Untick all</button>
            </div>
            <p v-if="!parts.length" class="muted small">{{ scan ? SCAN_SET_HINT : 'Tick the films in your box, or pick another choice.' }}</p>
            <p v-else-if="contents.length" class="muted small">Ticked from what the box lists. Tick or untick to match your box; each ticked film is linked.</p>
            <p v-else class="muted small">Untick any film that isn't in your box. Each ticked film is linked.</p>
          </fieldset>
        </template>
        <p v-if="!result.candidates.length" class="muted small">No match in the catalog.</p>
        <label class="choice">
          <input v-model="choice" type="radio" :name="`work-${uid}`" value="none" />
          <span class="text"><span class="title">None of these</span></span>
        </label>
      </fieldset>
      <p v-if="result?.strength === 'weak' && !choice && !boxMode" class="muted small">Not sure which one this is: pick it, or None of these. Nothing is linked until you choose.</p>

      <KeepAlive>
        <BoxFilms v-if="boxMode" :contents="contents" @update="box = $event" />
      </KeepAlive>

      <form class="again" @submit.prevent="search(again)">
        <label class="form-row">
          <span>Search for</span>
          <input v-model="again" class="input" enterkeyhint="search" maxlength="300" />
        </label>
        <button class="btn btn-soft" :disabled="loading || !again.trim()">Search</button>
      </form>
      <p v-if="result?.sources?.length" class="muted small">
        Data from
        <template v-for="(s, i) in result.sources" :key="s"><template v-if="i"> and </template>
          <a :href="s === 'tmdb' ? 'https://www.themoviedb.org' : 'https://openlibrary.org'" target="_blank" rel="noopener noreferrer">{{ SOURCE_LABEL[s] }}</a></template>.
        <!-- Credits are in the Account sheet (U1): it opens over this card, so nothing here is lost. -->
        <button type="button" class="credits-link" data-credits-link @click="openAccount('credits')">Credits</button>
      </p>
    </template>

    <template v-if="allowShare">
      <label class="share">
        <input v-model="share" type="checkbox" />
        <span>Add this release to the shared catalog</span>
      </label>
      <p v-if="share" class="muted small">Shared with everyone: {{ SHARED_TEXT }}. {{ PRIVATE_TEXT }}</p>
      <p v-if="share && setCard && !linkedWork && !linkedSet" class="muted small">The box's own name is not added as a title: only the release and its ticked films.</p>
      <p v-else-if="sharedAs" class="small shared-as" role="status">Shared as a new title: <strong>{{ sharedAs }}</strong></p>
      <p v-else-if="sharedAs === null" class="muted small" role="status">No title is added for it, only the release.</p>
    </template>
  </section>
</template>

<script setup>
import Skeleton from './ui/Skeleton.vue'
import StatusChip from './ui/StatusChip.vue'
import Message from './ui/Message.vue'
import BoxFilms from './BoxFilms.vue'
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { api } from '../lib/backend'
import { openAccount } from '../lib/shell'
import { PRIVATE_TEXT, SCAN_SET_HINT, SHARED_TEXT, SOURCE_LABEL, candidateLine, isSet, isSetCard, makesNewWork, matchParts, newWorkTitle,
  searchable, setFilms, typedQuery, workKind } from '../lib/catalog'

const KIND_LABEL = { tv: 'TV', movie: 'Film', book: 'Book', collection: 'Whole set' }

const props = defineProps({
  query: { type: Object, required: true },        // {title, kind, year, isbn}
  kind: { type: String, default: null },
  linkedWork: { type: Object, default: null },
  linkedWorks: { type: Array, default: null },     // every work of the release, in order (a set's films)
  allowShare: { type: Boolean, default: false },
  name: { type: String, default: '' },
  contents: { type: Array, default: () => [] },  // the films printed on the box (lib/catalog.js filmTitles), F7
  scan: { type: Boolean, default: false },        // on the scan page: no photo, so no list from the box
})
const emit = defineEmits(['update:modelValue'])

const uid = Math.random().toString(36).slice(2, 8)
const loading = ref(false)
const result = ref(null)
const choice = ref(null)
const parts = ref([])        // a set's ticked films
const share = ref(props.allowShare)
const linkedSet = computed(() => (props.linkedWorks?.length ?? 0) > 1)

// Picking a set ticks the films the box lists (F7); picking anything else clears them.
watch(choice, (c) => {
  const cand = isSet(c) ? result.value?.candidates?.find((x) => x.ref === c) : null
  parts.value = cand ? matchParts(cand.parts, props.contents) : []
})

// F7: a box of films. With no collection found, or "None of these" picked, its films come from the box.
const setCard = computed(() => props.allowShare && isSetCard({ kind: props.kind, result: result.value, contents: props.contents }))
const hasCollection = computed(() => (result.value?.candidates || []).some((c) => c.kind === 'collection'))
const boxMode = computed(() => setCard.value && result.value?.status === 'ok' && !loading.value
  && (!hasCollection.value || choice.value === 'none'))
const box = ref(null)        // BoxFilms' {refs, open, loading}
const again = ref(props.query.title || '')
const asked = ref({ title: props.query.title, year: props.query.year })

const heading = computed(() => ({
  movie: 'Which film is this?', tv: 'Which show is this?', screen: 'Which film or show is this?', book: 'Which book is this?',
  game: 'Shared catalog',
}[props.kind] || 'Catalog'))

async function search(title) {
  loading.value = true
  choice.value = null
  // A typed search replaces the title; the AI's year hint only goes with the AI's own title.
  const q = title === props.query.title ? props.query : typedQuery(props.query, title)
  asked.value = { title: q.title, year: q.year }
  try {
    result.value = await api.searchCatalog(q)
  } catch (e) {
    result.value = { status: 'unavailable', candidates: [], message: e.message }
  } finally {
    loading.value = false
  }
  // A box of films never preselects one film: its films come from the box (F7).
  if (result.value.strength === 'strong' && !setCard.value) choice.value = result.value.candidates[0].ref
}

onMounted(() => {
  if (!props.linkedWork && !linkedSet.value && searchable(props.kind) && (props.query.title || props.query.isbn)) search(props.query.title)
})

watch(() => props.query, (q) => { if (!searchable(props.kind)) asked.value = { title: q.title, year: q.year } })

// --- the new work's title, as the server will clean it ---

const source = computed(() => (props.allowShare && share.value && !props.linkedWork && !linkedSet.value
  && makesNewWork({ kind: props.kind, choice: choice.value, result: result.value, loading: loading.value, set: setCard.value })
  ? newWorkTitle(asked.value, props.name) : ''))
const sharedAs = ref(undefined)   // undefined: nothing to say; null: no work would be made
let timer = null

watch(source, (title) => {
  clearTimeout(timer)
  sharedAs.value = undefined
  if (!title) return
  timer = setTimeout(async () => {
    try {
      const r = await api.workTitle(title, workKind(props.kind))
      if (title === source.value) sharedAs.value = r.title
    } catch { /* no line; the server cleans the title on save either way */ }
  }, 300)
}, { immediate: true })
onUnmounted(() => clearTimeout(timer))

watch([choice, parts, share, result, asked, setCard, boxMode, box], () => {
  const cand = isSet(choice.value) ? result.value?.candidates?.find((x) => x.ref === choice.value) : null
  emit('update:modelValue', { choice: choice.value, parts: setFilms(cand, parts.value), share: share.value,
    query: asked.value, result: result.value, set: setCard.value, box: boxMode.value ? box.value : null })
}, { immediate: true })
</script>

<style scoped>
.catalog { gap: 10px; }
.choices { border: 0; margin: 0; padding: 0; display: grid; gap: 6px; min-width: 0; }
.choice {
  display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 10px; min-height: var(--tap);
  padding: 8px 12px; border: 1px solid rgb(var(--line) / var(--pv-hairline-a)); border-radius: 10px; cursor: pointer;
}
.choice:has(input:checked) { border-color: rgb(var(--accent)); background: rgb(var(--accent) / 0.12); }
.choice input { width: 20px; height: 20px; margin: 0; }
.text { display: grid; min-width: 0; }
.title { font-weight: 600; overflow-wrap: anywhere; }
.again { display: grid; grid-template-columns: 1fr auto; gap: 8px; align-items: end; }
.share { display: flex; gap: 10px; align-items: center; min-height: var(--tap); font-weight: 600; cursor: pointer; }
.share input { width: 20px; height: 20px; margin: 0; }
.linked, .shared-as { overflow-wrap: anywhere; }
.set-films { border: 1px solid rgb(var(--line) / var(--pv-hairline-a)); border-radius: 10px; margin: 0 0 4px 30px; padding: 8px 12px; display: grid; gap: 4px; min-width: 0; }
.set-films legend { padding: 0 4px; color: rgb(var(--muted)); }
.film { display: flex; gap: 10px; align-items: center; min-height: var(--tap); cursor: pointer; overflow-wrap: anywhere; }
.film input { width: 20px; height: 20px; margin: 0; flex: none; }
.set-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.films { list-style: decimal; margin: 0; padding-left: 22px; display: grid; gap: 2px; }
.films li { overflow-wrap: anywhere; }
/* A button that reads as the link it replaces. */
.credits-link { display: inline; padding: 0; border: 0; background: none; font: inherit; color: rgb(var(--accent)); text-decoration: underline; cursor: pointer; }
</style>
