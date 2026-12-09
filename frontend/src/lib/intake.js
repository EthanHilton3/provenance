/**
 * Intake rules that don't need a screen: turning the AI's proposal into an editable item draft, which values to mark
 * as unsure, the one-tap follow-up questions, the group "kind" to category mapping, and when to poll.
 *
 * The proposal is model output. Nothing here trusts it: it only pre-fills a draft that the owner edits and confirms,
 * and the backend validates what is confirmed exactly like a hand-made item.
 *
 * Flags are `{key: reason}`, where key is an ItemForm field ("name", "sealed"...) or "attributes.<key>". They mark
 * values to check, and a flag goes away when the owner changes that value (clearFlags).
 */
import { createBody, emptyDraft } from './item.js'
import { visibleFields } from './fields.js'

// --- group photos: the model's `kind` -> a built-in category ------------------------------------------------

/** [parent, child] or [top-level] by name. null: the owner must choose (a box set can hold anything). */
export const KIND_CATEGORY = {
  'novel or book': ['Books'],
  'manga or comic volume': ['Books', 'Manga'],
  'art book or guide': ['Books'],
  'box set or slipcase set': null,
  'video game': ['Video Games', 'Games'],
  'movie or TV disc set': ['Movies & TV', 'Discs'],
  'amiibo or figure': ['Toys', 'Figures'],
  'trading card or card product': ['Games & Puzzles', 'Trading card games'],
  'board game or puzzle': ['Games & Puzzles', 'Board games'],
  'toy or building set': ['Toys'],
  'wall art or decor': ['Home Decor'],
  'electronics or accessory': ['Electronics'],
  'kitchen appliance': ['Kitchen', 'Appliances'],
  kitchenware: ['Kitchen'],
  furniture: ['Furniture'],
  other: ['Other'],
}

/** The built-in category id for a kind, from the category rows (GET /api/categories); '' when none fits. */
export function categoryIdForKind(kind, rows = []) {
  const path = KIND_CATEGORY[kind] === undefined ? KIND_CATEGORY.other : KIND_CATEGORY[kind]
  if (!path) return ''
  const builtIn = rows.filter((c) => !c.owner_id)
  const top = builtIn.find((c) => !c.parent_id && c.name === path[0])
  if (!top) return ''
  if (path.length === 1) return top.id
  return builtIn.find((c) => c.parent_id === top.id && c.name === path[1])?.id || ''
}

// --- putting the model's words into fields -------------------------------------------------------------------

const norm = (s) => String(s ?? '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim()
const blank = (v) => v === undefined || v === null || (typeof v === 'string' && v.trim() === '')

/** The template field a free-text name refers to ("Disc count" or "disc_count" -> disc_count), or null. */
export function fieldFor(name, fields = []) {
  const n = norm(name)
  if (!n) return null
  return fields.find((f) => norm(f.key) === n || norm(f.label) === n) || null
}

/** A key for a value the template doesn't have: "Disc count!" -> "disc_count". */
export function keyFrom(name) {
  return norm(name).replace(/ /g, '_').slice(0, 64)
}

// Other ways the model writes an option. Without these, "holds one option" would pick the wrong one: "4K Ultra HD
// Blu-ray" holds "Blu-ray", "PlayStation 2" holds "PlayStation", "Super NES" holds "NES", "Xbox Series X" holds "Xbox".
// Keys and spellings are in norm() form; an entry counts only for a field that has that option.
const ALSO_WRITTEN = {
  '4k uhd': ['4k', 'uhd', 'ultra hd', '4k ultra hd', '4k blu ray', 'uhd blu ray', 'ultra hd blu ray', '4k uhd blu ray',
    '4k ultra hd blu ray'],
  'super nintendo': ['snes', 'super nes'],
  playstation: ['ps1', 'playstation 1'],
  ps2: ['playstation 2'],
  ps3: ['playstation 3'],
  ps4: ['playstation 4'],
  ps5: ['playstation 5'],
  psp: ['playstation portable'],
  'ps vita': ['playstation vita'],
  'xbox series x s': ['xbox series x', 'xbox series s'],
  'turbografx 16': ['pc engine'],
}
// Only these pick-lists are looked for inside a longer value. In the others a number or a word means something else
// ("10 year anniversary" is not a 10" record), so they take a value that is the option and nothing more.
const IN_A_SENTENCE = new Set(['format', 'platform', 'packaging', 'product_type'])
const CLAUSE = /[;,.()]+/
const JOINED = /\/|\+|&|\bor\b|\band\b/i
const GUESS = /\/|\bor\b/i // "4K UHD / Blu-ray", "4K or Blu-ray": the model can't tell which, so the owner is asked
const NOT = /\b(no|not|non|without)\b/i
// Names that start other products' names: "PlayStation VR" and "Xbox Series" are not the first PlayStation or Xbox.
const FAMILY = new Set(['playstation', 'xbox'])
const AFTER_FAMILY = new Set(['game', 'disc', 'console', 'controller', 'cartridge'])

// An option that joins two others ("4K UHD + Blu-ray", F6) is a combo pack: one case with discs of both formats.
const isCombo = (o) => o.includes('+')
// norm() keeping the "+", so "4K UHD Blu-ray" (one name: the 4K disc) is not the combo "4K UHD + Blu-ray".
const normJoined = (s) => String(s ?? '').split('+').map(norm).join(' + ')

/** The option the value is, in its spelling, or null. A "+" counts only against a combo option ("PS4+" is PS4). */
export function spelled(options = [], value) {
  const text = norm(value)
  return (text && options.find((o) => (isCombo(o) ? normJoined(o) === normJoined(value) : norm(o) === text))) || null
}

/**
 * The first combo option, in the field's order, whose parts are all held: {4K UHD, Blu-ray} is "4K UHD + Blu-ray",
 * and three formats give the first that fits, as the server's combo_of() does (there is no option for three).
 */
function comboOf(options, held) {
  return options.find((o) => isCombo(o)
    && o.split('+').every((part) => held.some((h) => norm(h) === norm(part)))) || null
}

// A bracket that holds none of the options says nothing about which: "Blu-ray (2 discs) + DVD" is "Blu-ray + DVD".
const dropEmptyBrackets = (options, value) =>
  value.replace(/\(([^()]*)\)/g, (whole, inner) => (heldBy(options, inner).length ? whole : ' '))

/** The options whose words appear in `part`. A match inside a longer one doesn't count. Combos are found by joins. */
function heldBy(options, part) {
  const words = norm(part).split(' ')
  const hits = []
  for (const o of options.filter((x) => norm(x) !== 'other' && !isCombo(x))) {
    for (const phrase of [norm(o), ...(ALSO_WRITTEN[norm(o)] || [])]) {
      const p = phrase.split(' ')
      for (let start = 0; start + p.length <= words.length; start++) {
        if (p.every((w, i) => words[start + i] === w)) hits.push({ o, phrase, start, end: start + p.length })
      }
    }
  }
  const size = (h) => h.end - h.start
  return [...new Set(hits
    .filter((h) => !hits.some((x) => x.start <= h.start && x.end >= h.end && size(x) > size(h)))
    .filter((h) => !FAMILY.has(h.phrase) || h.end === words.length || AFTER_FAMILY.has(words[h.end]))
    .map((h) => h.o))]
}

/**
 * The option a value means: the one it is, else the only one it holds as whole words ("Nintendo GameCube game disc"
 * is GameCube; "Switch 2" is not also "Switch"). null when it holds none or several, or joins one to something else
 * ("4K UHD / Blu-ray", "PlayStation 4/5"): nothing is chosen for the owner. Two or more options joined by "+", "&"
 * or "and" are the combo option they make ("4K Ultra HD + Blu-ray + Digital" is "4K UHD + Blu-ray"; three formats give
 * the first combo that fits, as on the server), when the field has one; joined words that hold no option are left
 * out. "or" and "/" are a guess between them, so they still ask. A part that says "no"
 * or "not" is left out ("Steelbook; disc format not visible"). "Other" must be the whole value.
 */
export function optionFor(options = [], value) {
  const equal = spelled(options, value)
  if (equal !== null) return equal
  const found = new Set()
  const text = dropEmptyBrackets(options, String(value ?? '').replace(/\bx\s*\/\s*s\b/gi, 'x s'))
  for (const clause of text.split(CLAUSE)) {
    if (!norm(clause) || NOT.test(clause)) continue
    const parts = clause.split(JOINED).filter((p) => norm(p)).map((p) => heldBy(options, p))
    const held = [...new Set(parts.flat())]
    if (held.length && parts.length > 1 && !parts.every((p) => p.length === 1 && p[0] === held[0])) {
      // Joined words that hold no option ("+ Digital") are left out, when at least two options make a combo.
      const combo = !GUESS.test(clause) && held.length >= 2 && parts.every((p) => p.length <= 1)
        && comboOf(options, held)
      if (!combo) return null
      found.add(combo)
      continue
    }
    for (const o of held) found.add(o)
  }
  return found.size === 1 ? [...found][0] : null
}

/** The option of this choice field that the value means, or null. */
const meant = (field, value) => (IN_A_SENTENCE.has(field.key) ? optionFor : spelled)(field.options || [], value)

/**
 * The value in the field's own terms: a choice option in its spelling, a number as a number, yes/no as a boolean.
 * Text that fits none of them comes back as it is; place() and cardToDraft() keep that out of the field (fits).
 */
export function fitValue(field, value) {
  const text = String(value).trim()
  if (!field) return text
  if (field.type === 'choice') return meant(field, text) ?? text
  if (field.type === 'number') {
    const n = Number(text.replace(/,/g, ''))
    return text !== '' && Number.isFinite(n) ? n : text
  }
  if (field.type === 'boolean') {
    if (/^(yes|true|y)$/i.test(text)) return true
    if (/^(no|false|n)$/i.test(text)) return false
  }
  return text
}

/** The choice fields with an option this value means ("Blu-ray steelbook" -> format and packaging). */
function choicesHolding(value, fields) {
  return fields.filter((f) => f.type === 'choice' && meant(f, value) !== null)
}

/** Whether the value is more than an option's name, so a text field should keep all of it. */
const saysMore = (value, held) => !held.some((f) => spelled(f.options, value) !== null)

/**
 * Puts `value` in the first of `keys` the category has, else under `fallback` as an "other detail". With `byOption`,
 * it goes to every choice field with an option it means. When it says more than that and its own field (the first of
 * `keys`) isn't one of them, the whole value is kept too, so no words are lost. Returns the attribute keys used.
 */
function place(attrs, fields, value, keys, fallback, { byOption = false } = {}) {
  if (blank(value)) return []
  const put = (key, field) => {
    if (blank(attrs[key])) attrs[key] = fitValue(field, value)
    return key
  }
  const own = keys.map((k) => fields.find((f) => f.key === k)).find(Boolean)
  const held = byOption ? choicesHolding(value, fields) : []
  const used = held.map((f) => put(f.key, f))
  if (held.length && (held.includes(own) || !saysMore(value, held))) return used
  if (own && !held.length && fits(own, value)) return [put(own.key, own)]
  // Text a pick-list can't take stays beside it, under a name no release is made from; a number's goes to `fallback`.
  if (own?.type === 'choice') return [...used, put(`${own.key}_as_written`, null)]
  if (own && own.type !== 'number') return [...used, put(own.key, own)]
  return [...used, put(fallback, null)]
}

/**
 * Whether a value can go in a field without losing or inventing anything. A pick-list takes only its options: its
 * value is shared and drives the duplicate check. Text never goes in a number field: a number input can't show
 * "vols 1-3", and typing over it keeps only the digits (Manga's Volume is a number: one item per volume).
 */
function fits(field, value) {
  if (field?.type === 'choice') return meant(field, value) !== null
  return !field || field.type !== 'number' || typeof fitValue(field, value) === 'number'
}

// A building set's number: "10307", "10307-1", "Set #10307". Attribute names the model uses for one.
const SET_NUMBER = /^(?:lego\s+)?(?:set\s*)?(?:(?:no\.?|number|#)\s*)?(\d{3,7}(?:-1)?)$/i
const SET_NUMBER_NAMES = /^(lego )?(set|model|item|product)( (number|no|num))?$|^number$/
const A_YEAR = /^(19|20)\d\d$/

const setNumberIn = (value) => String(value ?? '').trim().match(SET_NUMBER)?.[1] ?? null

/**
 * The set number among a card's attributes and edition: {number, from} (the attribute it came from, if one), or null.
 * An attribute called "set number" comes first, then the looser names ("item number"), then the edition, where a bare
 * year stays an edition. A "set number" that isn't a plain number is left to go in the field as written.
 */
function findSetNumber(given, edition, fields) {
  const exact = given.filter((a) => fieldFor(a.key, fields)?.key === 'set_number')
  const from = exact.find((a) => setNumberIn(a.value))
    ?? (exact.length ? null : given.find((a) => SET_NUMBER_NAMES.test(norm(a.key)) && setNumberIn(a.value)))
  if (from) return { number: setNumberIn(from.value), from }
  if (exact.length || A_YEAR.test(String(edition ?? '').trim())) return null
  const number = setNumberIn(edition)
  return number ? { number, from: null } : null
}

/** A pick-list left empty because the model's words fit none of its options: say so on the field. */
function flagUnmatched(attrs, fields, flags) {
  for (const f of fields) {
    if (f.type !== 'choice' || !blank(attrs[f.key]) || blank(attrs[`${f.key}_as_written`])) continue
    flags[`attributes.${f.key}`] = `The AI wrote "${attrs[`${f.key}_as_written`]}", which is not one of the choices`
  }
}

const EDITION_CHECK = 'AI guess: editions are often misread, check it'

/** sealed from the single-item card's condition, and whether it is a guess. */
export function sealedFromCondition(condition) {
  if (condition === 'sealed / new in box') return true
  if (condition === 'opened / used') return false
  return null
}

/**
 * A single-item card -> {draft, flags, question}. `fields` are the card's category fields (category_fields(),
 * inherited ones included); without them every value lands in "other details", which is still editable.
 */
export function cardToDraft(card, fields = [], { occasionId = '' } = {}) {
  const draft = { ...emptyDraft(card?.category_id || ''), occasion_id: occasionId || '' }
  const flags = {}
  if (!card) return { draft, flags, question: '' }
  draft.name = card.name || ''
  draft.brand = card.brand_or_maker || ''
  draft.franchise = card.franchise_or_series || ''
  draft.sealed = sealedFromCondition(card.condition)
  if (card.bundle_contents?.length) draft.notes = `Includes: ${card.bundle_contents.join(', ')}`

  const attrs = {}
  const given = (card.attributes || []).filter((a) => !blank(a?.key) && !blank(a?.value))

  // A building set's number goes in Set number, wherever the model put it. A different number elsewhere is kept.
  let edition = card.edition_or_model
  const used = new Set()
  const set = fields.some((f) => f.key === 'set_number') ? findSetNumber(given, edition, fields) : null
  if (set) {
    attrs.set_number = set.number
    flags['attributes.set_number'] = 'AI guess: check the set number'
    if (set.from) used.add(set.from)
    if (setNumberIn(edition) === set.number) edition = null
  }

  const ed = place(attrs, fields, edition, ['edition', 'model'], 'edition')
  const pf = place(attrs, fields, card.platform_or_format, ['platform', 'format'], 'format', { byOption: true })
  const hasPickList = fields.some((f) => f.type === 'choice' && (f.key === 'platform' || f.key === 'format'))
  for (const a of given) {
    if (used.has(a)) continue
    let field = fieldFor(a.key, fields)
    let key = field ? field.key : keyFrom(a.key)
    // "format" on a game, which has Platform instead: the same rule, or the words would be shared as the format.
    if (!field && hasPickList && (key === 'format' || key === 'platform')) {
      const held = choicesHolding(a.value, fields)
      for (const f of held) if (blank(attrs[f.key])) attrs[f.key] = fitValue(f, a.value)
      const landed = held.some((f) => f.key === 'platform' || f.key === 'format')
      if (!landed && blank(attrs[`${key}_as_written`])) attrs[`${key}_as_written`] = String(a.value).trim()
      continue
    }
    if (!fits(field, a.value)) {
      field = null
      key = `${key}_as_written` // not the field's own key, or the text would land in it after all
    }
    if (key === 'set_number' && set && setNumberIn(a.value) !== set.number) key = 'set_number_as_written'
    if (key && blank(attrs[key])) attrs[key] = fitValue(field, a.value)
  }
  draft.attributes = attrs

  if (card.confidence === 'low') flags.name = 'The AI was not sure what this is'
  else if (card.confidence === 'medium') flags.name = 'The AI was not sure of the exact product'
  for (const key of ed) flags[`attributes.${key}`] = EDITION_CHECK
  if (card.confidence !== 'high') for (const key of pf) flags[`attributes.${key}`] = 'AI guess, check it'
  flagUnmatched(attrs, fields, flags)
  if (draft.sealed !== null) flags.sealed = 'AI guess: sealed and opened are easy to mix up'
  return { draft, flags, question: card.ask_user || '' }
}

/**
 * One item from a group photo -> {draft, flags}. `categoryId` is the row's category (from its kind, or the owner's
 * choice) and `fields` its fields.
 */
export function foundToDraft(found, categoryId = '', fields = [], { occasionId = '' } = {}) {
  const draft = { ...emptyDraft(categoryId), occasion_id: occasionId || '' }
  const flags = {}
  draft.name = found.name || ''
  draft.franchise = found.series_or_franchise || ''
  draft.sealed = typeof found.sealed === 'boolean' ? found.sealed : null
  const attrs = {}
  // Books have an author, albums an artist: a creator goes there; anything else is the brand.
  const [creatorKey] = place(attrs, fields, found.creator_or_maker, ['author', 'artist', 'creators'], '__none')
  if (creatorKey === '__none') {
    delete attrs.__none
    draft.brand = found.creator_or_maker || ''
  }
  const vol = place(attrs, fields, found.volumes_or_count, ['volume', 'issue_or_volume'], 'volumes')
  const ed = place(attrs, fields, found.edition_or_format, ['edition', 'format'], 'edition', { byOption: true })
  draft.attributes = attrs

  if (found.confidence === 'low') flags.name = 'The AI was not sure what this is'
  else if (found.confidence === 'medium') flags.name = 'Check the exact title'
  for (const key of vol) flags[`attributes.${key}`] = 'AI guess: volume numbers are often misread, check them'
  for (const key of ed) flags[`attributes.${key}`] = EDITION_CHECK
  flagUnmatched(attrs, fields, flags)
  if (draft.sealed !== null) flags.sealed = 'AI guess: sealed and opened are easy to mix up'
  return { draft, flags }
}

/** The short mark a shelf row shows for one flag. */
export function noteFor(key) {
  if (key === 'name') return 'Check title'
  if (key === 'sealed') return 'Sealed is a guess'
  if (!key.startsWith('attributes.')) return 'Check'
  const field = key.slice(11).replace(/_as_written$/, '')
  return /volume/.test(field) ? 'Check volumes' : `Check ${field.replace(/_/g, ' ')}`
}

/** Flags whose value the owner has since changed are dropped: they've looked at it. */
export function clearFlags(before, after, flags) {
  const out = { ...flags }
  for (const key of Object.keys(flags)) {
    const [top, sub] = key.startsWith('attributes.') ? ['attributes', key.slice(11)] : [key, null]
    const a = sub ? before.attributes?.[sub] : before[top]
    const b = sub ? after.attributes?.[sub] : after[top]
    if (a !== b) delete out[key]
  }
  return out
}

// --- one-tap follow-up questions -----------------------------------------------------------------------------

// Discs' format has 7 options with its two combos (F6), and "Blu-ray or DVD?" is the question that matters most.
const MAX_CHOICES = 7
// The edition-level details the feasibility tests found the models miss most ("Blu-ray or DVD?") are asked first;
// other short choice fields follow in template order.
const FIRST = ['format', 'platform', 'packaging', 'product_type', 'base_or_expansion']
const rank = (f) => (FIRST.includes(f.key) ? FIRST.indexOf(f.key) : FIRST.length)

/**
 * Up to `max` one-tap questions for what is still missing: sealed when unknown, then the category's empty choice
 * fields with a short list of answers (a 37-option platform list is not one tap). Each is
 * {key, question, options: [{label, value}]}; key is "sealed" or "attributes.<key>".
 */
export function followUps(draft, fields = [], max = 2) {
  const out = []
  if (draft.sealed === null || draft.sealed === undefined) {
    out.push({ key: 'sealed', question: 'Still sealed?', options: [{ label: 'Sealed', value: true }, { label: 'Opened', value: false }] })
  }
  const attrs = draft.attributes || {}
  const candidates = visibleFields(fields, attrs)
    .filter((f) => blank(attrs[f.key]) && f.type === 'choice' && (f.options || []).length > 0 && f.options.length <= MAX_CHOICES)
    .sort((a, b) => rank(a) - rank(b)) // stable: template order within a rank
  for (const f of candidates) {
    if (out.length >= max) break
    out.push({ key: `attributes.${f.key}`, question: `${f.label}?`, options: f.options.map((o) => ({ label: o, value: o })) })
  }
  return out
}

/** The draft with one follow-up answered. */
export function answer(draft, key, value) {
  if (key.startsWith('attributes.')) return { ...draft, attributes: { ...draft.attributes, [key.slice(11)]: value } }
  return { ...draft, [key]: value }
}

// --- confirming ----------------------------------------------------------------------------------------------

/** The item body for POST /api/intake/jobs/{id}/confirm: the same body as a hand-made item, plus its occasion. */
export function confirmItem(draft) {
  return { ...createBody(draft), occasion_id: draft.occasion_id || null }
}

/**
 * A confirm's 422, split per item: `{0: {name: "...", "attributes.volume": "..."}}`, indexed like the items sent.
 * FastAPI reports each as loc ["body", "items", i, field, key?].
 */
export function itemErrors(body) {
  const out = {}
  const d = body && body.detail
  if (!Array.isArray(d)) return out
  for (const e of d) {
    const loc = Array.isArray(e?.loc) ? e.loc : []
    if (loc[0] !== 'body' || loc[1] !== 'items' || typeof loc[2] !== 'number' || typeof loc[3] !== 'string') continue
    const name = loc[3] === 'attributes' && typeof loc[4] === 'string' ? `attributes.${loc[4]}` : loc[3]
    out[loc[2]] ??= {}
    out[loc[2]][name] ??= String(e.msg || 'Not valid').replace(/^Value error, /, '')
  }
  return out
}

/** Grid rows that will be saved: selected, named and with a category. */
export function readyRows(rows) {
  return rows.filter((r) => r.selected && r.draft.name.trim() && r.draft.category_id)
}

// --- polling -------------------------------------------------------------------------------------------------

const PENDING = new Set(['queued', 'processing'])
export const hasPending = (jobs = []) => jobs.some((j) => PENDING.has(j.status))

/** Start quick, slow down while nothing changes, quick again when something does. */
export function nextDelay(previous, changed, { min = 2000, max = 15000 } = {}) {
  if (changed || !previous) return min
  return Math.min(max, Math.round(previous * 1.5))
}

/** A fingerprint of what the list shows, to tell whether a poll changed anything. */
export const jobsKey = (jobs = []) => jobs.map((j) => `${j.id}:${j.status}:${j.attempts}`).join('|')

export function statusText(job) {
  switch (job.status) {
    case 'queued': return job.error ? `Trying again soon. ${job.error}` : 'Waiting for the AI'
    case 'processing': return 'Reading the photo…'
    case 'needs_review': return job.mode === 'group'
      ? `Ready to review: ${job.card?.items?.length ?? 0} found`
      : `Ready to review${job.card?.name ? `: ${job.card.name}` : ''}`
    case 'failed': return job.error || 'The AI could not read this photo'
    case 'done': return 'Saved'
    case 'discarded': return 'Discarded'
    default: return job.status
  }
}

/**
 * A row on the Review page (U2): its title, a line of detail while the AI is reading or when it failed, and a chip that says
 * where it stands. `tone` is a StatusChip's. A card waiting for you is named by what the AI found.
 */
export function jobRow(job) {
  switch (job.status) {
    case 'needs_review': return {
      title: job.mode === 'group' ? `${job.card?.items?.length ?? 0} found on the shelf` : job.card?.name || 'Ready to check',
      detail: '', chip: { tone: 'accent', label: 'Ready' },
    }
    case 'failed': return { title: "Couldn't read this photo", detail: statusText(job), chip: { tone: 'warn', label: 'Needs you' } }
    case 'queued':
    case 'processing': return { title: job.status === 'queued' ? 'Waiting for the AI' : 'Reading the photo…', detail: job.status === 'queued' && job.error ? statusText(job) : '', chip: { tone: 'neutral', label: 'Being read', icon: 'none' } }
    default: return { title: statusText(job), detail: '', chip: null }
  }
}

/**
 * Where the review goes when nothing else waits: the Review page (/intake), saying how many were saved and any note
 * from the last save (P2: "Someone already linked this release to ...").
 */
export function afterSaveQuery(saved, note = '') {
  return { ...(saved ? { saved: String(saved) } : {}), ...(note ? { note } : {}) }
}
