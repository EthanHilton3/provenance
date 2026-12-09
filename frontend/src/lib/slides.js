// The item page's photos as slides (V4b; VISUAL_DIRECTION section 7, "The item page", part 1): which slide a scroll position
// is on, the arrows' and dots' state, the arrow keys, keeping the shown thumbnail in view, and which version (Cut out or As
// taken) a slide shows. Kept apart from the component so it can be tested without a browser.

/** The slide a sideways scroll position is on: the nearest, kept inside 0 to count - 1. */
export function slideIndexAt(scrollLeft, width, count) {
  if (!(count > 0) || !(width > 0)) return 0
  return Math.min(count - 1, Math.max(0, Math.round(scrollLeft / width)))
}

/** Where a slide starts, in scroll pixels. */
export function slideLeft(index, width) {
  return Math.max(0, index) * Math.max(0, width)
}

/** The two arrows: each is on while there is a photo to go to; at the first and last photo it fades to 30%. */
export function arrowState(index, count) {
  return { prev: count > 1 && index > 0, next: count > 1 && index < count - 1 }
}

/** The dots under the frame: one per photo, the shown one current. None for a single photo. */
export function dotsFor(count, index) {
  if (!(count > 1)) return []
  return Array.from({ length: count }, (_, i) => ({ index: i, current: i === index }))
}

/** What an arrow key does on the item page: -1 (previous), 1 (next) or 0. */
export function arrowKey(key) {
  if (key === 'ArrowLeft' || key === 'Left') return -1
  if (key === 'ArrowRight' || key === 'Right') return 1
  return 0
}

/** Whether a key press on the page should move the slides: not with a modifier, not while typing, not under a dialog. */
export function keysMove({ key, ctrl = false, meta = false, alt = false, typing = false, dialogOpen = false, count = 0 }) {
  return arrowKey(key) !== 0 && !ctrl && !meta && !alt && !typing && !dialogOpen && count > 1
}

/**
 * Where to scroll the thumbnail row so the shown thumbnail is fully in view (with `pad` px to spare); the same position when
 * it already is.
 */
export function keepInView(scrollLeft, viewWidth, itemLeft, itemWidth, pad = 8) {
  const left = itemLeft - pad
  const right = itemLeft + itemWidth + pad
  if (left < scrollLeft) return Math.max(0, left)
  if (right > scrollLeft + viewWidth) return Math.max(0, right - viewWidth)
  return scrollLeft
}

/** The switch's two choices, in the order shown. */
export const VIEW_SWITCH = Object.freeze([
  { value: 'cut', label: 'Cut out' },
  { value: 'taken', label: 'As taken' },
])

/**
 * Which version a slide shows: 'cut' (its cutout is made and switched on, and the view hasn't chosen As taken), 'taken', or
 * null when the photo has no cutout to show (no switch is drawn then). `asTaken` is the set of photo ids this view put on
 * As taken (for this view only, like Turn).
 */
export function slideVersion(photo, asTaken = new Set()) {
  if (!photo?.cutout_wanted || photo.cutout_status !== 'done' || !photo.cutout_url) return null
  return asTaken.has(photo.id) ? 'taken' : 'cut'
}

/** Whether a slide draws its blurred copy and its cutout layer: the shown one and its neighbours, so eight photos stay light. */
export function slideNear(i, index) {
  return Math.abs(i - index) <= 1
}
