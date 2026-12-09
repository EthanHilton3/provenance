// Back to a list lands where you left it (docs/BATCH_U_PLAN.md U1 step 4). The lists fill in after the page is drawn (the items
// arrive from the server), so asking the browser to scroll at once lands short. The router waits, up to a moment, for the page
// to be tall enough, then scrolls.

/** Whether a page `docHeight` tall, in a window `viewHeight` tall, can scroll to `top`. */
export const hasRoom = (top, docHeight, viewHeight) => top <= 1 || docHeight - viewHeight >= top - 1

export const WAIT_MS = 1500

// Each navigation's wait is numbered: a wait overtaken by a later navigation (a tab tapped while the list was still loading)
// gives up without scrolling, so it never moves the page that is showing now (vue-router does not cancel it itself).
let seq = 0
// How many waits are still going (V4b: the grows wait for the scroll to land before they find the tile to shrink into).
let inflight = 0

/** Resolves once no scroll wait is going (or after `max` ms). Polls with timers, which run while a View Transition holds the page. */
export function scrollIdle(max = 1800) {
  return new Promise((resolve) => {
    const started = Date.now()
    const look = () => (inflight === 0 || Date.now() - started > max ? resolve() : setTimeout(look, 20))
    look()
  })
}

/** The router's scrollBehavior: a saved position (Back, Forward) once the page has room for it, otherwise the top. */
export function scrollBehavior(_to, _from, saved) {
  const mine = ++seq
  if (!saved) return { top: 0 }
  if (typeof document === 'undefined') return saved
  const top = saved.top ?? 0
  return new Promise((resolve) => {
    const started = Date.now()
    inflight++
    const done = (v) => { inflight--; resolve(v) }
    // A timer, not requestAnimationFrame: frames don't run while a View Transition holds the page for the list to load.
    const look = () => {
      if (mine !== seq) return done(false) // a later navigation owns the scroll now
      const h = Math.max(document.documentElement.scrollHeight, document.body.scrollHeight)
      if (hasRoom(top, h, window.innerHeight) || Date.now() - started > WAIT_MS) done(saved)
      else setTimeout(look, 16)
    }
    look()
  })
}
