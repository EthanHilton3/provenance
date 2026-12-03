// The small decisions behind the pull-up sheet, kept apart from the component so they can be tested without a browser.

/** A drag down on the sheet's handle: how far, in px, and how long it took, in ms. */
export const DISMISS_DISTANCE = 110
/** A quick flick closes the sheet from less far: at least this many px per ms, and past MIN_FLICK_DISTANCE. */
export const FLICK_SPEED = 0.6
export const MIN_FLICK_DISTANCE = 40

/** Whether letting go of the handle after dragging `distance` px in `ms` should close the sheet. */
export function shouldDismiss(distance, ms) {
  if (!(distance > 0)) return false
  if (distance >= DISMISS_DISTANCE) return true
  return distance >= MIN_FLICK_DISTANCE && ms > 0 && distance / ms >= FLICK_SPEED
}

/** Where focus goes on Tab (or Shift+Tab) inside a trapped region, wrapping at both ends. -1 when there is nothing to focus. */
export function nextFocusIndex(current, count, backwards) {
  if (count <= 0) return -1
  if (current < 0 || current >= count) return backwards ? count - 1 : 0
  return backwards ? (current - 1 + count) % count : (current + 1) % count
}

/** The things Tab can land on. Hidden, disabled and negative-tabindex elements are left out. */
export const FOCUSABLE = [
  'a[href]', 'button:not([disabled])', 'input:not([disabled]):not([type="hidden"])', 'select:not([disabled])',
  'textarea:not([disabled])', '[tabindex]:not([tabindex="-1"])', 'summary',
].join(',')
