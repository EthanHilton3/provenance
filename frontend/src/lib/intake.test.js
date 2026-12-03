import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import {
  KIND_CATEGORY, answer, cardToDraft, categoryIdForKind, clearFlags, confirmItem, fitValue, followUps, foundToDraft,
  hasPending, itemErrors, jobsKey, keyFrom, nextDelay, noteFor, optionFor, readyRows, spelled, statusText,
} from './intake.js'
import { releaseBody } from './catalog.js'

// category_fields() for Video Games › Games and Movies & TV › Discs, Books › Manga (inherited fields included).
const GAMES = [
  { key: 'region', label: 'Region', type: 'text' },
  { key: 'platform', label: 'Platform', type: 'choice', options: ['NES', 'Wii', 'Switch', 'Switch 2', 'PS4', 'PS5', 'Xbox', 'PC', 'Other'] },
  { key: 'edition', label: 'Edition', type: 'text' },
  { key: 'completeness', label: 'Completeness', type: 'choice', options: ['Complete in box', 'Complete no box', 'Incomplete', 'Loose item'] },
]
const DISCS = [
  { key: 'kind', label: 'Kind', type: 'choice', options: ['Movie', 'TV', 'Other'] },
  { key: 'format', label: 'Format', type: 'choice', options: ['4K UHD', '4K UHD + Blu-ray', 'Blu-ray', 'Blu-ray + DVD', 'DVD', 'HD DVD', 'Other'] },
  { key: 'edition', label: 'Edition', type: 'text' },
  { key: 'packaging', label: 'Packaging', type: 'choice', options: ['Standard case', 'Steelbook', 'Slipcover', 'Box set', 'Other'] },
  { key: 'disc_count', label: 'Discs', type: 'number' },
]
const MANGA = [
  { key: 'author', label: 'Author', type: 'text' },
  { key: 'format', label: 'Format', type: 'choice', options: ['Hardcover', 'Paperback', 'Mass market', 'Other'] },
  { key: 'edition', label: 'Edition', type: 'text' },
  { key: 'volume', label: 'Volume', type: 'number' }, // a number: one item per volume
]

const CARD = {
  item_count: 1, category: 'Movies & TV > Discs', category_id: 'c-discs', name: 'Spirited Away', brand_or_maker: 'GKIDS',
  franchise_or_series: 'Studio Ghibli', edition_or_model: '25th anniversary', platform_or_format: null,
  attributes: [{ key: 'Disc count', value: '2' }, { key: 'packaging', value: 'steelbook' }, { key: 'Color', value: 'blue' }, { key: '', value: 'x' }],
  condition: 'cannot tell', bundle_contents: ['art cards'], catalog: 'tmdb_movie', catalog_query: 'Spirited Away',
  confidence: 'medium', ask_user: 'Is this the 4K UHD or the Blu-ray?',
}

test('a single card fills the draft in the category\'s own terms', () => {
  const { draft, flags, question } = cardToDraft(CARD, DISCS, { occasionId: 'occ1' })
  assert.equal(draft.name, 'Spirited Away')
  assert.equal(draft.category_id, 'c-discs')
  assert.equal(draft.brand, 'GKIDS')
  assert.equal(draft.franchise, 'Studio Ghibli')
  assert.equal(draft.occasion_id, 'occ1')
  assert.equal(draft.sealed, null) // "cannot tell" is not recorded, never "opened"
  assert.equal(draft.notes, 'Includes: art cards')
  assert.deepEqual(draft.attributes, { edition: '25th anniversary', disc_count: 2, packaging: 'Steelbook', color: 'blue' })
  assert.equal(question, 'Is this the 4K UHD or the Blu-ray?')
  assert.ok(flags.name && flags['attributes.edition'])
  assert.equal(flags.sealed, undefined)
})

test('the platform lands on the choice field, and a sure card flags only the edition and sealed', () => {
  const card = { ...CARD, category_id: 'c-games', confidence: 'high', condition: 'sealed / new in box', edition_or_model: null,
    platform_or_format: 'switch', attributes: [] }
  const { draft, flags } = cardToDraft(card, GAMES)
  assert.equal(draft.attributes.platform, 'Switch')
  assert.equal(draft.sealed, true)
  assert.deepEqual(Object.keys(flags).sort(), ['sealed'])  // sealed is never presented as certain
})

test('without the category fields every value is kept as an other detail', () => {
  const { draft } = cardToDraft({ ...CARD, platform_or_format: 'DVD' })
  assert.deepEqual(draft.attributes, { edition: '25th anniversary', format: 'DVD', disc_count: '2', packaging: 'steelbook', color: 'blue' })
  assert.equal(cardToDraft(null).draft.name, '') // a failed job: a blank card to fill in by hand
})

test('fitValue and keyFrom', () => {
  assert.equal(fitValue({ type: 'number' }, '1,000'), 1000)
  assert.equal(fitValue({ type: 'number' }, 'about 12'), 'about 12')
  assert.equal(fitValue({ type: 'boolean' }, 'Yes'), true)
  assert.equal(fitValue({ type: 'choice', options: ['Blu-ray'] }, 'BLU RAY'), 'Blu-ray')
  assert.equal(fitValue({ type: 'choice', options: ['Blu-ray'] }, 'Laserdisc'), 'Laserdisc')
  assert.equal(keyFrom('  Disc count! '), 'disc_count')
})

const FOUND = {
  name: 'Trigun Maximum', creator_or_maker: 'Yasuhiro Nightow', kind: 'manga or comic volume', series_or_franchise: 'Trigun',
  volumes_or_count: 'vols 1 and 2', edition_or_format: 'Deluxe', text_read_on_item: 'TRIGUN', confidence: 'high',
  position: 'top shelf', sealed: null,
}

test('a group row: creator to author, volumes and edition always marked as unsure', () => {
  const { draft, flags } = foundToDraft(FOUND, 'c-manga', MANGA)
  assert.equal(draft.category_id, 'c-manga')
  // Volume is a number field; a run ("vols 1 and 2") is kept as text beside it, never squeezed into it (the browser
  // walk found typing over it saved 13).
  assert.deepEqual(draft.attributes, { author: 'Yasuhiro Nightow', volumes: 'vols 1 and 2', edition: 'Deluxe' })
  assert.equal(draft.brand, '')
  assert.equal(draft.sealed, null)
  assert.ok(flags['attributes.volumes'] && flags['attributes.edition'])
  assert.equal(flags.name, undefined) // high confidence: the title isn't flagged
  // One volume number does go in the field, as a number, still marked.
  const one = foundToDraft({ ...FOUND, volumes_or_count: '3' }, 'c-manga', MANGA)
  assert.equal(one.draft.attributes.volume, 3)
  assert.ok(one.flags['attributes.volume'])
})

test('a text attribute named like a number field is kept beside it', () => {
  const { draft } = cardToDraft({ ...CARD, edition_or_model: null, attributes: [{ key: 'Volume', value: '1-3' }] }, MANGA)
  assert.deepEqual(draft.attributes, { volume_as_written: '1-3' })
})

test('a group row with no author field: the maker is the brand; a guess at sealed is flagged', () => {
  const { draft, flags } = foundToDraft({ ...FOUND, kind: 'video game', confidence: 'low', sealed: true, volumes_or_count: null,
    edition_or_format: 'Switch' }, 'c-games', GAMES)
  assert.equal(draft.brand, 'Yasuhiro Nightow')
  assert.deepEqual(draft.attributes, { platform: 'Switch' })
  assert.equal(draft.sealed, true)
  assert.ok(flags.name && flags.sealed && flags['attributes.platform'])
})

const ROWS = [
  { id: 'b', name: 'Books', parent_id: null, owner_id: null },
  { id: 'm', name: 'Manga', parent_id: 'b', owner_id: null },
  { id: 'vg', name: 'Video Games', parent_id: null, owner_id: null },
  { id: 'g', name: 'Games', parent_id: 'vg', owner_id: null },
  { id: 'o', name: 'Other', parent_id: null, owner_id: null },
  { id: 'mine', name: 'Manga', parent_id: 'b', owner_id: 'u1' },
]

test('kind to category: built-in only, box sets need a choice, unknown kinds are Other', () => {
  assert.equal(categoryIdForKind('manga or comic volume', ROWS), 'm')
  assert.equal(categoryIdForKind('novel or book', ROWS), 'b')
  assert.equal(categoryIdForKind('video game', ROWS), 'g')
  assert.equal(categoryIdForKind('box set or slipcase set', ROWS), '')
  assert.equal(categoryIdForKind('something new', ROWS), 'o')
  assert.equal(categoryIdForKind('movie or TV disc set', ROWS), '') // not in these rows
  assert.equal(Object.keys(KIND_CATEGORY).length, 16) // every kind in backend/app/ai.py KINDS
})

test('editing a flagged value clears its flag, and only that one', () => {
  const before = { name: 'A', sealed: null, attributes: { edition: 'x', volume: '1' } }
  const flags = { name: 'n', sealed: 's', 'attributes.edition': 'e', 'attributes.volume': 'v' }
  const after = { ...before, sealed: true, attributes: { ...before.attributes, edition: 'Deluxe' } }
  assert.deepEqual(clearFlags(before, after, flags), { name: 'n', 'attributes.volume': 'v' })
})

test('follow-ups: sealed when unknown, then the format before other short choices', () => {
  // Kind comes first in the template, but "Blu-ray or DVD?" is the detail the models miss, so it is asked first.
  const draft = { sealed: null, attributes: {} }
  const qs = followUps(draft, DISCS)
  assert.deepEqual(qs.map((q) => q.key), ['sealed', 'attributes.format'])
  assert.deepEqual(qs[1].options.map((o) => o.value), ['4K UHD', '4K UHD + Blu-ray', 'Blu-ray', 'Blu-ray + DVD', 'DVD', 'HD DVD', 'Other'])
  // Answered: the next questions move up (packaging is also a "first" field; kind follows in template order).
  const next = followUps(answer(answer(draft, 'sealed', false), 'attributes.format', 'DVD'), DISCS)
  assert.deepEqual(next.map((q) => q.key), ['attributes.packaging', 'attributes.kind'])
  // Long lists (the real platform list has 37) are not one tap; text fields never are.
  assert.deepEqual(followUps({ sealed: false, attributes: {} }, GAMES).map((q) => q.key), ['attributes.completeness'])
  assert.deepEqual(followUps({ sealed: true, attributes: {} }, []), [])
})

test('confirmItem is a hand-made item body plus the occasion', () => {
  const { draft } = cardToDraft(CARD, DISCS, { occasionId: 'occ1' })
  const body = confirmItem(draft)
  assert.equal(body.occasion_id, 'occ1')
  assert.equal(body.sealed, null)
  assert.equal(body.signed_by, null)
  assert.ok(!('flags' in body) && !('intake_job_id' in body))
  assert.equal(confirmItem({ ...draft, occasion_id: '' }).occasion_id, null)
})

test('readyRows: selected, named, with a category', () => {
  const row = (selected, name, category_id) => ({ selected, draft: { name, category_id } })
  const rows = [row(true, 'A', 'c'), row(false, 'B', 'c'), row(true, '  ', 'c'), row(true, 'Box set', '')]
  assert.deepEqual(readyRows(rows).map((r) => r.draft.name), ['A'])
})

test('polling: only while something is pending, slower while nothing changes', () => {
  assert.equal(hasPending([{ status: 'needs_review' }, { status: 'failed' }]), false)
  assert.equal(hasPending([{ status: 'needs_review' }, { status: 'queued' }]), true)
  assert.equal(nextDelay(0, false), 2000)
  assert.equal(nextDelay(2000, false), 3000)
  assert.equal(nextDelay(12000, false), 15000)
  assert.equal(nextDelay(15000, true), 2000)
  assert.notEqual(jobsKey([{ id: 1, status: 'queued', attempts: 1 }]), jobsKey([{ id: 1, status: 'queued', attempts: 2 }]))
})

test('status text', () => {
  assert.equal(statusText({ status: 'queued', error: 'The AI service is busy; will retry' }), 'Trying again soon. The AI service is busy; will retry')
  assert.equal(statusText({ status: 'needs_review', mode: 'group', card: { items: [1, 2] } }), 'Ready to review: 2 found')
  assert.equal(statusText({ status: 'failed', error: null }), 'The AI could not read this photo')
})

test('itemErrors splits a confirm 422 by item', () => {
  const body = { detail: [
    { loc: ['body', 'items', 1, 'name'], msg: 'String should have at least 1 character' },
    { loc: ['body', 'items', 1, 'attributes', 'volume', 'str'], msg: 'too long' },
    { loc: ['body', 'items', 0, 'condition_grade'], msg: "Input should be 'new'" },
    { loc: ['body', 'items'], msg: 'List should have at least 1 item' },
  ] }
  assert.deepEqual(itemErrors(body), {
    0: { condition_grade: "Input should be 'new'" },
    1: { name: 'String should have at least 1 character', 'attributes.volume': 'too long' },
  })
  assert.deepEqual(itemErrors({ detail: 'nope' }), {})
})

// --- pick-list values, set numbers and shelf kinds (S13 fixes 1, 7, 4) ---------------------------------------

// The real platform list (supabase/category_tree.json), where one option's words can sit inside another's.
const PLATFORMS = JSON.parse(readFileSync(new URL('../../../supabase/category_tree.json', import.meta.url), 'utf8'))
  .fields.platform.options
const REAL_GAMES = [{ key: 'platform', label: 'Platform', type: 'choice', options: PLATFORMS },
  { key: 'edition', label: 'Edition', type: 'text' }]
const bare = (over) => ({ ...CARD, edition_or_model: null, platform_or_format: null, attributes: [],
  bundle_contents: [], confidence: 'high', ...over })

test('optionFor: equal, else the only option held as whole words', () => {
  const of = (v) => optionFor(PLATFORMS, v)
  assert.equal(of('Nintendo GameCube game disc'), 'GameCube')
  assert.equal(of('Nintendo Switch'), 'Switch')
  assert.equal(of('Nintendo Switch 2 game'), 'Switch 2')
  assert.equal(of('Game Boy Color cartridge'), 'Game Boy Color')
  assert.equal(of('Original Game Boy'), 'Game Boy')
  assert.equal(of('Microsoft Xbox One'), 'Xbox One')
  assert.equal(of('Original Xbox disc'), 'Xbox')
  assert.equal(of('Nintendo Wii U'), 'Wii U')
  // Written out, these hold a shorter option that is a different machine.
  assert.equal(of('Sony PlayStation 2'), 'PS2')
  assert.equal(of('PlayStation Vita'), 'PS Vita')
  assert.equal(of('Xbox Series X'), 'Xbox Series X|S')
  assert.equal(of('Super NES'), 'Super Nintendo')
  // Several, none, part of a word, or ruled out: nothing is chosen.
  assert.equal(of('PS4 / PS5'), null)
  assert.equal(of('Xbox 360 and Xbox One'), null)
  assert.equal(of('Switchblade'), null)
  assert.equal(of('not a PC game'), null)
  assert.equal(of(''), null)

  const discs = (v) => optionFor(DISCS[1].options, v)
  assert.equal(discs('4K Ultra HD Blu-ray'), '4K UHD')
  assert.equal(discs('4K'), '4K UHD')
  assert.equal(discs('HD DVD disc'), 'HD DVD')
  assert.equal(discs('Blu-ray + DVD'), 'Blu-ray + DVD') // F6: a combo pack is an option of its own
  assert.equal(discs('4K or Blu-ray'), null)
  assert.equal(discs('other'), 'Other')
  assert.equal(discs('some other thing'), null) // "Other" is never found inside a sentence
})

test('S13: a wordy platform becomes the option, and nothing free is shared', () => {
  const { draft, flags } = cardToDraft(bare({ platform_or_format: 'Nintendo GameCube game disc', name: 'Wave Race' }), REAL_GAMES)
  assert.deepEqual(draft.attributes, { platform: 'GameCube' })
  assert.deepEqual(flags, {})
  assert.equal(releaseBody(draft, { kind: 'game' }).format, 'GameCube')
})

test('S13: "Steelbook; disc format not visible" is Packaging, and Format is left to ask', () => {
  const { draft } = cardToDraft(bare({ platform_or_format: 'Steelbook; disc format not visible' }), DISCS)
  assert.deepEqual(draft.attributes, { packaging: 'Steelbook', format_as_written: 'Steelbook; disc format not visible' })
  assert.ok(followUps(draft, DISCS).some((q) => q.key === 'attributes.format'))
})

test('words that fit no option are kept beside the empty field, which is marked', () => {
  const { draft, flags } = cardToDraft(bare({ platform_or_format: 'Blu-ray or DVD, not visible',
    attributes: [{ key: 'packaging', value: 'collector tin' }] }), DISCS)
  assert.deepEqual(draft.attributes, { format_as_written: 'Blu-ray or DVD, not visible', packaging_as_written: 'collector tin' })
  assert.match(flags['attributes.format'], /not one of the choices/)
  assert.match(flags['attributes.packaging'], /collector tin/)
  const shared = releaseBody({ ...draft, name: 'A film' }, { kind: 'movie' })
  assert.equal(shared.format, null)
  assert.equal(shared.edition, null)
  // A later value that does fit fills the field, and the mark is not shown.
  const filled = cardToDraft(bare({ platform_or_format: 'a disc', attributes: [{ key: 'Format', value: 'DVD video' }] }), DISCS)
  assert.deepEqual(filled.draft.attributes, { format_as_written: 'a disc', format: 'DVD' })
  assert.equal(filled.flags['attributes.format'], undefined)
})

test('a value naming two fields\' options fills both', () => {
  const { draft, flags } = cardToDraft(bare({ platform_or_format: 'Blu-ray steelbook', confidence: 'medium' }), DISCS)
  assert.deepEqual(draft.attributes, { format: 'Blu-ray', packaging: 'Steelbook' })
  assert.ok(flags['attributes.format'] && flags['attributes.packaging'])
})

test('a "format" attribute on a game follows the platform rule', () => {
  const free = cardToDraft(bare({ attributes: [{ key: 'format', value: 'physical cartridge' }] }), REAL_GAMES)
  assert.deepEqual(free.draft.attributes, { format_as_written: 'physical cartridge' })
  const named = cardToDraft(bare({ attributes: [{ key: 'Format', value: 'Switch cartridge' }] }), REAL_GAMES)
  assert.deepEqual(named.draft.attributes, { platform: 'Switch' })
})

test('a shelf row: an edition that names a format keeps its words too', () => {
  const found = { ...FOUND, volumes_or_count: null, creator_or_maker: null, edition_or_format: 'Deluxe hardcover' }
  assert.deepEqual(foundToDraft(found, 'c-manga', MANGA).draft.attributes, { format: 'Hardcover', edition: 'Deluxe hardcover' })
  const only = foundToDraft({ ...found, edition_or_format: 'hardcover' }, 'c-manga', MANGA)
  assert.deepEqual(only.draft.attributes, { format: 'Hardcover' })
})

// category_fields() for Toys › Building sets.
const SETS = [
  { key: 'set_number', label: 'Set number', type: 'text' },
  { key: 'piece_count', label: 'Pieces', type: 'number' },
  { key: 'completeness', label: 'Completeness', type: 'choice', options: ['Complete in box', 'Complete no box', 'Incomplete', 'Loose item'] },
]

test('S13: a building set\'s number goes in Set number', () => {
  const fromEdition = cardToDraft(bare({ edition_or_model: '10307' }), SETS)
  assert.deepEqual(fromEdition.draft.attributes, { set_number: '10307' })
  assert.ok(fromEdition.flags['attributes.set_number'])
  assert.deepEqual(cardToDraft(bare({ edition_or_model: 'Set #75192-1' }), SETS).draft.attributes, { set_number: '75192-1' })
  assert.deepEqual(cardToDraft(bare({ attributes: [{ key: 'Model number', value: '10307' }, { key: 'piece count', value: '10001' }] }), SETS)
    .draft.attributes, { set_number: '10307', piece_count: 10001 })
  // The same number twice is one value; a different one in the edition is not lost.
  const twice = bare({ edition_or_model: '10307', attributes: [{ key: 'set number', value: '10307' }] })
  assert.deepEqual(cardToDraft(twice, SETS).draft.attributes, { set_number: '10307' })
  const two = bare({ edition_or_model: '2024', attributes: [{ key: 'set number', value: '10307' }] })
  assert.deepEqual(cardToDraft(two, SETS).draft.attributes, { set_number: '10307', edition: '2024' })
  // Words are an edition, a piece count is not a set number, and other categories are untouched.
  assert.deepEqual(cardToDraft(bare({ edition_or_model: 'Ultimate Collector Series' }), SETS).draft.attributes,
    { edition: 'Ultimate Collector Series' })
  assert.deepEqual(cardToDraft(bare({ edition_or_model: '2001' }), DISCS).draft.attributes, { edition: '2001' })
})

test('the shelf kinds for kitchen things and furniture', () => {
  const rows = [
    { id: 'k', name: 'Kitchen', parent_id: null, owner_id: null },
    { id: 'a', name: 'Appliances', parent_id: 'k', owner_id: null },
    { id: 'f', name: 'Furniture', parent_id: null, owner_id: null },
  ]
  assert.equal(categoryIdForKind('kitchen appliance', rows), 'a')
  assert.equal(categoryIdForKind('kitchenware', rows), 'k')
  assert.equal(categoryIdForKind('furniture', rows), 'f')
})

// --- found in the F1 review ----------------------------------------------------------------------------------

test('a value that rules an option out does not become it', () => {
  const discs = (v) => optionFor(DISCS[1].options, v)
  const packaging = (v) => optionFor(DISCS[3].options, v)
  assert.equal(discs('not 4K UHD'), null)
  assert.equal(discs('not HD DVD'), null)
  assert.equal(packaging('no steelbook or slipcover'), null)
  assert.equal(packaging('no visible slipcover'), null)
  assert.equal(packaging('Steelbook, no slipcover'), 'Steelbook')
  assert.equal(discs('Blu-ray (not 4K)'), 'Blu-ray')
})

test('joined formats and unlisted machines are not chosen', () => {
  const discs = (v) => optionFor(DISCS[1].options, v)
  const platform = (v) => optionFor(PLATFORMS, v)
  for (const v of ['4K UHD / Blu-ray', 'UHD/Blu-ray', '4K UHD or Blu-ray', 'Blu-ray and digital']) assert.equal(discs(v), null, v)
  assert.equal(discs('4K Ultra HD Blu-ray'), '4K UHD')
  for (const v of ['PlayStation 4/5', 'PlayStation VR', 'PlayStation Classic', 'Xbox Series']) assert.equal(platform(v), null, v)
  assert.equal(platform('Xbox Series X/S'), 'Xbox Series X|S')
  assert.equal(platform('Xbox Series X|S game'), 'Xbox Series X|S')
  assert.equal(platform('PlayStation game disc'), 'PlayStation')
  assert.equal(platform('Sony PlayStation'), 'PlayStation')
})

test('a number or word in an edition fills no record size, speed or kind', () => {
  const ALBUMS = [
    { key: 'format', label: 'Format', type: 'choice', options: ['Vinyl', 'CD', 'Cassette', 'Other'] },
    { key: 'record_size', label: 'Record size', type: 'choice', options: ['12"', '10"', '7"'] },
    { key: 'edition', label: 'Edition', type: 'text' },
  ]
  const found = { ...FOUND, creator_or_maker: null, volumes_or_count: null }
  for (const text of ['10 year anniversary CD', 'CD Volume 7']) {
    assert.deepEqual(foundToDraft({ ...found, edition_or_format: text }, 'c', ALBUMS).draft.attributes,
      { format: 'CD', edition: text })
  }
  assert.deepEqual(cardToDraft(bare({ attributes: [{ key: 'record size', value: '12"' }] }), ALBUMS).draft.attributes,
    { record_size: '12"' })
})

test('words that go to another field, or to none, are still kept', () => {
  const CARDS = [
    { key: 'product_type', label: 'Product type', type: 'choice', options: ['Booster pack', 'Booster box', 'Other'] },
    { key: 'edition', label: 'Edition', type: 'text' },
  ]
  const found = { ...FOUND, creator_or_maker: null, volumes_or_count: null, edition_or_format: '1st Edition booster box' }
  assert.deepEqual(foundToDraft(found, 'c', CARDS).draft.attributes,
    { product_type: 'Booster box', edition: '1st Edition booster box' })
  const VHS = [{ key: 'kind', label: 'Movie or TV', type: 'choice', options: ['Movie', 'TV', 'Other'] },
    { key: 'edition', label: 'Edition', type: 'text' }]
  assert.deepEqual(cardToDraft(bare({ platform_or_format: 'VHS movie' }), VHS).draft.attributes, { format: 'VHS movie' })
  const { draft } = cardToDraft(bare({ platform_or_format: 'UMD slipcover' }), DISCS)
  assert.deepEqual(draft.attributes, { packaging: 'Slipcover', format_as_written: 'UMD slipcover' })
})

test('set numbers: the real one wins, and a year is not one', () => {
  const sets = (over) => cardToDraft(bare(over), SETS).draft.attributes
  assert.deepEqual(sets({ attributes: [{ key: 'item number', value: '6379521' }, { key: 'set number', value: '10307' }] }),
    { set_number: '10307', item_number: '6379521' })
  assert.deepEqual(sets({ edition_or_model: '2024' }), { edition: '2024' })
  assert.deepEqual(sets({ edition_or_model: '2022', attributes: [{ key: 'set number', value: '10307 (Eiffel Tower)' }] }),
    { set_number: '10307 (Eiffel Tower)', edition: '2022' })
  assert.deepEqual(sets({ edition_or_model: 'Set 2024' }), { set_number: '2024' })
  assert.deepEqual(sets({ attributes: [{ key: 'set number', value: '10307' }, { key: 'Set number', value: '10308' }] }),
    { set_number: '10307', set_number_as_written: '10308' })
})

test('a shelf row mark names the field it is about', () => {
  assert.deepEqual(['name', 'sealed', 'attributes.volumes', 'attributes.edition', 'attributes.platform',
    'attributes.format_as_written'].map(noteFor),
  ['Check title', 'Sealed is a guess', 'Check volumes', 'Check edition', 'Check platform', 'Check format'])
})

// --- two formats on one disc (F6) ----------------------------------------------------------------------------

const TREE = JSON.parse(readFileSync(new URL('../../../supabase/category_tree.json', import.meta.url), 'utf8'))
const REAL_DISC_FORMATS = TREE.categories.find((c) => c.name === 'Movies & TV').children
  .find((c) => c.name === 'Discs').fields.find((f) => f.key === 'format').options

test('the Discs fixture has the real format options', () => {
  assert.deepEqual(DISCS[1].options, REAL_DISC_FORMATS)
})

test('formats joined by + & or and are the combo; or and / still ask', () => {
  const discs = (v) => optionFor(REAL_DISC_FORMATS, v)
  for (const [v, combo] of [
    ['4K UHD + Blu-ray', '4K UHD + Blu-ray'], ['4k uhd + blu-ray', '4K UHD + Blu-ray'],
    ['4K Ultra HD + Blu-ray', '4K UHD + Blu-ray'], ['Blu-ray + 4K UHD', '4K UHD + Blu-ray'],
    ['Blu-ray & DVD', 'Blu-ray + DVD'], ['Blu-ray and DVD', 'Blu-ray + DVD'], ['DVD + Blu-ray', 'Blu-ray + DVD'],
    ['4K UHD + Blu-ray (2 discs); steelbook', '4K UHD + Blu-ray'],
    // F6 review: words that are no format are left out of the join, a bracket that names none is dropped, and
    // three formats give the first combo that fits, as the server's norm_format() and the listing hints do.
    ['4K UHD + Blu-ray + Digital', '4K UHD + Blu-ray'], ['Blu-ray + DVD + Digital', 'Blu-ray + DVD'],
    ['Blu-ray (2 discs) + DVD', 'Blu-ray + DVD'], ['4K UHD + Blu-ray + DVD', '4K UHD + Blu-ray'],
  ]) assert.equal(discs(v), combo, v)
  // A guess between two, one format with a word that is none, or two that are no combo: the owner is asked.
  for (const v of ['4K UHD / Blu-ray', '4K UHD or Blu-ray', 'Blu-ray/DVD', 'Blu-ray or DVD', 'Blu-ray / DVD + Digital',
    'Blu-ray + Digital', '4K UHD + DVD', 'HD DVD + DVD', '4K UHD + DVD + Digital']) assert.equal(discs(v), null, v)
  assert.equal(discs('Blu-ray (not 4K)'), 'Blu-ray') // a bracket that names an option is still read
  // One name is one format: "4K UHD Blu-ray" is the 4K disc, not the combo, though its words are the same.
  assert.equal(discs('4K UHD Blu-ray'), '4K UHD')
  assert.equal(discs('4K Ultra HD Blu-ray'), '4K UHD')
})

test('a stray "+" counts only against a combo option (F6 review)', () => {
  assert.equal(spelled(PLATFORMS, 'PS4+'), 'PS4')
  assert.equal(spelled(['4K UHD', 'Blu-ray', 'Other'], 'Blu-ray +'), 'Blu-ray')
  assert.equal(spelled(REAL_DISC_FORMATS, '4K UHD+Blu-ray'), '4K UHD + Blu-ray')
  assert.equal(spelled(REAL_DISC_FORMATS, '4K UHD Blu-ray'), null) // one name is not the combo
  assert.equal(fitValue({ key: 'platform', type: 'choice', options: PLATFORMS }, 'PS4+'), 'PS4')
})

test('a field without combo options still asks for joined formats', () => {
  const old = ['4K UHD', 'Blu-ray', 'DVD', 'HD DVD', 'Other']
  for (const v of ['4K UHD + Blu-ray', 'Blu-ray + DVD', 'Blu-ray and DVD']) assert.equal(optionFor(old, v), null, v)
})

test('a combo on the card fills the format and is shared as written', () => {
  const { draft, flags } = cardToDraft(bare({ platform_or_format: '4K Ultra HD + Blu-ray' }), DISCS)
  assert.equal(draft.attributes.format, '4K UHD + Blu-ray')
  assert.ok(!('format_as_written' in draft.attributes) && !flags['attributes.format'])
  const guess = cardToDraft(bare({ platform_or_format: '4K UHD / Blu-ray' }), DISCS)
  assert.equal(guess.draft.attributes.format, undefined)
  assert.equal(guess.draft.attributes.format_as_written, '4K UHD / Blu-ray')
})

test('the Format question still comes with all 7 formats; long lists still do not', () => {
  const qs = followUps({ sealed: false, attributes: {} }, DISCS)
  assert.equal(qs[0].key, 'attributes.format')
  assert.deepEqual(qs[0].options.map((o) => o.value), REAL_DISC_FORMATS)
  assert.equal(REAL_DISC_FORMATS.length, 7)
  assert.ok(!followUps({ sealed: false, attributes: {} }, REAL_GAMES).some((q) => q.key === 'attributes.platform'))
  assert.equal(fitValue(DISCS[1], 'Blu-ray + DVD'), 'Blu-ray + DVD')
})
