<template>
  <!-- One tile for everything a list opens (docs/VISUAL_DIRECTION.md section 6.2): 4:5, radius 16, the photo filling it over
       the item's tint at 35% on the field colour while it loads; at the bottom an overlay (clear to black at 78%) with the name
       (15 px, 600, white; long names wrap, never cut) and one meta line (12 px, white at 82%); an optional tag at the top left.
       Variants in the same frame:
         - a photo (`src`), or the tint with the name when there is none (the no-photo tile, as Thumb's placeholder);
         - `mosaic`: three of its things (a 1.4fr | 1fr grid, two rows, 3 px gaps, the first spanning both), for a set;
           with `grid`, four of them as a 2 x 2 grid (3 px gaps), for a collection (changed 2026-12-04);
         - `progress` (0 to 1) adds the set's 5 px bar under the meta line;
         - `missing`: a set's missing piece, no photo, a dashed edge, its number in Fraunces and its name, centred;
         - `cutout` (V4a, section 6.2 and 6.4): the main photo's cutout, framed by `cutoutFraming` (null: inside the tile
           4% from each side, 6% from the top, 20% from the bottom), over the tint at 20%, with a drop shadow; a 2 x 2
           cover's things the same, from their `cutout_url`. `framing` frames the photo as taken (null: cover).
       `turn` (U3) is the photo's stored turn, and each mosaic photo may carry its own (`{ url, name, turn }`): drawn turned,
       still filling its slot.
       V4b: a tile that opens an item or a collection is a grow's source (lib/grow.js finds it by `data-tile`); pressed it scales to .97.
       With `to` it is a link, with `action` a button; the whole tile is one target, named by its name and meta. A photo that fails to load
       shows the tint and says so (`photo-error`), so a page whose signed URLs have run out can fetch fresh ones. -->
  <component :is="to ? RouterLink : action ? 'button' : 'div'" v-bind="to ? { to } : action ? { type: 'button' } : {}"
             class="tile group relative block aspect-[4/5] w-full overflow-hidden rounded-[16px] text-left no-underline"
             :class="missing ? ['missing', { 'missing-action': action }] : 'bg-field lift'" :data-tile="variant">
    <template v-if="missing">
      <div class="flex h-full flex-col items-center justify-center gap-1 px-3 text-center">
        <span class="font-display text-[36px] font-semibold leading-none text-faint tabular-nums" aria-hidden="true">{{ number }}</span>
        <span class="text-[12px] leading-snug text-muted [overflow-wrap:anywhere]">{{ name }}</span>
        <span class="sr-only">, missing</span>
      </div>
    </template>

    <template v-else>
      <!-- The picture: one photo, a mosaic, or the tint. -->
      <div v-if="mosaic" class="mosaic absolute inset-0 grid gap-[3px]" :class="{ quad: grid }" aria-hidden="true">
        <div v-for="(p, i) in slots" :key="i" class="relative overflow-hidden bg-field" :class="i === 0 && !grid ? 'row-span-2' : ''">
          <div class="absolute inset-0" :class="[TINTS[tintFor(p?.name ?? name)], grid && p?.cutout_url && !brokenCut[i] ? 'opacity-[.2]' : '']" />
          <!-- V4a: in a collection's 2 x 2 cover, a thing with a cutout shows it, framed, over its tint at 20%. -->
          <div v-if="grid && p?.cutout_url && !brokenCut[i]" class="absolute inset-0" :style="framingStyle(p.cutout_framing)" data-tile-cutout>
            <div class="cut-box turn-box absolute" :style="BOX">
              <img :src="p.cutout_url" alt="" loading="lazy" decoding="async" class="absolute object-contain"
                   :class="coverTurnStyle(p.turn) ? '' : 'inset-0 h-full w-full'" :style="coverTurnStyle(p.turn)" @error="brokenCut[i] = true" />
            </div>
          </div>
          <div v-else-if="p?.url && !broken[i]" class="absolute inset-0" :style="framingStyle(p.framing)">
            <div class="turn-box absolute inset-0">
              <img :src="p.url" alt="" loading="lazy" decoding="async" class="absolute object-cover"
                   :class="coverTurnStyle(p.turn) ? '' : 'inset-0 h-full w-full'" :style="coverTurnStyle(p.turn)" :data-turn="p.turn || undefined"
                   @error="broken[i] = true; emit('photo-error')" />
            </div>
          </div>
        </div>
      </div>
      <template v-else>
        <div class="absolute inset-0" :class="[TINTS[tintFor(name)], shows === 'cutout' ? 'opacity-[.2]' : shows === 'photo' ? 'opacity-[.35]' : '']" aria-hidden="true" />
        <!-- V4a (section 6.2): a thing whose main photo has a cutout shows it, framed by its saved numbers (the default:
             inside 4% / 6% / 20% / 4%), over the tint at 20%, with the frame's drop shadow. -->
        <div v-if="shows === 'cutout'" class="absolute inset-0" :style="framingStyle(cutoutFraming)" aria-hidden="true" data-tile-cutout>
          <div class="cut-box turn-box absolute" :style="BOX">
            <img :src="cutout" alt="" loading="lazy" decoding="async" class="absolute object-contain" :class="turned ? '' : 'inset-0 h-full w-full'"
                 :style="turned" :data-turn="turn || undefined" @error="cutFailed = true" />
          </div>
        </div>
        <div v-else-if="shows === 'photo'" class="absolute inset-0" :style="framingStyle(framing)" aria-hidden="true">
          <div class="turn-box absolute inset-0">
            <img :src="src" :alt="''" loading="lazy" decoding="async" class="absolute object-cover" :class="turned ? '' : 'inset-0 h-full w-full'"
                 :style="turned" :data-turn="turn || undefined" @error="failed = true; emit('photo-error')" />
          </div>
        </div>
      </template>

      <span v-if="tag" class="photo-tag absolute left-2 top-2 inline-flex h-6 max-w-[calc(100%-16px)] items-center rounded-full px-2.5 text-[11px] font-semibold" :title="tag" data-tile-tag><span class="one-line">{{ tag }}</span></span>

      <div class="overlay absolute inset-x-0 bottom-0" :class="{ plain: !hasPicture }">
        <p class="m-0 break-words text-[15px] font-semibold leading-snug" :class="hasPicture ? 'photo-ink' : 'font-display text-[17px] text-text'">{{ name }}</p>
        <p v-if="meta" class="m-0 mt-0.5 text-[12px] leading-snug tabular-nums" :class="hasPicture ? 'photo-ink-soft' : 'text-muted'">{{ meta }}</p>
        <div v-if="progress !== null" class="bar mt-2 h-[5px] overflow-hidden rounded-full" role="progressbar" :aria-valuenow="Math.round(progress * 100)"
             aria-valuemin="0" aria-valuemax="100" :aria-label="`${name}: ${Math.round(progress * 100)}% complete`">
          <div class="h-full rounded-full bg-accent bar-fill" :style="{ width: `${Math.round(Math.min(1, Math.max(0, progress)) * 100)}%` }" />
        </div>
      </div>
    </template>
  </component>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import { TINT_CLASSES as TINTS, tintFor } from '../../lib/thumb'
import { mosaicSlots } from '../../lib/collections'
import { coverTurnStyle } from '../../lib/turn'
import { cutoutBoxStyle, framingStyle, tileVersion } from '../../lib/cutouts'

const props = defineProps({
  name: { type: String, required: true },
  meta: { type: String, default: '' },
  /** A short word at the top left ("Limited"), or where a thing is in Everything inside ("Manga › Trigun"): one line,
   * 24 px, 11 px 600 (section 6.2); a long one ends in an ellipsis, its full words in its title and in the tile's link. */
  tag: { type: String, default: '' },
  /** The photo's URL; none (or one that fails) shows the tint with the name. */
  src: { type: String, default: null },
  /** The photo's stored turn, clockwise: 0, 90, 180 or 270 (U3). A cutout is drawn with the same turn. */
  turn: { type: Number, default: 0 },
  /** V4a: the main photo's cutout (a signed URL), shown instead of the photo while it loads fine. */
  cutout: { type: String, default: null },
  /** V4a: the cutout's saved framing ({zoom, x, y}); null is the default (inside 4% / 6% / 20% / 4%). */
  cutoutFraming: { type: Object, default: null },
  /** V4a: the photo-as-taken's saved framing ({zoom, x, y}); null is the default (cover). */
  framing: { type: Object, default: null },
  /** [{ url, name }]: three of the things inside a set, or four inside a collection (with `grid`). */
  mosaic: { type: Array, default: null },
  /** The mosaic as a 2 x 2 grid of four: a collection's cover. */
  grid: Boolean,
  /** 0 to 1: a set's progress bar. */
  progress: { type: Number, default: null },
  /** A set's missing piece, with its `number`. */
  missing: Boolean,
  number: { type: [Number, String], default: '' },
  to: { type: [String, Object], default: undefined },
  /** Without a `to`: the tile is a button (a set's missing piece opens "Fill this piece"). Give it an aria-label. */
  action: Boolean,
})

const emit = defineEmits(['photo-error'])

const turned = computed(() => coverTurnStyle(props.turn))
const failed = ref(false)
watch(() => props.src, () => { failed.value = false })
const cutFailed = ref(false)
watch(() => props.cutout, () => { cutFailed.value = false })
// Which version shows: the cutout, else the photo as taken (a cutout that fails to load falls back to it), else the tint.
const shows = computed(() => tileVersion({ src: props.src, cutout: props.cutout, cutoutFailed: cutFailed.value, photoFailed: failed.value }))
const BOX = cutoutBoxStyle()
// Which mosaic slots failed. New photos (a refreshed list, or a tile reused for another collection) get a fresh try.
const broken = reactive({})
const brokenCut = reactive({})
watch(() => props.mosaic, () => { for (const b of [broken, brokenCut]) for (const k of Object.keys(b)) delete b[k] })
const slots = computed(() => mosaicSlots(props.mosaic ?? [], props.grid ? 4 : 3))
const hasPicture = computed(() => Boolean(props.mosaic) || shows.value !== 'none')
const variant = computed(() => (props.missing ? 'missing' : props.progress !== null ? 'set' : props.mosaic ? 'mosaic'
  : shows.value === 'cutout' ? 'cutout' : props.src ? 'photo' : 'no-photo'))
</script>

<style scoped>
.mosaic { grid-template-columns: 1.4fr 1fr; grid-template-rows: 1fr 1fr; }
.mosaic.quad { grid-template-columns: 1fr 1fr; }
.overlay { padding: 34px 12px 11px; background: linear-gradient(to bottom, transparent, rgb(var(--pv-photo-scrim) / 0.78)); }
.overlay.plain { background: none; }
.photo-ink { color: rgb(var(--pv-photo-ink)); }
.photo-ink-soft { color: rgb(var(--pv-photo-ink) / 0.82); }
.photo-tag { background: rgb(var(--pv-photo-scrim) / 0.55); color: rgb(var(--pv-photo-ink)); }
.one-line { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
/* V4a: a cutout's shadow follows the object's own edge (section 6.2). */
.cut-box { filter: drop-shadow(0 10px 14px rgb(var(--pv-photo-scrim) / 0.35)); }
.bar { background: rgb(var(--pv-photo-ink) / 0.3); }
.missing { border: 1.5px dashed rgb(var(--faint) / 0.7); }
.missing-action { cursor: pointer; transition: background-color 0.15s, transform 0.15s ease-out; }
@media (hover: hover) and (pointer: fine) {
  .missing-action:hover { background-color: rgb(var(--field)); }
}
.tile:focus-visible { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
@media (prefers-reduced-motion: no-preference) {
  .bar-fill { animation: pv-fill 0.6s ease-out; }
  /* V4b (section 8, Tile press): a tile you can open scales to .97 while pressed, 150 ms ease-out (the lift's transition). */
  a.tile:active, button.tile:active { transform: scale(0.97); }
}
@keyframes pv-fill { from { width: 0; } }
</style>
