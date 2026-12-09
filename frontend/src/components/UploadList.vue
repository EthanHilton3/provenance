<template>
  <ul v-if="list.length" class="uploads">
    <li v-for="(e, i) in list" :key="e.key" :class="['up', e.status]">
      <img v-if="e.preview" :src="e.preview" alt="" class="thumb" @error="e.preview = null" />
      <div v-else class="thumb blank" aria-hidden="true">IMG</div>
      <div class="body">
        <p class="name">{{ e.name }}</p>
        <ProgressBar v-if="e.status === 'uploading' || e.status === 'processing'" :value="Math.round(e.progress * 100)"
          :label="`${e.status === 'processing' ? 'Processing' : 'Uploading'} ${e.name}`"
          :value-text="e.status === 'processing' ? 'Processing' : `${Math.round(e.progress * 100)}%`"
          :class="{ 'animate-pulse motion-reduce:animate-none': e.status === 'processing' }" />
        <p class="status small" :class="{ err: e.status === 'error' }" aria-live="polite">{{ statusText(e) }}</p>
        <!-- V4a (section 6.4): the add form's Cut out switch per photo, while it waits to upload. Untouched, it shows the
             server's default (on for the photo that ends up main) and sends nothing; touched, it sends the choice. -->
        <div v-if="cutouts && e.status === 'waiting'" class="cut" data-cut-out>
          <span :id="`cut-${e.key}`" class="small">Cut out</span>
          <Switch :model-value="entryCutout(e, i)" :labelledby="`cut-${e.key}`" @update:model-value="(v) => (e.cutout = v)" />
        </div>
      </div>
      <button v-if="e.status === 'waiting' || e.status === 'error'" type="button" class="btn btn-quiet btn-sm"
        :aria-label="`Remove ${e.name}`" @click="$emit('remove', e)"><Icon name="close" :size="18" /></button>
    </li>
  </ul>
</template>

<script setup>
import Icon from './ui/Icon.vue'
import ProgressBar from './ui/ProgressBar.vue'
import Switch from './ui/Switch.vue'
import { entryCutout } from '../lib/cutouts'
const props = defineProps({
  list: { type: Array, required: true },
  waitingText: { type: String, default: 'Uploads after you save' },
  /** V4a: show each waiting photo's Cut out switch (its `cutout`). */
  cutouts: Boolean,
})
defineEmits(['remove'])

function statusText(e) {
  switch (e.status) {
    case 'waiting': return props.waitingText
    case 'uploading': return `Uploading… ${Math.round(e.progress * 100)}%`
    case 'processing': return 'Processing…'
    case 'done': return 'Uploaded'
    case 'error': return e.error || 'Upload failed'
  }
}
</script>

<style scoped>
.uploads { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
.up { display: flex; align-items: center; gap: 12px; padding: 8px; border: 1px solid rgb(var(--line) / var(--pv-hairline-a)); border-radius: 12px; background: rgb(var(--card)); }
.up.error { border-color: rgb(var(--warn)); }
.thumb { width: 52px; height: 52px; border-radius: 8px; object-fit: cover; flex: none; background: rgb(var(--chip)); }
.blank { display: grid; place-items: center; font-size: 11px; color: rgb(var(--faint)); }
.body { flex: 1; min-width: 0; display: grid; gap: 4px; }
.name { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: 0.95rem; }
.status { color: rgb(var(--muted)); }
.status.err { color: rgb(var(--warn-text)); }
.cut { display: flex; align-items: center; justify-content: space-between; gap: 12px; color: rgb(var(--text)); }
.done .status { color: rgb(var(--accent)); }
</style>
