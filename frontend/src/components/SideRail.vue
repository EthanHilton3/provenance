<template>
  <!-- The laptop's side rail, from 1024 px (docs/VISUAL_DIRECTION.md section 5.2; Continuity's SideRail): 248 px, fixed, on the
       scheme's `side`. The wordmark, the three pages with the same icons, then the review notice when photos are waiting ("2 photos
       waiting for you", a dot, "Review them", which opens Review), and the account at the foot. No sets or other lists in the rail. -->
  <aside class="fixed inset-y-0 left-0 z-30 hidden w-[248px] flex-col gap-[22px] border-r border-line/[.06] bg-side px-3.5 py-5 lg:flex"
         aria-label="Main" data-side-rail>
    <Wordmark to="/" size="rail" label="Provenance, Collections" class="px-2" />

    <nav aria-label="Pages">
      <ul class="m-0 flex list-none flex-col gap-0.5 p-0">
        <li v-for="t in TABS" :key="t.to">
          <RouterLink :to="t.to" class="flex min-h-11 items-center gap-3 rounded-[10px] px-3 text-[15px] no-underline transition-colors"
                      :class="tabActive(t, route.name) ? 'bg-accent/[.12] font-semibold text-accent' : 'font-medium text-muted hover:bg-card hover:text-text'"
                      :aria-current="tabActive(t, route.name) ? 'page' : undefined" :data-tab="t.id">
            <TabIcon :name="t.icon" :active="tabActive(t, route.name)" :size="20" />
            {{ t.label }}
          </RouterLink>
        </li>
      </ul>
    </nav>

    <!-- Photos waiting for a check (lib/review.js). Hidden when none wait. -->
    <section v-if="review.count > 0" class="rounded-card bg-card p-3.5 ring-1 ring-inset ring-line/[.08]" aria-labelledby="rail-review" data-review-notice>
      <p id="rail-review" class="m-0 flex items-center gap-2 text-[14px] font-semibold text-text">
        <span class="h-2 w-2 shrink-0 rounded-full bg-accent" aria-hidden="true" />{{ reviewWords(review.count) }}
      </p>
      <RouterLink to="/intake" class="mt-2 inline-flex min-h-11 items-center text-[14px] font-semibold text-accent no-underline hover:underline" data-review-link>Review them</RouterLink>
    </section>

    <button type="button" class="mt-auto flex min-h-[52px] items-center gap-2.5 rounded-xl px-2.5 py-1.5 text-left transition-colors hover:bg-card"
            :class="accountOpen ? 'bg-card' : ''" aria-haspopup="dialog" :aria-expanded="accountOpen" data-account-button @click="openAccount()">
      <span class="flex h-[34px] w-[34px] shrink-0 items-center justify-center rounded-full bg-chip text-[15px] font-semibold text-text ring-1 ring-inset ring-line/[.12]"
            aria-hidden="true">{{ initial }}</span>
      <span class="min-w-0">
        <span class="block text-sm font-semibold text-text">Account</span>
        <span class="block truncate text-xs text-faint">{{ auth.user?.email }}</span>
      </span>
    </button>
  </aside>
</template>

<script setup>
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { auth } from '../lib/auth'
import { review, reviewWords } from '../lib/review'
import { accountOpen, initialOf, openAccount, TABS, tabActive } from '../lib/shell'
import TabIcon from './ui/TabIcon.vue'
import Wordmark from './Wordmark.vue'

const route = useRoute()
const initial = computed(() => initialOf(auth.user?.email))
</script>
