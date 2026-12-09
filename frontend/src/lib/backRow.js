// The back row's one rule (docs/VISUAL_DIRECTION.md section 5.1): "‹ Parent name" goes back in history when the entry before
// this one is this app's page; otherwise (a page opened from a link, a bookmark or a reload with no history behind it) it goes
// to the parent's address. Kept apart from the component so a test can run it.

import { collectionName } from './pageCache.js'

/** Pages of this app that Back may return to: a signed-in page, not the front door, the log-in page or a shared link. */
export function isAppPage(path) {
  if (typeof path !== 'string' || !path.startsWith('/') || path.startsWith('//')) return false
  const first = path.split(/[?#]/)[0]
  return !(first === '/welcome' || first === '/login' || first === '/signin' || first.startsWith('/s/'))
}

// What to call the page Back returns to when it is not the parent: the kind of page it is.
const KINDS = [
  [/^\/collections\/[^/?#]+/, 'Collection'],
  [/^\/sets\/[^/?#]+/, 'Set'],
  [/^\/occasions\/[^/?#]+/, 'Occasion'],
  [/^\/people\/[^/?#]+/, 'Person'],
  [/^\/groups\/[^/?#]+/, 'Group'],
  [/^\/items\/new(?:[?#]|$)/, 'Add an item'],
  [/^\/items\/[^/?#]+/, 'Item'],
  [/^\/intake\/[^/?#]+/, 'Check the card'],
  [/^\/intake(?:[?#]|$)/, 'Review'],
  [/^\/scan(?:[?#]|$)/, 'Scan'],
  [/^\/items(?:[?#]|$)/, 'Items'],
  [/^\/sets(?:[?#]|$)/, 'Sets'],
  [/^\/(?:[?#]|$)/, 'Collections'],
]

/** The name of the page at `path`, for the back link. '' when it is not one we know. */
export function nameOfPath(path) {
  return KINDS.find(([re]) => re.test(path))?.[1] ?? ''
}

/**
 * What Back does. `state` is `history.state` (vue-router keeps the previous entry's address in `state.back`, null on the first
 * entry of a visit). Returns `{ history: true, name }` to step back, or `{ history: false, to, name }` to go to the parent.
 * The name is the parent's when history leads there (or somewhere we cannot name), otherwise the kind of page history leads to,
 * so the words always say where the tap goes.
 */
export function backPlan(state, parent, nameFor = () => '') {
  const prev = state?.back
  if (!isAppPage(prev)) return { history: false, to: parent.to, name: parent.name }
  const same = prev.split(/[?#]/)[0] === parent.to.split(/[?#]/)[0]
  return { history: true, to: parent.to, name: same ? parent.name : nameFor(prev) || nameOfPath(prev) || parent.name }
}

/**
 * The page's own name, when this visit has seen it (V4 check): a collection's, from what its page showed last, so the item
 * page's back link says `‹ Nintendo` rather than `‹ Collection`. '' when it isn't known.
 */
export function knownName(path) {
  const m = /^\/collections\/([^/?#]+)/.exec(String(path ?? ''))
  return m ? collectionName(m[1]) : ''
}
