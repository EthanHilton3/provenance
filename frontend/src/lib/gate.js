import { watch } from 'vue'

/**
 * Who may see which page (the router's one rule, kept apart from the router so a test can run it without a browser).
 * `to` is the page being opened (name, fullPath, meta); `signedIn` is whether a session exists.
 *  - Signed in, on the front page or the log-in page: go to the app.
 *  - Signed out, on a public page (the front page, the log-in page): stay.
 *  - Signed out, on the home page (Collections) (the route, so a query or a hash after the address doesn't matter): the front page, which says what Provenance is.
 *  - Signed out, on any other page (a link to one item, say): the log-in page, which brings you back there afterwards.
 * Returns a place to go to, or undefined to let the visit through.
 */
export function gate(to, signedIn) {
  if (signedIn) return to.name === 'welcome' || to.name === 'login' ? { name: 'collections' } : undefined
  if (to.meta?.public) return undefined
  return to.name === 'collections' ? { name: 'welcome' } : { name: 'login', query: { redirect: to.fullPath } }
}

/**
 * The rule above only runs when the page changes, so a log-in or log-out in another tab (the session is shared through
 * the browser's storage) would leave the wrong page showing. This runs it again when the session appears or goes.
 * `router` needs `currentRoute.value` and `replace()`; `auth` is the reactive { user } from lib/auth.js. Returns the stop function.
 */
export function followSession(router, auth) {
  return watch(() => Boolean(auth.user), (signedIn) => {
    const to = gate(router.currentRoute.value, signedIn)
    if (to) router.replace(to)
  })
}
