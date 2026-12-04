/**
 * Who may see which page (the router's one rule, kept apart from the router so a test can run it without a browser).
 * `to` is the page being opened (name, fullPath, meta); `signedIn` is whether a session exists.
 *  - Signed in, on the front page or the log-in page: go to the app.
 *  - Signed out, on a public page (the front page, the log-in page): stay.
 *  - Signed out, on the home address: the front page, which says what Provenance is.
 *  - Signed out, on any other page (a link to one item, say): the log-in page, which brings you back there afterwards.
 * Returns a place to go to, or undefined to let the visit through.
 */
export function gate(to, signedIn) {
  if (signedIn) return to.name === 'welcome' || to.name === 'login' ? { name: 'items' } : undefined
  if (to.meta?.public) return undefined
  return to.fullPath === '/' ? { name: 'welcome' } : { name: 'login', query: { redirect: to.fullPath } }
}
