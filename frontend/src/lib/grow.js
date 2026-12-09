// The two grows (V4b; VISUAL_DIRECTION section 8, "Motion"): a tile grows into what it opens (an item tile into the item page's
// photo frame, a collection tile into its page's cover band) and Back shrinks it home. They are View Transitions
// (`document.startViewTransition`) with one shared `view-transition-name` on the tile and its target at a time. Where View
// Transitions are missing, or under reduced motion, nothing here runs and the page simply changes.
//
// How it works, with no per-screen wiring:
//   - A click (capture phase) on a link to /items/:id or /collections/:id remembers which tile was tapped (a `[data-tile]`
//     link, or the thumbnail `[data-thumb]` inside a row) and where in the page (`[data-grow-place]`, as Just added has).
//   - The router's beforeEach starts the transition (the guard waits until the browser has the old picture), naming the tile.
//   - The router's afterEach waits for the new page's target (`[data-grow-target="item"]` or `"collection"`; Back: the tile,
//     after the list has loaded and the scroll is restored), names it, and lets the update finish. A page that never gets a
//     target within its budget (waitBudget) just changes.
//   - V4 check, fix 1: the page is frozen while it waits, so the waits are short, and the far end is made to be there at once.
//     The tap hands the tile's pictures to the page it opens (lib/growHandoff.js), which draws a stand-in frame or cover band
//     from them before its data arrives; the lists keep what they showed last (lib/pageCache.js), so Back finds its tile.
//   - The way back is the same in reverse, when the page left is the one the grow opened and the page returned to is the list
//     it came from.
// The pure parts (what a path is, which navigation grows, which tile to shrink into) are tested in grow.test.js.

import { handOff, isMosaic, picturesOf } from './growHandoff.js'
import { motionWanted } from './motion.js'
import { scrollIdle } from './scrollRestore.js'

export const GROW_NAME = 'grow'
export const GROW_MS = 320
export const GROW_EASING = 'cubic-bezier(.2,.8,.2,1)'
/**
 * The longest the page waits, frozen, for the other end of a grow (V4 check, fix 1: it was 1.2 s, and the item page's
 * frame came only with its data, so every tap froze the page for about a second). Opening: the stand-in frame is drawn at
 * once, so a short wait is plenty. Back: the list draws what it showed last, then the scroll is put back.
 */
export const FORWARD_WAIT_MS = 350
export const BACK_WAIT_MS = 600
export const MAX_WAIT_MS = Math.max(FORWARD_WAIT_MS, BACK_WAIT_MS)
/** A tapped tile is only remembered this long: a navigation that doesn't follow isn't a grow. */
export const PENDING_MS = 3000

/** '/items/abc' -> { kind: 'item', id: 'abc' }, '/collections/abc' -> { kind: 'collection', id: 'abc' }; anything else null. */
export function growPath(path) {
  const m = /^\/(items|collections)\/([^/?#]+)\/?$/.exec(String(path ?? ''))
  if (!m || m[2] === 'new') return null
  let id = m[2]
  try { id = decodeURIComponent(id) } catch { /* kept as it is */ }
  return { kind: m[1] === 'items' ? 'item' : 'collection', id }
}

/** The kind of page a route is: 'item', 'collection' or null. */
export function routeKind(route) {
  return route?.name === 'item' ? 'item' : route?.name === 'collection' ? 'collection' : null
}

/**
 * Which way a navigation grows: 'forward' (the tapped tile's page opens), 'back' (the page a grow opened gives way to the list
 * it grew from), or null (a plain page change).
 */
export function planGrow({ pending = null, origin = null, to, from, now = Date.now(), replace = false }) {
  if (replace) return null // router.replace (a delete or a missing page sends you away): there is no tile to grow from or shrink into
  if (pending && now - pending.at < PENDING_MS) {
    const g = growPath(to?.path)
    if (g && g.kind === pending.kind && g.id === pending.id) return 'forward'
  }
  if (origin && routeKind(from) === origin.kind && from?.params?.id === origin.id && to?.fullPath === origin.listPath) return 'back'
  return null
}

/**
 * Which tile on the list the page shrinks into: the one in the same place on the page as the one tapped (Just added or the
 * list below), on screen if that can be told; else any on screen; else the first that has a size. `cands` are
 * { place, top, bottom, visible } (visible: it has a size, so it isn't in a folded group); returns an index or -1.
 */
export function pickCandidate(cands = [], place = '', viewHeight = 0) {
  const shown = cands.map((c, i) => ({ ...c, i })).filter((c) => c.visible)
  const onScreen = (c) => c.bottom > 0 && c.top < viewHeight
  return (shown.find((c) => c.place === place && onScreen(c))
    ?? shown.find((c) => c.place === place)
    ?? shown.find(onScreen)
    ?? shown[0])?.i ?? -1
}

/** Whether a click on a link may start a grow: a plain left click on a link that stays in this tab and in the app. */
export function growableClick(e = {}, link = {}) {
  if (e.defaultPrevented || (e.button ?? 0) !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return false
  if (link.target && link.target !== '_self') return false
  if (link.download) return false
  if (/\bexternal\b/i.test(link.rel ?? '')) return false
  return true
}

/**
 * How long, at most, the page waits for the grow's other end: both ways wait, briefly (V4 check, fix 2: Back tried once, before
 * the list had drawn, so the in-app Back link never shrank). 0 for anything else.
 */
export function waitBudget(mode) {
  return mode === 'forward' ? FORWARD_WAIT_MS : mode === 'back' ? BACK_WAIT_MS : 0
}

/** Whether the grows can run: View Transitions exist, the tab is showing, and motion is wanted. */
export function supported(doc = globalThis.document, motion = motionWanted) {
  return Boolean(doc && typeof doc.startViewTransition === 'function' && !doc.hidden && motion())
}

// ---- The runtime (the browser) ---------------------------------------------------------------------------------------

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
let pending = null  // the tile last tapped
let origin = null   // the grow that opened the page showing: { kind, id, listPath, place }
let active = null   // the transition under way
let replacing = false // the navigation about to start is a router.replace

function sourceOf(a) {
  return a.matches('[data-tile]') ? a : a.querySelector('[data-thumb]')
}

function onClick(e) {
  const a = e.target?.closest?.('a[href]')
  if (!a || a.hasAttribute('data-back')) return
  if (!growableClick(e, { target: a.getAttribute('target'), download: a.hasAttribute('download'), rel: a.getAttribute('rel') })) { pending = null; return }
  let g = null
  try { g = growPath(new URL(a.href, globalThis.location.href).pathname) } catch { /* not a link of ours */ }
  const el = g ? sourceOf(a) : null
  pending = g && el ? { ...g, path: new URL(a.href, globalThis.location.href).pathname, el, place: a.closest('[data-grow-place]')?.dataset.growPlace ?? '', at: Date.now() } : null
  // Fix 1: what the tile shows goes with the tap, so the page it opens can draw its frame or band at once.
  if (pending) {
    handOff({ kind: g.kind, id: g.id, name: el.querySelector('.overlay p')?.textContent?.trim() ?? '', pictures: picturesOf(el), mosaic: isMosaic(el) })
  }
}

function settle(job, ok) {
  if (job.settled) return
  job.settled = true
  clearTimeout(job.timer)
  if (!ok) { try { job.transition?.skipTransition() } catch { /* already over */ } }
  job.resolveUpdate()
}

function cleanup(job) {
  for (const el of [job.src, job.target]) if (el) el.style.viewTransitionName = ''
  if (active === job) active = null
}

function begin(doc, to, from) {
  const replace = replacing
  replacing = false
  const mode = planGrow({ pending, origin, to, from, replace })
  const tapped = pending
  pending = null
  if (!mode || !supported(doc)) return undefined
  if (active) settle(active, false)
  const kind = mode === 'forward' ? tapped.kind : origin.kind
  const src = mode === 'forward' ? tapped.el : doc.querySelector(`[data-grow-target="${kind}"]`)
  if (!src || !src.isConnected) return undefined
  src.style.viewTransitionName = GROW_NAME
  const job = {
    mode, kind, src, target: null, settled: false, transition: null, timer: null, resolveUpdate: () => {},
    id: mode === 'forward' ? tapped.id : origin.id,
    place: mode === 'forward' ? tapped.place : origin.place,
    listPath: from.fullPath,
    before: new Set(doc.querySelectorAll('[data-grow-target]')),
  }
  const update = new Promise((r) => { job.resolveUpdate = r })
  active = job
  return new Promise((resolveGuard) => {
    let started = false
    try {
      job.transition = doc.startViewTransition(() => {
        started = true
        resolveGuard()
        job.timer = setTimeout(() => settle(job, false), MAX_WAIT_MS + 400)
        return update
      })
    } catch {
      cleanup(job)
      resolveGuard()
      return
    }
    job.transition.finished.catch(() => {}).finally(() => cleanup(job))
    // A transition the browser skips still runs its callback; this is for one that never starts at all.
    setTimeout(() => { if (!started) { settle(job, false); resolveGuard() } }, 500)
  })
}

async function imagesReady(el, ms = 350) {
  const pendingImgs = [...el.querySelectorAll('img')].filter((i) => i.getAttribute('src') && !i.complete)
  if (!pendingImgs.length) return
  await Promise.race([
    Promise.all(pendingImgs.map((i) => new Promise((r) => { i.addEventListener('load', r, { once: true }); i.addEventListener('error', r, { once: true }) }))),
    sleep(ms),
  ])
}

function findTile(doc, job) {
  const href = job.kind === 'item' ? `/items/${job.id}` : `/collections/${job.id}`
  const cands = [...doc.querySelectorAll('a[href]')]
    .filter((a) => !a.hasAttribute('data-back') && growPath(new URL(a.href, globalThis.location.href).pathname)
      && new URL(a.href, globalThis.location.href).pathname === href)
    .map((a) => {
      const el = sourceOf(a)
      if (!el) return null
      const r = el.getBoundingClientRect()
      return { el, place: a.closest('[data-grow-place]')?.dataset.growPlace ?? '', top: r.top, bottom: r.bottom, visible: r.width > 0 && r.height > 0 }
    })
    .filter(Boolean)
  const at = pickCandidate(cands, job.place, globalThis.innerHeight || 0)
  return at < 0 ? null : cands[at].el
}

async function arrive(doc, to, failure) {
  const job = active
  if (!job || job.settled) return
  if (failure) return settle(job, false)
  const expected = job.mode === 'forward' ? growPath(to.path)?.id === job.id : to.fullPath === origin?.listPath
  if (!expected) return settle(job, false)
  try {
    const deadline = Date.now() + waitBudget(job.mode) // one budget for everything the page waits for, frozen
    await sleep(0) // the router asks where to scroll once the page has drawn
    if (job.mode === 'back') {
      // The scroll is put back once the list has drawn; wait for that, but never past the budget.
      await Promise.race([scrollIdle(), sleep(Math.max(0, deadline - Date.now()))])
      await sleep(40)
    }
    let el = null
    for (;;) {
      if (job.settled) return
      el = job.mode === 'forward'
        ? [...doc.querySelectorAll(`[data-grow-target="${job.kind}"]`)].find((t) => !job.before.has(t)) ?? null
        : findTile(doc, job)
      if (el || Date.now() > deadline) break
      await sleep(30)
    }
    if (!el) return settle(job, false)
    await imagesReady(el, 150) // the tile's own pictures are already loaded; a short grace for any that aren't
    if (job.settled) return
    if (job.src?.isConnected) job.src.style.viewTransitionName = ''
    el.style.viewTransitionName = GROW_NAME
    job.target = el
    if (job.mode === 'forward') origin = { kind: job.kind, id: job.id, listPath: job.listPath, place: job.place }
    settle(job, true)
  } catch {
    settle(job, false)
  }
}

/** Starts the grows: call once, with the router, after it is made. */
export function installGrow(router, doc = globalThis.document) {
  doc.addEventListener('click', onClick, true)
  // vue-router doesn't say whether a navigation replaces: note the router.replace calls (and push with replace) ourselves.
  const replaceFn = router.replace.bind(router)
  router.replace = (loc) => { replacing = true; return replaceFn(loc) }
  const pushFn = router.push.bind(router)
  router.push = (loc) => { if (loc && typeof loc === 'object' && loc.replace) replacing = true; return pushFn(loc) }
  router.beforeEach((to, from) => begin(doc, to, from))
  router.afterEach((to, _from, failure) => { replacing = false; void arrive(doc, to, failure) })
}
