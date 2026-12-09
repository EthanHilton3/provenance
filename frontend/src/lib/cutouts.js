// Cutouts and framing (V4a; VISUAL_DIRECTION section 6.4 and section 6.2's cutout tile), kept apart from the views so
// they can be tested without a browser: which photos get the Cut out switch on, the item page's progress line (its words,
// its estimate, when it says the worker is missing), when to keep asking the server, which version a tile shows, and the
// framing maths.
//
// A photo's cutout (from GET /items/:id/photos): `cutout_wanted` (the owner's switch), `cutout_status` (none, queued,
// working, done, failed), `cutout_changed_at`, `cutout_error`, `cutout_url` (signed, once a file exists) and the framing
// numbers `cutout_zoom/x/y` and `taken_zoom/x/y`. Lists give tiles `photo_cutout_url`, `photo_cutout_framing` and
// `photo_framing` (a mosaic entry: `cutout_url`, `cutout_framing`, `framing`), only when set.

/** The estimate counts this many seconds a photo (BiRefNet on a laptop CPU, section 6.4). */
export const SECONDS_PER_PHOTO = 42
/** With nothing moving for this long, the line says the worker isn't running. */
export const STALE_SECONDS = 120
/** How often the item page asks again while a cutout is waiting or being made. */
export const POLL_MS = 5000

const WAITING = new Set(['queued', 'working'])

// ---- Choosing (section 6.4): the main photo starts on, the others off ------------------------------------------------

/** Whether a photo's Cut out switch is on, before anything is saved: what was picked, else on for the main (first) one. */
export function cutoutOn(id, index, picks = {}) {
  return id in (picks || {}) ? Boolean(picks[id]) : index === 0
}

/** The ids, in order, of photos (main first) whose switch is on. */
export function cutoutIds(photos = [], picks = {}) {
  return photos.filter((p, i) => cutoutOn(p.id, i, picks)).map((p) => p.id)
}

/** The switches the add form starts new photos with: on for the first photo of the form, off for the rest. */
export function newCutoutPick(already) {
  return already === 0
}

/**
 * What the add form's switch shows for a waiting upload (review fix 5): the user's choice once touched (`entry.cutout`, a
 * boolean, sent with the upload), else the server's default, which isn't sent: on for the photo that ends up first (the
 * main one), so removing the first photo or a failed first upload still leaves the new main photo on.
 */
export function entryCutout(entry, index) {
  return typeof entry?.cutout === 'boolean' ? entry.cutout : index === 0
}

// ---- The item page --------------------------------------------------------------------------------------------------

/** Whether the item page shows this photo's cutout: switched on, made, and its file signed. */
export function showsCutout(photo) {
  return Boolean(photo?.cutout_wanted && photo.cutout_status === 'done' && photo.cutout_url)
}

/** Whether the page should keep asking: a photo with its switch on is waiting or being cut out. */
export function shouldPoll(photos = []) {
  return photos.some((p) => p?.cutout_wanted && WAITING.has(p.cutout_status))
}

/** What the thumbnail carries: 'working' (it pulses), 'waiting' (a small dot) or null. */
export function thumbMark(photo) {
  if (!photo?.cutout_wanted) return null
  if (photo.cutout_status === 'working') return 'working'
  if (photo.cutout_status === 'queued') return 'waiting'
  return null
}

/** "about 2 min left" for `count` photos still to cut out, at SECONDS_PER_PHOTO each. */
export function timeLeft(count) {
  const minutes = Math.max(1, Math.round((count * SECONDS_PER_PHOTO) / 60))
  return `about ${minutes} min left`
}

/**
 * The progress line under the photo frame, or null when there's none to show. `photos` as the list gives them; `now`
 * (ms) and `seenMove` (ms, when this page last saw a status change, so a skewed clock never says "missing" too soon).
 * Returns {total, done, current, left, fraction, text, stale, failed: [ids]}:
 * - the run is every photo with its switch on that is waiting, being cut out, done or failed ("3 of 5");
 * - `text` is "Cutting out 3 of 5 · about 2 min left", or "Waiting for the cutout worker" when nothing has moved for
 *   STALE_SECONDS while some still wait; null when none wait (only failures to report);
 * - `failed` the ids of the failed ones, for "Couldn't cut this one out" and Try again.
 */
export function cutoutProgress(photos = [], { now = Date.now(), seenMove = 0 } = {}) {
  const run = photos.filter((p) => p?.cutout_wanted && ['queued', 'working', 'done', 'failed'].includes(p.cutout_status))
  const waiting = run.filter((p) => WAITING.has(p.cutout_status))
  const failed = run.filter((p) => p.cutout_status === 'failed').map((p) => p.id)
  if (!waiting.length && !failed.length) return null
  const done = run.filter((p) => p.cutout_status === 'done').length
  const total = run.length - failed.length
  // Review fix 3: one queue serves all my items, so a move anywhere in it (`cutout_queue_moved_at`, given while any of
  // this item's photos wait) means the worker is running, even while this item's photos wait behind other items'.
  const lastMove = Math.max(seenMove || 0, ...run.map((p) => Date.parse(p.cutout_changed_at) || 0),
    ...photos.map((p) => Date.parse(p?.cutout_queue_moved_at) || 0))
  const stale = waiting.length > 0 && lastMove > 0 && now - lastMove > STALE_SECONDS * 1000
  let text = null
  if (waiting.length) {
    text = stale ? 'Waiting for the cutout worker' : `Cutting out ${Math.min(total, done + 1)} of ${total} · ${timeLeft(waiting.length)}`
  }
  return { total, done, current: Math.min(total, done + 1), left: waiting.length, fraction: total ? done / total : 0, text, stale, failed }
}

/** The words for failed cutouts, beside Try again. */
export function failedSays(count) {
  return count === 1 ? "Couldn't cut this one out" : `Couldn't cut ${count} of these out`
}

/** A status signature of the photos' cutouts, to notice a change between two asks ("nothing has moved"). */
export function cutoutSignature(photos = []) {
  return photos.map((p) => `${p.id}:${p.cutout_wanted ? 1 : 0}:${p.cutout_status || 'none'}`).join('|')
}

/**
 * The photos from a fresh ask, keeping the signed URLs already shown for the same photo (each ask signs new ones, and
 * a new URL would make the picture load again and flicker every few seconds). A cutout that has just arrived takes the
 * fresh URL, and so does a cutout made again (each run writes a new file and removes the old one, so the old URL would
 * be a broken picture).
 */
export function mergePhotos(old = [], fresh = [], { now = Date.now() } = {}) {
  const byId = new Map(old.map((p) => [p.id, p]))
  return fresh.map((p) => {
    const was = byId.get(p.id)
    if (!was) return { ...p, signed_at: now, cutout_signed_at: now }
    // Review fix 7: a URL signed more than KEEP_URL_MS ago is replaced before its hour runs out (each has its stamp).
    const [url, signedAt] = keepSigned(was.url, was.signed_at, p.url, now)
    const [cutout, cutSignedAt] = keepSigned(was.cutout_url, was.cutout_signed_at, p.cutout_url, now)
    return { ...p, url, cutout_url: cutout, signed_at: signedAt, cutout_signed_at: cutSignedAt }
  })
}

function keepSigned(was, wasAt, fresh, now) {
  const kept = keepUrl(was, fresh)
  if (kept && kept === was && now - (wasAt || 0) < KEEP_URL_MS) return [was, wasAt]
  return [fresh || null, now]
}

/** Signed URLs are good for an hour (the list's `url_expires_in`); after this long the page takes fresh ones. */
export const KEEP_URL_MS = 50 * 60 * 1000

/** A freshly loaded list, stamped with when its URLs were signed (for mergePhotos). */
export function stampSigned(photos = [], now = Date.now()) {
  return photos.map((p) => ({ ...p, signed_at: now, cutout_signed_at: now }))
}

/** The URL already shown when it signs the same file as the fresh one (signed URLs differ only in their query). */
function keepUrl(was, fresh) {
  if (!was || !fresh) return fresh || null
  return was.split('?')[0] === fresh.split('?')[0] ? was : fresh
}

// ---- Tiles (section 6.2, the cutout variant) ------------------------------------------------------------------------

/**
 * What a tile shows from a list's thing (`photo_url`, `photo_turn`, `photo_cutout_url`, `photo_cutout_framing`,
 * `photo_framing`): bind it on a Tile. The cutout when there is one (the list only gives it when wanted and done), else
 * the photo as taken; each with its own framing.
 */
export function tilePicture(t) {
  return {
    src: t?.photo_url ?? null,
    turn: t?.photo_turn ?? 0,
    cutout: t?.photo_cutout_url ?? null,
    cutoutFraming: t?.photo_cutout_framing ?? null,
    framing: t?.photo_framing ?? null,
  }
}

/** V4c review: how long a list waits before asking again for a cover whose photo failed (lib/photos.js retryCover). */
export const RETRY_COVER_MS = 5 * 60 * 1000

/** Whether a cover that failed may be asked for again: never asked yet, or last asked RETRY_COVER_MS ago or more. */
export function retryDue(lastAt, now = Date.now(), wait = RETRY_COVER_MS) {
  return !(Number.isFinite(lastAt)) || now - lastAt >= wait
}

/** Which version a tile draws: 'cutout', 'photo' or 'none'. A cutout that failed to load falls back to the photo. */
export function tileVersion({ src = null, cutout = null, cutoutFailed = false, photoFailed = false } = {}) {
  if (cutout && !cutoutFailed) return 'cutout'
  if (src && !photoFailed) return 'photo'
  return 'none'
}

/**
 * The default framing of a cutout in a tile (section 6.4): it fits inside the tile 4% from each side, 6% from the top and
 * 20% from the bottom (room for the name), centred. As `inset` percentages for the box the cutout is contained in.
 */
export const CUTOUT_BOX = Object.freeze({ top: 6, right: 4, bottom: 20, left: 4 })

export function cutoutBoxStyle() {
  const b = CUTOUT_BOX
  return { top: `${b.top}%`, right: `${b.right}%`, bottom: `${b.bottom}%`, left: `${b.left}%` }
}

/**
 * V4c: the same for a thumbnail (section 6.4, "Thumbnails"), which has no name over its bottom: the cutout fits inside it 8% from
 * every side, centred. Its saved framing moves and zooms it from there, as on a tile.
 */
export const THUMB_CUTOUT_BOX = Object.freeze({ top: 8, right: 8, bottom: 8, left: 8 })

export function thumbCutoutBoxStyle() {
  const b = THUMB_CUTOUT_BOX
  return { top: `${b.top}%`, right: `${b.right}%`, bottom: `${b.bottom}%`, left: `${b.left}%` }
}

/** Zoom 1 to 3 and a shift of -1 to 1 (fractions of the tile), as the database keeps them; anything else is clamped. */
export function cleanFraming(f) {
  if (!f || typeof f !== 'object') return null
  const zoom = Number(f.zoom)
  const x = Number(f.x)
  const y = Number(f.y)
  if (![zoom, x, y].every(Number.isFinite)) return null
  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v))
  return { zoom: clamp(zoom, 1, 3), x: clamp(x, -1, 1), y: clamp(y, -1, 1) }
}

/**
 * The style for a framed picture: laid out the default way in a layer the tile's size, then moved by x and y (fractions
 * of the tile's width and height) and scaled by zoom about the tile's centre. Null for the default framing (no transform).
 */
export function framingStyle(framing) {
  const f = cleanFraming(framing)
  if (!f || (f.zoom === 1 && f.x === 0 && f.y === 0)) return null
  const pct = (v) => `${Math.round(v * 10000) / 100}%`
  return { transform: `translate(${pct(f.x)}, ${pct(f.y)}) scale(${f.zoom})`, transformOrigin: '50% 50%' }
}

// ---- Adjust (V4b; section 6.4): framing a photo in a 4:5 tile ------------------------------------------------------------
//
// A framing is {zoom, x, y}: the picture is laid out the default way in the tile, scaled by `zoom` about the tile's centre and
// moved by `x` and `y`, fractions of the tile's width and height (framingStyle above draws it). Adjust's preview is a real
// Tile with the same numbers, so the preview and every tile agree exactly. Each version (the cutout, the photo as taken)
// keeps its own.

export const DEFAULT_FRAMING = Object.freeze({ zoom: 1, x: 0, y: 0 })
export const MIN_ZOOM = 1
export const MAX_ZOOM = 3
/** How far a cutout may be moved from the middle, in tile widths and heights (it is a loose object on a tint). */
export const CUTOUT_PAN = 0.5

/**
 * How far a version may be moved from the middle at this zoom (a fraction of the tile). A photo as taken fills the tile
 * (`cover`), so it may move only as far as keeps its edge outside the tile: (zoom - 1) / 2. A cutout floats on a tint, so it
 * may go CUTOUT_PAN either way, and more once zoomed.
 */
export function panLimit(version, zoom) {
  const spare = Math.max(0, (zoom - 1) / 2)
  return version === 'cutout' ? CUTOUT_PAN + spare : spare
}

/** A framing kept inside what the database takes and what keeps the picture on the tile. */
export function clampFraming(f, version = 'taken') {
  const base = cleanFraming(f) ?? DEFAULT_FRAMING
  const zoom = Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, base.zoom))
  const lim = Math.min(1, panLimit(version, zoom))
  const clamp = (v) => Math.min(lim, Math.max(-lim, v)) || 0 // (no -0)
  return { zoom, x: clamp(base.x), y: clamp(base.y) }
}

/** Whether a framing is the default (null, or zoom 1 and no move). */
export function isDefaultFraming(f) {
  const c = cleanFraming(f)
  return !c || (c.zoom === 1 && c.x === 0 && c.y === 0)
}

const round4 = (v) => Math.round(v * 10000) / 10000

/** What to save for a framing: null for the default (it puts the default back), else the numbers to four places. */
export function framingToSave(f, version = 'taken') {
  const c = clampFraming(f, version)
  if (isDefaultFraming(c)) return null
  return { zoom: round4(c.zoom), x: round4(c.x), y: round4(c.y) }
}

/** Two framings that draw the same (null and the default are the same). */
export function sameFraming(a, b, version = 'cutout') {
  const x = framingToSave(a, version)
  const y = framingToSave(b, version)
  if (!x || !y) return !x && !y
  return x.zoom === y.zoom && x.x === y.x && x.y === y.y
}

/** A drag of `dx`, `dy` pixels over a frame `w` by `h` px: the picture follows the finger. */
export function dragFraming(f, dx, dy, w, h, version = 'taken') {
  const c = cleanFraming(f) ?? DEFAULT_FRAMING
  if (!(w > 0) || !(h > 0)) return clampFraming(c, version)
  return clampFraming({ zoom: c.zoom, x: c.x + dx / w, y: c.y + dy / h }, version)
}

/** A pinch that changed the finger gap by `scale` (new gap over start gap) while the middle moved `dx`, `dy` px. */
export function pinchFraming(start, scale, dx, dy, w, h, version = 'taken') {
  const c = cleanFraming(start) ?? DEFAULT_FRAMING
  const zoom = Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, c.zoom * (Number(scale) > 0 ? Number(scale) : 1)))
  return clampFraming({ zoom, x: c.x + (w > 0 ? dx / w : 0), y: c.y + (h > 0 ? dy / h : 0) }, version)
}

/** The zoom slider: this zoom, the move kept (and pulled back in if the new zoom allows less of it). */
export function zoomTo(f, zoom, version = 'taken') {
  const c = cleanFraming(f) ?? DEFAULT_FRAMING
  return clampFraming({ ...c, zoom: Number(zoom) }, version)
}

/** "150%": the slider's words (100% to 300%). */
export function zoomPercent(zoom) {
  return `${Math.round((cleanFraming({ zoom, x: 0, y: 0 })?.zoom ?? 1) * 100)}%`
}

/** A photo's two framings as the photo list gives them (flat columns): {cutout, taken}, each {zoom, x, y} or null. */
export function photoFramings(photo) {
  const of = (p) => cleanFraming({ zoom: photo?.[`${p}_zoom`] ?? NaN, x: photo?.[`${p}_x`] ?? NaN, y: photo?.[`${p}_y`] ?? NaN })
  return { cutout: of('cutout'), taken: of('taken') }
}

/**
 * What a list's cover for an item needs from its main photo (a row of the photo list): the URL, the turn, and what a tile
 * shows of it: the cutout (only when it is switched on and made) and each version's framing.
 */
export function photoLook(photo) {
  const f = photoFramings(photo)
  const cut = showsCutout(photo) ? photo.cutout_url : null
  return {
    url: photo?.url ?? null,
    turn: photo?.turn ?? 0,
    cutout: cut,
    cutoutFraming: cut ? f.cutout : null,
    framing: f.taken,
  }
}
