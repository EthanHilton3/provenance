import assert from 'node:assert/strict'
import { test } from 'node:test'
import { catalogKind, catalogQuery, filmsLine, isSet, makesNewWork, needsChoice, newWorkTitle, releaseBody, releaseLine,
  resolveRelease, setFilms, splitYear, typedQuery, workKind, workPick } from './catalog.js'

const byId = {
  m: { id: 'm', name: 'Movies & TV', parent_id: null, owner_id: null },
  d: { id: 'd', name: 'Discs', parent_id: 'm', owner_id: null },
  b: { id: 'b', name: 'Books', parent_id: null, owner_id: null },
  mg: { id: 'mg', name: 'Manga', parent_id: 'b', owner_id: null },
  v: { id: 'v', name: 'Video Games', parent_id: null, owner_id: null },
  g: { id: 'g', name: 'Games', parent_id: 'v', owner_id: null },
  c: { id: 'c', name: 'Controllers', parent_id: 'v', owner_id: null },
  k: { id: 'k', name: 'Kitchen', parent_id: null, owner_id: null },
  mine: { id: 'mine', name: 'My discs', parent_id: 'm', owner_id: 'u1' },
}

test('which categories use a catalog', () => {
  assert.equal(catalogKind('d', byId), 'screen')
  assert.equal(catalogKind('d', byId, { catalog: 'tmdb_movie' }), 'movie')
  assert.equal(catalogKind('d', byId, { catalog: 'tmdb_tv' }), 'tv')
  assert.equal(catalogKind('mg', byId), 'book')
  assert.equal(catalogKind('b', byId), 'book')
  assert.equal(catalogKind('g', byId), 'game')         // shared, but no catalog search
  assert.equal(catalogKind('c', byId), null)           // hardware: no
  assert.equal(catalogKind('k', byId), null)
  assert.equal(catalogKind('mine', byId), null)        // a user's own category: private, skipped
  assert.equal(catalogKind('', byId), null)
})

test('the search title comes from the card, with the year split off', () => {
  assert.deepEqual(splitYear('Princess Mononoke (1997)'), { title: 'Princess Mononoke', year: 1997 })
  const card = { catalog: 'tmdb_movie', catalog_query: 'Spirited Away (2001)', name: 'Spirited Away Steelbook' }
  assert.deepEqual(catalogQuery({ card, draft: { name: 'x' }, kind: 'movie' }), { title: 'Spirited Away', kind: 'movie', year: 2001, isbn: null, collection: false })
  assert.equal(catalogQuery({ card: { catalog: 'none', catalog_query: 'mug' }, draft: { name: 'The Hobbit' }, kind: 'book' }).title, 'The Hobbit')
  assert.equal(catalogQuery({ draft: { name: 'x' }, kind: 'movie', title: 'Typed again' }).title, 'Typed again')
})

test('ISBN from the field or a book barcode, for books only', () => {
  assert.equal(catalogQuery({ draft: { name: 'x', attributes: { isbn: '978-0-547-92822-7' } }, kind: 'book' }).isbn, '9780547928227')
  assert.equal(catalogQuery({ draft: { name: 'x' }, kind: 'book', barcode: '9780547928227' }).isbn, '9780547928227')
  assert.equal(catalogQuery({ draft: { name: 'x' }, kind: 'movie', barcode: '9780547928227' }).isbn, null)
  assert.equal(catalogQuery({ draft: { name: 'x' }, kind: 'book', barcode: '0883929704736' }).isbn, null)
})

const draft = {
  name: ' Spirited Away (Steelbook) ', category_id: 'd', notes: 'from grandma', price_paid: '20', occasion_id: 'o1',
  giver_id: 'p1', location: 'shelf', condition_grade: 'good',
  attributes: { format: 'Blu-ray', edition: 'Steelbook', disc_count: 2, region: 'A' },
}

test('a shared release carries catalog facts only', () => {
  const body = releaseBody(draft, { choice: 'tmdb_movie:129', query: { title: 'Spirited Away', year: 2001 }, kind: 'movie' })
  assert.deepEqual(body, { title: 'Spirited Away (Steelbook)', format: 'Blu-ray', edition: 'Steelbook', barcode: null,
    work: { ref: 'tmdb_movie:129' }, declined: [] })
  const text = JSON.stringify(body)
  for (const secret of ['grandma', '20', 'o1', 'p1', 'shelf', 'good']) assert.ok(!text.includes(secret), secret)
})

test('a steelbook is part of the shared edition; a standard case is not', () => {
  const ed = (attributes) => releaseBody({ name: 'x', attributes }).edition
  assert.equal(ed({ packaging: 'Steelbook' }), 'Steelbook')
  assert.equal(ed({ edition: 'Limited', packaging: 'Steelbook' }), 'Limited, Steelbook')
  assert.equal(ed({ edition: 'Steelbook', packaging: 'steelbook' }), 'Steelbook')
  assert.equal(ed({ edition: 'Extended', packaging: 'Standard case' }), 'Extended')
  assert.equal(ed({}), null)
})

test('"none of these" makes a new work from the search title', () => {
  const body = releaseBody(draft, { choice: 'none', query: { title: 'Spirited Away', year: 2001 }, kind: 'screen', declined: ['r1'] })
  assert.deepEqual(body.work, { new: { title: 'Spirited Away', year: 2001, kind: 'movie' } })
  assert.deepEqual(body.declined, ['r1'])
  const game = releaseBody({ name: 'Zelda', attributes: { platform: 'Switch' } }, { kind: 'game', barcode: '0045496906788' })
  assert.equal(game.format, 'Switch')
  assert.equal(game.barcode, '0045496906788')
  assert.deepEqual(game.work, { new: { title: 'Zelda', year: null, kind: 'game' } })
  assert.equal(workKind('tv'), 'tv')
})

test('sharing waits for a choice when the catalog offered some', () => {
  const result = { status: 'ok', candidates: [{ ref: 'tmdb_tv:246' }] }
  assert.equal(needsChoice({ share: true, kind: 'tv', choice: null, result }), true)
  assert.equal(needsChoice({ share: true, kind: 'tv', choice: 'none', result }), false)
  assert.equal(needsChoice({ share: false, kind: 'tv', choice: null, result }), false)
  assert.equal(needsChoice({ share: true, kind: 'game', choice: null, result: null }), false)
  assert.equal(needsChoice({ share: true, kind: 'tv', choice: null, result: { status: 'unavailable', candidates: [] } }), false)
})

test("a game's search text follows a corrected name; a film's does not (it has a search box)", () => {
  const card = { name: 'Pikmin 3', catalog: 'igdb_game', catalog_query: 'Pikmin 3 Nintendo Switch' }
  assert.equal(catalogQuery({ card, draft: { name: 'Pikmin 3 ' }, kind: 'game' }).title, 'Pikmin 3 Nintendo Switch')
  assert.equal(catalogQuery({ card, draft: { name: 'Pikmin 4' }, kind: 'game' }).title, 'Pikmin 4')
  assert.equal(catalogQuery({ card, draft: { name: 'Pikmin 4' }, kind: 'movie' }).title, 'Pikmin 3 Nintendo Switch')
})

test('a new work is announced only when saving would make one', () => {
  const offered = { status: 'ok', candidates: [{ ref: 'tmdb_tv:246' }] }
  assert.equal(makesNewWork({ kind: 'game', choice: null, result: null }), true)
  assert.equal(makesNewWork({ kind: 'tv', choice: 'none', result: offered }), true)
  assert.equal(makesNewWork({ kind: 'tv', choice: null, result: offered }), false)        // must choose first
  assert.equal(makesNewWork({ kind: 'tv', choice: 'tmdb_tv:246', result: offered }), false)
  assert.equal(makesNewWork({ kind: 'tv', choice: null, result: { status: 'ok', candidates: [] } }), true)
  assert.equal(makesNewWork({ kind: 'tv', choice: null, result: { status: 'unavailable', candidates: [] } }), true)
  assert.equal(makesNewWork({ kind: 'tv', choice: null, result: null, loading: true }), false)
  assert.equal(newWorkTitle({ title: '' }, ' Zelda '), 'Zelda')
})

test('resolveRelease reads each answer', async () => {
  const api = (r) => ({ createRelease: async () => r })
  assert.deepEqual(await resolveRelease(api({ status: 'created', release: { id: 'r' } }), {}), { releaseId: 'r', existing: false, release: { id: 'r' } })
  assert.deepEqual(await resolveRelease(api({ status: 'existing', release: { id: 'r' } }), {}), { releaseId: 'r', existing: true, release: { id: 'r' } })
  assert.deepEqual(await resolveRelease(api({ status: 'similar', similar: [{ id: 's' }] }), {}), { similar: [{ id: 's' }] })
  assert.ok((await resolveRelease(api({ status: 'unavailable', message: 'down' }), {})).message === 'down')
})

// --- F5: box sets ---

const LOTR = ['tmdb_movie:120', 'tmdb_movie:121', 'tmdb_movie:122']

test("the card's set hint goes with the search, and a set is a film search", () => {
  const card = { catalog: 'tmdb_collection', catalog_query: 'The Lord of the Rings film trilogy', name: 'LOTR' }
  assert.equal(catalogKind('d', byId, card), 'movie')
  assert.equal(catalogQuery({ card, draft: { name: 'x' }, kind: 'movie' }).collection, true)
  assert.equal(catalogQuery({ card: { ...card, catalog: 'tmdb_movie' }, draft: { name: 'x' }, kind: 'movie' }).collection, false)
})

test('a set is one choice that links its ticked films', () => {
  assert.ok(isSet('tmdb_collection:119') && !isSet('tmdb_movie:120') && !isSet('none') && !isSet(null))
  assert.deepEqual(workPick('tmdb_collection:119', LOTR), { refs: LOTR })
  assert.deepEqual(workPick('tmdb_collection:119', [LOTR[1]]), { ref: LOTR[1] })     // one film left is that film
  assert.deepEqual(workPick('tmdb_movie:120', LOTR), { ref: 'tmdb_movie:120' })       // a film ignores old ticks
  const body = releaseBody({ ...draft, name: 'LOTR trilogy' }, { choice: 'tmdb_collection:119', parts: LOTR, kind: 'movie',
    query: { title: 'The Lord of the Rings film trilogy' } })
  assert.deepEqual(body.work, { refs: LOTR })
})

test('a set with every film unticked is not a choice yet', () => {
  const result = { status: 'ok', candidates: [{ ref: 'tmdb_collection:119' }] }
  assert.equal(needsChoice({ share: true, kind: 'movie', choice: 'tmdb_collection:119', result, parts: [] }), true)
  assert.equal(needsChoice({ share: true, kind: 'movie', choice: 'tmdb_collection:119', result, parts: LOTR }), false)
  assert.equal(needsChoice({ share: false, kind: 'movie', choice: 'tmdb_collection:119', result, parts: [] }), false)
  assert.equal(makesNewWork({ kind: 'movie', choice: 'tmdb_collection:119', result }), false)
})

test('a suggested release that is a set shows its films, not one year', () => {
  const s = { title: 'LOTR', format: '4K UHD', edition: null, work_year: 2001, work_titles: ['A', 'B', 'C'] }
  assert.equal(releaseLine(s), 'LOTR · 4K UHD · Standard edition')
  assert.equal(filmsLine(s.work_titles), '3 films: A, B, C')
  assert.equal(releaseLine({ ...s, work_titles: ['A'] }), 'LOTR · 4K UHD · Standard edition · 2001')
  assert.equal(filmsLine(['A']), '')
  assert.equal(filmsLine(undefined), '')
})

// --- F5 review ---

test('untick a film and tick it again: the set keeps its own film order (finding 1)', () => {
  const cand = { ref: 'tmdb_collection:119', parts: LOTR.map((ref) => ({ ref })) }
  const clicked = [LOTR[1], LOTR[2], LOTR[0]]                // Fellowship unticked, then ticked again: last in click order
  assert.deepEqual(setFilms(cand, clicked), LOTR)
  assert.deepEqual(workPick(cand.ref, setFilms(cand, clicked)), { refs: LOTR })
  assert.deepEqual(setFilms(cand, [LOTR[2], LOTR[0]]), [LOTR[0], LOTR[2]])
  assert.deepEqual(setFilms(null, LOTR), [])
})

test("a typed search drops the AI's year, ISBN and set hint (finding 4)", () => {
  const q = { title: 'The Lord of the Rings film trilogy', kind: 'movie', year: 2001, isbn: null, collection: true }
  assert.deepEqual(typedQuery(q, 'Spirited Away'), { title: 'Spirited Away', kind: 'movie', year: null, isbn: null, collection: false })
})
