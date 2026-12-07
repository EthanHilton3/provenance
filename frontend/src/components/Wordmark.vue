<template>
  <!-- The jar beside "Provenance" (docs/VISUAL_DIRECTION.md section 3), as a link. `back` puts a chevron before it, for the log-in
       page, whose is the way back. Sizes: the front door's (the default: Continuity's, bigger from 1024 px), the phone's bar
       (19 px, section 3) and the laptop's rail (21 px). In the app the link goes to Collections, home. -->
  <RouterLink :to="to" :aria-label="label" class="-ml-1 inline-flex min-h-11 items-center gap-2 rounded-lg px-1 text-text no-underline">
    <Icon v-if="back" name="chevron-left" :size="20" :stroke="1.8" class="text-muted" />
    <BellJar :size="jar" :class="size === 'door' ? 'h-[26px] w-[26px] lg:h-[30px] lg:w-[30px]' : ''" />
    <span class="font-display font-semibold tracking-[-0.01em]" :class="TEXT[size]">Provenance</span>
  </RouterLink>
</template>

<script setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import BellJar from './ui/BellJar.vue'
import Icon from './ui/Icon.vue'

// Written out so Tailwind sees every class.
const TEXT = { door: 'text-xl lg:text-[22px]', bar: 'text-[19px]', rail: 'text-[21px]' }
const JAR = { door: 26, bar: 24, rail: 28 }

const props = defineProps({
  to: { type: [String, Object], default: '/welcome' },
  back: Boolean,
  label: { type: String, default: 'Provenance, the front page' },
  size: { type: String, default: 'door' }, // door, bar or rail
})
const jar = computed(() => JAR[props.size] ?? 26)
</script>
