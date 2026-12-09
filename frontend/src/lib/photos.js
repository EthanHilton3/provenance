/**
 * The first photo of each item for the home screen's thumbnails. The list API doesn't return photos, so this asks
 * for each item's photos as its row scrolls into view, a few at a time, and remembers the answer.
 * (The URLs are signed for an hour. A tile whose photo then fails asks again (retryCover, V4c); a thumbnail shows the tint.)
 */
import { reactive } from 'vue'
import { api } from './backend'
import { photoLook, retryDue } from './cutouts'

export const covers = reactive({}) // item id -> url | null
export const coverTurns = reactive({}) // item id -> the main photo's stored turn (U3: 0, 90, 180 or 270)
export const coverLooks = reactive({}) // item id -> the main photo's cutout and framing for a tile (V4b: lib/cutouts.js photoLook)
const queue = []
let running = 0
const MAX_AT_ONCE = 4

function pump() {
  while (running < MAX_AT_ONCE && queue.length) {
    const id = queue.shift()
    running++
    api.listPhotos(id)
      .then((photos) => {
        const main = photos.find((p) => p.url)
        covers[id] = main?.url ?? null
        coverTurns[id] = main?.turn ?? 0
        coverLooks[id] = photoLook(main)
      })
      .catch(() => { covers[id] = null; delete coverLooks[id] })
      .finally(() => { running--; pump() })
  }
}

export function wantCover(itemId) {
  if (itemId in covers || queue.includes(itemId)) return
  queue.push(itemId)
  pump()
}

export function forgetCover(itemId) {
  delete covers[itemId]
  delete coverTurns[itemId]
  delete coverLooks[itemId]
}

// V4c review: a tile whose photo stopped loading (its signed URL ran out, an hour after it was read) asks for the cover again.
// At most once per item per RETRY_COVER_MS, so a photo that is really broken doesn't ask over and over.
const retried = {}
export function retryCover(itemId, now = Date.now()) {
  if (!retryDue(retried[itemId], now)) return false
  retried[itemId] = now
  forgetCover(itemId)
  wantCover(itemId)
  return true
}

/** The item page tells the lists what it just read: the main photo's URL and turn, and (V4b) its look for a tile. */
export function setCover(itemId, url, turn = 0, main = null) {
  covers[itemId] = url
  coverTurns[itemId] = turn ?? 0
  coverLooks[itemId] = photoLook(main) // also for no main photo (a deleted one): the old cutout must not linger
}

/** What a Tile shows for an item whose cover has been read (V4b: Just added): `src`, `turn`, `cutout`, `cutoutFraming`, `framing`. */
export function coverPicture(itemId) {
  const look = coverLooks[itemId]
  return {
    src: covers[itemId] ?? null,
    turn: coverTurns[itemId] ?? 0,
    cutout: look?.cutout ?? null,
    cutoutFraming: look?.cutoutFraming ?? null,
    framing: look?.framing ?? null,
  }
}
