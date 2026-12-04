<template>
  <!-- A collection shared by link (S14a): public and read-only. The front door's top bar (the jar, the wordmark, Log in), the
       collection's name, its things as tiles with their main photo, then each collection inside it as a group. Only what
       the share function returns: names, photos and catalog facts, never a price, a place, notes or who gave it. A wrong
       or cleared link says "This link doesn't work any more", with no hint whether it ever did. Signed in, the bar's
       button is "Open Provenance" instead of Log in. A photo whose ten-minute URL has run out fetches fresh ones. -->
  <div class="flex min-h-dvh flex-col bg-ground text-text" data-shared-page>
    <header class="sticky top-0 z-10 border-b border-line bg-ground/90 backdrop-blur" style="padding-top: env(safe-area-inset-top, 0px)">
      <div class="page-col-wide flex min-h-16 items-center justify-between gap-4 !py-0 lg:min-h-[72px]">
        <Wordmark to="/welcome" label="Provenance, the front page" />
        <Button v-if="auth.user" to="/collections" size="sm" data-open-app>Open Provenance</Button>
        <Button v-else to="/login" size="sm">Log in</Button>
      </div>
    </header>

    <main class="page-col-wide grid flex-1 content-start gap-6">
      <div v-if="loading" class="grid gap-4">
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
        <header class="grid gap-1.5">
          <p class="eyebrow m-0">Shared collection</p>
          <h1 class="page-title">{{ shared.name }}</h1>
          <p class="page-lede m-0 tabular-nums">{{ lede }}</p>
        </header>

        <TileGrid v-if="shared.things.length" :label="`Things in ${shared.name}`">
          <li v-for="t in shared.things" :key="t.id"><Tile :name="t.name" :meta="thingMeta(t)" :src="t.photo_url" @photo-error="refreshPhotos" /></li>
        </TileGrid>

        <section v-for="g in shared.groups" :key="g.id" class="grid gap-3" :aria-labelledby="`g-${g.id}`" data-shared-group>
          <div>
            <p v-if="g.depth === 2" class="m-0 text-[13px] text-muted">In {{ parentName(g) }}</p>
            <h2 :id="`g-${g.id}`" class="m-0 font-display text-[22px] font-semibold">{{ g.name }}</h2>
          </div>
          <TileGrid v-if="g.things.length">
            <li v-for="t in g.things" :key="t.id"><Tile :name="t.name" :meta="thingMeta(t)" :src="t.photo_url" @photo-error="refreshPhotos" /></li>
          </TileGrid>
          <p v-else class="m-0 text-[15px] text-muted">Nothing in here yet.</p>
        </section>

        <p v-if="!shared.things.length && !shared.groups.length" class="m-0 text-[15px] text-muted">Nothing in here yet.</p>
      </template>
    </main>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import Button from '../components/ui/Button.vue'
import BellJar from '../components/ui/BellJar.vue'
import Message from '../components/ui/Message.vue'
import Skeleton from '../components/ui/Skeleton.vue'
import Tile from '../components/ui/Tile.vue'
import TileGrid from '../components/ui/TileGrid.vue'
import Wordmark from '../components/Wordmark.vue'
import { auth } from '../lib/auth'
import { api } from '../lib/backend'
import { photosStale, plural, thingMeta } from '../lib/collections'

const props = defineProps({ token: { type: String, required: true } })

const shared = ref(null)
const loading = ref(false)
const gone = ref(false)
const error = ref('')
let loadedAt = 0
let refreshing = false

const total = computed(() => (shared.value ? shared.value.things.length + shared.value.groups.reduce((n, g) => n + g.things.length, 0) : 0))
const lede = computed(() => {
  const inside = shared.value?.groups.length ?? 0
  return [plural(total.value, 'thing'), inside ? `${plural(inside, 'collection')} inside` : ''].filter(Boolean).join(' · ')
})
const parentName = (g) => shared.value.groups.find((x) => x.id === g.parent_id)?.name ?? shared.value.name

async function load() {
  loading.value = true
  error.value = ''
  gone.value = false
  try {
    shared.value = await api.getSharedCollection(props.token)
    loadedAt = Date.now()
    document.title = `${shared.value.name} · Provenance`
  } catch (e) {
    if (e.status === 404) gone.value = true
    else error.value = e.message
  } finally {
    loading.value = false
  }
}
watch(() => props.token, load, { immediate: true })

/** A photo failed: its URL may have run out. Fetch the page again, quietly, once for a batch of failures. */
async function refreshPhotos() {
  if (refreshing || !shared.value || !photosStale(loadedAt)) return
  refreshing = true
  try {
    shared.value = await api.getSharedCollection(props.token)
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
