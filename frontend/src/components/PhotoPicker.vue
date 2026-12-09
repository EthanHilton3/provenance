<!--
  Two ways in: "Take photo" opens the camera directly (capture), "Choose photos" opens the library or files
  (no capture, so the phone offers both). On a desktop both open the file picker. Emits the files and which way they
  came in ('camera' or 'library'), so intake can offer "+ Another photo of this item" after a shot.
-->
<template>
  <div class="row picker">
    <label class="btn btn-soft">
      <Icon name="camera" :size="20" />
      Take photo
      <input class="sr-only" type="file" accept="image/*" capture="environment" :disabled="disabled" :data-autofocus="autofocus ? '' : undefined" @change="pick($event, 'camera')" />
    </label>
    <label class="btn btn-soft">
      <Icon name="photos" :size="20" />
      Choose photos
      <input class="sr-only" type="file" accept="image/*" multiple :disabled="disabled" @change="pick($event, 'library')" />
    </label>
  </div>
</template>

<script setup>
import Icon from './ui/Icon.vue'
defineProps({ disabled: Boolean, /** Where the sheet puts focus when it opens on this step (the camera), instead of the first button. */ autofocus: Boolean })
const emit = defineEmits(['files'])
function pick(e, source) {
  const files = [...(e.target.files || [])]
  e.target.value = '' // so choosing the same file again still fires
  if (files.length) emit('files', files, source)
}
</script>

<style scoped>
.picker { flex-wrap: wrap; }
.picker .btn { flex: 1 1 140px; position: relative; }
.picker .btn:focus-within { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
</style>
