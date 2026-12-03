<template>
  <ul v-if="list.length" class="uploads">
    <li v-for="e in list" :key="e.key" :class="['up', e.status]">
      <img v-if="e.preview" :src="e.preview" alt="" class="thumb" @error="e.preview = null" />
      <div v-else class="thumb blank" aria-hidden="true">IMG</div>
      <div class="body">
        <p class="name">{{ e.name }}</p>
        <div v-if="e.status === 'uploading' || e.status === 'processing'" class="upload-bar" role="progressbar"
          :aria-valuenow="Math.round(e.progress * 100)" aria-valuemin="0" aria-valuemax="100">
          <span :style="{ width: `${Math.round(e.progress * 100)}%` }" />
        </div>
        <p class="status small" :class="{ err: e.status === 'error' }" aria-live="polite">{{ statusText(e) }}</p>
      </div>
      <button v-if="e.status === 'waiting' || e.status === 'error'" type="button" class="btn btn-quiet btn-sm"
        :aria-label="`Remove ${e.name}`" @click="$emit('remove', e)"><Icon name="close" :size="18" /></button>
    </li>
  </ul>
</template>

<script setup>
import Icon from './ui/Icon.vue'
const props = defineProps({ list: { type: Array, required: true }, waitingText: { type: String, default: 'Uploads after you save' } })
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
.done .status { color: rgb(var(--accent)); }
.upload-bar { height: 6px; border-radius: 3px; background: rgb(var(--chip)); overflow: hidden; }
.upload-bar span { display: block; height: 100%; background: rgb(var(--accent)); transition: width 0.15s; }
.processing .upload-bar span { animation: pulse 1.2s ease-in-out infinite; }
@keyframes pulse { 50% { opacity: 0.45; } }
</style>
