<template>
  <!-- An occasion's page (/occasions/:id) or a person's (/people/:id), as decided on Dec 2 (docs/VISUAL_DIRECTION.md
       section 7 "Items"): the back row ("‹ Items", and More: Rename, Merge into…, Delete); the title, with the occasion's
       date (or the person's relationship) and how many things; then the thank-yous (CK2, changed 2026-12-04: the
       occasion's switch, "Thank-yous to send · N" and "Sent · N" folding, Select for several, each mark asked first);
       then every thing as tiles. Delete starts on Cancel and says the things are kept. -->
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
      <Message v-if="error" tone="stop" data-page-error>{{ error }}</Message>

      <!-- CK2 (section 7 "Items", changed 2026-12-04): the thank-yous, above every thing as tiles. The occasion's switch;
           then, when any thing needs one, two foldable groups (section 6.3): to send (open) and Sent (folded, each row with
           its date). Select ticks several to mark at once. Marking sent, or undoing it, asks first in a sheet that starts on
           Cancel, with "Sent on" (today unless changed). -->
      <section v-if="anyThanks(things) || switchShown" class="grid gap-3" aria-labelledby="thanks-h" data-thanks>
        <div class="flex min-h-11 items-center justify-between gap-2">
          <h2 id="thanks-h" class="m-0 flex items-center gap-2 font-display text-xl font-semibold text-text">
            <Icon name="gift" :size="20" class="text-accent" />Thank-yous
          </h2>
          <Button v-if="toSend.length" variant="quiet" size="sm" :aria-pressed="selecting" data-select @click="toggleSelect">{{ selecting ? 'Cancel' : 'Select' }}</Button>
        </div>

        <div v-if="switchShown" class="card flex min-h-[60px] items-center gap-3 px-4 py-2" data-thanks-switch>
          <span class="min-w-0 flex-1">
            <span id="thanks-switch" class="block text-[15px] font-semibold text-text">Thank-yous for this occasion</span>
            <span class="mt-0.5 block text-[13px] leading-snug text-muted">{{ row.thank_yous ? 'Gifts here need a thank-you, unless one is set otherwise.' : 'Off: a gift here needs one only if you turn it on for that gift.' }}</span>
          </span>
          <Switch :model-value="Boolean(row.thank_yous)" labelledby="thanks-switch" :disabled="switching" @update:model-value="setSwitch" />
        </div>

        <template v-if="anyThanks(things)">
          <section v-for="g in thankGroups" :key="g.id" class="group card" :data-thanks-group="g.id">
            <button type="button" class="group-head" :aria-expanded="openThanks.has(g.id)" :aria-controls="`thanks-${g.id}`" @click="toggleThanks(g.id)">
              <Icon name="chevron-right" :size="18" class="chev" :class="{ open: openThanks.has(g.id) }" />
              <span class="gname">{{ g.name }} <span class="count tabular-nums">· {{ g.items.length }}</span></span>
              <span v-if="!openThanks.has(g.id) && g.items.length" class="peek" aria-hidden="true" data-peek>
                <Thumb v-for="t in g.items.slice(0, 3)" :key="t.id" :src="t.photo_url" :name="t.name" :size="30" />
              </span>
            </button>
            <div v-show="openThanks.has(g.id)" :id="`thanks-${g.id}`">
              <p v-if="!g.items.length" class="m-0 border-t border-line px-4 py-3 text-[15px] text-muted">{{ g.id === 'send' ? 'All sent.' : 'None sent yet.' }}</p>
              <ul v-else class="m-0 list-none border-t border-line p-0" :aria-label="g.name">
                <li v-for="t in g.items" :key="t.id" class="thank-item">
                  <label v-if="selecting && g.id === 'send'" class="thank-row cursor-pointer">
                    <Thumb :src="t.photo_url" :name="t.name" />
                    <span class="min-w-0 flex-1">
                      <span class="block break-words text-[15px] font-semibold leading-snug">{{ t.name }}</span>
                      <span v-if="thanksLine(kind, t)" class="mt-0.5 block text-[13px] leading-snug text-muted">{{ thanksLine(kind, t) }}</span>
                    </span>
                    <input type="checkbox" class="sr-only" :checked="picked.has(t.id)" data-thank-tick @change="togglePick(t.id)" />
                    <span class="tick" :class="{ on: picked.has(t.id) }" aria-hidden="true"><Icon v-if="picked.has(t.id)" name="check" :size="16" :stroke="2.6" /></span>
                  </label>
                  <div v-else class="thank-row">
                    <RouterLink :to="`/items/${t.id}`" class="flex min-w-0 flex-1 items-center gap-3 text-text no-underline">
                      <Thumb :src="t.photo_url" :name="t.name" />
                      <span class="min-w-0 flex-1">
                        <span class="block break-words text-[15px] font-semibold leading-snug">{{ t.name }}</span>
                        <span v-if="thanksLine(kind, t)" class="mt-0.5 block text-[13px] leading-snug text-muted">{{ thanksLine(kind, t) }}</span>
                      </span>
                    </RouterLink>
                    <Button v-if="g.id === 'send'" variant="soft" size="sm" class="shrink-0" :aria-label="`Mark the thank-you for ${t.name} sent`" data-mark @click="ask([t], true)">Mark sent</Button>
                    <Button v-else variant="quiet" size="sm" class="shrink-0" :aria-label="`Undo the thank-you for ${t.name}`" data-undo @click="ask([t], false)">Undo</Button>
                  </div>
                </li>
              </ul>
            </div>
          </section>

          <div v-if="selecting" class="sticky bottom-3 z-10 flex flex-wrap items-center gap-2.5 rounded-card bg-card/90 p-2 backdrop-blur" data-select-bar>
            <Button :disabled="!picked.size" data-mark-several @click="ask(toSend.filter((t) => picked.has(t.id)), true)">{{ picked.size ? `Mark ${picked.size} sent` : 'Tick the ones sent' }}</Button>
            <Button variant="quiet" size="sm" data-pick-all @click="pickAll">{{ picked.size === toSend.length ? 'Untick all' : 'Tick all' }}</Button>
          </div>
        </template>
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
    <Sheet v-model="merging" title="Merge into…" :dismissible="!busy" :description="row ? mergeSays(kind, row.name, row, choices.find((o) => o.id === mergeTarget)) : ''">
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

    <!-- Marking sent or undoing: it asks first, starting on Cancel. "Sent on" is today unless changed. -->
    <ConfirmSheet v-model="asking" :title="says.title" :message="says.message" :confirm-label="says.confirm" start-on-cancel
                  :busy="marking" :error="markError" data-mark-sheet @confirm="confirmMark">
      <label v-if="askSent" class="form-row"><span>Sent on</span>
        <input v-model="sentOn" type="date" class="field" :max="todayIso()" required data-sent-on /></label>
    </ConfirmSheet>

    <ConfirmSheet v-model="deleting" :title="`Delete “${row?.name}”?`" :message="deleteSays(kind, things.length)" confirm-label="Delete" danger
                  :busy="busy" :error="sheetError" @confirm="remove" />
  </div>
</template>

<script setup>
import { computed, nextTick, reactive, ref, watch } from 'vue'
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
import Switch from '../components/ui/Switch.vue'
import Thumb from '../components/ui/Thumb.vue'
import Tile from '../components/ui/Tile.vue'
import TileGrid from '../components/ui/TileGrid.vue'
import { api } from '../lib/backend'
import { THING_SORTS, matches, plural, sortThings, sortWords } from '../lib/collections'
import {
  anyThanks, deleteSays, markBody, markSays, markedSays, mergeChoices, mergeSays, pageLede, showSwitch, thanksLine,
  thanksSent, thanksToSend, tileMeta, todayIso,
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

const shown = computed(() => sortThings(things.value.filter((t) => matches(t.name, query.value)), sort.value))
const toSend = computed(() => thanksToSend(things.value))
const thankGroups = computed(() => [
  { id: 'send', name: 'Thank-yous to send', items: toSend.value },
  { id: 'sent', name: 'Sent', items: thanksSent(things.value) },
])
const switchShown = computed(() => showSwitch(props.kind, row.value, things.value))
const showLabel = computed(() => `Show ${plural(shown.value.length, 'thing')}`)

// ---- thank-yous (CK2) ----
const openThanks = reactive(new Set(['send']))
const toggleThanks = (id) => (openThanks.has(id) ? openThanks.delete(id) : openThanks.add(id))

const selecting = ref(false)
const picked = reactive(new Set())
function endSelect() { selecting.value = false; picked.clear() }
function toggleSelect() {
  if (selecting.value) return endSelect()
  selecting.value = true
  openThanks.add('send')
}
const togglePick = (id) => (picked.has(id) ? picked.delete(id) : picked.add(id))
function pickAll() {
  if (picked.size === toSend.value.length) picked.clear()
  else for (const t of toSend.value) picked.add(t.id)
}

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
  endSelect()
  openThanks.clear()
  openThanks.add('send')     // Sent starts folded
  notice.value = carried
  carried = ''
  load()
}, { immediate: true })

// ---- thank-yous: the sheet, one call for one or several, each with the version this page read.
const asking = ref(false)
const askSent = ref(true)
const askList = ref([])
const sentOn = ref('')
const marking = ref(false)
const markError = ref('')
const says = computed(() => (askList.value.length ? markSays(askList.value, askSent.value) : { title: '', message: '', confirm: 'Mark sent' }))

function ask(list, sent) {
  if (!list.length) return
  askList.value = list
  askSent.value = sent
  sentOn.value = todayIso()
  markError.value = ''
  notice.value = ''
  error.value = ''
  asking.value = true
}

async function confirmMark() {
  if (marking.value) return
  if (askSent.value && !sentOn.value) { markError.value = 'Pick the day it was sent.'; return }
  marking.value = true
  markError.value = ''
  const list = askList.value
  try {
    await api.markThankYous(markBody(list), askSent.value, askSent.value ? sentOn.value : null)
    asking.value = false
    endSelect()
    await load()
    notice.value = markedSays(list, askSent.value)
    if (!askSent.value) openThanks.add('send')
  } catch (e) {
    if (e.status === 409 || e.status === 404) {
      // Changed elsewhere (or gone) since this page opened: nothing was saved. The page is read again, so every row is
      // as saved, and the message names them.
      asking.value = false
      endSelect()
      await load()
      error.value = e.message
      await nextTick()
      document.querySelector('[data-page-error]')?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
    } else {
      markError.value = e.message
    }
  } finally {
    marking.value = false
  }
}

// The occasion's switch: which of its things need one changes, so the page is read again.
const switching = ref(false)
async function setSwitch(on) {
  if (switching.value) return
  switching.value = true
  error.value = ''
  notice.value = ''
  try {
    const saved = await api.setOccasionThankYous(row.value.id, on)
    row.value = { ...row.value, ...saved }
    endSelect()
    await load()
  } catch (e) {
    error.value = e.status === 404 ? "This occasion isn't there any more." : e.message
  } finally {
    switching.value = false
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
/* Section 6.3, as Items: a 48 px heading button, the chevron turning 90 degrees in 150 ms, the name 17 px 600, the count
   13 px muted, and a folded group's three small photos at the right. */
.group { overflow: hidden; }
.group-head {
  display: flex; width: 100%; min-width: 0; align-items: center; gap: 10px; min-height: 48px; padding: 0 12px 0 16px;
  border: 0; background: transparent; color: rgb(var(--text)); font: 600 17px var(--pv-font-ui); text-align: left; cursor: pointer;
}
.chev { flex: none; color: rgb(var(--muted)); transition: transform 0.15s; }
.chev.open { transform: rotate(90deg); }
.gname { flex: 1; min-width: 0; }
.count { color: rgb(var(--muted)); font-size: 13px; font-weight: 400; }
.peek { display: flex; flex: none; margin-left: auto; }
.peek > * + * { margin-left: -10px; }
.peek > * { box-shadow: 0 0 0 2px rgb(var(--card)); }
@media (prefers-reduced-motion: reduce) { .chev { transition: none; } }

.thank-row { @apply flex min-h-[74px] w-full items-center gap-3 border-t border-line px-3.5 py-2 text-left text-text transition-colors; }
.thank-item:first-child > .thank-row { @apply border-t-0; }
@media (hover: hover) and (pointer: fine) {
  .thank-row:hover { @apply bg-field; }
}
.thank-row:has(input:focus-visible) { @apply relative z-[1] ring-2 ring-inset ring-accent; }
/* The tick list's tick (TickList.vue). */
.tick { @apply flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-on-accent ring-2 ring-inset ring-line/25 transition-colors; }
.tick.on { @apply bg-accent ring-0; }
</style>
