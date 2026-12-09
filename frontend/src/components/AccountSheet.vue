<template>
  <!-- Account (docs/VISUAL_DIRECTION.md section 5.1, Continuity's AccountSheet): the round button in the phone's bar, or the foot
       of the laptop's rail, opens it over whatever page you're on, as in Gmail or YouTube. One scrolling sheet: who you are, putting
       the app on your phone, what happens to your data, About, Credits, and Sign out. A pull-up sheet on a phone, a centred dialog
       on a laptop (Sheet does that itself). Ledger is the only look, so there is no theme row. /about and /account open it over home. -->
  <Sheet v-model="accountOpen" title="Account" @close="onClose">
    <div class="space-y-[22px] pb-2" data-account-page>
      <div class="flex flex-col items-center gap-2 pb-0.5 pt-1.5 text-center outline-none" tabindex="-1" data-autofocus>
        <span class="flex h-[68px] w-[68px] items-center justify-center rounded-full bg-chip font-display text-[28px] font-semibold text-text ring-2 ring-accent/60 ring-offset-2 ring-offset-card"
              aria-hidden="true">{{ initial }}</span>
        <p class="m-0 mt-1 break-all text-base font-semibold" data-account-email>{{ auth.user?.email }}</p>
        <p class="m-0 text-[13px] text-faint">Your things follow you to every device.</p>
      </div>

      <section aria-labelledby="acc-phone" data-account-section="phone">
        <h3 id="acc-phone" class="eyebrow m-0 px-1 pb-2">On your phone</h3>
        <div class="lit rounded-card p-3.5">
          <p class="m-0 mb-3 text-[15px] leading-snug text-text">Put Provenance on your Home Screen and it opens full screen, like an app.</p>
          <ol class="m-0 list-none space-y-3.5 p-0">
            <li class="flex items-start gap-3">
              <span class="acc-step">1</span>
              <div><p class="acc-step-title">Open Provenance in Safari</p></div>
            </li>
            <li class="flex items-start gap-3">
              <span class="acc-step">2</span>
              <div>
                <p class="acc-step-title flex items-center gap-2">Tap Share
                  <span class="inline-flex h-[30px] w-[30px] items-center justify-center rounded-lg bg-chip text-accent">
                    <Icon name="share" :size="18" />
                    <span class="sr-only">(the square with an arrow pointing up)</span>
                  </span>
                </p>
                <p class="acc-step-note">At the bottom of the screen, or at the top on an iPad.</p>
              </div>
            </li>
            <li class="flex items-start gap-3">
              <span class="acc-step">3</span>
              <div><p class="acc-step-title">Tap Add to Home Screen, then Add</p><p class="acc-step-note">Scroll down the list if you don't see it.</p></div>
            </li>
          </ol>
          <p class="m-0 mt-3 text-[13px] leading-normal text-faint">On Android, in Chrome: the three-dot menu, then Add to Home screen. You'll log in once more the first time you open it.</p>
        </div>
      </section>

      <section aria-labelledby="acc-data" data-account-section="data">
        <h3 id="acc-data" class="eyebrow m-0 px-1 pb-2">Your data</h3>
        <ul class="lit m-0 list-none space-y-3 rounded-card p-3.5 text-[15px] leading-snug">
          <li><b>Your photos are private.</b> Your items, photos, prices and where you keep things are yours alone. Nobody else can see them, and they are never compared with anyone else's.</li>
          <li><b>What goes to OpenAI.</b> A photo you add from photos is sent to OpenAI to be read, and the words on a card (a title, an edition) are sent to find the same release in the catalog. It only proposes a card: nothing is saved until you check it and say so.</li>
          <li><b>The shared catalog and your things.</b> Works and releases (a title, an edition, a barcode) are a catalog everyone's scans and confirmations build up, so they hold catalog facts only. Which copy is yours, what you paid, where it is and who gave it stay private.</li>
        </ul>
      </section>

      <section id="acc-about-section" aria-labelledby="acc-about" data-account-section="about">
        <h3 id="acc-about" class="eyebrow m-0 px-1 pb-2">About Provenance</h3>
        <div class="lit space-y-3 rounded-card p-3.5 text-[15px] leading-relaxed">
          <p class="m-0">Provenance catalogs the things you own, down to the edition. Your items, photos and notes are private. Works and releases are a shared catalog that everyone's scans and confirmations build up.</p>
        </div>
      </section>

      <section id="acc-credits-section" aria-labelledby="acc-credits" data-account-section="credits" data-credits>
        <h3 id="acc-credits" class="eyebrow m-0 px-1 pb-2">Credits</h3>
        <div class="lit grid gap-3 rounded-card p-3.5">
          <TmdbCredit />
          <p class="m-0 text-[13px] leading-normal text-muted">Book data come from <a href="https://openlibrary.org" target="_blank" rel="noopener noreferrer" class="text-accent underline">Open Library</a>, the Internet Archive's open catalog.</p>
          <p class="m-0 text-[13px] leading-normal text-muted">Barcode lookups use <a href="https://www.upcitemdb.com" target="_blank" rel="noopener noreferrer" class="text-accent underline">UPCitemdb</a>.</p>
        </div>
      </section>

      <Button variant="soft" block :busy="leaving" data-sign-out @click="leave">Sign out</Button>
    </div>
  </Sheet>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { auth, signOut } from '../lib/auth'
import { clearReview } from '../lib/review'
import { accountOpen, accountSection, initialOf, titleFor } from '../lib/shell'
import Button from './ui/Button.vue'
import Icon from './ui/Icon.vue'
import Sheet from './ui/Sheet.vue'
import TmdbCredit from './TmdbCredit.vue'

const route = useRoute()
const router = useRouter()
const initial = computed(() => initialOf(auth.user?.email))
const leaving = ref(false)

// The browser tab says Account while it is open, and goes back to the page's name when it closes.
watch(accountOpen, async (open) => {
  if (open) {
    document.title = titleFor('Account')
    const at = accountSection.value
    if (at === 'about' || at === 'credits') {
      await nextTick()
      document.querySelector(`[data-account-section="${at}"]`)?.scrollIntoView({ block: 'start' })
    }
  } else document.title = titleFor(route.meta.title)
})

// /about and /account are the sheet over home: closing it leaves that address.
function onClose() {
  accountSection.value = 'main'
  if (route.meta.account) router.replace('/')
}

async function leave() {
  leaving.value = true
  try {
    await signOut()
    clearReview()
    accountOpen.value = false
    await router.replace({ name: 'welcome' })
  } finally {
    leaving.value = false
  }
}
</script>

<style scoped>
.acc-step { @apply flex h-[30px] w-[30px] shrink-0 items-center justify-center rounded-full bg-accent/15 text-sm font-bold text-accent; }
.acc-step-title { @apply m-0 mt-[3px] text-[15px] font-semibold; }
.acc-step-note { @apply m-0 mt-1 text-sm leading-normal text-muted; }
</style>
