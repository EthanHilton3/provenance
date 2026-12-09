// U1: the frame's rules (lib/shell.js, backRow.js, floatingAdd.js, review.js, scrollRestore.js, scrolledTitle.js), and the wiring
// read from the source: every signed-in page has its name and tab, a title the bar can show, and no old Back button.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { PAGES, TABS, initialOf, pageMeta, tabActive, tabFor, titleFor } from './shell.js'
import { backPlan, isAppPage, nameOfPath } from './backRow.js'
import { SCROLL_STEP, TOP_ZONE, plusHidden } from './floatingAdd.js'
import { MIN_GAP_MS, POLL_MS, mayRefresh, review, reviewCount, reviewWords, noteJobs, clearReview, refreshReview, shouldPoll } from './review.js'
import { hasRoom, scrollBehavior } from './scrollRestore.js'
import { titleGone } from './scrolledTitle.js'

const src = join(dirname(fileURLToPath(import.meta.url)), '..')
const read = (...p) => readFileSync(join(src, ...p), 'utf8')
const template = (...p) => read(...p).split(/<script|<style/)[0].replace(/<!--[\s\S]*?-->/g, '')

// ---- the tabs and the titles ----

test('the three tabs are Collections, Items and Sets, and Collections is home', () => {
  assert.deepEqual(TABS.map((t) => [t.label, t.to, t.icon]), [['Collections', '/', 'collections'], ['Items', '/items', 'items'], ['Sets', '/sets', 'sets']])
})

test('tabFor: a sub-page lights its parent tab, and the pages outside the tabs light none', () => {
  const lit = (name) => tabFor(name)?.id ?? null
  assert.equal(lit('collections'), 'collections')
  assert.equal(lit('collection'), 'collections')
  assert.equal(lit('items'), 'items')
  for (const n of ['item', 'occasion', 'person', 'group', 'intake', 'review', 'add', 'scan']) assert.equal(lit(n), 'items', n)
  assert.equal(lit('sets'), 'sets')
  assert.equal(lit('set'), 'sets')
  assert.equal(lit('notfound'), null)
  for (const n of ['welcome', 'login', 'shared', 'kit', 'nope', undefined]) assert.equal(lit(n), null, String(n))
  // tabActive reads the same rule, one tab at a time
  assert.deepEqual(TABS.filter((t) => tabActive(t, 'set')).map((t) => t.id), ['sets'])
  assert.deepEqual(TABS.filter((t) => tabActive(t, 'login')), [])
})

test('titleFor names the page, then Provenance', () => {
  assert.equal(titleFor('Items'), 'Items · Provenance')
  assert.equal(titleFor('Check the card'), 'Check the card · Provenance')
  assert.equal(titleFor(''), 'Provenance')
  assert.equal(titleFor(undefined), 'Provenance')
})

test('every page has a name, and pageMeta carries it with the route\'s own flags', () => {
  for (const [name, p] of Object.entries(PAGES)) assert.ok(p.title && p.title.trim(), name)
  assert.deepEqual(pageMeta('items'), { title: 'Items', tab: 'items' })
  assert.deepEqual(pageMeta('collection', { wide: true }), { title: 'Collection', tab: 'collections', wide: true })
  assert.equal(pageMeta('about').account, 'about')
  assert.equal(pageMeta('account').account, 'main')
})

test('the Account button shows the first letter of the email, as a capital', () => {
  assert.equal(initialOf('ethan@example.com'), 'E')
  assert.equal(initialOf('  zed@example.com'), 'Z')
  assert.equal(initialOf(''), '?')
  assert.equal(initialOf(undefined), '?')
  assert.equal(initialOf(null), '?')
})

test('the routes: every signed-in page takes its meta from PAGES, Items is /items, and an unknown address says so', () => {
  const router = read('router.js')
  const names = [...router.matchAll(/name: '(\w+)'/g)].map((m) => m[1])
  const bare = new Set(['shared', 'welcome', 'login', 'kit'])
  for (const n of names.filter((n) => !bare.has(n))) {
    assert.ok(PAGES[n], `${n} has a name and a tab in PAGES`)
    assert.match(router, new RegExp(`name: '${n}'[^\\n]*meta: pageMeta\\('${n}'`), `${n}'s route uses it`)
  }
  assert.match(router, /path: '\/', name: 'collections'/)
  assert.match(router, /path: '\/collections', redirect: '\/'/)
  assert.match(router, /path: '\/items', name: 'items'/)
  assert.match(router, /path: '\/:rest\(\.\*\)\*', name: 'notfound', component: \(\) => import\('\.\/views\/NotFoundView\.vue'\)/)
  assert.doesNotMatch(router, /redirect: '\/' \},\s*\],/)   // no silent redirect to the app at the end
  assert.match(router, /document\.title = titleFor\(to\.meta\.title\)/)
  assert.match(router, /scrollBehavior,/)
  assert.match(template('views/NotFoundView.vue'), /Nothing here[\s\S]*<Button to="\/">/)
})

// ---- the back row ----

test('backPlan: history when the entry before is this app\'s, otherwise the parent\'s address', () => {
  const parent = { name: 'Items', to: '/items' }
  assert.deepEqual(backPlan({ back: '/items' }, parent), { history: true, to: '/items', name: 'Items' })
  assert.deepEqual(backPlan({ back: '/items?x=1' }, parent), { history: true, to: '/items', name: 'Items' })
  // Opened from a link, a bookmark or a fresh tab: nothing of ours behind it
  assert.deepEqual(backPlan({ back: null }, parent), { history: false, to: '/items', name: 'Items' })
  assert.deepEqual(backPlan({}, parent), { history: false, to: '/items', name: 'Items' })
  assert.deepEqual(backPlan(null, parent), { history: false, to: '/items', name: 'Items' })
  assert.deepEqual(backPlan(undefined, parent), { history: false, to: '/items', name: 'Items' })
  // The front door, the log-in page and a shared link are not places to go back to
  for (const back of ['/welcome', '/login', '/login?redirect=%2Fitems', '/signin', '/s/abc', 'https://example.com/', '//evil.example/x']) {
    assert.equal(backPlan({ back }, parent).history, false, back)
  }
})

test('backPlan: the words say where the tap goes, so an item opened from a collection says Collection, not Items', () => {
  const parent = { name: 'Items', to: '/items' }
  assert.equal(backPlan({ back: '/collections/c1' }, parent).name, 'Collection')
  assert.equal(backPlan({ back: '/sets/s1' }, parent).name, 'Set')
  assert.equal(backPlan({ back: '/' }, parent).name, 'Collections')
  assert.equal(backPlan({ back: '/sets' }, parent).name, 'Sets')
  assert.equal(backPlan({ back: '/intake' }, { name: 'Items', to: '/items' }).name, 'Review')
  // A collection inside a collection: back to the parent's own name when that is where history leads
  assert.deepEqual(backPlan({ back: '/collections/p1' }, { name: 'Trigun', to: '/collections/p1' }), { history: true, to: '/collections/p1', name: 'Trigun' })
  // an address we cannot name keeps the parent's name
  assert.equal(backPlan({ back: '/somewhere-else' }, parent).name, 'Items')
})

test('isAppPage and nameOfPath', () => {
  assert.equal(isAppPage('/items/abc'), true)
  assert.equal(isAppPage('/'), true)
  assert.equal(isAppPage(''), false)
  assert.equal(isAppPage(undefined), false)
  assert.equal(nameOfPath('/items/new'), 'Add an item')
  assert.equal(nameOfPath('/intake/j1'), 'Check the card')
  assert.equal(nameOfPath('/items'), 'Items')
})

test('the pages that open from a list have the back row, and the old ad-hoc Back buttons are gone', () => {
  const rows = { CollectionView: 'backName', SetView: 'name="Sets"', GroupingView: 'name="Items"', ItemDetailView: 'name="Items"', IntakeView: 'name="Items"',
    ReviewView: 'name="Review"', ScanView: 'name="Items"', AddItemView: 'name="Items"' }
  for (const [v, bit] of Object.entries(rows)) {
    const t = template('views', `${v}.vue`)
    assert.match(t, /<BackRow\b/, v)
    assert.ok(t.includes(bit), `${v}: ${bit}`)
    assert.doesNotMatch(t, /class="[^"]*\bback\b[^"]*"/, `${v}: no old Back button`)
    assert.doesNotMatch(read('views', `${v}.vue`), /\.back \{/, `${v}: its style went too`)
  }
  const row = template('components/BackRow.vue')
  assert.match(row, /data-back-row/)
  assert.match(row, /<slot \/>/)                      // the page's buttons at the right
  assert.match(read('components/BackRow.vue'), /history\.state/)
})

test('nothing links "/" meaning Items any more', () => {
  const found = []
  const walk = (d) => readdirSync(join(src, d), { withFileTypes: true }).forEach((e) => {
    const rel = `${d}/${e.name}`
    if (e.isDirectory()) return walk(rel)
    if (!/\.(vue|js)$/.test(e.name) || /\.test\.js$/.test(e.name) || /KitView|AccountSheet/.test(e.name)) return  // the Account sheet goes home on purpose
    const t = read(rel)
    if (/to="\/"[^>]*>(Back to )?Items|"\/">Open Items|replace\('\/'\)/.test(t)) found.push(rel)
  })
  for (const d of ['views', 'components']) walk(d)
  assert.deepEqual(found, [])
})

// ---- the floating + ----

test('plusHidden: down hides it, up shows it, a tremor changes nothing, and the top of the page never hides it', () => {
  assert.equal(plusHidden(false, 100, 100 + SCROLL_STEP), true)
  assert.equal(plusHidden(false, 300, 340), true)
  assert.equal(plusHidden(true, 340, 340 - SCROLL_STEP), false)
  assert.equal(plusHidden(true, 340, 300), false)
  assert.equal(plusHidden(false, 300, 300 + SCROLL_STEP - 1), false, 'a tremor down does not hide it')
  assert.equal(plusHidden(true, 300, 300 + SCROLL_STEP - 1), true, 'nor does it bring it back')
  assert.equal(plusHidden(true, 300, 300 - (SCROLL_STEP - 1)), true)
  assert.equal(plusHidden(false, 0, TOP_ZONE), false, 'near the top it is always shown')
  assert.equal(plusHidden(true, 80, TOP_ZONE - 1), false)
  assert.equal(plusHidden(false, 20, 20 + SCROLL_STEP + 4), false)
})

test('plusHidden: under reduced motion it stays put', () => {
  assert.equal(plusHidden(false, 100, 400, { reduced: true }), false)
  assert.equal(plusHidden(true, 100, 400, { reduced: true }), false)
})

test('the floating +: 56 px, radius 18, 18 px in and 16 px above the tab bar, 200 ms ease-out, phone only, named by what it does', () => {
  const f = read('components/FloatingAdd.vue')
  assert.match(f, /right: 18px; bottom: calc\(var\(--pv-nav-h\) \+ 16px\)/)
  assert.match(f, /width: 56px; height: 56px; border: 0; border-radius: 18px/)
  assert.match(f, /box-shadow: 0 10px 24px rgb\(var\(--pv-photo-scrim\) \/ 0\.35\)/)
  assert.match(f, /transition: transform 0\.2s ease-out/)
  assert.match(f, /class="floating-add"/)
  assert.match(f, /@media \(min-width: 1024px\) \{ \.floating-add \{ display: none; \} \}/)
  assert.match(f, /:aria-label="label"/)
  assert.match(f, /<Icon name="plus" :size="28" :stroke="2\.2" \/>/)
  const labels = { 'views/CollectionsView.vue': 'New collection', 'views/ItemsView.vue': 'Add items', 'views/SetsView.vue': 'New set', 'views/CollectionView.vue': 'Add to this collection' }
  for (const [f2, label] of Object.entries(labels)) assert.match(template(f2), new RegExp(`<FloatingAdd[^>]*label="${label}"`), f2)
  // never on a set's page or an item page
  for (const f2 of ['views/SetView.vue', 'views/ItemDetailView.vue']) assert.doesNotMatch(read(f2), /FloatingAdd/, f2)
  // Items' + opens the Add items sheet (U2), the same as the button beside the title
  assert.match(template('views/ItemsView.vue'), /<FloatingAdd label="Add items"[^>]*@click="openAdd"/)
})

// ---- photos waiting ----

test('reviewCount: jobs that need a check or failed count; queued, processing, done and discarded do not', () => {
  const jobs = ['needs_review', 'needs_review', 'failed', 'queued', 'processing', 'done', 'discarded'].map((status, i) => ({ id: `j${i}`, status }))
  assert.equal(reviewCount(jobs), 3)
  assert.equal(reviewCount([]), 0)
  assert.equal(reviewCount(undefined), 0)
})

test('reviewWords: "2 photos waiting for you", "1 photo waiting for you", nothing for none', () => {
  assert.equal(reviewWords(2), '2 photos waiting for you')
  assert.equal(reviewWords(1), '1 photo waiting for you')
  assert.equal(reviewWords(0), '')
})

test('mayRefresh: never twice at once, and never faster than the intake list\'s quickest poll (2 s)', () => {
  assert.equal(MIN_GAP_MS, 2000)
  assert.match(read('lib/intake.js'), /min = 2000/, 'the same floor as the intake list')
  assert.equal(mayRefresh(5000, 0, false), true, 'the first ask')
  assert.equal(mayRefresh(5000, 4000, false), false)
  assert.equal(mayRefresh(5000 + MIN_GAP_MS, 5000, false), true)
  assert.equal(mayRefresh(9000, 1000, true), false, 'one already on its way')
})

test('noteJobs and clearReview keep the count the rail and Items read', () => {
  noteJobs([{ status: 'needs_review' }, { status: 'queued' }, { status: 'failed' }])
  assert.equal(review.count, 2)
  assert.equal(review.loaded, true)
  clearReview()
  assert.equal(review.count, 0)
  assert.equal(review.loaded, false)
})

test('the rail shows the notice only when photos wait, and App asks on navigation and when the tab is visible, on a laptop', () => {
  const rail = template('components/SideRail.vue')
  assert.match(rail, /<section v-if="review\.count > 0"[^>]*data-review-notice>/)
  assert.match(rail, /reviewWords\(review\.count\)/)
  assert.match(rail, /<RouterLink to="\/intake"[^>]*>Review them<\/RouterLink>/)
  const app = read('App.vue')
  assert.match(app, /watch\(\(\) => \[route\.fullPath, auth\.user\?\.id\], look\)/)
  assert.match(app, /addEventListener\('visibilitychange', look\)/)
  assert.match(app, /min-width: 1024px/)
  // Items counts with the same module
  assert.match(read('views/ItemsView.vue'), /import \{ forgetReview, readingDelay, review, refreshReview \} from '\.\.\/lib\/review'/)
})

// ---- the page title, the scroll and the frame ----

test('titleGone: the name shows in the bar once the big title has scrolled up under it, never while it is below the screen', () => {
  assert.equal(titleGone(false, 20, 52), true)
  assert.equal(titleGone(false, -80, 52), true)
  assert.equal(titleGone(true, 200, 52), false, 'still in view')
  assert.equal(titleGone(false, 900, 52), false, 'below the screen: a short page')
})

test('hasRoom: Back waits for the list to be tall enough to scroll to where it was', () => {
  assert.equal(hasRoom(0, 600, 800), true, 'the top is always there')
  assert.equal(hasRoom(1500, 900, 800), false)   // the list has not come in yet
  assert.equal(hasRoom(1500, 2400, 800), true)
  assert.equal(hasRoom(1500, 2300, 800), true)
})

test('the frame: a bar and a tab bar under 1024 px, the rail from 1024, the bar\'s name fading in over 150 ms', () => {
  const bar = read('components/AppHeader.vue')
  assert.match(bar, /fixed inset-x-0 top-0 z-30[^"]*lg:hidden/)
  assert.match(bar, /h-\[52px\]/)
  assert.match(bar, /duration-150/)
  assert.match(bar, /aria-hidden="true" data-bar-title/)
  assert.match(bar, /aria-label="Account"/)
  const tabs = read('components/BottomNav.vue')
  assert.match(tabs, /fixed inset-x-0 bottom-0 z-30[^"]*lg:hidden/)
  assert.match(tabs, /h-14 /)
  assert.match(tabs, /tab-bounce/)
  assert.match(read('components/SideRail.vue'), /w-\[248px\][^"]*bg-side[^"]*lg:flex/)
  const css = read('style.css')
  assert.match(css, /--pv-nav-h: calc\(56px \+ env\(safe-area-inset-bottom, 0px\)\)/)
  assert.match(css, /--pv-rail-w: 248px/)
  assert.match(css, /@keyframes pv-tab-bounce/)
  // The page leaves room for the bar above and the tab bar and + below
  assert.match(css, /\.app\.framed \.app-body \{ padding-top: var\(--pv-head-h\); padding-left: var\(--pv-rail-w\); \}/)
  assert.match(css, /padding-bottom: calc\(var\(--pv-nav-h\) \+ 96px\)/)
  // The front door, the log-in page and a shared link keep their own bar
  assert.match(template('App.vue'), /<RouterView v-if="route\.meta\.bare" \/>/)
})

test('every signed-in page has one big title the bar can follow, with data-page-title', () => {
  for (const f of ['components/ui/ListTop.vue', 'views/NotFoundView.vue', 'views/AddItemView.vue', 'views/IntakeView.vue', 'views/ReviewView.vue',
    'views/ScanView.vue', 'views/ItemDetailView.vue', 'views/CollectionView.vue', 'views/SetView.vue', 'views/GroupingView.vue']) {
    const t = template(f)
    const h1s = [...t.matchAll(/<h1\b[^>]*>/g)].map((m) => m[0])
    assert.ok(h1s.length >= 1, f)
    for (const h of h1s) assert.match(h, /data-page-title/, `${f}: ${h}`)
  }
  assert.match(read('lib/scrolledTitle.js'), /querySelector\('\[data-page-title\]'\)/)
})

test('the Account sheet: you, On your phone, Your data, About, Credits and Sign out; no theme row; /about and /account open it over home', () => {
  const t = template('components/AccountSheet.vue')
  for (const bit of ['data-account-email', 'On your phone', 'Add to Home Screen', 'Your data', 'OpenAI', 'About Provenance', 'Credits', '<TmdbCredit', 'Open Library', 'UPCitemdb', 'data-sign-out']) {
    assert.ok(t.includes(bit), bit)
  }
  assert.doesNotMatch(t, /theme|Look\b/i)
  assert.match(read('router.js'), /if \(to\.meta\.account && auth\.user\) openAccount\(to\.meta\.account\)/)
  assert.match(read('components/AccountSheet.vue'), /if \(route\.meta\.account\) router\.replace\('\/'\)/)
  // The bar's About and Sign out went, and the catalog card's Credits link opens the sheet in place
  assert.doesNotMatch(template('App.vue'), /About|Sign out/)
  assert.match(read('components/CatalogMatch.vue'), /@click="openAccount\('credits'\)"/)
  assert.equal(readdirSync(join(src, 'views')).includes('AboutView.vue'), false)
})

// ---- U1 review fixes ----

test('review fix: a count asked for before sign-out is dropped, and does not hold up the next person\'s first ask', async () => {
  clearReview()
  let answer
  const slow = refreshReview(() => new Promise((r) => { answer = r }))
  clearReview() // signed out while it was on its way
  const fresh = await refreshReview(async () => [{ status: 'needs_review' }])
  assert.equal(fresh, 1, 'the new session asks at once')
  answer([{ status: 'failed' }, { status: 'failed' }, { status: 'needs_review' }])
  await slow
  assert.equal(review.count, 1, 'the old session\'s answer is not shown')
  clearReview()
})

test('review fix: the rail asks again while the tab stays visible on a laptop, with one timer that stops', () => {
  assert.equal(POLL_MS, 15000)
  assert.match(read('lib/intake.js'), /max = 15000/, 'the intake list\'s slowest poll')
  assert.equal(shouldPoll({ signedIn: true, wide: true, hidden: false }), true)
  assert.equal(shouldPoll({ signedIn: false, wide: true, hidden: false }), false, 'signed out: never')
  assert.equal(shouldPoll({ signedIn: true, wide: false, hidden: false }), false, 'a phone has no rail')
  assert.equal(shouldPoll({ signedIn: true, wide: true, hidden: true }), false, 'a hidden tab stops')
  const app = read('App.vue')
  assert.match(app, /function look\(\) \{\s*stopPoll\(\)\s*if \(!polling\(\)\) return/, 'one timer at most: cleared before anything else')
  assert.match(app, /timer = setTimeout\(look, POLL_MS\)/)
  assert.match(app, /onBeforeUnmount\(\(\) => \{\s*stopPoll\(\)/)
  assert.match(app, /watch\(\(\) => auth\.user\?\.id, \(now, was\) => \{ if \(now !== was\) clearReview\(\) \}\)/)
})

test('review fix: a scroll wait overtaken by a later navigation never scrolls the page now showing', async () => {
  const saved = { globalThis: { document: globalThis.document, window: globalThis.window, requestAnimationFrame: globalThis.requestAnimationFrame } }
  globalThis.document = { documentElement: { scrollHeight: 900 }, body: { scrollHeight: 900 } } // the list has not come in yet
  globalThis.window = { innerHeight: 800 }
  globalThis.requestAnimationFrame = (f) => setTimeout(f, 5)
  try {
    const back = scrollBehavior({}, {}, { left: 0, top: 1500 })
    assert.deepEqual(scrollBehavior({}, {}, null), { top: 0 }, 'a tab tapped meanwhile')
    assert.equal(await back, false, 'the old wait gives up')
    const again = scrollBehavior({}, {}, { left: 0, top: 1500 })
    globalThis.document.documentElement.scrollHeight = 2400
    assert.deepEqual(await again, { left: 0, top: 1500 }, 'with no later navigation it still lands')
  } finally {
    Object.assign(globalThis, saved.globalThis)
  }
})

test('review fix: bars that stick to the bottom of a signed-in page sit above the phone\'s tab bar', () => {
  // The item's Save and Cancel while editing: U3 moved them into the Edit sheet's footer, so the page has no sticky bar.
  assert.doesNotMatch(read('views/ItemDetailView.vue'), /\.sticky \{|bottom: var\(--pv-nav-h\)/)
  assert.match(template('components/item/EditItemSheet.vue'), /<template v-if="draft && !conflict" #footer>[\s\S]*data-edit-save/)
  // A thank-you list's Select bar.
  assert.match(template('views/GroupingView.vue'), /class="sticky bottom-\[calc\(var\(--pv-nav-h\)\+12px\)\][^"]*"[^>]*data-select-bar/)
  // The review screen's save bar keeps clear of the home indicator where there is no tab bar (an iPad from 1024 px).
  assert.match(read('components/IntakeGrid.vue'), /\.save-bar \{[^}]*bottom: var\(--pv-nav-h\)[^}]*env\(safe-area-inset-bottom, 0px\) - var\(--pv-nav-h\)/)
  // Nothing else in a signed-in page sticks to bottom 0 under the tab bar.
  const offenders = []
  const walk = (dir) => readdirSync(join(src, dir), { withFileTypes: true }).forEach((e) => {
    const rel = join(dir, e.name)
    if (e.isDirectory()) return walk(rel)
    if (!/\.vue$/.test(e.name) || /KitView|SharedCollectionView|WelcomeView|SignInView/.test(e.name)) return
    if (/sticky[^;"]*;?\s*bottom: 0\b|class="[^"]*\bsticky\b[^"]*\bbottom-(0|1|2|3|4)\b/.test(read(rel))) offenders.push(rel)
  })
  walk('views'); walk('components')
  assert.deepEqual(offenders, [])
})
