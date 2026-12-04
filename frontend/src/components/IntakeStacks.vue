<!--
  The Add screen's photos before upload, one tile per item (P1). A photo is its own item; tap photos to select them,
  then "Same item" (in the parent) stacks them. A stack shows as one tile with a count badge; tap it to unstack.
  Plain controls on today's look (U2 restyles them): tiles 4:5, radius 16; the badge is a photo tag (white on
  black at 55%), as in VISUAL_DIRECTION §2. P2: "Barcode read" under a tile whose photos showed a barcode (§7 Items).
-->
<template>
  <ul v-if="list.length" class="tiles">
    <li v-for="g in groups" :key="g[0].stack" class="tile" :class="{ picked: selected.includes(g[0].stack), err: hasError(g) }">
      <button type="button" class="face" :disabled="disabled || (g.length === 1 && !canStack)"
        :aria-pressed="g.length === 1 ? selected.includes(g[0].stack) : undefined"
        :aria-label="g.length > 1 ? `${g.length} photos of one item. Tap to unstack` : `${g[0].name}. Tap to select`"
        @click="g.length > 1 ? $emit('unstack', g[0].stack) : $emit('toggle', g[0].stack)">
        <img v-if="g[0].preview" :src="g[0].preview" alt="" @error="g[0].preview = null" />
        <span v-else class="blank" aria-hidden="true">IMG</span>
        <span v-if="g.length > 1" class="badge">{{ g.length }} photos</span>
        <span v-if="selected.includes(g[0].stack)" class="check" aria-hidden="true">✓</span>
      </button>
      <p class="status small" :class="{ bad: hasError(g) }" aria-live="polite">{{ statusOf(g) }}</p>
      <p v-if="codes.has(g[0].stack)" class="code small" :title="`Barcode ${codes.get(g[0].stack)}`">
        <Icon name="barcode" :size="14" />Barcode read
      </p>
      <p v-else-if="same.has(g[0].stack)" class="code-note small">Same barcode as another photo; read once</p>
      <p v-else-if="reading.has(g[0].stack)" class="code-note small" aria-live="polite">Reading barcode…</p>
      <button v-if="removable(g)" type="button" class="btn btn-quiet btn-sm remove" :disabled="disabled"
        :aria-label="g.length === 1 ? `Remove ${g[0].name}` : hasError(g) && !g.every((e) => e.status === 'error' || e.status === 'waiting') ? 'Remove the photos that failed' : 'Remove these photos'" @click="$emit('remove', g[0].stack)"><Icon name="close" :size="18" /></button>
    </li>
  </ul>
</template>

<script setup>
import Icon from './ui/Icon.vue'
import { computed } from 'vue'
import { canRemove as removable, stacksOf } from '../lib/stacks'

const props = defineProps({
  list: { type: Array, required: true },
  selected: { type: Array, default: () => [] },
  canStack: Boolean,      // only "One item" photos stack
  codes: { type: Map, default: () => new Map() },   // P2: stack id -> the barcode read off its photos
  same: { type: Set, default: () => new Set() },     // P2: stacks showing a code another stack carries
  reading: { type: Set, default: () => new Set() },  // P2: stacks with a photo still being read
  disabled: Boolean,
})
defineEmits(['toggle', 'unstack', 'remove'])

const groups = computed(() => stacksOf(props.list))
const hasError = (g) => g.some((e) => e.status === 'error')

function statusOf(g) {
  const err = g.find((e) => e.status === 'error')
  if (err) return err.error || 'Upload failed'
  const busy = g.filter((e) => e.status === 'uploading' || e.status === 'processing').length
  const done = g.filter((e) => e.status === 'done').length
  if (busy) return g.length > 1 ? `Uploading ${done + 1} of ${g.length}…` : 'Uploading…'
  if (done === g.length) return 'Uploaded'
  return g.length > 1 ? 'One item' : 'Ready'
}
</script>

<style scoped>
.tiles { list-style: none; margin: 0; padding: 0; display: grid; gap: 10px; grid-template-columns: repeat(auto-fill, minmax(84px, 1fr)); }
.tile { position: relative; display: grid; gap: 4px; min-width: 0; }
.face {
  position: relative; display: block; width: 100%; aspect-ratio: 4 / 5; padding: 0; overflow: hidden; cursor: pointer;
  border: 1px solid rgb(var(--line) / var(--pv-hairline-a)); border-radius: 16px; background: rgb(var(--chip)); color: inherit;
}
.face:disabled { cursor: default; }
.face:focus-visible { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
.face img { width: 100%; height: 100%; object-fit: cover; }
.blank { display: grid; place-items: center; height: 100%; font-size: 11px; color: rgb(var(--faint)); }
.picked .face { border-color: rgb(var(--accent)); box-shadow: 0 0 0 2px rgb(var(--accent)); }
.err .face { border-color: rgb(var(--warn)); }
.badge, .check {
  position: absolute; padding: 2px 8px; border-radius: 999px; background: rgb(var(--pv-photo-scrim) / 0.55); color: rgb(var(--pv-photo-ink));
  font-size: 12px; font-weight: 600; font-variant-numeric: tabular-nums;
}
.badge { left: 6px; bottom: 6px; }
.check { right: 6px; top: 6px; background: rgb(var(--accent)); color: rgb(var(--on-accent)); }
.status { color: rgb(var(--muted)); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.status.bad { color: rgb(var(--warn-text)); white-space: normal; }
.code { display: flex; align-items: center; gap: 4px; color: rgb(var(--accent)); font-weight: 600; line-height: 1.2; }
.code svg { flex: none; }
.code-note { color: rgb(var(--muted)); line-height: 1.2; }
.remove { position: absolute; top: 2px; left: 2px; min-height: 32px; padding: 0 8px; background: rgb(var(--pv-photo-scrim) / 0.55); color: rgb(var(--pv-photo-ink)); }
</style>
