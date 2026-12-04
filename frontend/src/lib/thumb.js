// What a thumbnail shows when there is no photo (or the photo didn't load): the item's name on one of a few tints made from
// the scheme's roles, so they change with it. The same name always gets the same tint, so a list doesn't change colours as it
// redraws. Adapted from Continuity's poster tints (VISUAL_DIRECTION section 2.3: thumbnails are 58 px, radius 10).

export const THUMB_TINTS = 6
export const THUMB_SIZE = 58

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
