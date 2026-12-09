// What a thumbnail shows when there is no photo (or the photo didn't load): the item's name on one of a few tints made from
// the scheme's roles, so they change with it. The same name always gets the same tint, so a list doesn't change colours as it
// redraws. Adapted from Continuity's poster tints (VISUAL_DIRECTION section 2.3: thumbnails are 58 px, radius 10).

export const THUMB_TINTS = 6
export const THUMB_SIZE = 58

// The six tints, each from roles, so they change with the scheme. Written out so Tailwind sees every class. Order matters:
// tintFor picks by index. Thumb and Tile both draw them.
export const TINT_CLASSES = [
  'bg-gradient-to-br from-raised to-field',
  'bg-gradient-to-br from-mark-body to-field',
  'bg-gradient-to-br from-chip to-mark-body',
  'bg-gradient-to-br from-accent-deep/35 to-field',
  'bg-gradient-to-br from-good/20 to-field',
  'bg-gradient-to-br from-warn/25 to-field',
]

// The role colour each tint starts from (the `from-` colour above), for the item page's wash (V4b).
const TINT_ROLES = ['raised', 'mark-body', 'chip', 'accent-deep', 'good', 'warn']

/**
 * The item page's colour wash (section 7, the item page, V4b): the item's tint at 45%, as a colour to put in a radial gradient
 * that fades to nothing by 72%. The same name always gets the same colour, as its tile does.
 */
export function tintWash(name, alpha = 0.45) {
  return `rgb(var(--${TINT_ROLES[tintFor(name)]}) / ${alpha})`
}

/** The wash's size (section 7): behind the top of the page, 560 px high, full width, clear by 72% of the way out. */
export const WASH = Object.freeze({ height: 560, from: 0.45, clearBy: 72 })

/** A small stable number from a name, 0 to THUMB_TINTS - 1. */
export function tintFor(name) {
  let h = 0
  for (const ch of String(name ?? '').trim().toLowerCase()) h = (h * 31 + ch.charCodeAt(0)) >>> 0
  return h % THUMB_TINTS
}

/** The name's size on a thumbnail `width` px wide: 10 px on the standard 58 px one, never under 8. */
export function nameSize(width) {
  return Math.max(8, Math.round(width * 0.17))
}

/** The height of a thumbnail `width` px wide: a square, or 4:3 (the shape of a photo). */
export function thumbHeight(width, ratio = 'square') {
  return ratio === '4:3' ? Math.round((width * 3) / 4) : width
}
