<template>
  <!-- A collection's page below its back row (docs/VISUAL_DIRECTION.md section 7 "A collection", changed 2026-12-04), shared
       by the owner's page and the shared link's page (CK3): the list top (title, the stat row, search, Filter and sort, the
       quiet line), and under the stat row the Show switch, By collection · Everything inside.
         - By collection: "Collections inside" as tiles (an uploaded cover fills the tile, else the 2 x 2 mosaic), then
           this collection's own things as plain tiles, in the chosen Order.
         - Everything inside: every thing at every level once. Filter and sort's Arrange by: Collection or Category (the
           things under foldable headings, section 6.3, with Fold all and Open all in the quiet line) or Item (one grid);
           Order: A to Z, Z to A, Newest, Oldest (the groups and the things in each). Each tile is tagged top left with
           where it is ("Manga › Trigun"), arranged by collection too (CK3 review 3).
       The choices, and the folded groups, are kept per collection on this device. Sort only for now: U4's filters join
       this sheet later. -->
  <div class="grid gap-5">
    <ListTop v-model="query" :title="title" :stats="stats" :search-label="searchLabel" :show-label="showLabel" :quiet="viewQuiet(view)"
             @reset="resetView">
      <template v-if="$slots.action" #action><slot name="action" /></template>
      <template #after-stats>
        <Segmented v-model="view.show" :options="SHOWS" label="Show" class="max-w-[440px]" data-show />
      </template>
      <template #filter>
        <div v-if="view.show === 'inside'" class="form-row">
          <span :id="`${uid}-arrange`">Arrange by</span>
          <Segmented v-model="view.arrange" :options="ARRANGES" :labelledby="`${uid}-arrange`" data-arrange />
        </div>
        <div class="form-row">
          <span :id="`${uid}-order`">Order</span>
          <Segmented v-model="view.order" :options="ORDERS" :labelledby="`${uid}-order`" data-order />
        </div>
      </template>
      <template v-if="grouped" #quiet-after>
        <span><button type="button" class="fold-all" data-fold-all @click="foldAll(true)">Fold all</button><span aria-hidden="true"> · </span><button type="button" class="fold-all" data-open-all @click="foldAll(false)">Open all</button></span>
      </template>
    </ListTop>

    <slot name="notices" />

    <!-- By collection -->
    <template v-if="view.show === 'collection'">
      <section v-if="shownChildren.length" class="grid gap-3" :aria-labelledby="`${uid}-inside`">
        <h2 :id="`${uid}-inside`" class="eyebrow">Collections inside</h2>
        <TileGrid>
          <li v-for="k in shownChildren" :key="k.id">
            <Tile :to="childTo(k)" :name="k.name" :meta="collectionMeta(k)" v-bind="collectionPicture(k)" grid @photo-error="emit('photo-error')" />
          </li>
        </TileGrid>
      </section>

      <section v-if="shownThings.length" class="grid gap-3" :aria-labelledby="`${uid}-things`">
        <h2 :id="`${uid}-things`" class="eyebrow">Things</h2>
        <TileGrid>
          <li v-for="t in shownThings" :key="t.id">
            <Tile :to="thingTo ? thingTo(t) : undefined" :name="t.name" :meta="thingMeta(t, categoryOf(t))" :src="t.photo_url" :turn="t.photo_turn ?? 0" @photo-error="emit('photo-error')" />
          </li>
        </TileGrid>
      </section>

      <p v-if="query && !shownChildren.length && !shownThings.length" class="m-0 text-[15px] text-muted">Nothing here called “{{ query.trim() }}”.</p>
      <slot v-else-if="!children.length && !things.length" name="empty" />
    </template>

    <!-- Everything inside -->
    <template v-else>
      <div v-if="insideLoading && !inside" class="grid grid-cols-2 gap-[10px] lg:grid-cols-5 lg:gap-4">
        <Skeleton v-for="n in 4" :key="n" variant="block" height="aspect-[4/5]" :label="n === 1 ? 'Loading everything inside' : ''" />
      </div>
      <Message v-else-if="insideError && !inside" tone="stop">
        {{ insideError }}
        <template #action><Button variant="quiet" size="sm" @click="emit('need-inside')">Try again</Button></template>
      </Message>
      <template v-else-if="inside">
        <p v-if="query && !groups.length" class="m-0 text-[15px] text-muted">Nothing in here called “{{ query.trim() }}”.</p>
        <p v-else-if="!inside.length" class="m-0 text-[15px] text-muted" data-nothing-inside>Nothing in here yet, at any level.</p>

        <TileGrid v-else-if="!grouped" :label="`Everything inside ${title}`">
          <li v-for="t in groups[0].items" :key="t.id">
            <Tile :to="thingTo ? thingTo(t) : undefined" :name="t.name" :meta="thingMeta(t, categoryOf(t))" :src="t.photo_url" :turn="t.photo_turn ?? 0"
                  :tag="placeName(t.places, title)" @photo-error="emit('photo-error')" />
          </li>
        </TileGrid>

        <template v-else>
        <section v-for="(g, i) in groups" :key="g.id" class="grid gap-3" data-inside-group>
          <button type="button" class="group-head" :aria-expanded="!folded.has(g.id)" :aria-controls="gid(i)" @click="toggle(g.id)">
            <Icon name="chevron-right" :size="18" class="chev" :class="{ open: !folded.has(g.id) }" />
            <span class="gname">{{ g.name }}</span>
            <span class="count tabular-nums">{{ g.items.length }}</span>
            <span v-if="folded.has(g.id)" class="peek" aria-hidden="true" data-peek>
              <Thumb v-for="t in g.items.slice(0, 3)" :key="t.id" :src="t.photo_url" :turn="t.photo_turn ?? 0" :name="t.name" :size="30" />
            </span>
          </button>
          <TileGrid v-show="!folded.has(g.id)" :id="gid(i)" :label="g.name">
            <li v-for="t in g.items" :key="t.id">
              <Tile :to="thingTo ? thingTo(t) : undefined" :name="t.name" :meta="thingMeta(t, categoryOf(t))" :src="t.photo_url" :turn="t.photo_turn ?? 0"
                    :tag="placeName(t.places, title)" @photo-error="emit('photo-error')" />
            </li>
          </TileGrid>
        </section>
        </template>
      </template>
    </template>
  </div>
</template>

<script setup>
import { computed, reactive, useId, watch } from 'vue'
import Button from './ui/Button.vue'
import Icon from './ui/Icon.vue'
import ListTop from './ui/ListTop.vue'
import Message from './ui/Message.vue'
import Segmented from './ui/Segmented.vue'
import Skeleton from './ui/Skeleton.vue'
import Thumb from './ui/Thumb.vue'
import Tile from './ui/Tile.vue'
import TileGrid from './ui/TileGrid.vue'
import {
  ARRANGES, DEFAULT_VIEW, ORDERS, SHOWS, arrangeInside, collectionMeta, collectionPicture, foldScope, matches, orderThings,
  placeName, plural, readView, thingMeta, viewQuiet, writeView,
} from '../lib/collections'
import { readFolded, writeFolded } from '../lib/groupings'

const props = defineProps({
  title: { type: String, required: true },
  /** The stat row: Subcollections · Things · Sets. */
  stats: { type: Array, required: true },
  searchLabel: { type: String, required: true },
  /** Where this collection's view is kept on the device (lib/collections viewKey). */
  storeKey: { type: String, required: true },
  /** The collections directly inside it: { id, name, subcollections, things, cover_url, mosaic }. */
  children: { type: Array, default: () => [] },
  childTo: { type: Function, required: true },
  /** Its own things, each { id, name, added_at, photo_url, ... }. */
  things: { type: Array, default: () => [] },
  /** A thing's page, or none (the shared link's tiles open nothing). */
  thingTo: { type: Function, default: null },
  /** A thing's category's name (for its meta line and Arrange by Category). */
  categoryOf: { type: Function, default: (t) => t.category },
  /** Everything inside, once each with its `places` ([] is this collection itself); null until it is loaded. */
  inside: { type: Array, default: null },
  insideLoading: Boolean,
  insideError: { type: String, default: '' },
})
const emit = defineEmits(['need-inside', 'photo-error'])
const uid = useId()

const query = defineModel('query', { type: String, default: '' })
const view = reactive(readView(props.storeKey))
watch(() => props.storeKey, (key) => Object.assign(view, readView(key)))
watch(() => ({ ...view }), (v) => writeView(props.storeKey, v), { deep: true })
watch(() => [view.show, props.inside, props.insideLoading], () => {
  if (view.show === 'inside' && !props.inside && !props.insideLoading && !props.insideError) emit('need-inside')
}, { immediate: true })

function resetView() {
  view.arrange = DEFAULT_VIEW.arrange
  view.order = DEFAULT_VIEW.order
}

const shownChildren = computed(() => props.children.filter((k) => matches(k.name, query.value)))
const shownThings = computed(() => orderThings(props.things.filter((t) => matches(t.name, query.value)), view.order))
const groups = computed(() => arrangeInside((props.inside ?? []).filter((t) => matches(t.name, query.value)), {
  arrange: view.arrange, order: view.order, selfName: props.title, categoryOf: props.categoryOf,
}).filter((g) => g.items.length))
const grouped = computed(() => view.show === 'inside' && view.arrange !== 'item' && Boolean(props.inside?.length))
const showLabel = computed(() => (view.show === 'inside'
  ? `Show ${plural(groups.value.reduce((n, g) => n + g.items.length, 0), 'thing')}`
  : `Show ${plural(shownChildren.value.length + shownThings.value.length, 'result')}`))

// The folded groups, per collection and arrangement, on this device.
const scope = computed(() => foldScope(props.storeKey, view.arrange))
const folded = reactive(new Set(readFolded(scope.value)))
watch(scope, (s) => {
  folded.clear()
  for (const id of readFolded(s)) folded.add(id)
})
// A group's element id by its place in the list (CK3 review 7): names like "Pokémon" and "Pokémón" never collide.
const gid = (i) => `${uid}-g-${i}`
function toggle(id) {
  folded.has(id) ? folded.delete(id) : folded.add(id)
  writeFolded(scope.value, folded)
}
function foldAll(fold) {
  for (const g of groups.value) fold ? folded.add(g.id) : folded.delete(g.id)
  writeFolded(scope.value, folded)
}
</script>

<style scoped>
/* Section 6.3: a 48 px heading button, the chevron turning 90 degrees in 150 ms, the name 17 px 600, the count 13 px muted,
   and a folded group's three small photos, overlapping, at its right. */
.group-head {
  display: flex; width: 100%; min-width: 0; align-items: center; gap: 10px; min-height: 48px; padding: 0 4px;
  border: 0; border-bottom: 1px solid rgb(var(--line) / var(--pv-hairline-a)); background: transparent; color: rgb(var(--text));
  font: 600 17px var(--pv-font-ui); text-align: left; cursor: pointer;
}
.chev { flex: none; color: rgb(var(--muted)); transition: transform 0.15s; }
.chev.open { transform: rotate(90deg); }
.gname { min-width: 0; overflow-wrap: anywhere; }
.count { color: rgb(var(--muted)); font-size: 13px; font-weight: 400; }
.peek { display: flex; flex: none; margin-left: auto; }
.peek > * + * { margin-left: -10px; }
.peek > * { box-shadow: 0 0 0 2px rgb(var(--ground)); }
.fold-all {
  display: inline-flex; min-height: 44px; align-items: center; margin: -14px 0; padding: 0 2px; border: 0; background: none;
  color: rgb(var(--text)); font: inherit; font-weight: 600; text-decoration: underline; text-underline-offset: 3px; cursor: pointer;
}
</style>
