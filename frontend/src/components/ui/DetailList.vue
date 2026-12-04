<template>
  <!-- A short list of details, one line each with its current value (the item page's "Details"). A group label sits above it in
       small capitals. The rows are DetailRow: read-only lines with a value, or lines that open an editor in place, so nothing
       jumps to another screen. -->
  <section :aria-label="label || undefined">
    <p v-if="label" class="eyebrow m-0 mb-1.5 ml-1" aria-hidden="true">{{ label }}</p>
    <ul class="m-0 list-none divide-y divide-line overflow-hidden rounded-[14px] bg-field p-0">
      <slot />
    </ul>
  </section>
</template>

<script setup>
defineProps({ label: { type: String, default: '' } })
</script>
