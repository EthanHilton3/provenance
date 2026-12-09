<template>
  <!-- Just added (VISUAL_DIRECTION section 7, "Items", V4): under Items' search and above the Category · Occasion · Person switch, a
       heading (17 px 600) and one sideways row of the newest things as tiles (128 px wide on a phone, 176 on a laptop, gaps 10 and
       16, snapping), each tile's meta line saying when it was added ("Today", "Yesterday", "Dec 3"). Tiles show a cutout, framed,
       as every tile does (they read the cover that the list keeps: lib/photos.js). The page hides this while searching and when
       there is nothing. Back from an item shrinks into the tile that was tapped (`data-grow-place`). -->
  <section class="grid gap-3" aria-labelledby="just-added-h" data-just-added data-grow-place="just-added">
    <h2 id="just-added-h" class="m-0 text-[17px] font-semibold leading-snug text-text">Just added</h2>
    <ul class="row" aria-label="Just added" data-just-added-row>
      <li v-for="it in items" :key="it.id">
        <Tile :to="`/items/${it.id}`" :name="it.name" :meta="whenWords(it.created_at, now)" v-bind="coverPicture(it.id)" @photo-error="retryCover(it.id)" />
      </li>
    </ul>
  </section>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import Tile from './ui/Tile.vue'
import { whenWords } from '../lib/justAdded'
import { coverPicture, retryCover, wantCover } from '../lib/photos'

const props = defineProps({
  /** The things to show, newest first (lib/justAdded.js justAdded): { id, name, created_at }. */
  items: { type: Array, required: true },
})
// "Today" and "Yesterday" are read against this: refreshed when the tab comes back or the window is focused, so the words stay
// right on a page left open overnight.
const now = ref(new Date())
const refresh = () => { if (!document.hidden) now.value = new Date() }
onMounted(() => { document.addEventListener('visibilitychange', refresh); window.addEventListener('focus', refresh) })
onBeforeUnmount(() => { document.removeEventListener('visibilitychange', refresh); window.removeEventListener('focus', refresh) })
// Each tile's cover is read as the list reads its rows' (a few at a time).
watch(() => props.items, (list) => list.forEach((it) => wantCover(it.id)), { immediate: true })
</script>

<style scoped>
/* One sideways row; each tile 128 px wide (176 on a laptop), snapping. Room above and below for a tile's press and shadow. */
.row {
  display: flex; gap: 10px; margin: 0 -16px; padding: 4px 16px 6px; list-style: none; overflow-x: auto; scroll-snap-type: x proximity;
  scroll-padding: 0 16px; scrollbar-width: thin;
  /* V4 check, fix 3: a quiet scrollbar in the theme's colours, not the system's grey (a mouse on a laptop still needs one). */
  scrollbar-color: rgb(var(--faint) / 0.45) transparent;
}
.row > li { flex: none; width: 128px; scroll-snap-align: start; }
@media (min-width: 640px) { .row { margin: 0 -24px; padding: 4px 24px 6px; scroll-padding: 0 24px; } }
@media (min-width: 1024px) {
  .row { gap: 16px; margin: 0 -36px; padding: 4px 36px 6px; scroll-padding: 0 36px; }
  .row > li { width: 176px; }
}
</style>
