<template>
  <!-- Items (docs/VISUAL_DIRECTION.md section 7 "Items"): the list top (section 6.1) with the Category · Occasion · Person
       switch between the search and the quiet line, then the groups, which fold (section 6.3); the folded set is kept per
       grouping on this device. Things with no occasion or no giver are the last group. An occasion's or a person's group
       has an Open link to its page. G1: by Person, a group that gave is a heading of its own (the group icon), and a thing
       shows under every heading it belongs to. V4c: a group's things are tiles in the tile grid (section 6.2), each from its main
       photo's cover (lib/photos.js coverPicture: the cutout, framed, when it has one), and a folded group's peek shows the same. Add items (the sheet, U2) is the button beside the title on a laptop and the floating + on a phone; the Review line sits between the lede and the search when photos wait or are being read. -->
  <div class="stack">
    <ListTop v-model="query" title="Items" :lede="lede" search-label="Search your things" :show-label="showLabel"
             :quiet="{ lead: 'Sorted by', value: sortWords(THING_SORTS, sort) }" @reset="sort = 'newest'">
      <template #action><Button data-add @click="openAdd">Add items</Button></template>
      <template #after-stats><ReviewLine :waiting="review.count" :reading="review.reading" /></template>
      <template #filter>
        <div class="form-row">
          <span id="item-sort">Sort things</span>
          <Segmented v-model="sort" :options="THING_SORTS" labelledby="item-sort" />
        </div>
      </template>
      <!-- V4: Just added, under the search and above the switch (hidden while searching, and when there is nothing). -->
      <template #between>
        <JustAdded v-if="justList.length" :items="justList" />
        <Segmented v-model="by" :options="GROUPINGS" label="Group by" data-grouping />
      </template>
      <template v-if="groups.length" #quiet-after>
        <!-- Two buttons, Fold all and Open all (changed 2026-12-04; it was one word that flipped). -->
        <span><button type="button" class="fold-all" data-fold-all @click="foldAll(true)">Fold all</button><span aria-hidden="true"> · </span><button type="button" class="fold-all" data-open-all @click="foldAll(false)">Open all</button></span>
      </template>
    </ListTop>

    <Message v-if="error" tone="stop">
      {{ error }}
      <template #action><button class="btn btn-quiet btn-sm" @click="reload">Try again</button></template>
    </Message>

    <div v-if="loading && !items.length" class="grid grid-cols-2 gap-[10px] lg:grid-cols-5 lg:gap-4" data-items-loading>
      <Skeleton v-for="n in 4" :key="n" variant="block" height="aspect-[4/5]" :label="n === 1 ? 'Loading your items' : ''" />
    </div>

    <section v-else-if="!items.length && !error" class="empty card card-pad">
      <Icon name="box" :size="56" :stroke="1" class="text-faint" />
      <h2>Nothing catalogued yet</h2>
      <p class="muted">Start with one thing you'd hate to lose track of: a game, a book, a gift. Add a photo so you'll know it at a glance.</p>
      <Button data-add-first @click="openAdd">Add your first item</Button>
    </section>

    <Message v-if="namesError" tone="stop" data-names-error>
      {{ namesError }}
      <template #action><Button variant="quiet" size="sm" @click="reloadNames">Try again</Button></template>
    </Message>

    <p v-if="query && items.length && !groups.length" class="m-0 text-[15px] text-muted">Nothing {{ next ? 'loaded yet ' : '' }}called “{{ query.trim() }}”.</p>

    <!-- V4c: each group's things are tiles (section 6.2, the one tile; a cutout where the main photo has one), in the tile grid. -->
    <section v-for="g in groups" :key="`${by}:${g.id}`" class="grid gap-3" :data-group="g.id">
      <div class="head-row">
        <button class="group-head" :aria-expanded="!folded.has(g.id)" :aria-controls="`g-${g.id}`" @click="toggle(g.id)">
          <Icon name="chevron-right" :size="18" class="chev" :class="{ open: !folded.has(g.id) }" />
          <span class="gname">
            <span v-if="g.parent" class="parent">{{ g.parent }}<Icon name="chevron-right" :size="14" class="sep" /></span>
            <Icon v-if="g.icon" :name="g.icon" :size="18" class="gicon" />{{ g.name }}
          </span>
          <span class="count tabular-nums">{{ g.items.length }}</span>
          <span v-if="folded.has(g.id)" v-visible="() => g.items.slice(0, 3).forEach((it) => wantCover(it.id))" class="peek" aria-hidden="true" data-peek>
            <Thumb v-for="it in g.items.slice(0, 3)" :key="it.id" v-bind="coverPicture(it.id)" :name="it.name" :size="30" />
          </span>
        </button>
        <RouterLink v-if="g.to" :to="g.to" class="btn btn-quiet btn-sm shrink-0" :aria-label="`Open ${g.name}`" data-open-group>Open</RouterLink>
      </div>
      <TileGrid v-show="!folded.has(g.id)" :id="`g-${g.id}`" :label="groupLabel(g)">
        <li v-for="it in g.items" :key="it.id" v-visible="() => wantCover(it.id)">
          <Tile :to="`/items/${it.id}`" :name="it.name" :meta="tileMeta(it)" v-bind="coverPicture(it.id)" @photo-error="retryCover(it.id)" />
        </li>
      </TileGrid>
    </section>

    <Button v-if="next" variant="soft" block :busy="loading" @click="loadMore">Load more</Button>

    <!-- Add items on a phone opens the same sheet as the labelled button beside the title. -->
    <FloatingAdd label="Add items" data-fab-add-items @click="openAdd" />
    <AddItemsSheet v-model="adding" :barcode="keptBarcode" :limits="limits" @drop-barcode="keptBarcode = ''" @uploaded="onUploaded" />
  </div>
</template>

<script setup>
import Skeleton from '../components/ui/Skeleton.vue'
import Button from '../components/ui/Button.vue'
import AddItemsSheet from '../components/AddItemsSheet.vue'
import FloatingAdd from '../components/FloatingAdd.vue'
import JustAdded from '../components/JustAdded.vue'
import ReviewLine from '../components/ReviewLine.vue'
import Message from '../components/ui/Message.vue'
import Icon from '../components/ui/Icon.vue'
import ListTop from '../components/ui/ListTop.vue'
import Segmented from '../components/ui/Segmented.vue'
import Thumb from '../components/ui/Thumb.vue'
import Tile from '../components/ui/Tile.vue'
import TileGrid from '../components/ui/TileGrid.vue'
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../lib/backend'
import { addRequest, afterUpload } from '../lib/addItems'
import { categories, loadCategories } from '../lib/categories'
import { THING_SORTS, matches, plural, sortThings, sortWords } from '../lib/collections'
import { GROUPINGS, countThings, groupItems, groupLabel, itemTileMeta, namesProblem, readFolded, writeFolded } from '../lib/groupings'
import { loadOccasions, occasions } from '../lib/occasions'
import { loadPeople, people } from '../lib/people'
import { groups as groupStore, loadGroups } from '../lib/groups'
import { coverPicture, retryCover, wantCover } from '../lib/photos'
import { display } from '../lib/item'
import { justAdded } from '../lib/justAdded'
import { firstPageAgain, recall, remember } from '../lib/pageCache'
import { forgetReview, readingDelay, review, refreshReview } from '../lib/review'
import { vVisible } from '../lib/visible'

const PAGE = 50
// V4 check, fix 2: what Items showed last in this visit draws at once (Back finds its row), then the first page is asked again.
const kept = recall('items')
const items = ref(kept?.items ?? [])
const next = ref(kept?.next ?? null)
const loading = ref(false)
const error = ref('')
const query = ref('')
const sort = ref('newest')

async function fetchPage(cursor) {
  loading.value = true
  error.value = ''
  try {
    const [page] = await Promise.all([api.listItems({ limit: PAGE, cursor }), loadCategories()])
    const got = cursor ? { items: [...items.value, ...page.items], next: page.next } : firstPageAgain(page.items, page.next, items.value, next.value, PAGE)
    items.value = got.items
    next.value = got.next
    remember('items', got)
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
const reload = () => fetchPage(null)
const loadMore = () => fetchPage(next.value)

// The Review line reads lib/review.js's counts (photos waiting for you, and photos the AI is still reading), the ones the laptop's
// rail notice reads too. While some are still being read it asks again (5 s, slowing to 15 s while nothing changes; readingDelay), so
// the line turns into "waiting for you" by itself. One timer at a time: each call clears the last.
let readingTimer = null
let readingWait = 0
let left = false // Items has gone: an ask that answers after that schedules nothing
const countsKey = () => `${review.count}:${review.reading}`
function pollReading(changed = true) {
  clearTimeout(readingTimer)
  readingTimer = null
  if (left || !(review.reading > 0) || document.hidden) { readingWait = 0; return }
  readingWait = readingDelay(readingWait, changed)
  readingTimer = setTimeout(async () => {
    const before = countsKey()
    await refreshReview()
    pollReading(countsKey() !== before)
  }, readingWait)
}
watch(() => review.reading, () => pollReading())
const onVisible = () => { if (!document.hidden) refreshReview(); pollReading() }
document.addEventListener('visibilitychange', onVisible)
onBeforeUnmount(() => { left = true; clearTimeout(readingTimer); readingTimer = null; document.removeEventListener('visibilitychange', onVisible) })

// The Add items sheet (U2). Opened by the + or the button beside the title, or by an address: /items?add=1, or
// /items?add=photos&barcode=<code> from the scan page (a barcode that isn't in the catalog keeps its code for the photo taken next).
// Both are taken out of the address as the sheet opens, so a reload or Back doesn't open it again.
const route = useRoute()
const router = useRouter()
const adding = ref(false)
const keptBarcode = ref('')
const openAdd = () => { adding.value = true }
function takeAddRequest() {
  const req = addRequest(route.query)
  if (!req.open) return
  keptBarcode.value = req.barcode
  adding.value = true
  const { add, barcode, ...rest } = route.query
  router.replace({ query: rest })
}
watch(() => [route.query.add, route.query.barcode], takeAddRequest, { immediate: true })
// A barcode kept from the scan page goes with that one visit to the sheet: closed without its photo, the next + is an ordinary one.
watch(adding, (open) => { if (!open) keptBarcode.value = '' })
// The photos were sent: the counts are asked for again, and once every photo is sent (the sheet closed) Review opens, where
// they are being read (Ethan, 2026-12-09). Photos left in the sheet (some didn't upload) keep Items and the sheet open.
function onUploaded(created, left = 0) {
  forgetReview()
  refreshReview()
  loadLimits()
  const to = afterUpload(left)
  if (to) router.push(to)
}
// Today's counts against the daily limits, in the sheet (P2). The sheet works without them.
const limits = ref(null)
async function loadLimits() {
  try { limits.value = await api.limitsToday() } catch { /* the sheet works without them */ }
}
// The occasions' and people's names for those groupings, asked again each visit (a page may have renamed or merged one).
onMounted(() => { reload(); refreshReview(); pollReading(); loadLimits(); loadOccasions({ fresh: true }); loadPeople({ fresh: true }); loadGroups({ fresh: true }) })

// When this grouping's names didn't load, say so (the groups would only say "An occasion" or "Someone").
const namesError = computed(() => namesProblem(by.value, { occasions: occasions.error, people: people.error, groups: groupStore.error }))
function reloadNames() {
  if (by.value === 'occasion') loadOccasions({ fresh: true })
  else if (by.value === 'person') { loadPeople({ fresh: true }); loadGroups({ fresh: true }) }
}

// V4: the 8 newest things, none while a search is on.
const justList = computed(() => justAdded(items.value, { query: query.value }))

const lede = computed(() => (items.value.length ? `${plural(items.value.length, 'thing')}${next.value ? ' loaded so far' : ''}` : ''))

// The grouping, kept on this device like the folds.
const BY_KEY = 'provenance.items.grouping'
const by = ref(readBy())
function readBy() {
  try {
    const v = localStorage.getItem(BY_KEY)
    return GROUPINGS.some((g) => g.value === v) ? v : 'category'
  } catch { return 'category' }
}

const groups = computed(() => groupItems(
  sortThings(items.value.filter((it) => matches(it.name, query.value)), sort.value),
  by.value, { categoryById: categories.byId, occasions: occasions.list, people: people.list, groups: groupStore.list },
))
const showLabel = computed(() => `Show ${plural(countThings(groups.value), 'thing')}`)

// Which groups are folded away, per grouping, on this device.
const folded = reactive(new Set(readFolded(by.value)))
watch(by, (v) => {
  try { localStorage.setItem(BY_KEY, v) } catch { /* private mode */ }
  folded.clear()
  for (const id of readFolded(v)) folded.add(id)
})
function toggle(id) {
  folded.has(id) ? folded.delete(id) : folded.add(id)
  writeFolded(by.value, folded)
}
function foldAll(fold) {
  for (const g of groups.value) fold ? folded.add(g.id) : folded.delete(g.id)
  writeFolded(by.value, folded)
}

// V4c: a tile's meta line (the category, unless grouped by it; the condition; Sealed).
function tileMeta(it) {
  const condition = it.condition_grade ? display('condition_grade', it.condition_grade) : ''
  return itemTileMeta(it, by.value, categories.byId[it.category_id]?.name ?? '', condition)
}
</script>

<style scoped>
.empty { display: grid; gap: 12px; justify-items: center; text-align: center; padding: 32px 20px; color: rgb(var(--muted)); }
.empty h2 { color: rgb(var(--text)); font-family: var(--pv-font-display); font-size: 1.25rem; }
.empty p { max-width: 34ch; }

/* Section 6.3: a 48 px heading button, the chevron turning 90 degrees in 150 ms, the name 17 px 600, the count 13 px muted.
   V4c: over the page, as a collection's grouped things are, with a hairline under it and the tiles below. */
.head-row { display: flex; align-items: center; gap: 4px; border-bottom: 1px solid rgb(var(--line) / var(--pv-hairline-a)); }
.group-head {
  display: flex; flex: 1; min-width: 0; align-items: center; gap: 10px; min-height: 48px; padding: 0 4px;
  border: 0; background: transparent; color: rgb(var(--text)); font: 600 17px var(--pv-font-ui); text-align: left; cursor: pointer;
}
.chev { color: rgb(var(--muted)); transition: transform 0.15s; }
.sep { display: inline-block; vertical-align: -2px; margin: 0 2px; }
.chev.open { transform: rotate(90deg); }
.gname { flex: 1; min-width: 0; }
.parent { color: rgb(var(--muted)); font-weight: 500; }
/* G1: a group that gave (people who give together) has its own heading, with the group icon. */
.gicon { display: inline-block; vertical-align: -3px; margin-right: 6px; color: rgb(var(--muted)); }
.count { color: rgb(var(--muted)); font-size: 13px; font-weight: 400; }
/* A folded group's three small photos, overlapping, at the right of its heading. */
.peek { display: flex; flex: none; margin-left: auto; }
.peek > * + * { margin-left: -10px; }
.peek > * { box-shadow: 0 0 0 2px rgb(var(--ground)); }
.fold-all {
  display: inline-flex; min-height: 44px; align-items: center; margin: -14px 0; padding: 0 2px; border: 0; background: none;
  color: rgb(var(--text)); font: inherit; font-weight: 600; text-decoration: underline; text-underline-offset: 3px; cursor: pointer;
}

</style>
