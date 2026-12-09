// What a tapped tile already shows, handed to the page it opens (V4 check, fix 1). The item page draws its photo frame, and a
// collection's page its cover band, from these pictures at once, before its own data arrives, so a grow (lib/grow.js) finds
// its target in the first frame instead of holding the page frozen while the data loads. The page's own frame replaces the
// stand-in when the data comes. Kept in memory only, for one tap, and only for a short while.

/** How long a hand-off is good for: a page that opens later than this draws its usual skeleton. */
export const HANDOFF_MS = 10000

let last = null

/**
 * The pictures inside a tile (or a row's thumbnail), in order: { url, cutout, turn }. `cutout` is true for a cutout (shown
 * whole over the tint, with a shadow). Images without a source are left out.
 */
export function picturesOf(el) {
  if (!el?.querySelectorAll) return []
  return [...el.querySelectorAll('img')]
    .map((img) => ({
      url: img.currentSrc || img.getAttribute('src') || '',
      // A tile's cutout, or (V4c) a row thumbnail's: a thank-you row's Thumb shows the cutout too.
      cutout: Boolean(img.closest?.('[data-tile-cutout], [data-thumb-cutout]')),
      turn: Number(img.dataset?.turn) || 0,
    }))
    .filter((p) => p.url)
}

/** Whether the tile is a 2 x 2 (or mosaic) cover rather than one picture. */
export function isMosaic(el) {
  return Boolean(el?.querySelector?.('.mosaic'))
}

/** Remember what was tapped: { kind: 'item' | 'collection', id, name, pictures, mosaic }. */
export function handOff(h, now = Date.now()) {
  last = h && h.kind && h.id ? { ...h, at: now } : null
}

/** The hand-off for this page, if the tap was for it and recent; null otherwise. */
export function takeHandoff(kind, id, now = Date.now()) {
  if (!last || last.kind !== kind || last.id !== id || now - last.at > HANDOFF_MS) return null
  return last
}

/** The item page's stand-in picture: the first one (the tile shows the main photo, or its cutout). */
export function standInPicture(h) {
  return h?.pictures?.[0] ?? null
}

/** A collection's stand-in, in the shape CoverBand reads: an uploaded cover fills the band; a mosaic's things sit side by side. */
export function standInCollection(h) {
  if (!h) return null
  const pics = h.pictures ?? []
  if (!h.mosaic) return { id: h.id, name: h.name ?? '', cover_url: pics[0]?.url ?? null, mosaic: [] }
  return {
    id: h.id, name: h.name ?? '', cover_url: null,
    mosaic: pics.map((p) => (p.cutout ? { name: h.name ?? '', cutout_url: p.url, turn: p.turn } : { name: h.name ?? '', url: p.url, turn: p.turn })),
  }
}
