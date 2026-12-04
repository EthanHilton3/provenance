/**
 * The two daily counters under the Add buttons (P2; VISUAL_DIRECTION §7 "Items", added 2026-12-03): "Photos read
 * today: 150 of 200" and "Barcode lookups today: 10 of 20". From GET /api/limits/today, the caller's own counts. The
 * window is the last 24 hours, as the limits count it; at the limit the line says when the oldest counted one drops
 * out, which is when one more is allowed.
 */

/** "3:15 pm", or "tomorrow, 9:02 am" when that is not today. */
export function freesAt(at, now = new Date()) {
  const h = at.getHours()
  const time = `${h % 12 || 12}:${String(at.getMinutes()).padStart(2, '0')} ${h < 12 ? 'am' : 'pm'}`
  return at.toDateString() === now.toDateString() ? time : `tomorrow, ${time}`
}

export const atLimit = (counter) => !!counter && counter.used >= counter.limit

/** One counter's line, or '' when it isn't known (the buttons work without it). */
export function limitLine(label, counter, now = new Date()) {
  if (!counter || typeof counter.used !== 'number' || typeof counter.limit !== 'number') return ''
  const line = `${label} today: ${counter.used} of ${counter.limit}`
  if (!atLimit(counter) || !counter.next_at) return line
  const at = new Date(counter.next_at)
  return Number.isNaN(at.getTime()) ? line : `${line}. More from ${freesAt(at, now)}`
}

export const photosLine = (limits, now) => limitLine('Photos read', limits?.photos, now)
/**
 * The lookups line. While lookups are paused for everyone (the app's daily budget spent, or the catalog asked us to
 * wait) it says so, since your own count may still look free.
 */
export function lookupsLine(limits, now = new Date()) {
  const paused = limits?.barcode_lookups?.paused_until ? new Date(limits.barcode_lookups.paused_until) : null
  if (paused && !Number.isNaN(paused.getTime()) && paused > now) {
    return `Barcode lookups are paused for everyone until ${freesAt(paused, now)}`
  }
  return limitLine('Barcode lookups', limits?.barcode_lookups, now)
}

/** True when the lookups line is a warning: your share is used, or lookups are paused for everyone. */
export function lookupsBlocked(limits, now = new Date()) {
  const paused = limits?.barcode_lookups?.paused_until ? new Date(limits.barcode_lookups.paused_until) : null
  return atLimit(limits?.barcode_lookups) || (!!paused && paused > now)
}
