<template>
  <div class="stack">
    <div class="head">
      <h1 class="page-title">My things</h1>
      <p v-if="items.length" class="page-lede">
        {{ items.length }} {{ items.length === 1 ? 'item' : 'items' }}{{ next ? ' loaded so far' : '' }}
        in {{ groups.length }} {{ groups.length === 1 ? 'category' : 'categories' }}
      </p>
    </div>

    <RouterLink to="/intake" class="intake card" :class="{ pending: toReview, 'lit-accent': toReview }">
      <span class="ic" aria-hidden="true">
        <Icon name="camera" :size="22" />
      </span>
      <span class="text">
        <span class="name">Add from photos</span>
        <span class="sub">{{ toReview ? `${toReview} ${toReview === 1 ? 'photo' : 'photos'} waiting for you` : 'The AI fills in the card; you check it' }}</span>
        <span class="sub hint">{{ ENOUGH_HINT }}</span>
        <span v-if="photosLine(limits)" class="sub limit" :class="{ full: atLimit(limits?.photos) }">{{ photosLine(limits) }}</span>
      </span>
      <Icon name="chevron-right" :size="20" class="chev" />
    </RouterLink>

    <RouterLink to="/scan" class="intake card">
      <span class="ic" aria-hidden="true">
        <Icon name="barcode" :size="22" />
      </span>
      <span class="text">
        <span class="name">Scan a barcode</span>
        <span class="sub">Movies, games and books: the card appears at once</span>
        <span class="sub hint">{{ BARCODE_HINT }}</span>
        <span v-if="lookupsLine(limits)" class="sub limit" :class="{ full: lookupsBlocked(limits) }">{{ lookupsLine(limits) }}</span>
      </span>
      <Icon name="chevron-right" :size="20" class="chev" />
    </RouterLink>

    <Message v-if="error" tone="stop">
      {{ error }}
      <template #action><button class="btn btn-quiet btn-sm" @click="reload">Try again</button></template>
    </Message>

    <section v-if="loading && !items.length" class="card px-4 py-1"><Skeleton variant="thumb-row" :count="4" label="Loading your items" /></section>

    <section v-else-if="!items.length && !error" class="empty card card-pad">
      <Icon name="box" :size="56" :stroke="1" class="text-faint" />
      <h2>Nothing catalogued yet</h2>
      <p class="muted">Start with one thing you'd hate to lose track of: a game, a book, a gift. Add a photo so you'll know it at a glance.</p>
      <RouterLink to="/items/new" class="btn btn-primary">Add your first item</RouterLink>
    </section>

    <section v-for="g in groups" :key="g.id" class="group card">
      <button class="group-head" :aria-expanded="!collapsed.has(g.id)" :aria-controls="`g-${g.id}`" @click="toggle(g.id)">
        <Icon name="chevron-right" :size="18" class="chev" :class="{ open: !collapsed.has(g.id) }" />
        <span class="gname">
          <span v-if="g.parent" class="parent">{{ g.parent }}<Icon name="chevron-right" :size="14" class="sep" /></span>
          {{ g.name }}
        </span>
        <span class="count">{{ g.items.length }}</span>
      </button>
      <ul v-show="!collapsed.has(g.id)" :id="`g-${g.id}`" class="list">
        <ListRow v-for="it in g.items" :key="it.id" :to="`/items/${it.id}`" :title="it.name" v-visible="() => wantCover(it.id)">
          <template #leading><Thumb :src="covers[it.id]" :name="it.name" /></template>
          <template v-if="subline(it)">{{ subline(it) }}</template>
        </ListRow>
      </ul>
    </section>

    <Button v-if="next" variant="soft" block :busy="loading" @click="loadMore">Load more</Button>

    <RouterLink v-if="items.length" to="/items/new" class="btn btn-primary fab">+ Add item</RouterLink>
  </div>
</template>

<script setup>
import Skeleton from '../components/ui/Skeleton.vue'
import Button from '../components/ui/Button.vue'
import Message from '../components/ui/Message.vue'
import Icon from '../components/ui/Icon.vue'
import ListRow from '../components/ui/ListRow.vue'
import Thumb from '../components/ui/Thumb.vue'
import { computed, onMounted, reactive, ref } from 'vue'
import { api } from '../lib/backend'
import { BARCODE_HINT, ENOUGH_HINT } from '../lib/hints'
import { categories, loadCategories } from '../lib/categories'
import { covers, wantCover } from '../lib/photos'
import { display } from '../lib/item'
import { atLimit, lookupsBlocked, lookupsLine, photosLine } from '../lib/limits'

const PAGE = 50
const items = ref([])
const next = ref(null)
const loading = ref(false)
const error = ref('')

async function fetchPage(cursor) {
  loading.value = true
  error.value = ''
  try {
    const [page] = await Promise.all([api.listItems({ limit: PAGE, cursor }), loadCategories()])
    items.value = cursor ? [...items.value, ...page.items] : page.items
    next.value = page.next
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
const reload = () => fetchPage(null)
const loadMore = () => fetchPage(next.value)

// Photos from earlier visits still waiting for a review or a retry, so unfinished intake is never forgotten.
const toReview = ref(0)
async function countIntake() {
  try {
    const open = await api.listIntakeJobs({ open: true, limit: 100 })
    toReview.value = open.filter((j) => j.status === 'needs_review' || j.status === 'failed').length
  } catch { /* the list works without it */ }
}
// Today's counts against the daily limits, under the two Add buttons (P2). The buttons work without them.
const limits = ref(null)
async function loadLimits() {
  try { limits.value = await api.limitsToday() } catch { /* the buttons work without them */ }
}
onMounted(() => { reload(); countIntake(); loadLimits() })

const groups = computed(() => {
  const byCat = new Map()
  for (const it of items.value) {
    if (!byCat.has(it.category_id)) byCat.set(it.category_id, [])
    byCat.get(it.category_id).push(it)
  }
  return [...byCat].map(([id, list]) => {
    const c = categories.byId[id]
    const parent = c?.parent_id ? categories.byId[c.parent_id]?.name : null
    return { id, name: c?.name ?? 'Unknown category', parent, sort: `${parent ?? c?.name ?? '~'} ${parent ? c.name : ''}`, items: list }
  }).sort((a, b) => a.sort.localeCompare(b.sort))
})

// Which groups are folded away, remembered on this device.
const KEY = 'provenance.collapsed'
const collapsed = reactive(new Set(readCollapsed()))
function readCollapsed() {
  try { return JSON.parse(localStorage.getItem(KEY) || '[]') } catch { return [] }
}
function toggle(id) {
  collapsed.has(id) ? collapsed.delete(id) : collapsed.add(id)
  try { localStorage.setItem(KEY, JSON.stringify([...collapsed])) } catch { /* private mode */ }
}

function subline(it) {
  return [it.condition_grade && display('condition_grade', it.condition_grade), it.sealed && 'Sealed', it.source]
    .filter(Boolean).join(' · ')
}

// Ask for an item's thumbnail only once its row is on screen (collapsed groups never ask).
const observer = typeof IntersectionObserver !== 'undefined'
  ? new IntersectionObserver((entries) => {
      for (const e of entries) {
        if (e.isIntersecting) {
          e.target._onVisible?.()
          observer.unobserve(e.target)
        }
      }
    }, { rootMargin: '200px' })
  : null
const vVisible = {
  mounted(el, { value }) {
    if (!observer) return value()
    el._onVisible = value
    observer.observe(el)
  },
  unmounted(el) { observer?.unobserve(el) },
}
</script>

<style scoped>
.head { display: grid; gap: 4px; }
.intake { display: flex; align-items: center; gap: 12px; min-height: 64px; padding: 8px 16px; color: inherit; text-decoration: none; }
.intake:hover { background: rgb(var(--raised)); }
.intake.pending .sub { color: rgb(var(--accent)); font-weight: 600; }
.ic { display: grid; place-items: center; width: 40px; height: 40px; flex: none; border-radius: 10px; background: rgb(var(--accent) / 0.12); color: rgb(var(--accent)); }
.empty { display: grid; gap: 12px; justify-items: center; text-align: center; padding: 32px 20px; color: rgb(var(--muted)); }
.empty h2 { color: rgb(var(--text)); font-family: var(--pv-font-display); font-size: 1.25rem; }
.empty p { max-width: 34ch; }

.group { overflow: hidden; }
.group-head {
  display: flex; align-items: center; gap: 10px; width: 100%; min-height: 52px; padding: 0 16px;
  border: 0; background: transparent; color: rgb(var(--text)); font: 600 1rem var(--pv-font-ui); text-align: left; cursor: pointer;
}
.chev { color: rgb(var(--muted)); transition: transform 0.15s; }
.sep { display: inline-block; vertical-align: -2px; margin: 0 2px; }
.chev.open { transform: rotate(90deg); }
.gname { flex: 1; min-width: 0; }
.parent { color: rgb(var(--muted)); font-weight: 500; }
.count {
  min-width: 28px; padding: 2px 8px; border-radius: 999px; background: rgb(var(--chip));
  color: rgb(var(--muted)); font-size: 0.85rem; text-align: center;
}

.list { list-style: none; margin: 0; padding: 0; border-top: 1px solid rgb(var(--line) / var(--pv-hairline-a)); }
.text { display: grid; min-width: 0; }
.name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sub { color: rgb(var(--muted)); font-size: 0.85rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sub.hint { white-space: normal; }
.intake.pending .sub.hint { color: rgb(var(--muted)); font-weight: 400; }
.sub.limit { white-space: normal; font-variant-numeric: tabular-nums; }
.intake.pending .sub.limit { color: rgb(var(--muted)); font-weight: 400; }
.sub.limit.full, .intake.pending .sub.limit.full { color: rgb(var(--warn-text)); }
</style>
