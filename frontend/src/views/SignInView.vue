<template>
  <div class="signin">
    <div class="intro">
      <h1 class="page-title">Provenance</h1>
      <p class="page-lede">Know exactly what you own, and where it came from.</p>
    </div>

    <form class="card card-pad stack" @submit.prevent="submit">
      <Segmented :model-value="mode" label="Sign in or create an account" :options="MODES" @update:model-value="switchTo" />

      <Message v-if="!configured" tone="stop" live="none">
        Supabase isn't set up: add VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY to frontend/.env.local and restart the dev server.
      </Message>
      <Message v-else-if="route.query.expired" tone="info">Your session ended. Sign in again to carry on.</Message>

      <label class="form-row">
        <span>Email</span>
        <input v-model.trim="email" class="input" type="email" autocomplete="email" inputmode="email" required />
      </label>
      <label class="form-row">
        <span>Password</span>
        <input v-model="password" class="input" type="password" :autocomplete="mode === 'up' ? 'new-password' : 'current-password'"
          :minlength="mode === 'up' ? 8 : undefined" required />
        <small v-if="mode === 'up'" class="muted small">At least 8 characters.</small>
      </label>

      <Message v-if="error" tone="stop">{{ error }}</Message>
      <Message v-if="checkEmail" tone="info" live="status">
        Check {{ email }} for a confirmation link, then come back and sign in.
      </Message>

      <button class="btn btn-primary btn-block" :disabled="busy || !configured">
        {{ busy ? 'One moment…' : mode === 'in' ? 'Sign in' : 'Create account' }}
      </button>
    </form>
  </div>
</template>

<script setup>
import Segmented from '../components/ui/Segmented.vue'
import Message from '../components/ui/Message.vue'
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { signIn, signUp } from '../lib/auth'
import { configured } from '../lib/supabase'

const route = useRoute()
const router = useRouter()
const MODES = [{ value: 'in', label: 'Sign in' }, { value: 'up', label: 'Create account' }]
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
.signin { display: grid; gap: 24px; padding-top: 12vh; max-width: 420px; margin: 0 auto; }
.intro { display: grid; gap: 6px; }
</style>
