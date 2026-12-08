<template>
  <div class="app" :class="{ wide: route.meta.wide, framed }">
    <!-- The front page, the log-in page and a shared link (meta.bare) are the whole width with a bar of their own. -->
    <RouterView v-if="route.meta.bare" />
    <template v-else>
      <!-- The frame (docs/VISUAL_DIRECTION.md section 5): under 1024 px a bar at the top and the tab bar at the bottom; from 1024 px
           the side rail. Only for someone signed in. -->
      <template v-if="auth.user">
        <AppHeader />
        <SideRail />
      </template>
      <div class="app-body">
        <main :class="route.meta.wide ? 'page-col-wide' : 'page-col'">
          <RouterView />
        </main>
      </div>
      <template v-if="auth.user">
        <BottomNav />
        <AccountSheet />
      </template>
    </template>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import AccountSheet from './components/AccountSheet.vue'
import AppHeader from './components/AppHeader.vue'
import BottomNav from './components/BottomNav.vue'
import SideRail from './components/SideRail.vue'
import { auth } from './lib/auth'
import { POLL_MS, clearReview, refreshReview, shouldPoll } from './lib/review'

const route = useRoute()
const framed = computed(() => Boolean(auth.user) && !route.meta.bare)

// The rail's review notice (laptop only: a phone shows Items' own Review line): the count of photos waiting, asked again when the
// page changes, when the tab becomes visible, and every POLL_MS while it stays visible, so a photo the worker finishes shows up
// without leaving the page (lib/review.js keeps it from asking faster than the intake list does). One timer at most, stopped when
// the tab is hidden, on a phone width, signed out, or when the app goes away.
const wide = () => typeof matchMedia === 'function' && matchMedia('(min-width: 1024px)').matches
const polling = () => shouldPoll({ signedIn: Boolean(auth.user), wide: wide(), hidden: document.hidden })
let timer = null
function stopPoll() {
  clearTimeout(timer)
  timer = null
}
function look() {
  stopPoll()
  if (!polling()) return
  void refreshReview()
  timer = setTimeout(look, POLL_MS)
}
// Someone else signing in on this tab starts from nothing (a session that ended without the Account sheet's Sign out too).
watch(() => auth.user?.id, (now, was) => { if (now !== was) clearReview() })
watch(() => [route.fullPath, auth.user?.id], look)
onMounted(() => {
  look()
  document.addEventListener('visibilitychange', look)
})
onBeforeUnmount(() => {
  stopPoll()
  document.removeEventListener('visibilitychange', look)
})
</script>
