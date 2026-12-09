<!--
  Review one intake job: the single-item card or the group grid. After saving or discarding, goes to the next photo
  waiting for review, or back to the intake list. A job still with the AI shows progress until it's ready.
-->
<template>
  <div class="stack">
    <BackRow name="Review" to="/intake">
      <span v-if="waiting > 0" class="muted small">{{ waiting }} more to review</span>
    </BackRow>
    <h1 class="page-title" data-page-title>{{ job?.mode === 'group' ? 'Check the shelf' : 'Check the card' }}</h1>

    <Message v-if="note" tone="info" live="status">{{ note }}</Message>

    <Message v-if="error" tone="stop">
      {{ error }}
      <template #action><button class="btn btn-quiet btn-sm" @click="load">Try again</button></template>
    </Message>
    <Skeleton v-else-if="!job" variant="card" label="Loading this photo" />

    <template v-else-if="job.status === 'queued' || job.status === 'processing'">
      <Message tone="info" live="status">
        {{ statusText(job) }}. This page updates by itself{{ job.mode === 'group' ? '; a shelf takes about half a minute' : '' }}.
      </Message>
    </template>

    <Message v-else-if="job.status === 'done'" tone="info" live="status">
      Already saved:
      <RouterLink v-for="it in job.items" :key="it.id" :to="`/items/${it.id}`" class="saved-link">{{ it.name }}</RouterLink>
    </Message>
    <Message v-else-if="job.status === 'discarded'" tone="info" live="status">This photo was discarded.</Message>

    <template v-else>
      <IntakeGrid v-if="job.mode === 'group'" :key="job.id" :job="job" @finished="next" />
      <IntakeCard v-else :key="job.id" :job="job" @finished="next" @reread="onReread" />
    </template>
  </div>
</template>

<script setup>
import Skeleton from '../components/ui/Skeleton.vue'
import Message from '../components/ui/Message.vue'
import BackRow from '../components/BackRow.vue'
import { onBeforeUnmount, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import IntakeCard from '../components/IntakeCard.vue'
import IntakeGrid from '../components/IntakeGrid.vue'
import { api } from '../lib/backend'
import { loadCategories } from '../lib/categories'
import { afterSaveQuery, nextDelay, statusText } from '../lib/intake'
import { loadOccasions } from '../lib/occasions'
import { forgetCover } from '../lib/photos'
import { forgetReview, refreshReview } from '../lib/review'

const props = defineProps({ id: { type: String, required: true } })
const router = useRouter()
const job = ref(null)
const error = ref('')
const waiting = ref(0)
let timer = null
let delay = 0
let savedSoFar = 0

async function load() {
  error.value = ''
  clearTimeout(timer)
  try {
    const [j] = await Promise.all([api.getIntakeJob(props.id), loadCategories(), loadOccasions()])
    const changed = !job.value || job.value.status !== j.status || job.value.attempts !== j.attempts
    job.value = j
    if (j.status === 'queued' || j.status === 'processing') {
      delay = nextDelay(delay, changed)
      timer = setTimeout(load, delay)
    }
    countWaiting()
  } catch (e) {
    error.value = e.status === 404 ? 'No such photo to review.' : `Could not load this photo. ${e.message}`
  }
}

async function countWaiting() {
  try {
    const open = await api.listIntakeJobs({ open: true, limit: 100 })
    waiting.value = open.filter((j) => j.status === 'needs_review' && j.id !== props.id).length
    return open
  } catch {
    return []
  }
}

// A note from the last save (P2: the release's film was not linked, and why), kept onto the next card or the list.
const note = ref('')

async function next({ saved, items = [], note: said = '' }) {
  savedSoFar += saved
  note.value = said
  for (const it of items) forgetCover(it.id)
  const open = await countWaiting()
  const following = open.filter((j) => j.status === 'needs_review' && j.id !== props.id).at(-1) // oldest first
  if (following) router.replace(`/intake/${following.id}`)
  else router.replace({ path: '/intake', query: afterSaveQuery(savedSoFar, note.value) })
}

// "Add a photo and read again" (Ethan's check of batch U, 2026-12-09): the job is back with the AI. This page shows it being
// read and updates by itself; the new card opens when it is ready. The rail and Items' line count it as being read at once.
function onReread(j, said = '') {
  note.value = said // photos left out over the 4
  job.value = j
  delay = 0
  forgetReview()
  refreshReview()
  load()
}

watch(() => props.id, () => { job.value = null; delay = 0; load() }, { immediate: true })
onBeforeUnmount(() => clearTimeout(timer))
</script>

<style scoped>
.saved-link { display: block; margin-top: 4px; font-weight: 600; }
</style>
