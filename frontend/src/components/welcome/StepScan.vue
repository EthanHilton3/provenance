<template>
  <!-- Step 1's picture: front and back of a box, a barcode read. Made-up stand-ins in the scheme's own colours (no photo),
       decoration only. -->
  <div class="card card-pad grid gap-3" aria-hidden="true" data-step-picture="scan">
    <div class="grid grid-cols-3 gap-2.5">
      <div class="relative aspect-[4/5] rounded-xl bg-gradient-to-br from-flag-line to-mark-body">
        <span class="photo-label">{{ SCAN.front }}</span>
      </div>
      <div class="relative flex aspect-[4/5] items-center justify-center rounded-xl bg-gradient-to-br from-raised to-chip text-text">
        <Icon name="barcode" :size="38" :stroke="1.6" />
        <span class="photo-label">{{ SCAN.back }}</span>
      </div>
      <div class="flex aspect-[4/5] flex-col items-center justify-center gap-1 rounded-xl border border-dashed border-line/25 text-[11px] text-faint">
        <Icon name="plus" :size="20" />{{ SCAN.more }}
      </div>
    </div>
    <span class="inline-flex min-h-[26px] items-center gap-1.5 self-start rounded-full bg-chip px-2.5 text-xs font-semibold text-accent">
      <Icon name="check" :size="14" :stroke="2.2" />{{ SCAN.chip }}
    </span>
  </div>
</template>

<script setup>
import Icon from '../ui/Icon.vue'
import { SCAN } from '../../lib/frontDoor'
</script>

<style scoped>
/* A small tag on a photo: white on a black fade, the same in both schemes (VISUAL_DIRECTION 2.1). */
.photo-label {
  position: absolute; left: 6px; bottom: 6px; padding: 2px 6px; border-radius: 6px; font-size: 10px; font-weight: 600; line-height: 14px;
  background: rgb(var(--pv-photo-scrim) / 0.55); color: rgb(var(--pv-photo-ink));
}
</style>
