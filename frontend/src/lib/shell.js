// The app's frame (docs/VISUAL_DIRECTION.md section 5): the three tabs, which page lights which tab, the browser tab's
// title and the Account sheet's state. The tab bar (phone) and the side rail (laptop) both draw TABS, so they can't
// disagree. Plain JS with no component in it, so a test runs it without a browser.
import { ref } from 'vue'

/** Collections is home. `to` is the tab's address. */
export const TABS = [
  { id: 'collections', to: '/', label: 'Collections', icon: 'collections' },
  { id: 'items', to: '/items', label: 'Items', icon: 'items' },
  { id: 'sets', to: '/sets', label: 'Sets', icon: 'sets' },
]

/**
 * Every signed-in page by route name: the name in the bar and the browser tab, and the tab its sub-pages light
 * (a collection lights Collections, a set lights Sets; an item, an occasion, a person, a group, adding and Review light Items).
 * `tab: null` lights none.
 */
export const PAGES = {
  collections: { title: 'Collections', tab: 'collections' },
  collection: { title: 'Collection', tab: 'collections' },
  items: { title: 'Items', tab: 'items' },
  item: { title: 'Item', tab: 'items' },
  add: { title: 'Add an item', tab: 'items' },
  scan: { title: 'Scan a barcode', tab: 'items' },
  intake: { title: 'Add from photos', tab: 'items' },
  review: { title: 'Check the card', tab: 'items' },
  occasion: { title: 'Occasion', tab: 'items' },
  person: { title: 'Person', tab: 'items' },
  group: { title: 'Group', tab: 'items' },
  sets: { title: 'Sets', tab: 'sets' },
  set: { title: 'Set', tab: 'sets' },
  about: { title: 'About', tab: 'collections', account: 'about' },
  account: { title: 'Account', tab: 'collections', account: 'main' },
  notfound: { title: 'Nothing here', tab: null },
}

/** A route's meta: its page's name and tab, plus anything else the route needs (wide, public, bare). */
export const pageMeta = (name, extra = {}) => ({ ...(PAGES[name] ?? {}), ...extra })

/** The tab a page lights, or null (the front door, the log-in page and the Nothing-here page light none). */
export const tabFor = (routeName) => {
  const id = PAGES[String(routeName)]?.tab
  return TABS.find((t) => t.id === id) ?? null
}
export const tabActive = (tab, routeName) => tabFor(routeName)?.id === tab.id

// --- The browser tab: "Items · Provenance" ---

export const APP = 'Provenance'
export const titleFor = (name) => (name ? `${name} · ${APP}` : APP)

/** The first letter of an email, for the round Account button. */
export const initialOf = (email) => (typeof email === 'string' ? (email.trim()[0] ?? '?') : '?').toUpperCase()

// --- Account: a sheet over whatever page you are on (a centred dialog on a laptop), never a tab ---

export const accountOpen = ref(false)
/** Where the sheet scrolls to when it opens: 'main' (the top), 'about' or 'credits'. */
export const accountSection = ref('main')

export function openAccount(section = 'main') {
  accountSection.value = section
  accountOpen.value = true
}
