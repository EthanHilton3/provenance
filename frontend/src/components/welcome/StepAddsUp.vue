<template>
  <!-- Step 3's picture: two sets' progress and an occasion's thank-yous. Decoration, made-up numbers. -->
  <div class="card card-pad grid gap-3.5" aria-hidden="true" data-step-picture="adds-up">
    <div v-for="s in ADDS_UP.sets" :key="s.name" class="grid gap-1.5">
      <div class="flex justify-between text-sm"><span class="font-semibold">{{ s.name }}</span><span class="text-muted">{{ s.have }} of {{ s.of }}</span></div>
      <div class="h-2 overflow-hidden rounded bg-raised"><span class="block h-full rounded bg-accent" :style="{ width: Math.round((s.have / s.of) * 100) + '%' }"></span></div>
    </div>
    <div class="h-px bg-line/10"></div>
    <div class="flex items-center gap-2.5">
      <Icon name="gift" :size="22" :stroke="1.8" class="text-accent" />
      <div class="min-w-0 flex-1">
        <p class="m-0 text-sm font-semibold">{{ ADDS_UP.occasion.name }}</p>
        <p class="m-0 mt-px text-xs text-muted">{{ ADDS_UP.occasion.line }}</p>
      </div>
      <span class="inline-flex min-h-[26px] items-center rounded-full bg-chip px-2.5 text-xs font-semibold text-warn-text">{{ ADDS_UP.occasion.chip }}</span>
    </div>
  </div>
</template>

<script setup>
import Icon from '../ui/Icon.vue'
import { ADDS_UP } from '../../lib/frontDoor'
</script>
