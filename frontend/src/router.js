import { createRouter, createWebHistory } from 'vue-router'
import { legacyIntake } from './lib/addItems'
import { auth, authReady } from './lib/auth'
import { followSession, gate } from './lib/gate'
import { accountOpen, openAccount, pageMeta, titleFor } from './lib/shell'
import { scrollBehavior } from './lib/scrollRestore'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    // Collections is home (U1); Items is /items. Each page has its name and its tab in meta (lib/shell.js PAGES): the bar and the
    // browser tab read the name, the tab bar and the rail light the tab, so a sub-page lights its parent's.
    { path: '/', name: 'collections', component: () => import('./views/CollectionsView.vue'), meta: pageMeta('collections', { wide: true }) },
    { path: '/collections', redirect: '/' },
    { path: '/collections/:id', name: 'collection', component: () => import('./views/CollectionView.vue'), props: true, meta: pageMeta('collection', { wide: true }) },
    { path: '/items', name: 'items', component: () => import('./views/ItemsView.vue'), meta: pageMeta('items') },
    { path: '/items/new', name: 'add', component: () => import('./views/AddItemView.vue'), meta: pageMeta('add') },
    { path: '/items/:id', name: 'item', component: () => import('./views/ItemDetailView.vue'), props: true, meta: pageMeta('item', { wide: true }) },
    { path: '/scan', name: 'scan', component: () => import('./views/ScanView.vue'), meta: pageMeta('scan') },
    // Review (U2): the photos waiting. The old /intake?barcode=<code> (the scan page's "Photograph the box") is the Add items sheet on Items now.
    { path: '/intake', name: 'intake', component: () => import('./views/IntakeView.vue'), meta: pageMeta('intake'), beforeEnter: (to) => legacyIntake(to.query) },
    { path: '/intake/:id', name: 'review', component: () => import('./views/ReviewView.vue'), props: true, meta: pageMeta('review', { wide: true }) },
    // Account is a sheet over home, never a page: /about and /account (the old address) draw Collections and the frame opens the
    // sheet (App.vue); closing it goes to /.
    { path: '/about', name: 'about', component: () => import('./views/CollectionsView.vue'), meta: pageMeta('about', { wide: true }) },
    { path: '/account', name: 'account', component: () => import('./views/CollectionsView.vue'), meta: pageMeta('account', { wide: true }) },
    // Sets (S15a): the sets on my tab; a set's own page (S15b).
    { path: '/sets', name: 'sets', component: () => import('./views/SetsView.vue'), meta: pageMeta('sets', { wide: true }) },
    { path: '/sets/:id', name: 'set', component: () => import('./views/SetView.vue'), props: true, meta: pageMeta('set', { wide: true }) },
    // An occasion's and a person's page (S14b), opened from Items' Occasion and Person groups.
    { path: '/occasions/:id', name: 'occasion', component: () => import('./views/GroupingView.vue'), props: (r) => ({ kind: 'occasion', id: r.params.id }), meta: pageMeta('occasion', { wide: true }) },
    { path: '/people/:id', name: 'person', component: () => import('./views/GroupingView.vue'), props: (r) => ({ kind: 'person', id: r.params.id }), meta: pageMeta('person', { wide: true }) },
    // G1: a group's page (people who give together), opened from an item's From chips and Items by Person.
    { path: '/groups/:id', name: 'group', component: () => import('./views/GroupingView.vue'), props: (r) => ({ kind: 'group', id: r.params.id }), meta: pageMeta('group', { wide: true }) },
    // A collection shared by link: public and read-only, with the front door's top bar (bare, like the front page).
    // CK3: a collection inside it opens inside the link, /s/<token>/<collection id>.
    { path: '/s/:token/:cid?', name: 'shared', component: () => import('./views/SharedCollectionView.vue'), props: true, meta: { public: true, bare: true } },
    // The front door: a signed-out visitor's first page and the log-in page. Both are public and "bare": the whole width,
    // with their own top bar, not the app's bar and page column (App.vue).
    { path: '/welcome', name: 'welcome', component: () => import('./views/WelcomeView.vue'), meta: { public: true, bare: true } },
    { path: '/login', name: 'login', component: () => import('./views/SignInView.vue'), meta: { public: true, bare: true } },
    { path: '/signin', redirect: (to) => ({ name: 'login', query: to.query }) },
    // The component kit: a development page, left out of a build (import.meta.env.DEV is false there and Vite drops the branch).
    ...(import.meta.env.DEV
      ? [{ path: '/kit', name: 'kit', component: () => import('./views/KitView.vue'), meta: { public: true } }]
      : []),
    // An address that is nothing: a page that says so, with a way home (it was a silent redirect to Items).
    { path: '/:rest(.*)*', name: 'notfound', component: () => import('./views/NotFoundView.vue'), meta: pageMeta('notfound') },
  ],
  // Back to a list lands where it was (the page is given a moment to fill in); anything else starts at the top.
  scrollBehavior,
})

router.beforeEach(async (to) => {
  await authReady
  return gate(to, Boolean(auth.user))
})

// The browser tab reads "Items · Provenance". The front door and the log-in page keep the plain name.
router.afterEach((to) => {
  if (!accountOpen.value) document.title = titleFor(to.meta.title)
  // /about and /account: the sheet over home (signed in only; a signed-out visitor is on the log-in page by now).
  if (to.meta.account && auth.user) openAccount(to.meta.account)
})

followSession(router, auth)

export default router
