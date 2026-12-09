<template>
  <!-- A collection page's cover band (VISUAL_DIRECTION section 7, "A collection", V4): under the back row, the collection's cover
       across the page, radius 22, 150 px high on a phone and 220 on a laptop: its uploaded cover photo filling it, or its cover
       things side by side (3 px gaps), each shown whole (`contain`, its cutout when it has one) over its tint. A collection tile
       grows into it (lib/grow.js finds it by `data-grow-target`). Decorative: the page's title says what it is. -->
  <div class="band" :data-band="band.kind" data-grow-target="collection" aria-hidden="true">
    <template v-if="band.kind === 'photo'">
      <img :src="band.url" alt="" class="absolute inset-0 h-full w-full object-cover" decoding="async" />
    </template>
    <template v-else-if="band.kind === 'things'">
      <div class="things">
        <div v-for="(t, i) in band.things" :key="`${t.item_id ?? i}`" class="thing" :data-band-thing="t.item_id">
          <div class="absolute inset-0" :class="[TINTS[tintFor(t.name)], t.cutout_url && !broken[i] ? 'opacity-[.2]' : 'opacity-[.35]']" />
          <div v-if="t.cutout_url && !broken[i]" class="turn-box absolute cut-box">
            <img :src="t.cutout_url" alt="" decoding="async" class="absolute object-contain" :class="turn(t) ? '' : 'inset-0 h-full w-full'"
                 :style="turn(t)" @error="broken[i] = true" />
          </div>
          <div v-else-if="t.url && !broken[i]" class="turn-box absolute inset-0">
            <img :src="t.url" alt="" decoding="async" class="absolute object-contain" :class="turn(t) ? '' : 'inset-0 h-full w-full'"
                 :style="turn(t)" @error="broken[i] = true" />
          </div>
        </div>
      </div>
    </template>
    <div v-else class="absolute inset-0" :class="TINTS[tintFor(name)]" />
  </div>
</template>

<script setup>
import { computed, reactive, watch } from 'vue'
import { coverBand } from '../lib/collections'
import { TINT_CLASSES as TINTS, tintFor } from '../lib/thumb'
import { coverTurnStyle } from '../lib/turn'

const props = defineProps({
  /** The collection as its page has it: name, cover_url, mosaic. */
  collection: { type: Object, required: true },
})
const band = computed(() => coverBand(props.collection))
const name = computed(() => props.collection?.name ?? '')
const turn = (t) => coverTurnStyle(t.turn)
// A picture that fails to load leaves its tint.
const broken = reactive({})
watch(() => props.collection, () => { for (const k of Object.keys(broken)) delete broken[k] })
</script>

<style scoped>
.band { position: relative; height: 150px; overflow: hidden; border-radius: 22px; background: rgb(var(--field)); }
@media (min-width: 1024px) { .band { height: 220px; } }
.things { position: absolute; inset: 0; display: flex; gap: 3px; }
.thing { position: relative; flex: 1 1 0; min-width: 0; overflow: hidden; background: rgb(var(--field)); }
/* Each cutout keeps its own edge's shadow, as a tile's does. */
.cut-box { inset: 8% 6%; filter: drop-shadow(0 10px 14px rgb(var(--pv-photo-scrim) / 0.35)); }
</style>
