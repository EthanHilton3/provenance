<template>
  <!-- The grid every list's tiles sit in (docs/VISUAL_DIRECTION.md sections 2.3 and 6.2): 2 columns with 10 px gaps under
       1024 px, 5 columns with 16 px gaps from 1024. A list, so a screen reader counts the tiles. -->
  <ul class="m-0 grid list-none grid-cols-2 gap-[10px] p-0 lg:grid-cols-5 lg:gap-4" :aria-label="label" data-tile-grid>
    <slot />
  </ul>
</template>

<script setup>
defineProps({
  /** What the grid holds, when no heading names it ("Collections inside"). */
  label: { type: String, default: undefined },
})
</script>
