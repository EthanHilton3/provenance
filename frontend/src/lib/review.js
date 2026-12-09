// Photos waiting for you: the jobs the AI has read (or could not) that you have not yet checked. One module for the laptop rail's
// notice now and Items' Review line (U2), so both say the same number. Refreshed when the page changes, when the tab becomes
// visible and every POLL_MS while it stays visible (so a photo the worker finishes shows up without leaving the page), never
// faster than the intake list's own quickest poll (2 s), and never twice at once.
import { reactive } from 'vue'

/** The same rule Items has always used: an open job that needs a check, or failed and needs a decision. */
export const WAITING = new Set(['needs_review', 'failed'])
export const reviewCount = (jobs = []) => jobs.filter((j) => WAITING.has(j.status)).length

/** The intake list's quickest poll (lib/intake.js nextDelay's min), in ms. */
export const MIN_GAP_MS = 2000

/** "2 photos waiting for you", "1 photo waiting for you", '' for none. */
export const reviewWords = (n) => (n > 0 ? `${n} ${n === 1 ? 'photo' : 'photos'} waiting for you` : '')

/** Whether a refresh may run now: nothing in flight, and the last one at least MIN_GAP_MS ago. */
export const mayRefresh = (now, last, inFlight) => !inFlight && (last === 0 || now - last >= MIN_GAP_MS)

/** While the tab stays visible, the rail asks again this often: the intake list's slowest poll (lib/intake.js nextDelay's max). */
export const POLL_MS = 15000

/** Whether the rail keeps asking: someone signed in, on a laptop (the phone has no rail), with the tab in view. */
export const shouldPoll = ({ signedIn, wide, hidden }) => Boolean(signedIn && wide && !hidden)

export const review = reactive({ count: 0, loaded: false })
let last = 0
let inFlight = false
// Bumped by clearReview (sign-out): an answer asked for by the session before it is dropped, not shown to the next person.
let session = 0

async function openJobs() {
  const { api } = await import('./backend') // here, so the rules above load without the router (a test)
  return api.listIntakeJobs({ open: true, limit: 100 })
}

/** Asks the server how many are waiting, unless that was done a moment ago. Never throws: the notice just stays as it was.
 *  `fetchJobs` is for a test. */
export async function refreshReview(fetchJobs = openJobs) {
  if (!mayRefresh(Date.now(), last, inFlight)) return review.count
  const mine = session
  inFlight = true
  last = Date.now()
  try {
    const open = await fetchJobs()
    if (mine === session) {
      review.count = reviewCount(open)
      review.loaded = true
    }
  } catch { /* the notice and the Items line work without it */ } finally {
    if (mine === session) inFlight = false
  }
  return review.count
}

/** A save or a discard just changed the number: forget what we knew and ask again. */
export function forgetReview() {
  last = 0
}

/** Sign-out: the next person starts from nothing. */
export function clearReview() {
  session += 1
  inFlight = false // the old session's ask, if any, no longer holds up the new one
  review.count = 0
  review.loaded = false
  last = 0
}

/** A page that already holds the open jobs (the intake list) tells the count, so the rail and Items agree with it at once. */
export function noteJobs(jobs) {
  review.count = reviewCount(jobs)
  review.loaded = true
  last = Date.now()
}
