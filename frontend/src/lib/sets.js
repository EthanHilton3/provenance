// The small decisions behind the Sets tab and New set (S15a; docs/VISUAL_DIRECTION.md section 7 "Sets"), kept apart
// from the components so they can be tested without a browser.
import { matches, plural } from './collections.js'

// ---- Filter and sort --------------------------------------------------------------------------------------------

export const SHOWS = [
  { value: 'all', label: 'All' },
  { value: 'progress', label: 'In progress' },
  { value: 'complete', label: 'Complete' },
  { value: 'none', label: 'Not started' },
]
export const SET_SORTS = [
  { value: 'closest', label: 'Closest to done' },
  { value: 'fewest', label: 'Fewest to go' },
  { value: 'most', label: 'Most to go' },
  { value: 'name', label: 'Name' },
  { value: 'newest', label: 'Newest' },
]

/** Default: In progress, closest to done; the whole Done range; Any for both steppers (null is Any). */
export const defaultFilters = () => ({ show: 'progress', done: [0, 100], haveAtLeast: null, needAtMost: null, sort: 'closest' })

/** Which sets a Show choice keeps. A set with no pieces is "not started". */
export function shows(s, show) {
  const have = s.have ?? 0
  const total = s.total ?? 0
  if (show === 'progress') return have > 0 && have < total
  if (show === 'complete') return total > 0 && have >= total
  if (show === 'none') return have === 0
  return true
}

/** The sets the filters keep, by name too (the search field). */
export function filterSets(list, f, query = '') {
  const [lo, hi] = f.done
  return list.filter((s) => matches(s.name, query)
    && shows(s, f.show)
    && (s.done ?? 0) >= lo && (s.done ?? 0) <= hi
    && (f.haveAtLeast == null || (s.have ?? 0) >= f.haveAtLeast)
    && (f.needAtMost == null || (s.need ?? 0) <= f.needAtMost))
}

const byName = (a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: 'base', numeric: true })
const newest = (a, b) => String(b.added_at ?? '').localeCompare(String(a.added_at ?? ''))

export function sortSets(list, by = 'closest') {
  const out = [...list]
  if (by === 'name') return out.sort(byName)
  if (by === 'newest') return out.sort((a, b) => newest(a, b) || byName(a, b))
  if (by === 'fewest') return out.sort((a, b) => (a.need ?? 0) - (b.need ?? 0) || (b.done ?? 0) - (a.done ?? 0) || byName(a, b))
  if (by === 'most') return out.sort((a, b) => (b.need ?? 0) - (a.need ?? 0) || byName(a, b))
  // Closest to done: the highest share first; a tie goes to the one with fewer to go.
  return out.sort((a, b) => (b.have ?? 0) / Math.max(b.total ?? 0, 1) - (a.have ?? 0) / Math.max(a.total ?? 0, 1)
    || (a.need ?? 0) - (b.need ?? 0) || byName(a, b))
}

/** The badge on the filter button: how many filters differ from the default (sorting is not a filter). */
export function filterCount(f) {
  const d = defaultFilters()
  return [f.show !== d.show, f.done[0] !== 0 || f.done[1] !== 100, f.haveAtLeast != null, f.needAtMost != null]
    .filter(Boolean).length
}

/** The quiet line: "In progress · sorted by closest to done", with the choice of sort in bold. */
export function quietLine(f) {
  const show = SHOWS.find((o) => o.value === f.show)?.label ?? 'All'
  const sort = (SET_SORTS.find((o) => o.value === f.sort) ?? SET_SORTS[0]).label
  return { lead: `${show === 'All' ? 'All sets' : show} · sorted by`, value: sort.charAt(0).toLowerCase() + sort.slice(1) }
}

export const showLabel = (n) => `Show ${plural(n, 'set')}`

/** The filters after New set adds or makes a set: Show all, the whole range, Any for both steppers, the sort kept, so
 * the new set is on the page whatever the filters were (a new set usually has nothing yet). The search is cleared too. */
export const filtersAfterAdd = (f) => ({ ...defaultFilters(), show: 'all', sort: f.sort })

/** What the page says when the filters hide every set (the page offers Reset beside it). */
export function nothingShown(f, query) {
  if (query?.trim()) return `No set called “${query.trim()}”.`
  if (filterCount(f) === 0) return 'No sets in progress.'
  return 'No sets match these filters.'
}

// ---- The steppers and the range -----------------------------------------------------------------------------------

/**
 * A stepper that starts at Any (null). Plus from Any goes to `min` (Have at least: 1, since "at least 0" is Any; Still
 * need at most: 0, the complete sets); minus at `min` goes back to Any.
 */
export function stepUp(value, { min = 0, max = 9999 } = {}) {
  if (value == null) return min
  return Math.min(max, value + 1)
}
export function stepDown(value, { min = 0 } = {}) {
  if (value == null) return null
  return value <= min ? null : value - 1
}
export const stepWords = (value) => (value == null ? 'Any' : String(value))

/** Two handles on 0 to 100: they never cross (a handle pushed past the other stops at it). */
export function moveHandle([lo, hi], which, to) {
  const v = Math.max(0, Math.min(100, Math.round(Number(to) || 0)))
  return which === 'lo' ? [Math.min(v, hi), hi] : [lo, Math.max(v, lo)]
}
/** Which handle is drawn on top. Where the two meet the top one is the one that gets the drag, so near 100% it's the
 * low one (the high one can't go higher) and near 0% the high one (the low one can't go lower). */
export const topHandle = ([lo]) => (lo >= 50 ? 'lo' : 'hi')
export const rangeWords = ([lo, hi]) => (lo === 0 && hi === 100 ? 'Any' : `${lo}% to ${hi}%`)

// ---- Tiles ------------------------------------------------------------------------------------------------------

/** A set tile's meta line: "8 of 13 · 62%" (the server's percent: 100 only when every piece is there). */
export const setTileMeta = (s) => `${s.have ?? 0} of ${s.total ?? 0} · ${s.done ?? 0}%`
export const setProgress = (s) => (s.done ?? 0) / 100

// ---- New set -----------------------------------------------------------------------------------------------------

export const MIN_FIND = 3           // a search waits for three letters (the server asks TMDB only from three: MIN_CATALOG_QUERY)
export const FIND_DELAY_MS = 450    // and for a pause in typing, so the film catalog is asked once, not per letter

/**
 * Numbers each search so only the newest answer is used. `cancel()` makes every search still out of date: when the
 * field gets too short, or the sheet opens again, a late answer must not fill it.
 */
export function askCounter() {
  let n = 0
  return { next: () => ++n, cancel: () => { n += 1 }, current: (id) => id === n }
}

/** A find result's grey line: "13 pieces · TMDB", "In your sets". */
export function resultLine(r) {
  const parts = [plural(r.pieces ?? 0, 'piece')]
  if (r.source === 'tmdb') parts.push('Films, from TMDB')
  if (r.on_tab) parts.push('In your sets')
  return parts.join(' · ')
}

/** A new piece row. `key` keeps Vue's rows steady while names are typed and pieces added. */
let nextKey = 1
export const newPiece = (name = '') => ({ key: nextKey++, name, itemId: null })

/** Make your own starts with one empty piece. */
export const startPieces = (n = 1) => Array.from({ length: n }, () => newPiece())

/** What "Make the set" sends: the pieces in order, each with its name, and the thing that fills it. Empty rows at the
 * end are dropped; an empty row in the middle stops it (`problem`). */
export function piecesToSend(pieces) {
  let last = pieces.length
  while (last > 0 && !pieces[last - 1].name.trim() && !pieces[last - 1].itemId) last--
  const kept = pieces.slice(0, last)
  const gap = kept.findIndex((p) => !p.name.trim())
  if (!kept.length) return { pieces: [], problem: 'Add a piece: a name for each one, in order.' }
  if (gap >= 0) return { pieces: [], problem: `Piece ${gap + 1} needs a name.` }
  return { pieces: kept.map((p) => ({ name: p.name.trim(), ...(p.itemId ? { item_id: p.itemId } : {}) })), problem: '' }
}

/** "Make the set · 13 pieces". */
export function makeSetLabel(pieces) {
  const n = piecesToSend(pieces).pieces.length
  return n ? `Make the set · ${plural(n, 'piece')}` : 'Make the set'
}

/** "3 filled" for the pieces list's heading. */
export const filledCount = (pieces) => pieces.filter((p) => p.itemId).length

/** "Add a piece" carries on a numbered name: after "Volume 2" comes "Volume 3", after "#12" comes "#13". Anything
 * else starts empty. */
export function nextPieceName(prev = '') {
  const m = String(prev).match(/^(.*?)(\d+)(\D*)$/)
  if (!m || !String(prev).trim()) return ''
  const n = String(Number(m[2]) + 1).padStart(m[2].length, '0')
  return `${m[1]}${n}${m[3]}`
}
