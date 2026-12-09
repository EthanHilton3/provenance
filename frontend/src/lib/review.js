// Photos waiting for you: the jobs the AI has read (or could not) that you have not yet checked. One module for the laptop rail's
// notice now and Items' Review line (U2), so both say the same number. Refreshed when the page changes, when the tab becomes
// visible and every POLL_MS while it stays visible (so a photo the worker finishes shows up without leaving the page), never
// faster than the intake list's own quickest poll (2 s), and never twice at once.
import { reactive } from 'vue'

/** The same rule Items has always used: an open job that needs a check, or failed and needs a decision. */
export const WAITING = new Set(['needs_review', 'failed'])
export const reviewCount = (jobs = []) => jobs.filter((j) => WAITING.has(j.status)).length

/** Jobs the AI is still reading (queued or processing): not waiting for you yet, but not gone. */
export const READING = new Set(['queued', 'processing'])
export const readingCount = (jobs = []) => jobs.filter((j) => READING.has(j.status)).length

/** The intake list's quickest poll (lib/intake.js nextDelay's min), in ms. */
export const MIN_GAP_MS = 2000

/** "2 photos waiting for you", "1 photo waiting for you", '' for none. */
export const reviewWords = (n) => (n > 0 ? `${n} ${n === 1 ? 'photo' : 'photos'} waiting for you` : '')

/**
 * The Review line's words on Items (U2): what waits for you first, and what the AI is still reading after it. A photo that
 * failed counts as waiting (it needs a decision: try again, add by hand, discard), as the rail's notice has always counted it.
 * Only photos being read: "1 photo being read". Both: "2 photos waiting for you · 1 being read". Nothing: '' (no line).
 */
export function reviewLine(waiting = 0, reading = 0) {
  if (waiting > 0) return reading > 0 ? `${reviewWords(waiting)} · ${reading} being read` : reviewWords(waiting)
  if (reading > 0) return `${reading} ${reading === 1 ? 'photo' : 'photos'} being read`
  return ''
}

/** Whether a refresh may run now: nothing in flight, and the last one at least MIN_GAP_MS ago. */
export const mayRefresh = (now, last, inFlight) => !inFlight && (last === 0 || now - last >= MIN_GAP_MS)

/** While the tab stays visible, the rail asks again this often: the intake list's slowest poll (lib/intake.js nextDelay's max). */
export const POLL_MS = 15000

/** Items' Review line asks again while photos are being read (U2): every 5 s at first, slowing by half each time nothing changed,
 *  to the rail's 15 s, so a tab left open with the worker stopped doesn't ask every 5 s all day. Back to 5 s when a count moves. */
export const READING_POLL_MS = 5000
export const readingDelay = (previous, changed) => (changed || !previous ? READING_POLL_MS : Math.min(POLL_MS, Math.round(previous * 1.5)))

/** Whether the rail keeps asking: someone signed in, on a laptop (the phone has no rail), with the tab in view. */
export const shouldPoll = ({ signedIn, wide, hidden }) => Boolean(signedIn && wide && !hidden)

// `count`: waiting for you (the rail's notice reads this); `reading`: still with the AI (Items' line adds it).
export const review = reactive({ count: 0, reading: 0, loaded: false })
let last = 0
let inFlight = false
// Set by forgetReview while an ask is in flight: that answer was asked for before the change (an upload, a save), so one more follows.
let stale = false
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
      review.reading = readingCount(open)
      review.loaded = true
    }
  } catch { /* the notice and the Items line work without it */ } finally {
    if (mine === session) inFlight = false
  }
  if (mine === session && stale) {
    stale = false
    return refreshReview(fetchJobs)
  }
  return review.count
}

/** A save, a discard or an upload just changed the number: forget what we knew and ask again. An ask already on its way was sent
 *  before the change, so its answer is followed by a fresh one (else the new photos could stay out of the line until the next poll). */
export function forgetReview() {
  last = 0
  if (inFlight) stale = true
}

/** Sign-out: the next person starts from nothing. */
export function clearReview() {
  session += 1
  inFlight = false // the old session's ask, if any, no longer holds up the new one
  stale = false
  review.count = 0
  review.reading = 0
  review.loaded = false
  last = 0
}

/** A page that already holds the open jobs (the intake list) tells the count, so the rail and Items agree with it at once. */
export function noteJobs(jobs) {
  review.count = reviewCount(jobs)
  review.reading = readingCount(jobs)
  review.loaded = true
  last = Date.now()
}
