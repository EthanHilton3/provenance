/**
 * Catalog linking and shared releases (S12), without a screen: which categories search a catalog, what to search
 * for, and what a shared release is made of.
 *
 * Films and shows search TMDB, books Open Library (by ISBN first). Video games have no catalog yet (no IGDB) but can
 * still be shared. Every other category skips all of it: those things stay private and unique.
 *
 * What is shared is only catalog facts: the release's title, format, edition and barcode, and the work's title, year
 * and kind. `releaseBody` builds exactly that, and the backend accepts nothing else. Notes, photos, occasion, price,
 * who gave it and where it is never leave the item.
 */

export const SHARED_TEXT = 'its title, format, edition and barcode, and the title, year and kind of the film, show, book or game'
export const PRIVATE_TEXT = 'Your notes, photos, occasion, price, condition, who gave it and where it is stay private.'

/** The catalog kind of a category: movie, tv or screen (film or show, not known which), book, game, or null. */
export function catalogKind(categoryId, byId = {}, card = null) {
  const c = byId[categoryId]
  if (!c) return null
  const top = c.parent_id ? byId[c.parent_id] : c
  if (c.owner_id || top?.owner_id) return null
  switch (top?.name) {
    case 'Movies & TV':
      return card?.catalog === 'tmdb_movie' || card?.catalog === 'tmdb_collection' ? 'movie'
        : card?.catalog === 'tmdb_tv' ? 'tv' : 'screen'
    case 'Books': return 'book'
    case 'Video Games': return c.name === 'Games' ? 'game' : null
    default: return null
  }
}

export const searchable = (kind) => ['movie', 'tv', 'screen', 'book'].includes(kind)
export const shareable = (kind) => searchable(kind) || kind === 'game'

const YEAR = /\(\s*((?:1[89]|20)\d\d)\s*\)/

/** 'Princess Mononoke (1997)' -> {title: 'Princess Mononoke', year: 1997}. */
export function splitYear(text) {
  const t = String(text ?? '').trim()
  const m = t.match(YEAR)
  if (!m) return { title: t, year: null }
  return { title: (t.slice(0, m.index) + t.slice(m.index + m[0].length)).replace(/^[\s:-]+|[\s:-]+$/g, ''), year: Number(m[1]) }
}

export function isbnOf(...values) {
  for (const v of values) {
    const d = String(v ?? '').replace(/[\s-]/g, '')
    if (/^97[89]\d{10}$/.test(d)) return d
  }
  return null
}

/** Whether the owner changed the name the AI gave. */
const renamed = (card, draft) => Boolean(card?.name) && String(draft.name ?? '').trim() !== card.name.trim()

/**
 * What to search for. The AI's card has a clean search title (`catalog_query`, sometimes with the year in brackets,
 * which is split off as a hint); without one, the item's name. An ISBN comes from the item's ISBN field or a barcode.
 * A game has no search box, so a name the owner corrected replaces the AI's search text.
 */
export function catalogQuery({ card = null, draft = {}, kind = null, barcode = null, title = null } = {}) {
  const useCard = card?.catalog_query && card?.catalog !== 'none' && !(kind === 'game' && renamed(card, draft))
  const raw = title ?? (useCard ? card.catalog_query : draft.name)
  const { title: clean, year } = splitYear(raw)
  return { title: clean, kind, year, isbn: kind === 'book' ? isbnOf(draft.attributes?.isbn, barcode) : null,
    collection: card?.catalog === 'tmdb_collection' }
}

/** A box set (F5): a TMDB collection's ref. Picking it links the films kept ticked (`parts`), all of them by default. */
export const isSet = (choice) => typeof choice === 'string' && choice.startsWith('tmdb_collection:')

/**
 * A set's ticked films in the set's own order (oldest first), whatever order they were ticked in: the release keeps
 * this order (release_works.position) for everyone.
 */
export function setFilms(candidate, ticked = []) {
  return (candidate?.parts || []).map((p) => p.ref).filter((ref) => ticked.includes(ref))
}

/** A search the owner typed: his title alone, without the AI's year, ISBN or set hint. */
export function typedQuery(query, title) {
  return { ...query, title, year: null, isbn: null, collection: false }
}

/** The work a release is made with: one catalog entry, or a set's ticked films (one film left is just that film). */
export function workPick(choice, parts = []) {
  if (!isSet(choice)) return { ref: choice }
  return parts.length === 1 ? { ref: parts[0] } : { refs: [...parts] }
}

/** The kind a new work gets: a film-or-show the owner didn't narrow down is filed as a film. */
export function workKind(kind) {
  return kind === 'screen' ? 'movie' : ['movie', 'tv', 'book', 'game'].includes(kind) ? kind : 'other'
}

const blank = (v) => v === undefined || v === null || String(v).trim() === ''

/** The title a new work is asked for; the server cleans it before sharing (POST /api/releases/work-title shows how). */
export const newWorkTitle = (query, name) => String(query?.title || name || '').trim()

/**
 * POST /api/releases: the release from the approved draft, and its work: the catalog entry the owner picked, or
 * (for "none of these", or a game) a new work from the search title and year. A box set (`set`, F7) with no
 * collection picked sends the films ticked under "Films in this box" (`box.refs`), or no work at all.
 */
export function releaseBody(draft, { choice = null, parts = [], query = {}, kind = null, barcode = null, declined = [],
  set = false, box = null } = {}) {
  const a = draft.attributes || {}
  const format = !blank(a.format) ? a.format : !blank(a.platform) ? a.platform : null
  // Discs keep packaging apart from the edition, but a steelbook is a different release from the plain case, so it
  // is part of the shared edition (the duplicate check must tell them apart). A standard case adds nothing.
  const packaging = !blank(a.packaging) && !/^standard/i.test(String(a.packaging)) ? String(a.packaging) : null
  const edition = [blank(a.edition) ? null : String(a.edition).trim(), packaging]
    .filter((v, i, all) => v && all.findIndex((w) => w?.toLowerCase() === v.toLowerCase()) === i).join(', ') || null
  // F7: a box of films saves its films from the box (or none) unless a collection was picked; never a work named
  // after the set, and never a single film the box list was shown in place of.
  const work = set && !isSet(choice) && (box || !choice || choice === 'none') ? refsPick(box?.refs || [])
    : choice && choice !== 'none' ? workPick(choice, parts)
      : { new: { title: newWorkTitle(query, draft.name), year: query.year || null, kind: workKind(kind) } }
  return {
    title: draft.name.trim(),
    format: format === null ? null : String(format),
    edition,
    barcode: barcode || null,
    work,
    declined,
  }
}

/**
 * The owner must say which work it is before sharing: a candidate, or "none of these". Games have no search. A set
 * with every film unticked is no choice yet. Under "Films in this box" (`box`), each film the box lists that the
 * catalog wasn't sure of must be picked or skipped first.
 */
export function needsChoice({ share, kind, choice, result, parts = [], box = null }) {
  if (share && isSet(choice) && !parts.length) return true
  if (share && box) return box.open > 0 || box.loading > 0   // F7: every film the box lists answered (or skipped)
  if (!share || !searchable(kind) || choice) return false
  return result?.status === 'ok' && (result.candidates?.length ?? 0) > 0
}

/** What the card says when needsChoice() stops a save. */
export function choiceMessage({ choice = null, box = null } = {}) {
  if (isSet(choice)) return 'Tick the films in your box, or pick another choice.'
  if (box?.loading) return 'Still looking up the films on the box; try again in a moment.'
  if (box?.open) return 'Some films on the box are marked Not sure: pick each one, or Skip it.'
  return 'Pick the matching title, or None of these, so the shared catalog gets the right one.'
}

/** Whether saving now would share a new work rather than a catalog entry (as releaseBody and needsChoice decide). */
export function makesNewWork({ kind, choice, result, loading = false, set = false }) {
  if (set) return false   // F7: a box set never shares a work named after the set
  if (choice === 'none' || !searchable(kind)) return true
  return !choice && !loading && !needsChoice({ share: true, kind, choice, result })
}

/**
 * Makes or finds the shared release. {releaseId} to save the item with; {similar} to ask "use it?" (nothing was
 * made); {message} when the duplicate check couldn't run (save without a shared release).
 */
export async function resolveRelease(api, body) {
  const r = await api.createRelease(body)
  if (r.status === 'similar') return { similar: r.similar }
  if (r.status === 'unavailable') return { message: r.message || "Couldn't check the shared catalog right now." }
  return { releaseId: r.release.id, existing: r.status === 'existing', release: r.release }
}

export const SOURCE_LABEL = { tmdb: 'TMDB', open_library: 'Open Library' }

export function candidateLine(c) {
  return `${c.title}${c.year ? ` (${c.year})` : ''}`
}

export function releaseLine(r) {
  const set = (r.work_titles?.length ?? 0) > 1
  return [r.title, r.format, r.edition || 'Standard edition', !set && r.work_year ? String(r.work_year) : null]
    .filter(Boolean).join(' · ')
}

/** A box set's films, for a line under it: "3 films: A, B, C". Empty for one film or none. */
export function filmsLine(titles) {
  const t = titles || []
  return t.length > 1 ? `${t.length} films: ${t.join(', ')}` : ''
}

// --- F7: a box set's films, from what is printed on the box ---------------------------------------------------------

/** The work for a list of films: none, one film, or a set (2 to 50, in order). */
export function refsPick(refs = []) {
  const r = [...new Set(refs)].slice(0, 50)
  return r.length === 0 ? null : r.length === 1 ? { ref: r[0] } : { refs: r }
}

// Words that only describe what else is in the box ("4 Blu-ray discs", "Booklet", "Season 1", "Theatrical Cut"),
// never a film. A line is an extra only if it has at least one of them and nothing but them, numbers and FILLER:
// "300", "1917", "X", "The Box", "Case 39" and "Special" are films.
const EXTRA_WORDS = new Set(('disc discs blu ray bluray dvd dvds 4k uhd ultra hd digital code codes copy copies booklet '
  + 'booklets art card cards poster posters postcard postcards slipcover slipcovers steelbook insert inserts bonus '
  + 'features featurette featurettes extras soundtrack cd cds season seasons episode episodes volume volumes vol page '
  + 'pages collectible collectibles sticker stickers print prints lithograph lithographs theatrical extended cut '
  + 'edition director directors behind scenes making documentary commentary commentaries trailer trailers deleted '
  + 'version versions').split(' '))
const FILLER = new Set('and with of the a an plus x s special feature extra box set case book cover slip'.split(' '))

const plain = (text) => String(text ?? '').normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase()
  .replace(/&/g, ' and ').replace(/[^a-z0-9]+/g, ' ').trim()

/** Whether a line of the box's contents names only extras (discs, a booklet, a season), not a film. */
export function isExtra(text) {
  const words = plain(text).split(' ').filter(Boolean)
  return words.some((w) => EXTRA_WORDS.has(w))
    && words.every((w) => /^\d+$/.test(w) || EXTRA_WORDS.has(w) || FILLER.has(w))
}

/** The films a card's `bundle_contents` lists: the box's own words, in its order, without extras or repeats. */
export function filmTitles(contents) {
  const seen = new Set()
  const out = []
  for (const raw of contents || []) {
    const t = String(raw ?? '').trim().slice(0, 300)
    const key = plain(t)
    if (!key || isExtra(t) || seen.has(key)) continue
    seen.add(key)
    out.push(t)
  }
  return out.slice(0, 50)
}

/**
 * A box of films (F7): the search looked for sets (the title names one, or the card says tmdb_collection), or, for a
 * film, the box lists two films or more. A film or show not narrowed down counts only when the search looked for sets
 * (a show's box lists "Book One: Water" or "Part 1"); a show never.
 */
export function isSetCard({ kind, result = null, contents = [] }) {
  if (kind === 'screen') return Boolean(result?.sets)   // a show's box lists "Book One", "Part 2": not films
  if (kind !== 'movie') return false
  return Boolean(result?.sets) || contents.length >= 2
}

// What a title says about the copy, not the film: dropped before comparing.
const COPY_WORDS = /\b(?:extended|theatrical|special|collectors?|directors?|cut|edition|remastered|restored|4k|uhd|ultra|hd|blu ray|bluray|dvd|disc|version)\b/g

/** A title for comparing: no accents, case, punctuation, "the", bracketed year or copy words. */
export function normFilm(text) {
  const t = plain(String(text ?? '').replace(/[([]\s*(?:1[89]|20)\d\d\s*[)\]]/g, ' ')).replace(COPY_WORDS, ' ')
  return t.split(' ').filter((w) => w && w !== 'the').join(' ')
}

/** The ways a title can be written: whole, and after a "Pokémon: " or "The Lord of the Rings: " prefix. The box's
 * own words may also carry a subtitle after a dash ("Pokémon: The First Movie - Mewtwo Strikes Back"). */
function forms(text, box = false) {
  const s = String(text ?? '')
  const out = [{ t: normFilm(s), weight: 1 }]
  const colon = s.indexOf(':')
  if (colon > 0) out.push({ t: normFilm(s.slice(colon + 1)), weight: 1 })
  if (box) {
    // Before a dash: never exact (below the strong line), and only a name of three words or more: "Batman - Mask of
    // the Phantasm" is not "Batman".
    const dash = s.search(/\s[-–—]\s/)
    const head = dash > 0 ? normFilm(s.slice(0, dash)) : ''
    if (head.split(' ').length >= 3) out.push({ t: head, weight: DASH_WEIGHT })
  }
  return out.filter((f) => f.t)
}

const DASH_WEIGHT = 0.95

function distance(a, b) {
  let prev = Array.from({ length: b.length + 1 }, (_, j) => j)
  for (let i = 1; i <= a.length; i++) {
    const row = [i]
    for (let j = 1; j <= b.length; j++) {
      row[j] = Math.min(prev[j] + 1, row[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1))
    }
    prev = row
  }
  return prev[b.length]
}

const numbers = (s) => (s.match(/\d+/g) || []).join(' ')

/** How alike two compared titles are, 0 to 1. Numbers must agree ("Toy Story 2" is never "Toy Story 3"). */
export function likeness(a, b) {
  if (!a || !b) return 0
  if (a === b) return 1
  if (numbers(a) !== numbers(b)) return 0
  return 1 - distance(a, b) / Math.max(a.length, b.length)
}

export const CLOSE_ENOUGH = 0.85

/** How well a line from the box names a film: the best of their forms. */
export function filmMatch(boxText, title) {
  let best = 0
  for (const a of forms(boxText, true)) {
    for (const b of forms(title)) best = Math.max(best, likeness(a.t, b.t) * a.weight * b.weight)
  }
  return best
}

/**
 * Which of a collection's films the box lists (F7): each film matched to at most one line of the box and each line
 * to one film, best pairs first, if close enough. The refs come back in the collection's order. None when nothing
 * matches: the owner ticks them. With no list from the box at all (the scan page, an empty bundle_contents), none
 * either (Ethan, 2026-12-04: a franchise collection can hold 20 films and the box 4); the scan page says how a photo
 * of the back gets them ticked (SCAN_SET_HINT). A release that already has films keeps them and needs no ticks.
 */
export const SCAN_SET_HINT = 'Tick the films in your box. Or photograph its back (Items, Add items, Take a photo): the films printed there are ticked for you.'

export function matchParts(parts = [], contents = []) {
  if (!contents.length) return []   // nothing to match against (the scan page): the owner ticks them
  const pairs = []
  parts.forEach((p, i) => contents.forEach((c, j) => {
    const score = filmMatch(c, p.title)
    if (score >= CLOSE_ENOUGH) pairs.push({ i, j, score })
  }))
  pairs.sort((x, y) => y.score - x.score)
  const usedParts = new Set()
  const usedLines = new Set()
  for (const { i, j } of pairs) {
    if (usedParts.has(i) || usedLines.has(j)) continue
    usedParts.add(i)
    usedLines.add(j)
  }
  return parts.filter((_, i) => usedParts.has(i)).map((p) => p.ref)
}

/**
 * One line of "Films in this box", from the catalog's answer for the box's words (F7). A strong match is ticked (so
 * is the one film the box names exactly, its prefix left off); a weak one is a question (its top three films, and Skip), never chosen for the owner; nothing found, or the catalog
 * down, is said and not linked.
 * {text, status: strong | question | none | error, candidates, pick (a ref, 'skip' or null), ticked}
 */
export function boxRow(text, answer) {
  const cands = (answer?.candidates || []).filter((c) => c.kind !== 'collection')
  if (answer?.status !== 'ok') return { text, status: 'error', candidates: [], pick: null, ticked: false }
  if (answer.strength === 'strong' && cands.length && answer.candidates[0].ref === cands[0].ref) {
    return { text, status: 'strong', candidates: [cands[0]], pick: cands[0].ref, ticked: true }
  }
  // The box often leaves off a prefix TMDB keeps ("The Two Towers" for "The Lord of the Rings: The Two Towers"): one
  // film, and only one, named exactly so (as matchParts compares) is as good as a strong match.
  const exact = cands.filter((c) => filmMatch(text, c.title) === 1)
  if (exact.length === 1) return { text, status: 'strong', candidates: exact, pick: exact[0].ref, ticked: true }
  if (cands.length) return { text, status: 'question', candidates: cands.slice(0, 3), pick: null, ticked: false }
  return { text, status: 'none', candidates: [], pick: null, ticked: false }
}

/** What "Films in this box" adds up to: the linked films in the box's order (each once), the questions still open,
 * and the lines still being looked up. */
export function boxState(rows = []) {
  const refs = []
  for (const r of rows) {
    const ref = r.status === 'strong' ? (r.ticked ? r.pick : null)
      : r.status === 'question' && r.pick && r.pick !== 'skip' ? r.pick : null
    if (ref && !refs.includes(ref)) refs.push(ref)
  }
  return { refs, open: rows.filter((r) => r.status === 'question' && !r.pick).length,
    loading: rows.filter((r) => r.status === 'loading').length }
}

/**
 * Saving an item onto a release that has no work yet (a barcode hit, on the scan page or a photo's card, P2): links
 * the work picked under Catalog match (or a set's ticked films). The first link wins. Never stops the save: returns a
 * note for the owner ('' when there is nothing to say).
 */
export async function linkPickedWork(api, release, picked) {
  const ref = picked?.choice
  if (!release || release.work || !ref || ref === 'none') return ''
  if (isSet(ref) && !picked.parts?.length) return 'Not linked to the catalog: no film of the set was ticked.'
  try {
    const r = await api.linkReleaseWork(release.id, workPick(ref, picked.parts))
    const had = (r.works?.length ?? 0) > 1 ? `a set of ${r.works.length} films` : candidateLine(r.work)
    return r.linked ? '' : `Someone already linked this release to ${had}; it stays that way.`
  } catch (e) {
    return `Not linked to the catalog: ${e.message}`
  }
}

/** A barcode hit's Catalog match shows only for a film, show or book, or a release that already has its work. */
export const hitMatcherShown = (kind, release) => searchable(kind) || !!release?.work

/**
 * What a save on a hit may link: the Catalog match's pick only while that matcher is on the card. A pick made before
 * the category changed to one with no catalog must never link the shared release (the first link wins for everyone).
 */
export const hitPick = (kind, release, picked) => (hitMatcherShown(kind, release) ? picked : null)
