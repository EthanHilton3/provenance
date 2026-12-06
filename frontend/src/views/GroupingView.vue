<template>
  <!-- An occasion's page (/occasions/:id) or a person's (/people/:id), as decided on Dec 2 (docs/VISUAL_DIRECTION.md
       section 7 "Items"): the back row ("‹ Items", and More: Rename, Merge into…, Delete); the title, with the occasion's
       date (or the person's relationship) and how many things; then "Thank-yous to send · N" with the gift icon, the
       things that have a giver and no thank-you, grouped by person, each with a tick that saves through the item's
       version check; then all its things as tiles. Delete starts on Cancel and says the things are kept. -->
  <div class="grid gap-5">
    <div class="-mb-2 flex min-h-11 items-center justify-between gap-2" data-back-row>
      <RouterLink to="/" class="btn btn-quiet btn-sm -ml-3 min-w-0" data-back>
        <Icon name="chevron-left" :size="18" /><span class="truncate">Items</span>
      </RouterLink>
      <Menu v-if="row" :items="MORE" :label="`Options for ${row.name}`" @select="onMore" />
    </div>

    <div v-if="loading && !row" class="grid gap-4">
      <Skeleton variant="line" :count="2" :label="`Loading this ${noun}`" />
      <div class="grid grid-cols-2 gap-[10px] lg:grid-cols-5 lg:gap-4" aria-hidden="true">
        <Skeleton v-for="n in 4" :key="n" variant="block" height="aspect-[4/5]" label="" />
      </div>
    </div>

    <section v-else-if="notFound" class="card card-pad grid gap-3">
      <h1 class="page-title">{{ kind === 'occasion' ? 'Occasion not found' : 'Person not found' }}</h1>
      <p class="text-muted">It may have been deleted, or merged into another.</p>
      <Button variant="soft" to="/">Back to Items</Button>
    </section>

    <Message v-else-if="error && !row" tone="stop">
      {{ error }}
      <template #action><Button variant="quiet" size="sm" @click="load">Try again</Button></template>
    </Message>

    <template v-else-if="row">
      <ListTop v-model="query" :title="row.name" :lede="pageLede(kind, row, things.length)" :search-label="`Search ${row.name}`"
               :show-label="showLabel" :quiet="{ lead: 'Sorted by', value: sortWords(THING_SORTS, sort) }" @reset="sort = 'newest'">
        <template #filter>
          <div class="form-row">
            <span id="page-sort">Sort things</span>
            <Segmented v-model="sort" :options="THING_SORTS" labelledby="page-sort" />
          </div>
        </template>
      </ListTop>

      <Message v-if="notice" tone="good" live="status">{{ notice }}</Message>
      <Message v-if="error" tone="stop">{{ error }}</Message>

      <section v-if="thanks.length" class="grid gap-3" aria-labelledby="thanks-h" data-thanks>
        <h2 id="thanks-h" class="m-0 flex items-center gap-2 font-display text-xl font-semibold text-text">
          <Icon name="gift" :size="20" class="text-accent" />
          <span>Thank-yous to send · <span class="tabular-nums">{{ thanksLeft(things) }}</span></span>
        </h2>
        <div v-for="g in thanks" :key="g.id" class="grid gap-2">
          <h3 v-if="kind === 'occasion'" class="eyebrow m-0">{{ g.name }}</h3>
          <ul class="lit m-0 list-none overflow-hidden rounded-card p-0" :aria-label="kind === 'occasion' ? `From ${g.name}` : 'Thank-yous to send'">
            <li v-for="t in g.items" :key="t.id" class="thank-item">
              <label class="thank-row" :class="{ busy: saving.has(t.id) }">
                <Thumb :src="t.photo_url" :name="t.name" />
                <span class="min-w-0 flex-1">
                  <span class="block break-words text-[15px] font-semibold leading-snug">{{ t.name }}</span>
                  <span class="mt-0.5 block text-[13px] leading-snug text-muted">{{ t.thank_you_sent ? 'Thank-you sent' : kind === 'person' && t.occasion_name ? t.occasion_name : 'Not sent yet' }}</span>
                </span>
                <input type="checkbox" class="sr-only" :checked="t.thank_you_sent" :disabled="saving.has(t.id)"
                       :aria-label="`Thank-you sent for ${t.name}`" data-thank-tick @change="tick(t, $event.target)" />
                <span class="tick" :class="{ on: t.thank_you_sent }" aria-hidden="true">
                  <Icon v-if="saving.has(t.id)" name="spinner" :size="14" :stroke="2.8" class="animate-spin text-muted motion-reduce:animate-none" />
                  <Icon v-else-if="t.thank_you_sent" name="check" :size="16" :stroke="2.6" />
                </span>
              </label>
            </li>
          </ul>
        </div>
      </section>

      <section v-if="shown.length" class="grid gap-3" aria-labelledby="things-h">
        <h2 id="things-h" class="eyebrow">Things</h2>
        <TileGrid>
          <li v-for="t in shown" :key="t.id">
            <Tile :to="`/items/${t.id}`" :name="t.name" :meta="tileMeta(kind, t)" :src="t.photo_url" />
          </li>
        </TileGrid>
      </section>

      <p v-if="query && !shown.length && things.length" class="m-0 text-[15px] text-muted">Nothing here called “{{ query.trim() }}”.</p>

      <section v-else-if="!things.length" class="card card-pad grid justify-items-center gap-3 px-5 py-8 text-center">
        <Icon :name="kind === 'occasion' ? 'box' : 'gift'" :size="48" :stroke="1" class="text-faint" />
        <h2 class="font-display text-xl text-text">{{ kind === 'occasion' ? 'Nothing from this occasion yet' : 'Nothing from them yet' }}</h2>
        <p class="max-w-[38ch] text-muted">{{ kind === 'occasion' ? 'Things you add with this occasion show here.' : 'Things you add with them as the giver show here.' }}</p>
      </section>
    </template>

    <!-- Rename -->
    <Sheet v-model="renaming" title="Rename" :dismissible="!busy">
      <label class="form-row"><span>Name</span>
        <input v-model="newName" class="field" maxlength="120" data-autofocus autocomplete="off" @keydown.enter.prevent="rename" /></label>
      <Message v-if="sheetError" tone="stop">{{ sheetError }}</Message>
      <template #footer><Button block :busy="busy" :disabled="!newName.trim()" @click="rename">Save</Button></template>
    </Sheet>

    <!-- Merge into… -->
    <Sheet v-model="merging" title="Merge into…" :dismissible="!busy" :description="row ? mergeSays(kind, row.name) : ''">
      <Skeleton v-if="choicesLoading" variant="line" :count="2" :label="`Loading your ${kind === 'occasion' ? 'occasions' : 'people'}`" />
      <p v-else-if="!choices.length && !sheetError" class="m-0 text-[15px] text-muted">
        {{ kind === 'occasion' ? 'There is no other occasion to merge it into.' : 'There is no one else to merge them into.' }}</p>
      <label v-else-if="choices.length" class="form-row"><span>{{ kind === 'occasion' ? 'Keep this occasion' : 'Keep this person' }}</span>
        <select v-model="mergeTarget" class="field" data-merge-target>
          <!-- Nothing chosen to start with (changed 2026-12-04): Merge waits for a pick. -->
          <option :value="null" disabled>{{ kind === 'occasion' ? 'Choose an occasion' : 'Choose a person' }}</option>
          <option v-for="o in choices" :key="o.id" :value="o.id">{{ o.name }}</option>
        </select></label>
      <Message v-if="sheetError" tone="stop">{{ sheetError }}</Message>
      <template #footer><Button block :busy="busy" :disabled="choicesLoading || !mergeTarget" data-merge @click="merge">Merge</Button></template>
    </Sheet>

    <ConfirmSheet v-model="deleting" :title="`Delete “${row?.name}”?`" :message="deleteSays(kind, things.length)" confirm-label="Delete" danger
                  :busy="busy" :error="sheetError" @confirm="remove" />
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import Button from '../components/ui/Button.vue'
import ConfirmSheet from '../components/ui/ConfirmSheet.vue'
import Icon from '../components/ui/Icon.vue'
import ListTop from '../components/ui/ListTop.vue'
import Menu from '../components/ui/Menu.vue'
import Message from '../components/ui/Message.vue'
import Segmented from '../components/ui/Segmented.vue'
import Sheet from '../components/ui/Sheet.vue'
import Skeleton from '../components/ui/Skeleton.vue'
import Thumb from '../components/ui/Thumb.vue'
import Tile from '../components/ui/Tile.vue'
import TileGrid from '../components/ui/TileGrid.vue'
import { ConflictError } from '../lib/api'
import { api } from '../lib/backend'
import { THING_SORTS, matches, plural, sortThings, sortWords } from '../lib/collections'
import {
  afterTick, conflictSays, deleteSays, mergeChoices, mergeSays, pageLede, thanksGroups, thanksLeft, tileMeta,
} from '../lib/groupings'
import { forgetOccasions } from '../lib/occasions'
import { forgetPeople } from '../lib/people'

const props = defineProps({
  kind: { type: String, required: true }, // 'occasion' or 'person'
  id: { type: String, required: true },
})
const router = useRouter()

const MORE = [
  { id: 'rename', label: 'Rename', icon: 'pencil' },
  { id: 'merge', label: 'Merge into…', icon: 'swap' },
  { id: 'delete', label: 'Delete', icon: 'trash', danger: true },
]
const noun = computed(() => (props.kind === 'occasion' ? 'occasion' : 'person'))
const base = computed(() => (props.kind === 'occasion' ? '/occasions/' : '/people/'))
const calls = computed(() => (props.kind === 'occasion'
  ? { get: api.getOccasion, rename: api.renameOccasion, remove: api.deleteOccasion, merge: api.mergeOccasion, list: api.listOccasions, forget: forgetOccasions }
  : { get: api.getPerson, rename: api.renamePerson, remove: api.deletePerson, merge: api.mergePerson, list: api.listPeople, forget: forgetPeople }))

const row = ref(null)
const things = ref([])
const loading = ref(false)
const notFound = ref(false)
const error = ref('')
const notice = ref('')
let carried = ''            // a notice for the page we're going to (after a merge)
const query = ref('')
const sort = ref('newest')
const tickedHere = reactive(new Set())
const saving = reactive(new Set())

const shown = computed(() => sortThings(things.value.filter((t) => matches(t.name, query.value)), sort.value))
const thanks = computed(() => thanksGroups(things.value, tickedHere))
const showLabel = computed(() => `Show ${plural(shown.value.length, 'thing')}`)

async function load() {
  loading.value = true
  error.value = ''
  try {
    const out = await calls.value.get(props.id)
    row.value = out[props.kind]
    things.value = out.things
    notFound.value = false
  } catch (e) {
    if (e.status === 404) { notFound.value = true; row.value = null } else error.value = e.message
  } finally {
    loading.value = false
  }
}
watch(() => [props.kind, props.id], () => {
  row.value = null
  things.value = []
  query.value = ''
  tickedHere.clear()
  notice.value = carried
  carried = ''
  load()
}, { immediate: true })

// ---- the thank-you tick: through the item's version check ----
async function tick(t, box) {
  const sent = box.checked
  if (saving.has(t.id)) return
  saving.add(t.id)
  error.value = ''
  notice.value = ''
  const swap = (next) => { things.value = things.value.map((x) => (x.id === t.id ? next : x)) }
  try {
    const out = await api.updateItem(t.id, { version: t.version, thank_you_sent: sent })
    tickedHere.add(t.id)
    swap(afterTick(t, out))
  } catch (e) {
    if (e instanceof ConflictError) {
      // Someone changed it since this page loaded (its giver or occasion may be different now): the page is read
      // again, so every row is as saved, then it says what happened.
      tickedHere.add(t.id)
      await load()
      const now = things.value.find((x) => x.id === t.id)
      box.checked = Boolean(now?.thank_you_sent)     // the box shows what is saved, not the tap that wasn't
      if (!error.value) error.value = conflictSays(t.name)
    } else {
      box.checked = t.thank_you_sent        // the tick goes back to what is saved
      error.value = e.status === 404 ? `“${t.name}” isn't there any more.` : e.message
    }
  } finally {
    saving.delete(t.id)
  }
}

// ---- More ----
const busy = ref(false)
const sheetError = ref('')
const renaming = ref(false)
const merging = ref(false)
const deleting = ref(false)
const newName = ref('')
const choices = ref([])
const choicesLoading = ref(false)
const mergeTarget = ref(null)

async function run(work) {
  busy.value = true
  sheetError.value = ''
  try {
    await work()
  } catch (e) {
    sheetError.value = e.message
  } finally {
    busy.value = false
  }
}

async function onMore(id) {
  sheetError.value = ''
  notice.value = ''
  if (id === 'rename') { newName.value = row.value.name; renaming.value = true }
  else if (id === 'delete') deleting.value = true
  else if (id === 'merge') {
    choices.value = []
    mergeTarget.value = null
    merging.value = true
    choicesLoading.value = true
    try {
      choices.value = mergeChoices(await calls.value.list(), row.value.id)   // nothing chosen: Merge waits for a pick
    } catch (e) {
      sheetError.value = e.message
    } finally {
      choicesLoading.value = false
    }
  }
}

const rename = () => run(async () => {
  if (!newName.value.trim()) return
  row.value = { ...row.value, ...(await calls.value.rename(row.value.id, newName.value.trim())) }
  calls.value.forget()
  renaming.value = false
})
const merge = () => run(async () => {
  const into = choices.value.find((o) => o.id === mergeTarget.value)
  const out = await calls.value.merge(row.value.id, mergeTarget.value)
  calls.value.forget()
  merging.value = false
  carried = `Merged “${row.value.name}” into “${into?.name}”: ${plural(out.moved, 'thing')} moved here.`
  router.replace(`${base.value}${out.into}`)
})
const remove = () => run(async () => {
  await calls.value.remove(row.value.id)
  calls.value.forget()
  deleting.value = false
  router.replace('/')
})
</script>

<style scoped>
.thank-row { @apply flex min-h-[74px] w-full cursor-pointer items-center gap-3 border-t border-line px-3.5 py-2 text-left text-text transition-colors; }
.thank-item:first-child > .thank-row { @apply border-t-0; }
.thank-row.busy { @apply cursor-default; }
@media (hover: hover) and (pointer: fine) {
  .thank-row:hover { @apply bg-field; }
}
.thank-row:has(input:focus-visible) { @apply relative z-[1] ring-2 ring-inset ring-accent; }
/* The tick list's tick (TickList.vue). */
.tick { @apply flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-on-accent ring-2 ring-inset ring-line/25 transition-colors; }
.tick.on { @apply bg-accent ring-0; }
</style>
