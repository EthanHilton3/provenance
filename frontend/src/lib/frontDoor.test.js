// U6: the front page (/welcome) and the log-in page. The router's one rule (who goes where), the page's sections, one Log in
// button look, the same content on a phone and a laptop, and no calls to a server from the front page.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { gate } from './gate.js'
import { CREDITS, HERO, PRIVATE, STEPS, TABS, ADDS_UP, CARD } from './frontDoor.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const template = (...p) => read(...p).split(/<script|<style/)[0].replace(/<!--[\s\S]*?-->/g, '')
const page = template('views', 'WelcomeView.vue')

const at = (name, fullPath, meta = {}) => ({ name, fullPath, meta })
const WELCOME = at('welcome', '/welcome', { public: true, bare: true })
const LOGIN = at('login', '/login', { public: true, bare: true })

// ---- the redirect rules ----

test('signed out: the home address goes to the front page, not to the log-in form', () => {
  assert.deepEqual(gate(at('collections', '/'), false), { name: 'welcome' })
})

test('signed out: any other private page goes to log in and remembers where you were going', () => {
  assert.deepEqual(gate(at('item', '/items/abc'), false), { name: 'login', query: { redirect: '/items/abc' } })
  assert.deepEqual(gate(at('about', '/about'), false), { name: 'login', query: { redirect: '/about' } })
})

test('signed out: the front page and the log-in page are open', () => {
  assert.equal(gate(WELCOME, false), undefined)
  assert.equal(gate(LOGIN, false), undefined)
})

test('signed in: the front page and the log-in page go to the app; everything else is open', () => {
  assert.deepEqual(gate(WELCOME, true), { name: 'collections' })
  assert.deepEqual(gate(LOGIN, true), { name: 'collections' })
  assert.equal(gate(at('collections', '/'), true), undefined)
  assert.equal(gate(at('item', '/items/abc'), true), undefined)
})

test('the router runs the rule after the session is read, with welcome and login as public bare routes', () => {
  const router = read('router.js')
  assert.match(router, /router\.beforeEach\(async \(to\) => \{\s*await authReady\s*return gate\(to, Boolean\(auth\.user\)\)/)
  assert.match(router, /path: '\/welcome', name: 'welcome'[^\n]*meta: \{ public: true, bare: true \}/)
  assert.match(router, /path: '\/login', name: 'login'[^\n]*meta: \{ public: true, bare: true \}/)
  assert.match(router, /path: '\/signin', redirect:/, 'the old address still arrives')
})

test('signing out lands on the front page, and an expired session on the log-in page', () => {
  const app = read('App.vue')
  assert.match(read('components', 'AccountSheet.vue'), /await signOut\(\)\s*clearReview\(\)\s*accountOpen\.value = false\s*await router\.replace\(\{ name: 'welcome' \}\)/)
  assert.match(read('lib', 'backend.js'), /router\.replace\(\{ name: 'login', query: \{ redirect: here\.fullPath, expired: '1' \} \}\)/)
  // The app's bar and page column are for the app: the two bare pages bring their own.
  assert.match(app, /<RouterView v-if="route\.meta\.bare" \/>/)
})

// ---- the page's sections ----

test('the front page has a top bar that stays put, the hero, three steps, three tabs, the privacy card and the closing', () => {
  assert.match(page, /<header class="sticky top-0 z-10[^"]*"[^>]*data-top-bar>/)
  assert.match(page, /data-section="hero"/)
  assert.match(page, /<h1 id="hero-h"[^>]*>\{\{ HERO\.headline \}\}/)
  assert.match(page, /id="how"[^>]*data-section="how"/)
  assert.match(page, /v-for="\(step, i\) in STEPS"/)
  assert.match(page, /data-section="tabs"/)
  assert.match(page, /data-section="private"/)
  assert.match(page, /<footer[^>]*data-section="closing"/)
  assert.equal(STEPS.length, 3)
  assert.deepEqual(TABS.map((t) => t.name), ['Collections', 'Items', 'Sets'])
  assert.deepEqual(TABS.map((t) => t.icon), ['collections', 'items', 'sets'])
  // Each step has its own picture.
  for (const c of ['StepScan', 'StepCard', 'StepAddsUp']) assert.match(page, new RegExp(`<${c}\\b`))
})

test('the order is the board\'s: bar, hero, how it works, tabs, private, closing', () => {
  const order = ['data-top-bar', 'data-section="hero"', 'data-section="how"', 'data-section="tabs"', 'data-section="private"', 'data-section="closing"']
  const at = order.map((s) => page.indexOf(s))
  assert.ok(at.every((i) => i >= 0))
  assert.deepEqual([...at].sort((a, b) => a - b), at)
})

test('the pictures show the board\'s sample: a barcode read, a box set with its films ticked, set progress and thank-yous', () => {
  assert.equal(CARD.films.length, 3)
  assert.equal(ADDS_UP.sets.length, 2)
  assert.ok(ADDS_UP.sets.every((s) => s.have <= s.of))
  assert.match(ADDS_UP.occasion.chip, /thank-yous/)
  assert.match(template('components', 'welcome', 'StepScan.vue'), /name="barcode"/)
})

test('the credits: TMDB with its logo and notice, and Open Library (no IGDB until games have a catalog, Ethan 2026-12-04)', () => {
  const tmdb = template('components', 'TmdbCredit.vue')
  assert.match(tmdb, /src="\/tmdb\.svg" alt="TMDB"/)
  assert.match(tmdb, /not endorsed,\s+certified, or otherwise approved by TMDB/)
  assert.match(page, /<TmdbCredit\b/)
  assert.deepEqual(CREDITS.map((c) => c.name), ['Open Library'])
  assert.doesNotMatch(page, /IGDB/)
  assert.match(page, /v-for="c in CREDITS"/)
  // The Account sheet (where About and Credits live since U1) shows the same one, not its own copy.
  assert.match(template('components', 'AccountSheet.vue'), /<TmdbCredit\b/)
})

test('the jar is above the headline on a phone and to the right of the words, 300 px, on a laptop', () => {
  assert.match(page, /class="[^"]*\border-first\b[^"]*lg:order-2[^"]*"[^>]*>\s*<BellJar :size="128" class="h-32 w-32 lg:h-\[300px\] lg:w-\[300px\]"/)
  assert.match(page, /class="[^"]*lg:order-1[^"]*"/)
})

test('phone and laptop have the same content: nothing on the page is hidden at one width and not the other', () => {
  assert.doesNotMatch(page, /\blg:hidden\b/)
  assert.doesNotMatch(page, /(?<![:\w-])hidden\b/)
  assert.doesNotMatch(page, /\blg:(inline|block|flex)\b[^"]*"[^>]*>\s*\{\{/, 'no laptop-only text')
})

// ---- one Log in look ----

test('every Log in on the front page is the same green primary button', () => {
  const buttons = [...page.matchAll(/<Button\b[^>]*data-log-in="(\w+)"[^>]*>\s*Log in\s*<\/Button>/g)]
  assert.deepEqual(buttons.map((m) => m[1]), ['top', 'hero', 'bottom'])
  for (const [tag] of buttons) {
    assert.match(tag, /to="\/login"/)
    assert.doesNotMatch(tag, /variant=/, 'the default look is primary')
  }
  // No other control on the page says Log in.
  assert.equal([...page.matchAll(/>\s*Log in\s*</g)].length, 3)
  // The Button's default is the green one, and the log-in form's own button is that same class.
  assert.match(read('components', 'ui', 'Button.vue'), /variant: \{ type: String, default: 'primary' \}/)
  assert.match(template('views', 'SignInView.vue'), /<button class="btn btn-primary btn-block[^"]*"[^>]*data-log-in="form"/)
})

test('the log-in page: the wordmark goes back to the front page, an 80 px jar over "Welcome back", Create account stays', () => {
  const login = template('views', 'SignInView.vue')
  assert.match(login, /<Wordmark back to="\/welcome"/)
  assert.match(login, /<BellJar :size="80"/)
  assert.match(read('lib', 'frontDoor.js'), /headline: 'Welcome back'/)
  assert.match(login, /<Segmented\b/)
  assert.match(read('views', 'SignInView.vue'), /label: 'Create account'/)
  // From 1024 px a panel with the big jar and the headline beside the form.
  assert.match(login, /<section class="aside hidden[^"]*lg:flex"[^>]*aria-hidden="true">\s*<BellJar :size="150"/)
  assert.match(login, new RegExp(String.raw`\{\{ HERO\.headline \}\}`))
  assert.equal(HERO.headline, 'Know exactly what you have.')
})

test('the wordmark links to the front page', () => {
  assert.match(read('components', 'Wordmark.vue'), /to: \{ type: \[String, Object\], default: '\/welcome' \}/)
  assert.match(page, /<Wordmark to="\/welcome"/)
})

// ---- no server ----

test('the front page calls no server: no api, auth, supabase or catalog import, no fetch, and fixed sample data', () => {
  const files = ['views/WelcomeView.vue', 'components/Wordmark.vue', 'components/TmdbCredit.vue', 'lib/frontDoor.js',
    ...readdirSync(join(src, 'components', 'welcome')).map((f) => `components/welcome/${f}`)]
  for (const f of files) {
    const text = read(...f.split('/'))
    const imports = [...text.matchAll(/from '([^']+)'/g)].map((m) => m[1])
    for (const i of imports) assert.doesNotMatch(i, /\/(api|backend|auth|supabase|catalog|intake|photos|uploads)$/, `${f} imports ${i}`)
    assert.doesNotMatch(text, /\bfetch\(|XMLHttpRequest|\bapi\.|supabase|useRoute\(\)\.query|onMounted\(async/, f)
    // Only anchors leave the page; nothing is loaded from elsewhere.
    assert.doesNotMatch(text, /<(img|script|iframe|link)\b[^>]*(src|href)="https?:/, f)
  }
  assert.doesNotMatch(read('lib', 'frontDoor.js'), /^import /m)
})

test('the sample data is made up: no price, no email, no person', () => {
  const all = JSON.stringify({ HERO, PRIVATE, STEPS, TABS, ADDS_UP, CARD })
  assert.doesNotMatch(all, /[$€£]\s?\d|@|\d{2,}\.\d{2}/)
})

// ---- U6 review ----

test('every text file under src is valid UTF-8 (a label saved as Windows-1252 shows a replacement character)', () => {
  const walk = (d) => readdirSync(d).flatMap((n) => {
    const p = join(d, n)
    return statSync(p).isDirectory() ? walk(p) : /\.(vue|js|css|html|json|svg|md)$/.test(n) ? [p] : []
  })
  const bad = []
  for (const f of walk(src)) {
    try { new TextDecoder('utf-8', { fatal: true }).decode(readFileSync(f)) } catch { bad.push(f.slice(src.length + 1)) }
  }
  assert.deepEqual(bad, [])
  assert.match(read('views', 'SignInView.vue'), /'One moment…'/)
})

test('signed out, the home address goes to the front page whatever follows it (a query or a hash)', () => {
  assert.deepEqual(gate({ name: 'collections', fullPath: '/?ref=x', path: '/', meta: {} }, false), { name: 'welcome' })
  assert.deepEqual(gate({ name: 'collections', fullPath: '/#top', path: '/', meta: {} }, false), { name: 'welcome' })
  // Another private page still keeps its way back.
  assert.deepEqual(gate({ name: 'item', fullPath: '/items/abc?x=1', path: '/items/abc', meta: {} }, false), { name: 'login', query: { redirect: '/items/abc?x=1' } })
})

test("the Account sheet holds About and Credits (U1), and says Items, never 'my things'", () => {
  const t = template('components', 'AccountSheet.vue')
  assert.match(t, /About Provenance/)
  assert.match(t, /Credits/)
  assert.doesNotMatch(t, /my things/i)
})

test('a log-in or log-out in another tab moves this one: signed out on a private page goes to the front page area, signed in on the front page goes to the app', async () => {
  const { reactive, nextTick } = await import('vue')
  const { followSession } = await import('./gate.js')
  const moves = []
  const route = { value: { name: 'item', fullPath: '/items/abc', meta: {} } }
  const router = { currentRoute: route, replace: (to) => moves.push(to) }
  const auth = reactive({ user: { id: 'u' } })
  const stop = followSession(router, auth)
  auth.user = null
  await nextTick()
  assert.deepEqual(moves.splice(0), [{ name: 'login', query: { redirect: '/items/abc' } }])
  route.value = { name: 'collections', fullPath: '/', path: '/', meta: {} }
  auth.user = { id: 'u' }
  await nextTick()
  assert.deepEqual(moves.splice(0), [], 'signing in on a private page changes nothing')
  auth.user = null
  await nextTick()
  assert.deepEqual(moves.splice(0), [{ name: 'welcome' }])
  route.value = { name: 'welcome', fullPath: '/welcome', meta: { public: true } }
  auth.user = { id: 'u' }
  await nextTick()
  assert.deepEqual(moves.splice(0), [{ name: 'collections' }])
  stop()
  auth.user = null
  await nextTick()
  assert.deepEqual(moves, [])
  assert.match(read('router.js'), /followSession\(router, auth\)/)
})
