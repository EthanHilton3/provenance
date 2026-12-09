// The small decisions behind the Sets tab and New set (S15a; docs/VISUAL_DIRECTION.md section 7 "Sets"), kept apart
// from the components so they can be tested without a browser.
import { matches, pathName, plural, treeOrder } from './collections.js'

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

/** Default: All, closest to done (changed 2026-12-04; it was In progress); the whole Done range; Any for both steppers
 * (null is Any). Reset goes back to this. */
export const defaultFilters = () => ({ show: 'all', done: [0, 100], haveAtLeast: null, needAtMost: null, sort: 'closest' })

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
  if (filterCount(f) === 0) return 'No sets yet.'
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
/** The Done range's tick marks, with labels (added 2026-12-04); the handles still stop anywhere between them. */
export const DONE_TICKS = [0, 25, 50, 75, 100]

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

// ---- A set's page (S15b; docs/VISUAL_DIRECTION.md section 7 "A set") -----------------------------------------------

/** The stat row: Have · Still need · Done (3, 2, 60%). */
export function setStats(s) {
  return [
    { label: 'Have', value: s.have ?? 0 },
    { label: 'Still need', value: s.need ?? 0 },
    { label: 'Done', value: `${s.done ?? 0}%` },
  ]
}

/** More: my own set can be renamed and deleted; a ready-made one only comes off my tab. Delete is last (danger). */
export function setMenu(s) {
  if (s?.mine) {
    return [
      { id: 'rename', label: 'Rename', icon: 'pencil' },
      { id: 'delete', label: 'Delete', icon: 'trash', danger: true },
    ]
  }
  return [{ id: 'remove', label: 'Remove from my sets', icon: 'trash', danger: true }]
}

export function deleteSetMessage(s) {
  const n = s?.total ?? 0
  return `The set and its ${plural(n, 'piece')} are deleted. The things you filled it with are kept.`
}
export const removeSetMessage = 'It leaves your Sets tab, along with any pieces you filled by hand. The set stays in the catalog; you can add it again.'

/** The quiet line under the search: always number order. */
export const SET_QUIET = { lead: '', value: 'In number order' }

/** "Search this set" matches a piece's name or the name of the thing in it; a number ("4", "#4") matches that piece only. */
export function filterPieces(pieces, query = '') {
  const q = String(query).trim().replace(/^#/, '')
  if (!q) return pieces
  // A number ("5" or "#5") is a piece's number and nothing else: "5" must not find piece 15 or "Volume 15".
  if (/^\d+$/.test(q)) return pieces.filter((p) => String(p.position) === q)
  return pieces.filter((p) => matches(p.name, q) || matches(p.thing?.name ?? '', q) || String(p.position) === q)
}

/**
 * The tiles in number order: each piece I have is an item tile (a thing that holds several pieces, a box, is ONE tile
 * where its first piece is, with all its numbers in its line), and each piece I'm missing is a missing tile in its place.
 */
export function pieceTiles(pieces) {
  const byThing = new Map()
  const tiles = []
  for (const p of pieces) {
    if (!p.thing) {
      tiles.push({ kind: 'missing', key: `m${p.position}`, position: p.position, name: p.name, piece: p })
      continue
    }
    const seen = byThing.get(p.thing.id)
    if (seen) {
      seen.positions.push(p.position)
      continue
    }
    const tile = { kind: 'thing', key: `t${p.thing.id}`, thing: p.thing, positions: [p.position], piece: p }
    byThing.set(p.thing.id, tile)
    tiles.push(tile)
  }
  return tiles
}

/** Numbers in words: "#4", "#4 and #5", "#4 to #7" (a run of three or more), "#1, #2 and #5". `compress` is for what a thing
 * holds; the list of what's still needed is spelled out ("#1, #2, #3, #8 and #9"). */
export function numberWords(positions, { compress = false, cap = Infinity } = {}) {
  const nums = [...positions].sort((a, b) => a - b)
  const shown = nums.slice(0, cap)
  const parts = []
  for (let i = 0; i < shown.length;) {
    let j = i
    while (compress && j + 1 < shown.length && shown[j + 1] === shown[j] + 1) j++
    if (j - i >= 2) {
      parts.push(`#${shown[i]} to #${shown[j]}`)
      i = j + 1
    } else {
      parts.push(`#${shown[i]}`)
      i++
    }
  }
  if (nums.length > shown.length) parts.push(`${nums.length - shown.length} more`)
  if (parts.length < 2) return parts[0] ?? ''
  return `${parts.slice(0, -1).join(', ')} and ${parts.at(-1)}`
}

/** A thing tile's meta line: the piece numbers it holds ("#4", "#4 to #7"). */
export const thingTileMeta = (t) => numberWords(t.positions, { compress: true })

/** A missing tile opens "Fill this piece": its accessible name. */
export const missingLabel = (t) => `Piece ${t.position}, ${t.name}, missing. Fill this piece`

/** "In your collections: Trigun" when the set's pieces are in any; nothing when not. */
export const collectionsLine = (collections) => (collections?.length ? `In your collections: ${collections.map((c) => c.name).join(', ')}` : '')

/** What a page says when search hides every piece. */
export const noPieces = (query) => `No piece called “${String(query).trim()}”.`

// ---- Fill this piece ----------------------------------------------------------------------------------------------

export const FILL_TITLE = 'Fill this piece'
export const fillLine = (piece) => `#${piece.position} · ${piece.name}`
export const fillLabel = (piece) => `Fill piece ${piece.position}`
/** The pieces a thing could fill: the ones nothing holds yet (Add to a set), by number. */
export const missingPieces = (pieces) => pieces.filter((p) => !p.thing).sort((a, b) => a.position - b.position)

// ---- The item page: take a hand-filled thing out of a set --------------------------------------------------------------

export const TAKE_OUT = 'Take it out of this set'
export const takeOutTitle = (s, itemName) => `Take “${itemName}” out of “${s.name}”?`
/** `hand` is the pieces this thing fills by hand; the film's own pieces are never touched. */
export function takeOutMessage(s) {
  const n = s?.hand?.length ?? 0
  const which = numberWords(s?.hand ?? [])
  return `${n === 1 ? 'Piece' : 'Pieces'} ${which} go${n === 1 ? 'es' : ''} back to missing unless another of your things is that film. The thing itself stays in your things.`
}
/** After the item page cuts a long list: "and 3 more sets". */
export const moreSets = (n) => `and ${plural(n, 'more set')}`

// ---- The item page: In sets and In collections ---------------------------------------------------------------------

export const CELL_STATES = ['this', 'owned', 'gap']

/** The set's progress on the item page: "8 of 13". */
export const setCount = (s) => `${s.have ?? 0} of ${s.total ?? 0}`

/** A cell's accessible name: "#4 Volume 4: this one", "#5: you have it", "#6: still need". */
export function cellName(c) {
  const what = c.state === 'this' ? 'this one' : c.state === 'owned' ? 'you have it' : 'still need'
  return `#${c.position}${c.name ? ` ${c.name}` : ''}: ${what}`
}

/** The whole strip for a screen reader. */
export const stripLabel = (s) => `${s.name}: ${setCount(s)}. ${s.cells.map(cellName).join('; ')}`

/** "This box is #4 to #7 · still need #1, #2, #3, #8 and #9". One piece reads "This is #4"; nothing missing says so. */
export function boxLine(cells, cap = 8) {
  const mine = cells.filter((c) => c.state === 'this').map((c) => c.position)
  const gaps = cells.filter((c) => c.state === 'gap').map((c) => c.position)
  const head = mine.length > 1 ? `This box is ${numberWords(mine, { compress: true })}` : `This is ${numberWords(mine)}`
  if (!mine.length) return gaps.length ? `Still need ${numberWords(gaps, { cap })}` : ''
  return gaps.length ? `${head} · still need ${numberWords(gaps, { cap })}` : `${head} · that's every piece`
}

/** A collection's chip: its full path with the leaf last (Anime and manga › Manga › Trigun), the leaf in bold on screen. */
export function chipParts(c) {
  return { path: (c.path ?? []).map((p) => p.name), leaf: c.name }
}
export const chipWords = (c) => [...chipParts(c).path, c.name].join(' › ')

/** The quiet action on each In collections chip (Ethan, 2026-12-04), asking first in a sheet that starts on Cancel. */
export const REMOVE_FROM_COLLECTION = 'Remove from this collection'
export const removeFromTitle = (c, itemName) => `Remove “${itemName}” from “${c.name}”?`
export const REMOVE_FROM_SAYS = "It leaves this collection only: it stays in your things and in any other collection it's in."

/** Add to a collection: the collections the thing isn't in yet, in tree order, with their full paths. */
export function collectionsToAdd(all, inside) {
  const have = new Set(inside.map((c) => c.id))
  return treeOrder(all).filter((c) => !have.has(c.id)).map((c) => ({ id: c.id, label: pathName(all, c.id) }))
}
