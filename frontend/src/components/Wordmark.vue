<template>
  <!-- The jar beside "Provenance" (docs/VISUAL_DIRECTION.md section 3), as a link to the front page. `back` puts a chevron
       before it, for the log-in page, whose is the way back. Sizes are Continuity's: the bar on a phone, the
       bigger one from 1024 px. -->
  <RouterLink :to="to" :aria-label="label" class="-ml-1 inline-flex min-h-11 items-center gap-2 rounded-lg px-1 text-text no-underline">
    <Icon v-if="back" name="chevron-left" :size="20" :stroke="1.8" class="text-muted" />
    <BellJar :size="26" class="h-[26px] w-[26px] lg:h-[30px] lg:w-[30px]" />
    <span class="font-display text-xl font-semibold tracking-[-0.01em] lg:text-[22px]">Provenance</span>
  </RouterLink>
</template>

<script setup>
import { RouterLink } from 'vue-router'
import BellJar from './ui/BellJar.vue'
import Icon from './ui/Icon.vue'

defineProps({
  to: { type: [String, Object], default: '/welcome' },
  back: Boolean,
  label: { type: String, default: 'Provenance, the front page' },
})
</script>
