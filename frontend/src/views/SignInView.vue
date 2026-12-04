<template>
  <!-- The log-in page (docs/VISUAL_DIRECTION.md section 7, "The front door"; canvas board "Q6", the log-in sketch): the
       wordmark top left (the way back to the front page), the jar over "Welcome back", then the form. Create account is
       the other half of the Segmented switch, as it always was. From 1024 px a panel with the big jar and the headline
       sits beside the form. -->
  <div class="flex min-h-dvh bg-ground text-text" data-login-page>
    <!-- Decoration: the form says everything, so a screen reader skips it. -->
    <section class="aside hidden min-w-0 flex-[1_1_480px] flex-col items-center justify-center gap-5 border-r border-line bg-side p-8 text-center lg:flex" aria-hidden="true">
      <BellJar :size="150" class="h-[150px] w-[150px]" />
      <p class="m-0 max-w-[440px] font-display text-[44px] font-semibold leading-[1.05] tracking-[-0.01em]">{{ HERO.headline }}</p>
      <p class="m-0 max-w-[380px] text-base leading-normal text-muted">{{ HERO.line }}</p>
    </section>

    <div class="side flex min-h-dvh min-w-0 flex-1 flex-col lg:flex-[1_1_420px]">
      <header class="back-bar">
        <Wordmark back to="/welcome" label="Provenance, back to the front page" />
      </header>

      <main class="mx-auto flex w-full max-w-md flex-1 flex-col gap-[22px] px-6 pt-5 lg:max-w-[464px] lg:justify-center lg:px-8 lg:pt-0">
        <div class="flex flex-col items-center gap-2.5 text-center lg:items-start lg:gap-2 lg:text-left">
          <BellJar :size="80" class="h-20 w-20 lg:hidden" />
          <h1 class="page-title mt-1 lg:mt-0">{{ mode === 'in' ? LOG_IN.headline : 'Make your account' }}</h1>
          <p class="m-0 text-base text-muted">{{ mode === 'in' ? LOG_IN.line : 'Then photograph something you own.' }}</p>
        </div>

        <form class="mt-1.5 flex flex-col gap-4 lg:mt-0" @submit.prevent="submit">
          <Segmented :model-value="mode" label="Log in or create an account" :options="MODES" @update:model-value="switchTo" />

          <Message v-if="!configured" tone="stop" live="none">
            Supabase isn't set up: add VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY to frontend/.env.local and restart the dev server.
          </Message>
          <Message v-else-if="route.query.expired" tone="info">Your session ended. Log in again to carry on.</Message>

          <label class="form-row">
            <span>Email</span>
            <input v-model.trim="email" class="input min-h-[52px]" type="email" autocomplete="email" inputmode="email" placeholder="you@example.com" required />
          </label>
          <label class="form-row">
            <span>Password</span>
            <input v-model="password" class="input min-h-[52px]" type="password" :autocomplete="mode === 'up' ? 'new-password' : 'current-password'"
              :minlength="mode === 'up' ? 8 : undefined" required />
            <small v-if="mode === 'up'" class="muted small">At least 8 characters.</small>
          </label>

          <Message v-if="error" tone="stop">{{ error }}</Message>
          <Message v-if="checkEmail" tone="info" live="status">
            Check {{ email }} for a confirmation link, then come back and log in.
          </Message>

          <!-- The same green button as Log in on the front page. -->
          <button class="btn btn-primary btn-block mt-1 min-h-[52px] rounded-[14px] text-base" :disabled="busy || !configured" data-log-in="form">
            {{ busy ? 'One moment…' : mode === 'in' ? 'Log in' : 'Create account' }}
          </button>
        </form>

        <p class="m-0 mt-auto pt-2 text-center text-[13px] leading-normal text-faint lg:mt-0 lg:pt-0 lg:text-left" style="padding-bottom: calc(1.875rem + env(safe-area-inset-bottom, 0px))">
          Private by default: your items, photos and prices are yours alone.
        </p>
      </main>
    </div>
  </div>
</template>

<script setup>
import BellJar from '../components/ui/BellJar.vue'
import Segmented from '../components/ui/Segmented.vue'
import Message from '../components/ui/Message.vue'
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { signIn, signUp } from '../lib/auth'
import { configured } from '../lib/supabase'
import Wordmark from '../components/Wordmark.vue'
import { HERO, LOG_IN } from '../lib/frontDoor'

const route = useRoute()
const router = useRouter()
const MODES = [{ value: 'in', label: 'Log in' }, { value: 'up', label: 'Create account' }]
const mode = ref('in')
const email = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)
const checkEmail = ref(false)

function switchTo(m) {
  mode.value = m
  error.value = ''
  checkEmail.value = false
}

async function submit() {
  error.value = ''
  checkEmail.value = false
  busy.value = true
  try {
    if (mode.value === 'in') {
      await signIn(email.value, password.value)
    } else if (!(await signUp(email.value, password.value))) {
      checkEmail.value = true
      mode.value = 'in'
      return
    }
    const redirect = typeof route.query.redirect === 'string' && route.query.redirect.startsWith('/') ? route.query.redirect : '/'
    router.replace(redirect)
  } catch (e) {
    error.value = e?.message || 'That did not work. Try again.'
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
/* A soft light behind the jar: at the top on a phone, in the panel on a laptop. */
.side { background: radial-gradient(circle at 50% 22%, rgb(var(--accent) / 0.12) 0%, rgb(var(--ground) / 0) 46%); padding-top: env(safe-area-inset-top, 0px); }
.aside { background-image: radial-gradient(circle at 50% 42%, rgb(var(--accent) / 0.18) 0%, rgb(var(--side) / 0) 52%); }
@media (min-width: 1024px) { .side { background: none; } }
.back-bar { padding-left: max(0.75rem, env(safe-area-inset-left, 0px)); padding-right: max(0.75rem, env(safe-area-inset-right, 0px)); }
@media (min-width: 1024px) { .back-bar { padding: 1rem 2rem 0; } }
</style>
