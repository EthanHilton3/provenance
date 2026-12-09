<!--
  Review (docs/VISUAL_DIRECTION.md section 7 "Items", U2): every photo still waiting on the AI or on you, from this visit or an
  earlier one (the jobs live on the server, so you can leave and come back). Review opens a card to check; a photo the AI could not
  read can be tried again, added by hand or discarded. There are no upload controls here any more: photos are added in the Add items
  sheet on Items, and this page says so when nothing waits. The list polls only while the AI still has work, slows down while
  nothing changes, and pauses while the tab is hidden. /intake?saved=<n> (after the last review card is saved) shows its
  "Saved n items" message here; /intake?barcode=<code> (the old address) goes to the sheet on Items (the router).
-->
<template>
  <div class="stack">
    <BackRow name="Items" to="/items" />
    <header class="grid gap-1">
      <h1 class="page-title" data-page-title>Review</h1>
      <p v-if="lede" class="page-lede tabular-nums">{{ lede }}</p>
    </header>

    <Message v-if="route.query.saved" tone="info" live="status">
      Saved {{ route.query.saved }} {{ route.query.saved === '1' ? 'item' : 'items' }}. <RouterLink to="/items">Open Items</RouterLink>
      <span v-if="route.query.note" class="saved-note">{{ route.query.note }}</span>
    </Message>

    <p class="sr-only" aria-live="polite">{{ polling ? 'Checking…' : '' }}</p>
    <Message v-if="loadError" tone="stop">
      {{ loadError }}
      <template #action><button class="btn btn-quiet btn-sm" @click="refresh">Try again</button></template>
    </Message>

    <section v-else-if="loaded && !jobs.length" class="empty card" data-review-empty>
      <h2>Nothing is waiting for you</h2>
      <p class="muted">Photos you add are read for you and come back here as cards to check.</p>
      <Button data-review-add @click="router.push(addAddress())">Add items</Button>
    </section>

    <ul v-if="jobs.length" class="jobs card" aria-label="Photos waiting">
      <li v-for="j in jobs" :key="j.id" class="job" :class="j.status" :data-job="j.status">
        <Thumb :src="urlFor(j)" :turn="j.photo?.turn ?? 0" :name="jobRow(j).title" />
        <div class="body">
          <p class="title">{{ jobRow(j).title }}</p>
          <p class="facts">
            <StatusChip v-if="jobRow(j).chip" :tone="jobRow(j).chip.tone" :icon="jobRow(j).chip.icon">{{ jobRow(j).chip.label }}</StatusChip>
            <StatusChip v-if="j.mode === 'group'" tone="neutral">Many items</StatusChip>
            <StatusChip v-if="stackLabel(j)" tone="neutral">{{ stackLabel(j) }}</StatusChip>
            <StatusChip v-if="j.occasion_id && occasionName(j.occasion_id)" tone="neutral">{{ occasionName(j.occasion_id) }}</StatusChip>
          </p>
          <p v-if="jobRow(j).detail" class="detail">{{ jobRow(j).detail }}</p>
          <div class="acts">
            <Button v-if="j.status === 'needs_review'" size="sm" :to="`/intake/${j.id}`">Review</Button>
            <template v-if="j.status === 'failed'">
              <Button variant="soft" size="sm" :disabled="acting === j.id" @click="retry(j)">Try again</Button>
              <Button variant="soft" size="sm" :to="`/intake/${j.id}`">Add by hand</Button>
            </template>
            <Button v-if="j.status !== 'processing'" variant="danger-quiet" size="sm" class="discard" :disabled="acting === j.id" @click="toDiscard = j">Discard</Button>
          </div>
          <p v-if="actionError[j.id]" class="field-error" role="alert">{{ actionError[j.id] }}</p>
        </div>
      </li>
    </ul>

    <ConfirmSheet :model-value="!!toDiscard" title="Discard this photo?" confirm-label="Discard" :busy="!!acting" :error="discardError"
      @cancel="toDiscard = null; discardError = ''" @confirm="discard"
      danger message="The photo and anything the AI found in it will be deleted. Nothing is saved to your things." />
  </div>
</template>

<script setup>
import Button from '../components/ui/Button.vue'
import StatusChip from '../components/ui/StatusChip.vue'
import Message from '../components/ui/Message.vue'
import Thumb from '../components/ui/Thumb.vue'
import BackRow from '../components/BackRow.vue'
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { onBeforeRouteUpdate, useRoute, useRouter } from 'vue-router'
import ConfirmSheet from '../components/ui/ConfirmSheet.vue'
import { api } from '../lib/backend'
import { addAddress, legacyIntake } from '../lib/addItems'
import { hasPending, jobRow, jobsKey, nextDelay } from '../lib/intake'
import { forgetDraft, loadDraft } from '../lib/intakeDrafts'
import { noteJobs, readingCount, reviewCount, reviewLine } from '../lib/review'
import { loadOccasions, occasionName } from '../lib/occasions'
import { addedIds, dropAddedPhotos, stackLabel } from '../lib/stacks'

const route = useRoute()
const router = useRouter()
// The router's beforeEnter sends an old /intake?barcode= to the sheet on Items, but it doesn't run when only the query changes
// (the address typed or followed while already on Review): the same rule here.
onBeforeRouteUpdate((to) => legacyIntake(to.query))

// --- the list of open jobs, polled politely ---

const jobs = ref([])
const loaded = ref(false)
const loadError = ref('')
const polling = ref(false)
let timer = null
let delay = 0
let stopped = false
const lede = computed(() => reviewLine(reviewCount(jobs.value), readingCount(jobs.value)))

// Signed URLs change on every poll; keep the first one for each photo so thumbnails don't reload.
const urls = reactive({})
const urlFor = (j) => (j.photo ? urls[j.photo.id] : null)
function keepUrls(list) {
  for (const j of list) if (j.photo && !(j.photo.id in urls)) urls[j.photo.id] = j.photo.url
}

function merge(fresh) {
  keepUrls(fresh)
  const byId = new Map(jobs.value.map((j) => [j.id, j]))
  for (const j of fresh) byId.set(j.id, j)
  jobs.value = [...byId.values()].filter((j) => !['done', 'discarded'].includes(j.status))
    .sort((a, b) => b.created_at.localeCompare(a.created_at))
}

async function refresh() {
  const before = jobsKey(jobs.value)
  polling.value = true
  try {
    const list = await api.listIntakeJobs({ open: true, limit: 100 })
    noteJobs(list) // the rail's notice and Items' line count the same jobs
    keepUrls(list)
    jobs.value = list
    loadError.value = ''
    loaded.value = true
  } catch (e) {
    loadError.value = `Could not load your photos. ${e.message}`
  } finally {
    polling.value = false
  }
  return jobsKey(jobs.value) !== before
}

function schedule(changed) {
  clearTimeout(timer)
  timer = null
  if (stopped || document.hidden || !hasPending(jobs.value)) return
  delay = nextDelay(delay, changed)
  timer = setTimeout(async () => schedule(await refresh()), delay)
}

function onVisible() {
  if (!document.hidden) refresh().then(() => schedule(true))
  else clearTimeout(timer)
}

onMounted(async () => {
  loadOccasions()
  await refresh()
  schedule(true)
  document.addEventListener('visibilitychange', onVisible)
})
onBeforeUnmount(() => {
  stopped = true
  clearTimeout(timer)
  document.removeEventListener('visibilitychange', onVisible)
})

// --- per-job actions ---

const acting = ref(null)
const actionError = reactive({})
const toDiscard = ref(null)
const discardError = ref('')

async function retry(j) {
  acting.value = j.id
  delete actionError[j.id]
  try {
    merge([await api.retryIntakeJob(j.id)])
    noteJobs(jobs.value) // the rail and Items' line count it as being read again, at once
    schedule(true)
  } catch (e) {
    actionError[j.id] = e.message
  } finally {
    acting.value = null
  }
}

async function discard() {
  const j = toDiscard.value
  acting.value = j.id
  discardError.value = ''
  try {
    await api.discardIntakeJob(j.id)
    await dropAddedPhotos(api, addedIds(loadDraft(j.id))) // photos added on its card and never saved
    forgetDraft(j.id)
    jobs.value = jobs.value.filter((x) => x.id !== j.id)
    noteJobs(jobs.value)
    toDiscard.value = null
  } catch (e) {
    discardError.value = e.message
  } finally {
    acting.value = null
  }
}
</script>

<style scoped>
.saved-note { display: block; margin-top: 4px; }
.empty { display: grid; gap: 10px; justify-items: center; padding: 28px 20px; text-align: center; }
.empty h2 { font-family: var(--pv-font-display); font-size: 1.25rem; }
.empty p { max-width: 34ch; margin: 0; }
.jobs { list-style: none; margin: 0; padding: 0; overflow: hidden; }
.job { display: flex; align-items: flex-start; gap: 12px; padding: 12px 14px; border-top: 1px solid rgb(var(--line) / var(--pv-hairline-a)); }
.job:first-child { border-top: 0; }
.body { flex: 1; min-width: 0; display: grid; gap: 6px; }
.title { margin: 0; font-size: 15px; font-weight: 600; line-height: 1.3; overflow-wrap: anywhere; }
.facts { margin: 0; display: flex; flex-wrap: wrap; gap: 6px; }
.facts:empty { display: none; }
.detail { margin: 0; font-size: 13px; line-height: 1.35; color: rgb(var(--muted)); overflow-wrap: anywhere; }
.job.failed .detail { color: rgb(var(--warn-text)); }
.acts { display: flex; flex-wrap: wrap; gap: 6px; }
.acts .discard { margin-left: auto; }
</style>
