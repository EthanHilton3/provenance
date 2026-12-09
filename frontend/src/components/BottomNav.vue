<template>
  <!-- The phone's tab bar, below 1024 px (docs/VISUAL_DIRECTION.md section 5.1; Continuity's BottomNav): three equal tabs,
       Collections · Items · Sets, 56 px plus the bottom safe area, fixed so the thumb reaches it. Each icon sits in a pill that
       fills faintly in the accent when it is the page you're on (a sub-page lights its parent's tab), the word always under it,
       and a 150 ms bounce when tapped. -->
  <nav aria-label="Main" class="tab-bar fixed inset-x-0 bottom-0 z-30 border-t border-line/[.06] lg:hidden" data-tab-bar
       style="padding-bottom: env(safe-area-inset-bottom, 0px)">
    <ul class="m-0 mx-auto grid max-w-2xl list-none grid-cols-3 p-0">
      <li v-for="t in TABS" :key="t.to">
        <RouterLink :to="t.to" class="flex h-14 flex-col items-center justify-center gap-0.5 text-xs no-underline"
                    :class="tabActive(t, route.name) ? 'font-semibold text-accent' : 'font-medium text-muted'"
                    :aria-current="tabActive(t, route.name) ? 'page' : undefined" :data-tab="t.id" @click="bounce(t.to)">
          <span class="flex h-[30px] w-14 items-center justify-center rounded-full transition-colors"
                :class="[tabActive(t, route.name) ? 'bg-accent/15' : '', bouncing === t.to ? 'tab-bounce' : '']"
                @animationend="bouncing = ''">
            <TabIcon :name="t.icon" :active="tabActive(t, route.name)" />
          </span>
          {{ t.label }}
        </RouterLink>
      </li>
    </ul>
  </nav>
</template>

<script setup>
import { ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { TABS, tabActive } from '../lib/shell'
import TabIcon from './ui/TabIcon.vue'

const route = useRoute()
const bouncing = ref('')
function bounce(to) {
  bouncing.value = ''
  requestAnimationFrame(() => { bouncing.value = to }) // restart it if the same tab is tapped twice
}
</script>

<style scoped>
.tab-bar { background: rgb(var(--ground)); }
</style>
