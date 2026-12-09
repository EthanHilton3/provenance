import { createRouter, createWebHistory } from 'vue-router'
import { auth, authReady } from './lib/auth'
import { followSession, gate } from './lib/gate'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'items', component: () => import('./views/ItemsView.vue') },
    { path: '/items/new', name: 'add', component: () => import('./views/AddItemView.vue') },
    { path: '/items/:id', name: 'item', component: () => import('./views/ItemDetailView.vue'), props: true },
    { path: '/scan', name: 'scan', component: () => import('./views/ScanView.vue') },
    { path: '/intake', name: 'intake', component: () => import('./views/IntakeView.vue') },
    { path: '/intake/:id', name: 'review', component: () => import('./views/ReviewView.vue'), props: true, meta: { wide: true } },
    { path: '/about', name: 'about', component: () => import('./views/AboutView.vue') },
    // Collections (S14a). Items stays at / until U1 makes Collections home; the top bar links here.
    { path: '/collections', name: 'collections', component: () => import('./views/CollectionsView.vue'), meta: { wide: true } },
    { path: '/collections/:id', name: 'collection', component: () => import('./views/CollectionView.vue'), props: true, meta: { wide: true } },
    // Sets (S15a): the sets on my tab; a set's own page (S15b).
    { path: '/sets', name: 'sets', component: () => import('./views/SetsView.vue'), meta: { wide: true } },
    { path: '/sets/:id', name: 'set', component: () => import('./views/SetView.vue'), props: true, meta: { wide: true } },
    // An occasion's and a person's page (S14b), opened from Items' Occasion and Person groups.
    { path: '/occasions/:id', name: 'occasion', component: () => import('./views/GroupingView.vue'), props: (r) => ({ kind: 'occasion', id: r.params.id }), meta: { wide: true } },
    { path: '/people/:id', name: 'person', component: () => import('./views/GroupingView.vue'), props: (r) => ({ kind: 'person', id: r.params.id }), meta: { wide: true } },
    // G1: a group's page (people who give together), opened from an item's From chips and Items by Person.
    { path: '/groups/:id', name: 'group', component: () => import('./views/GroupingView.vue'), props: (r) => ({ kind: 'group', id: r.params.id }), meta: { wide: true } },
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
    { path: '/:rest(.*)*', redirect: '/' },
  ],
  scrollBehavior: (_to, _from, saved) => saved || { top: 0 },
})

router.beforeEach(async (to) => {
  await authReady
  return gate(to, Boolean(auth.user))
})

followSession(router, auth)

export default router
