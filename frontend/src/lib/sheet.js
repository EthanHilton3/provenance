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

/**
 * Whether focus should go back to `el` (what opened a sheet) now that the sheet has closed. Not when it has left the page, and not
 * when it sits inside another sheet that is itself closing in the same moment (a confirm and the sheet under it, closed together:
 * putting focus there would drop it to the page when that sheet goes). A closing sheet's root carries the Transition's
 * sheet-leave-active class, added while the page redraws, so this is asked after the redraw.
 */
export function canRestoreFocus(el) {
  if (!el || !el.isConnected) return false
  return !el.closest?.('.sheet-leave-active')
}

/** Whether a menu with `count` items should open above its button: not enough room below, and more room above. */
export function menuOpensUp(roomBelow, roomAbove, count) {
  return roomBelow < count * 48 + 24 && roomAbove > roomBelow
}
