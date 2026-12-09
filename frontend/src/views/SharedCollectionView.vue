<template>
  <!-- A collection shared by link (S14a; laid out like a collection's page since CK3, VISUAL_DIRECTION section 7 "A
       collection", "Shared by link", changed 2026-12-04): public and read-only. The front door's top bar (the jar, the
       wordmark, Log in; Open Provenance when signed in), the eyebrow "Shared by link · read only", then CollectionBody as
       on the owner's page: the title, the stat row, the Show switch with its Filter and sort, "Collections inside" as tiles
       that open inside the link (/s/<token>/<id>, with a back row "‹ parent name"), then its own things. Only what the
       share function returns: names, cover photos and catalog facts. A wrong or cleared link, and a collection that isn't
       in the link, say "This link doesn't work any more", with no hint whether it ever did. A photo whose ten-minute URL
       has run out fetches fresh ones. -->
  <div class="flex min-h-dvh flex-col bg-ground text-text" data-shared-page>
    <header class="sticky top-0 z-10 border-b border-line bg-ground/90 backdrop-blur" style="padding-top: env(safe-area-inset-top, 0px)">
      <div class="page-col-wide flex min-h-16 items-center justify-between gap-4 !py-0 lg:min-h-[72px]">
        <Wordmark to="/welcome" label="Provenance, the front page" />
        <Button v-if="auth.user" to="/collections" size="sm" data-open-app>Open Provenance</Button>
        <Button v-else to="/login" size="sm">Log in</Button>
      </div>
    </header>

    <main class="page-col-wide grid flex-1 content-start gap-5">
      <div v-if="loading && !shared" class="grid gap-4">
        <Skeleton variant="line" :count="2" label="Loading the collection" />
        <div class="grid grid-cols-2 gap-[10px] lg:grid-cols-5 lg:gap-4" aria-hidden="true">
          <Skeleton v-for="n in 4" :key="n" variant="block" height="aspect-[4/5]" label="" />
        </div>
      </div>

      <section v-else-if="gone" class="grid justify-items-center gap-3 py-10 text-center" data-link-gone>
        <BellJar :size="80" class="h-20 w-20" />
        <h1 class="page-title">This link doesn't work any more</h1>
        <p class="max-w-[40ch] text-muted">Ask whoever sent it for a new one.</p>
      </section>

      <Message v-else-if="error" tone="stop">
        {{ error }}
        <template #action><Button variant="quiet" size="sm" @click="load">Try again</Button></template>
      </Message>

      <template v-else-if="shared">
        <div class="-mb-3 grid gap-1">
          <div v-if="parent" class="flex min-h-11 items-center" data-back-row>
            <RouterLink :to="sharedTo(token, parent.id, shared.root_id)" class="btn btn-quiet btn-sm -ml-3 min-w-0" data-back>
              <Icon name="chevron-left" :size="18" /><span class="truncate">{{ parent.name }}</span>
            </RouterLink>
          </div>
          <p class="eyebrow m-0" data-shared-eyebrow>Shared by link · read only</p>
        </div>
        <CollectionBody :key="shared.collection.id" :title="shared.collection.name" :stats="statRow(shared.collection)"
                        :search-label="`Search ${shared.collection.name}`" :store-key="viewKey(`shared.${shared.collection.id}`)"
                        :children="shared.children" :child-to="(k) => sharedTo(token, k.id, shared.root_id)" :things="shared.things"
                        :inside="shared.inside" @photo-error="refreshPhotos">
          <template #empty><p class="m-0 text-[15px] text-muted">Nothing in here yet.</p></template>
        </CollectionBody>
      </template>
    </main>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import Button from '../components/ui/Button.vue'
import BellJar from '../components/ui/BellJar.vue'
import Icon from '../components/ui/Icon.vue'
import Message from '../components/ui/Message.vue'
import Skeleton from '../components/ui/Skeleton.vue'
import CollectionBody from '../components/CollectionBody.vue'
import Wordmark from '../components/Wordmark.vue'
import { auth } from '../lib/auth'
import { api } from '../lib/backend'
import { latestOnly, photosStale, sharedTo, statRow, viewKey } from '../lib/collections'

const props = defineProps({
  token: { type: String, required: true },
  /** A collection inside the shared one (/s/<token>/<id>); none is the shared collection itself. */
  cid: { type: String, default: null },
})

const shared = ref(null)
const loading = ref(false)
const gone = ref(false)
const error = ref('')
let loadedAt = 0
let refreshing = false

/** The back row's collection: the one this is directly inside, while it is inside the link. */
const parent = computed(() => shared.value?.path?.at(-1) ?? null)

// Opening one collection and then another quickly can answer out of order: only the latest load is shown (review 4).
const loads = latestOnly()

async function load() {
  const ticket = loads.next()
  loading.value = true
  error.value = ''
  gone.value = false
  shared.value = null
  try {
    const out = await api.getSharedCollection(props.token, props.cid || null)
    if (!loads.isLatest(ticket)) return
    shared.value = out
    loadedAt = Date.now()
    document.title = `${out.collection.name} · Provenance`
  } catch (e) {
    if (!loads.isLatest(ticket)) return
    if (e.status === 404) gone.value = true
    else error.value = e.message
  } finally {
    if (loads.isLatest(ticket)) loading.value = false
  }
}
watch(() => [props.token, props.cid], load, { immediate: true })

/** A photo failed: its URL may have run out. Fetch the page again, quietly, once for a batch of failures. */
async function refreshPhotos() {
  if (refreshing || !shared.value || !photosStale(loadedAt)) return
  refreshing = true
  const ticket = loads.next()
  try {
    const fresh = await api.getSharedCollection(props.token, props.cid || null)
    if (loads.isLatest(ticket) && fresh.collection.id === shared.value?.collection.id) shared.value = fresh
  } catch {
    // Stopped sharing meanwhile, or offline: keep what is shown, with tints where photos failed.
  } finally {
    loadedAt = Date.now()
    refreshing = false
  }
}
const appTitle = document.title
onBeforeUnmount(() => { document.title = appTitle })
</script>
