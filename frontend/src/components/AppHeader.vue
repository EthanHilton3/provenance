<template>
  <!-- The phone's top bar, on every signed-in page below 1024 px (docs/VISUAL_DIRECTION.md section 5.1; Continuity's AppHeader):
       52 px plus the top safe area, fixed while the page scrolls under it, `ground` at 90% with a blur and a hairline under it.
       Left, the wordmark (to Collections); right, the Account button (the first letter of your email), which opens Account from
       anywhere. Middle: the page's name, which fades in (150 ms) once its big title has scrolled under the bar. aria-hidden: the
       page's own heading already names it. -->
  <header ref="bar" class="app-bar fixed inset-x-0 top-0 z-30 border-b border-line/[.06] lg:hidden" data-app-bar
          style="padding-top: env(safe-area-inset-top, 0px)">
    <div class="mx-auto flex h-[52px] max-w-2xl items-center gap-2 pl-4 pr-2 sm:pl-6 sm:pr-4">
      <Wordmark to="/" size="bar" label="Provenance, Collections" class="shrink-0" data-wordmark />
      <p class="m-0 flex min-w-0 flex-1 items-center justify-center text-[15px] font-semibold text-text transition-opacity duration-150"
         :class="scrolledTitle ? 'opacity-100' : 'opacity-0'" aria-hidden="true" data-bar-title>
        <span class="min-w-0 truncate">{{ scrolledTitle }}</span>
      </p>
      <button type="button" class="flex h-11 w-11 shrink-0 items-center justify-center rounded-full" aria-label="Account"
              :aria-expanded="accountOpen" aria-haspopup="dialog" data-account-button @click="openAccount()">
        <span class="flex h-[34px] w-[34px] items-center justify-center rounded-full bg-chip text-[15px] font-semibold text-text ring-1 ring-inset ring-line/[.12] transition-colors hover:bg-raised">
          {{ initial }}
        </span>
      </button>
    </div>
  </header>
</template>

<script setup>
import { computed, ref } from 'vue'
import { auth } from '../lib/auth'
import { useScrolledTitle } from '../lib/scrolledTitle'
import { accountOpen, initialOf, openAccount } from '../lib/shell'
import Wordmark from './Wordmark.vue'

const initial = computed(() => initialOf(auth.user?.email))
const bar = ref(null)
const scrolledTitle = useScrolledTitle(bar) // the page name, once the big title is out of sight
</script>

<style scoped>
/* `ground` at 90% with a blur (section 5.1). */
.app-bar { background: rgb(var(--ground) / 0.9); -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px); }
</style>
