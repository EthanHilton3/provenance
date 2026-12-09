<template>
  <div class="app" :class="{ wide: route.meta.wide }">
    <!-- The front page and the log-in page (meta.bare) are the whole width with a bar of their own. -->
    <RouterView v-if="route.meta.bare" />
    <template v-else>
    <header v-if="auth.user" class="topbar">
      <RouterLink to="/" class="brand"><BellJar :size="24" />Provenance</RouterLink>
      <nav class="nav">
        <!-- Before U1 (the tab bar and the rail): Items, Collections and Sets are reached from here; Items stays at /. Under
             430 px the Items link steps out and the wordmark (which also goes to /) is the way to Items (style.css). -->
        <RouterLink to="/" class="btn btn-quiet btn-sm" data-nav="items">Items</RouterLink>
        <RouterLink to="/collections" class="btn btn-quiet btn-sm" data-nav="collections">Collections</RouterLink>
        <RouterLink to="/sets" class="btn btn-quiet btn-sm" data-nav="sets">Sets</RouterLink>
        <RouterLink to="/about" class="btn btn-quiet btn-sm" data-nav="about">About</RouterLink>
        <button class="btn btn-quiet btn-sm" @click="leave">Sign out</button>
      </nav>
    </header>
    <main :class="route.meta.wide ? 'page-col-wide' : 'page-col'">
      <RouterView />
    </main>
    </template>
  </div>
</template>

<script setup>
import { useRoute, useRouter } from 'vue-router'
import BellJar from './components/ui/BellJar.vue'
import { auth, signOut } from './lib/auth'

const router = useRouter()
const route = useRoute()
async function leave() {
  await signOut()
  router.replace({ name: 'welcome' })
}
</script>
