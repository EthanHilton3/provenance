// F7: a box set's films from what is printed on the box (lib/catalog.js), and "None of these" on a set making no work.
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFileSync } from 'node:fs'
import { SCAN_SET_HINT, boxRow, boxState, choiceMessage, filmMatch, filmTitles, isExtra, isSetCard, makesNewWork, matchParts,
  needsChoice, normFilm, refsPick, releaseBody } from './catalog.js'

const LOTR = [
  { ref: 'tmdb_movie:120', title: 'The Lord of the Rings: The Fellowship of the Ring', year: 2001 },
  { ref: 'tmdb_movie:121', title: 'The Lord of the Rings: The Two Towers', year: 2002 },
  { ref: 'tmdb_movie:122', title: 'The Lord of the Rings: The Return of the King', year: 2003 },
]
const POKEMON = [   // a franchise collection: far more films than any one box holds
  { ref: 'tmdb_movie:1', title: 'Pokémon: The First Movie', year: 1998 },
  { ref: 'tmdb_movie:2', title: 'Pokémon: The Movie 2000', year: 1999 },
  { ref: 'tmdb_movie:3', title: 'Pokémon 3: The Movie', year: 2000 },
  { ref: 'tmdb_movie:4', title: 'Pokémon 4Ever', year: 2001 },
  { ref: 'tmdb_movie:5', title: 'Pokémon Heroes', year: 2002 },
  { ref: 'tmdb_movie:6', title: 'Pokémon: Jirachi: Wish Maker', year: 2003 },
  { ref: 'tmdb_movie:10', title: 'Pokémon: The Rise of Darkrai', year: 2007 },
  { ref: 'tmdb_movie:11', title: 'Pokémon: Giratina and the Sky Warrior', year: 2008 },
]

// --- matching the box's words to a collection's films ------------------------------------------------------------

test('exact titles match', () => {
  assert.equal(filmMatch('The Lord of the Rings: The Two Towers', LOTR[1].title), 1)
})

test('case, punctuation, accents, "the" and a bracketed year make no difference', () => {
  assert.equal(normFilm('THE TWO TOWERS (2002)'), normFilm('The Two Towers'))
  assert.equal(filmMatch('pokemon 4ever', 'Pokémon 4Ever'), 1)
  assert.equal(filmMatch('The Return of the King (Extended Edition)', LOTR[2].title), 1)
})

test('a prefix before a colon may be left off the box ("Pokémon: ", "The Lord of the Rings: ")', () => {
  assert.equal(filmMatch('The First Movie', 'Pokémon: The First Movie'), 1)
  assert.equal(filmMatch('Fellowship of the Ring', LOTR[0].title), 1)
  const dash = filmMatch('Pokémon: The First Movie - Mewtwo Strikes Back', 'Pokémon: The First Movie')
  assert.ok(dash >= 0.85 && dash < 1, String(dash))          // close enough to pre-tick, never exact
})

test('review 5: a short name before a dash is not that film', () => {
  assert.ok(filmMatch('Batman - Mask of the Phantasm', 'Batman') < 0.85)
  assert.deepEqual(matchParts([{ ref: 'tmdb_movie:268', title: 'Batman', year: 1989 }], ['Batman - Mask of the Phantasm']), [])
  const row = boxRow('Batman - Mask of the Phantasm', { status: 'ok', strength: 'weak',
    candidates: [{ ref: 'tmdb_movie:268', title: 'Batman', year: 1989, kind: 'movie' }] })
  assert.equal(row.status, 'question')
  assert.equal(row.pick, null)
})

test('a typo is close enough; a different number never is', () => {
  assert.ok(filmMatch('The Two Tower', LOTR[1].title) >= 0.85)
  assert.ok(filmMatch('Pokemon 4 Ever', 'Pokémon 4Ever') >= 0.85)
  assert.equal(filmMatch('Toy Story 2', 'Toy Story 3'), 0)
  assert.equal(filmMatch('Pokémon 3: The Movie', 'Pokémon: The Movie 2000'), 0)
})

test('nothing alike does not match', () => {
  assert.ok(filmMatch('Return of the Jedi', LOTR[2].title) < 0.85)
  assert.equal(filmMatch('', LOTR[0].title), 0)
})

// --- the card's pre-ticks ---------------------------------------------------------------------------------------

test('picking a collection ticks only the films the box lists, in the collection\'s order', () => {
  const box = ['Pokémon 4Ever', 'Pokemon: The Movie 2000', 'The First Movie', 'Pokémon 3 The Movie']
  assert.deepEqual(matchParts(POKEMON, box), ['tmdb_movie:1', 'tmdb_movie:2', 'tmdb_movie:3', 'tmdb_movie:4'])
})

test('the trilogy box ticks its three films', () => {
  assert.deepEqual(matchParts(LOTR, ['The Fellowship of the Ring', 'The Two Towers', 'The Return of the King']),
    LOTR.map((p) => p.ref))
})

test('each line of the box ticks one film at most, and each film once', () => {
  assert.deepEqual(matchParts(LOTR, ['The Two Towers', 'The Two Towers']), ['tmdb_movie:121'])
})

test('a list with no match ticks nothing', () => {
  assert.deepEqual(matchParts(POKEMON, ['Spirited Away', 'Totoro']), [])
})

test('Ethan 2026-12-04: no list from the box at all (the scan page) ticks nothing, and says how to get the films ticked', () => {
  assert.deepEqual(matchParts(LOTR, []), [])
  assert.deepEqual(matchParts(POKEMON), [])
  assert.match(SCAN_SET_HINT, /^Tick the films in your box/)
  assert.match(SCAN_SET_HINT, /photograph/i)
  const view = readFileSync(new URL('../views/ScanView.vue', import.meta.url), 'utf8')
  assert.match(view, /<CatalogMatch[^>]*:kind="kind" scan\s/)
  const match = readFileSync(new URL('../components/CatalogMatch.vue', import.meta.url), 'utf8')
  assert.match(match, /scan \? SCAN_SET_HINT/)
})

// --- what the box lists, and when a card is a box set ------------------------------------------------------------

test('extras on the box are not films', () => {
  for (const x of ['4 Blu-ray discs', 'Booklet', 'Digital code', 'Art cards', 'Season 1', 'Bonus disc']) assert.ok(isExtra(x), x)
  for (const x of ['The Jungle Book', 'The Da Vinci Code', 'Spirited Away', 'Up']) assert.ok(!isExtra(x), x)
  assert.deepEqual(filmTitles(['Spirited Away', '4 Blu-ray discs', ' spirited away ', '', null, 'Princess Mononoki', 'booklet']),
    ['Spirited Away', 'Princess Mononoki'])
})

test('review 4: a film named only by numbers or listed words is still a film; versions and featurettes are extras', () => {
  assert.deepEqual(filmTitles(['300', 'Watchmen']), ['300', 'Watchmen'])
  for (const x of ['1917', '2012', '9', 'X', 'The Box', 'Case 39', 'Special']) assert.ok(!isExtra(x), x)
  for (const x of ['Theatrical Cut', 'Extended Edition', "Director's Cut", 'Behind the Scenes', 'Bonus featurettes']) {
    assert.ok(isExtra(x), x)
  }
})

test('review 3: a film-or-show card is a box of films only when the search looked for sets', () => {
  assert.equal(isSetCard({ kind: 'screen', result: { sets: false }, contents: ['Book One: Water', 'Book Two: Earth'] }), false)
  assert.equal(isSetCard({ kind: 'screen', result: { sets: false }, contents: ['Part 1', 'Chapter 2'] }), false)
  assert.equal(isSetCard({ kind: 'screen', result: { sets: true }, contents: [] }), true)
  assert.equal(isSetCard({ kind: 'movie', result: { sets: false }, contents: ['Spirited Away', 'Totoro'] }), true)
})

test('a card is a box of films when the search looked for sets or the box lists two films', () => {
  assert.equal(isSetCard({ kind: 'movie', result: { sets: true } }), true)
  assert.equal(isSetCard({ kind: 'movie', contents: ['A', 'B'] }), true)
  assert.equal(isSetCard({ kind: 'movie', result: { sets: false }, contents: ['A'] }), false)
  assert.equal(isSetCard({ kind: 'tv', result: { sets: true }, contents: ['Season 1', 'Season 2'] }), false)   // a show's box
  assert.equal(isSetCard({ kind: 'book', contents: ['A', 'B'] }), false)
})

// --- Films in this box -------------------------------------------------------------------------------------------

const film = (ref, title, year) => ({ ref, title, year, kind: 'movie', source: 'tmdb' })

test('a strong match is listed ticked', () => {
  const row = boxRow('Spirited Away', { status: 'ok', strength: 'strong', candidates: [film('tmdb_movie:129', 'Spirited Away', 2001)] })
  assert.equal(row.status, 'strong')
  assert.equal(row.ticked, true)
  assert.equal(row.pick, 'tmdb_movie:129')
})

test('a weak match is a question with its top three films, nothing chosen', () => {
  const cands = [1, 2, 3, 4].map((i) => film(`tmdb_movie:${i}`, `Film ${i}`, 2000 + i))
  const row = boxRow('Princess Mononoki', { status: 'ok', strength: 'weak',
    candidates: [{ ref: 'tmdb_collection:9', kind: 'collection', title: 'A set' }, ...cands] })
  assert.equal(row.status, 'question')
  assert.deepEqual(row.candidates.map((c) => c.ref), ['tmdb_movie:1', 'tmdb_movie:2', 'tmdb_movie:3'])   // no collections
  assert.equal(row.pick, null)
  assert.equal(row.ticked, false)
})

test('the one film the box names exactly, its prefix left off, is ticked; two such films stay a question', () => {
  const row = boxRow('The Two Towers', { status: 'ok', strength: 'weak', candidates: [
    film('tmdb_movie:121', 'The Lord of the Rings: The Two Towers', 2002), film('tmdb_movie:999', 'Two Towers Live', 2010)] })
  assert.equal(row.status, 'strong')
  assert.equal(row.pick, 'tmdb_movie:121')
  const twice = boxRow('The Lion King', { status: 'ok', strength: 'weak', candidates: [
    film('tmdb_movie:8587', 'The Lion King', 1994), film('tmdb_movie:420818', 'The Lion King', 2019)] })
  assert.equal(twice.status, 'question')
  assert.equal(twice.pick, null)
  const typo = boxRow('Princess Mononoki', { status: 'ok', strength: 'weak', candidates: [film('tmdb_movie:128', 'Princess Mononoke', 1997)] })
  assert.equal(typo.status, 'question')                       // a typo is close, not exact: asked, never chosen
})

test('nothing found, or the catalog down, is said and not linked', () => {
  assert.equal(boxRow('Zzz', { status: 'ok', strength: null, candidates: [] }).status, 'none')
  assert.equal(boxRow('Zzz', { status: 'unavailable', candidates: [] }).status, 'error')
  assert.equal(boxRow('Zzz', undefined).status, 'error')
})

test('the box adds up to its ticked and picked films in the box\'s order; Skip and unticked are left out', () => {
  const rows = [
    { status: 'strong', pick: 'a', ticked: true },
    { status: 'question', pick: 'b' },
    { status: 'strong', pick: 'c', ticked: false },            // unticked by the owner
    { status: 'question', pick: 'skip' },                      // Skip
    { status: 'none', pick: null },
    { status: 'strong', pick: 'a', ticked: true },             // the same film twice: linked once
    { status: 'strong', pick: 'd', ticked: true },             // added with Add a film, at the end
  ]
  assert.deepEqual(boxState(rows), { refs: ['a', 'b', 'd'], open: 0, loading: 0 })
})

test('an open question or a title still being looked up holds the save', () => {
  const box = boxState([{ status: 'question', pick: null }, { status: 'loading' }, { status: 'strong', pick: 'a', ticked: true }])
  assert.deepEqual(box, { refs: ['a'], open: 1, loading: 1 })
  assert.equal(needsChoice({ share: true, kind: 'movie', choice: null, result: { status: 'ok', candidates: [] }, box }), true)
  assert.equal(needsChoice({ share: true, kind: 'movie', choice: null, result: { status: 'ok', candidates: [{}] },
    box: { refs: [], open: 0, loading: 0 } }), false)                                // answered: no single film to pick
  assert.equal(needsChoice({ share: false, kind: 'movie', choice: null, result: null, box }), false)
  assert.match(choiceMessage({ box: { open: 1, loading: 0 } }), /Not sure/)
  assert.match(choiceMessage({ box: { open: 0, loading: 1 } }), /Still looking up/)
  assert.match(choiceMessage({ choice: 'tmdb_collection:1' }), /Tick the films/)
})

// --- saving -----------------------------------------------------------------------------------------------------

const draft = { name: 'Studio Ghibli 4-Film Collection', attributes: { format: 'Blu-ray' } }

test('save sends the box\'s films as refs, one film as that film, none as no work', () => {
  const opts = { choice: null, query: { title: 'Studio Ghibli 4-Film Collection' }, kind: 'movie', set: true }
  assert.deepEqual(releaseBody(draft, { ...opts, box: { refs: ['tmdb_movie:129', 'tmdb_movie:8392'] } }).work,
    { refs: ['tmdb_movie:129', 'tmdb_movie:8392'] })
  assert.deepEqual(releaseBody(draft, { ...opts, box: { refs: ['tmdb_movie:129'] } }).work, { ref: 'tmdb_movie:129' })
  assert.equal(releaseBody(draft, { ...opts, box: { refs: [] } }).work, null)
  assert.equal(releaseBody(draft, { ...opts, box: null }).work, null)                 // the catalog was down
  assert.equal(refsPick(Array.from({ length: 60 }, (_, i) => `tmdb_movie:${i}`)).refs.length, 50)
})

test('review 1: a box of films saves its own films, never a single film chosen out of sight', () => {
  const opts = { choice: 'tmdb_movie:1', query: { title: 'Some Film' }, kind: 'movie', set: true }
  assert.deepEqual(releaseBody(draft, { ...opts, box: { refs: ['tmdb_movie:2', 'tmdb_movie:3'] } }).work,
    { refs: ['tmdb_movie:2', 'tmdb_movie:3'] })
  assert.equal(releaseBody(draft, { ...opts, box: { refs: [] } }).work, null)
  // with a collection on the list, picking one of its single films is still allowed (no box shown)
  assert.deepEqual(releaseBody(draft, { ...opts, box: null }).work, { ref: 'tmdb_movie:1' })
})

test('"None of these" on a set never makes a work; the release is still shared', () => {
  const body = releaseBody(draft, { choice: 'none', query: { title: 'The Lord of the Rings film trilogy' }, kind: 'movie',
    set: true, box: { refs: [] } })
  assert.equal(body.work, null)
  assert.equal(body.title, 'Studio Ghibli 4-Film Collection')
  assert.equal(body.format, 'Blu-ray')
  assert.equal(makesNewWork({ kind: 'movie', choice: 'none', result: null, set: true }), false)
})

test('a picked collection still sends its ticked films', () => {
  const body = releaseBody(draft, { choice: 'tmdb_collection:119', parts: LOTR.map((p) => p.ref), kind: 'movie', set: true })
  assert.deepEqual(body.work, { refs: LOTR.map((p) => p.ref) })
})

test('a single film is unchanged: None of these makes its new work, a pick links it', () => {
  const one = { name: 'Spirited Away', attributes: {} }
  assert.deepEqual(releaseBody(one, { choice: 'none', query: { title: 'Spirited Away', year: 2001 }, kind: 'movie' }).work,
    { new: { title: 'Spirited Away', year: 2001, kind: 'movie' } })
  assert.deepEqual(releaseBody(one, { choice: 'tmdb_movie:129', kind: 'movie', set: false }).work, { ref: 'tmdb_movie:129' })
  assert.equal(makesNewWork({ kind: 'movie', choice: 'none', result: null }), true)
})
