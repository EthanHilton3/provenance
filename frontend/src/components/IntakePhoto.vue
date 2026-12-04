<!--
  The photo being reviewed. Tap to see it full screen (to read spines on a shelf photo); tap again to close.
  `tag`: a photo tag top left on the frame ("Main photo · 1 of 3"), VISUAL_DIRECTION §2.1 and §7.
-->
<template>
  <figure class="ph">
    <button v-if="url && !broken" type="button" class="open" :aria-label="`Show the photo full screen`" @click="big = true">
      <img :src="url" :alt="alt" @error="broken = true" />
      <span v-if="tag" class="photo-tag">{{ tag }}</span>
    </button>
    <div v-else class="none muted small">
      {{ url ? 'The photo could not be loaded.' : 'No photo.' }}
      <span v-if="tag" class="photo-tag">{{ tag }}</span>
    </div>
    <figcaption v-if="url && !broken" class="muted small">Tap to enlarge</figcaption>
    <Teleport to="body">
      <div v-if="big" class="full" role="dialog" aria-modal="true" aria-label="Photo" tabindex="-1" @click="big = false" @keydown.esc="big = false">
        <img :src="url" :alt="alt" />
        <button type="button" class="btn btn-soft close" @click.stop="big = false">Close</button>
      </div>
    </Teleport>
  </figure>
</template>

<script setup>
import { ref } from 'vue'

defineProps({
  url: { type: String, default: '' },
  alt: { type: String, default: 'The photo you uploaded' },
  tag: { type: String, default: '' },
})
const big = ref(false)
const broken = ref(false)
</script>

<style scoped>
.ph { margin: 0; display: grid; gap: 4px; }
.open { position: relative; display: block; width: 100%; padding: 0; border: 0; background: rgb(var(--chip)); border-radius: 16px; overflow: hidden; cursor: zoom-in; }
.open img { width: 100%; max-height: 42vh; object-fit: contain; margin: 0 auto; }
.none { position: relative; display: grid; place-items: center; min-height: 120px; border-radius: 16px; background: rgb(var(--chip)); }
figcaption { text-align: center; }
/* Photo tags are not themed: white on black at 55%, 24 px, 11 px 600 (VISUAL_DIRECTION §2.1). */
.photo-tag {
  position: absolute; top: 10px; left: 10px; height: 24px; padding: 0 10px; border-radius: 999px;
  display: inline-flex; align-items: center; background: rgb(var(--pv-photo-scrim) / 0.55); color: rgb(var(--pv-photo-ink));
  font-size: 11px; font-weight: 600; line-height: 1; font-variant-numeric: tabular-nums; pointer-events: none;
}
.full {
  position: fixed; inset: 0; z-index: 60; display: grid; place-items: center; background: rgb(var(--pv-photo-scrim) / 0.92);
  overflow: auto; padding: env(safe-area-inset-top) 0 env(safe-area-inset-bottom); cursor: zoom-out;
}
.full img { max-width: none; width: min(100vw, 2048px); height: auto; }
.close { position: fixed; top: calc(env(safe-area-inset-top) + 12px); right: 12px; }
@media (min-width: 900px) { .open img { max-height: 70vh; } }
</style>
