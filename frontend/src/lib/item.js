import { fromChips, picksBody, picksFromGivers, samePicks } from './givers.js'
import { MY_CURRENCY, cleanAmount, formatMoney, fullPriceOf, savingLine } from './money.js'

/**
 * Item editing rules that don't need a screen: which fields the S7 forms edit, how an edit becomes a PATCH, and
 * what differs between two versions of an item (for the "changed since you loaded it" panel).
 */

export const CONDITIONS = [
  ['new', 'New'],
  ['like_new', 'Like new'],
  ['very_good', 'Very good'],
  ['good', 'Good'],
  ['fair', 'Fair'],
  ['poor', 'Poor'],
]
const CONDITION_LABEL = Object.fromEntries(CONDITIONS)

/**
 * The item columns the forms edit, with their labels. `attributes` (the category's fields) is handled per key.
 * Franchise, brand and signed-by are columns because every item has them and they are searched across categories.
 */
export const ITEM_FIELDS = [
  ['name', 'Name'],
  ['category_id', 'Category'],
  ['franchise', 'Franchise / series'],
  ['brand', 'Brand / maker'],
  ['signed_by', 'Signed by'],
  ['condition_grade', 'Condition'],
  ['sealed', 'Sealed'],
  ['acquired_on', 'Acquired'],
  ['source', 'Where from'],
  ['price_paid', 'Price paid'],
  ['notes', 'Notes'],
]
// sealed: true, false, or null for "not recorded" (S10: the AI often can't tell, and a guess must not become a fact).
const NULLABLE = new Set(['condition_grade', 'acquired_on', 'source', 'notes', 'franchise', 'brand', 'signed_by', 'sealed',
  'price_paid'])
/** The columns in the form's "More details" section. */
export const MORE_DETAILS = ['franchise', 'brand', 'signed_by']

const isEmpty = (v) => v === null || v === undefined || (typeof v === 'string' && v.trim() === '')
/**
 * Equal for editing purposes: blank text and null are the same, and so are "3" and 3. A price (`key` 'price_paid')
 * compares as a number, so "40.00" is the 40 that was loaded; other values do not ("03" is not 3).
 */
export function same(a, b, key = null) {
  if (isEmpty(a) && isEmpty(b)) return true
  if (isEmpty(a) || isEmpty(b)) return false
  if (key === 'price_paid') {
    const x = Number(String(a).trim())
    const y = Number(String(b).trim())
    if (Number.isFinite(x) && Number.isFinite(y)) return x === y
  }
  if (typeof a === 'string' || typeof b === 'string') return String(a).trim() === String(b).trim()
  return a === b
}

/** A blank form for a new item. */
export function emptyDraft(categoryId = '') {
  return { name: '', category_id: categoryId, franchise: '', brand: '', signed_by: '', condition_grade: '', sealed: null,
    acquired_on: '', source: '', price_paid: '', notes: '', attributes: {}, full_price: '', full_price_currency: 'USD',
    givers: [] }
}

/** An editable copy of a saved item. */
export function draftFrom(item) {
  const d = {}
  for (const [k] of ITEM_FIELDS) d[k] = item[k] ?? (k === 'sealed' ? null : '')
  if (typeof d.price_paid === 'number') d.price_paid = d.price_paid.toFixed(2)
  d.attributes = { ...(item.attributes || {}) }
  // R1: the release's full price, typed here only while the release has none (it is not an item column).
  d.full_price = ''
  d.full_price_currency = 'USD'
  // G1: who gave it, as the From picker's picks (a group once, with who was in it for this gift).
  d.givers = picksFromGivers(item.givers)
  return d
}

function clean(key, value) {
  if (key === 'price_paid' && value !== null && value !== undefined) value = cleanAmount(value)
  if (typeof value === 'string') value = value.trim()
  if (NULLABLE.has(key) && isEmpty(value)) return null
  return value
}

/** Category field values with blanks dropped, so an emptied field is removed rather than stored as "". */
export function cleanAttributes(attrs) {
  const out = {}
  for (const [k, v] of Object.entries(attrs || {})) {
    if (!isEmpty(v)) out[k] = typeof v === 'string' ? v.trim() : v
  }
  return out
}

/** The body for POST /api/items. */
export function createBody(draft) {
  const body = {}
  for (const [k] of ITEM_FIELDS) body[k] = clean(k, draft[k])
  body.attributes = cleanAttributes(draft.attributes)
  if (draft.release_id) body.release_id = draft.release_id // from a barcode scan: my copy of a shared release
  // R1: the release's full price, filled only if it has none. Never stored on the item, and only with a release.
  const fp = draft.release_id ? fullPriceOf(draft) : null
  if (fp) body.full_price = fp
  if (draft.givers?.length) body.givers = picksBody(draft.givers)   // G1: saved with the item, in the picker's order
  return body
}

/**
 * The PATCH body for the edits in `draft` (compared with `base`, the item as it was loaded), applied on top of
 * `onto`. Normally `onto` is `base`. After a 409, `onto` is the current row: only the fields you changed are sent,
 * so the other person's changes to other fields survive, and their version is used. Null when nothing changed.
 */
export function buildPatch(base, draft, onto = base) {
  const patch = {}
  for (const [k] of ITEM_FIELDS) {
    const value = clean(k, draft[k]) // as it would be saved: "$40" is the 40 that was loaded
    if (!same(value, base[k], k)) patch[k] = value
  }
  const before = base.attributes || {}
  const after = draft.attributes || {}
  const changedKeys = [...new Set([...Object.keys(before), ...Object.keys(after)])].filter((k) => !same(before[k], after[k]))
  if (changedKeys.length) {
    const attrs = { ...(onto.attributes || {}) }
    for (const k of changedKeys) {
      if (isEmpty(after[k])) delete attrs[k]
      else attrs[k] = typeof after[k] === 'string' ? after[k].trim() : after[k]
    }
    patch.attributes = attrs
  }
  const fp = fullPriceOf(draft) // R1: for the item's release; the screen leaves it blank when the release has one
  if (fp) patch.full_price = fp
  // G1: the givers replace them all when they changed (each one's thank-you is kept by the server).
  if (draft.givers && !samePicks(draft.givers, picksFromGivers(base.givers))) patch.givers = picksBody(draft.givers)
  if (!Object.keys(patch).length) return null
  patch.version = onto.version
  return patch
}

/**
 * What differs between two versions of an item, as display rows: `{key, label, from, to}`. Category field keys
 * come out as `attributes.<key>`; `labelFor(key)` names them (the category's field label), else the key is used.
 */
export function differences(a, b, labelFor = () => null) {
  const rows = []
  for (const [k, label] of ITEM_FIELDS) {
    if (!same(a[k], b[k], k)) rows.push({ key: k, label, from: a[k], to: b[k] })
  }
  const aa = a.attributes || {}
  const bb = b.attributes || {}
  for (const k of new Set([...Object.keys(aa), ...Object.keys(bb)])) {
    if (!same(aa[k], bb[k])) rows.push({ key: `attributes.${k}`, label: labelFor(k) || k, from: aa[k], to: bb[k] })
  }
  // G1 review: who gave it (a 409's row carries its givers). A side without them (an older reply) says nothing.
  if (Array.isArray(a.givers) && Array.isArray(b.givers) && !samePicks(picksOfSide(a.givers), picksOfSide(b.givers))) {
    rows.push({ key: 'givers', label: 'From', from: giverNames(a.givers), to: giverNames(b.givers) })
  }
  return rows
}

// An item's givers come as rows ({person, name, group, sent...}); a draft's as picks ({person} | {group, people}).
const isGiverRows = (list) => list.some((g) => 'sent' in g || 'name' in g)
const picksOfSide = (list) => (isGiverRows(list) ? picksFromGivers(list) : list)
const giverNames = (list) => (isGiverRows(list) ? fromChips(list).map((c) => c.name).join(', ') : '')

/** A value as words for reading, not editing. */
export function display(key, value, { categoryName } = {}) {
  if (isEmpty(value)) return '—'
  if (key === 'category_id') return categoryName ? categoryName(value) : value
  if (key === 'condition_grade') return CONDITION_LABEL[value] || value
  if (key === 'sealed') return value ? 'Sealed' : 'Opened'
  if (key === 'price_paid') return formatMoney(value) || String(value)
  if (typeof value === 'boolean') return value ? 'Yes' : 'No'
  if (key === 'acquired_on') {
    const d = new Date(`${value}T00:00:00`)
    return Number.isNaN(d.getTime()) ? value : d.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' })
  }
  return String(value)
}

// --- the item page's details (R1: prices, and who it was from) --------------------------------------------------

const DETAIL_ROWS = [
  ['Franchise / series', 'franchise'], ['Brand / maker', 'brand'], ['Signed by', 'signed_by'],
  ['Condition', 'condition_grade'], ['Sealed', 'sealed'], ['Acquired', 'acquired_on'], ['Where from', 'source'],
]

/**
 * The item page's detail rows, in order: `{label, value, icon?, tone?}`. "From" carries the gift icon: G1 made it chips,
 * one per giver (`chips`, a group once by its name), with the occasion as its value; the thank-yous are a card of their
 * own (lib/givers.js itemThankRows); "Price paid" (private), "Full price" (from the shared release) and, when both
 * are known and the price paid is lower, the saving line (`tone: 'good'`, no label) carry the tag icon. `release` is
 * the item's shared release ({msrp, msrp_currency}) or null.
 */
export function detailRows(item, release = null, locale = undefined) {
  if (!item) return []
  const rows = DETAIL_ROWS
    .filter(([, k]) => (k === 'sealed' ? item.sealed != null : !isEmpty(item[k])))
    .map(([label, k]) => ({ label, value: display(k, item[k]) }))
  const chips = fromChips(item.givers)
  const occasion = isEmpty(item.occasion?.name) ? '' : item.occasion.name
  // CK2: "Needs a thank-you" goes under it.
  if (chips.length || occasion) rows.push({ id: 'from', label: 'From', value: occasion, chips, icon: 'gift' })
  const paid = isEmpty(item.price_paid) ? null : item.price_paid
  const msrp = release && !isEmpty(release.msrp) ? release.msrp : null
  if (paid !== null) rows.push({ label: 'Price paid', value: formatMoney(paid, MY_CURRENCY, locale), icon: 'tag' })
  if (msrp !== null) rows.push({ label: 'Full price', value: formatMoney(msrp, release.msrp_currency, locale), icon: 'tag' })
  const saving = paid !== null && msrp !== null ? savingLine(paid, msrp, release.msrp_currency, locale) : ''
  if (saving) rows.push({ label: '', value: saving, icon: 'tag', tone: 'good' })
  if (!isEmpty(item.notes)) rows.push({ label: 'Notes', value: display('notes', item.notes) })
  return rows
}

/**
 * An item row from a save (which carries no names) with the occasion's name kept from the row it replaces, while it
 * still points at the same one. G1: the givers too, unless the save sent its own (a save that changed them does).
 */
export function keepNames(next, prev) {
  const keep = (rel, key) => next[rel] ?? (next[key] && prev && next[key] === prev[key] ? prev[rel] ?? null : null)
  return { ...next, occasion: keep('occasion', 'occasion_id'), givers: next.givers ?? prev?.givers ?? [] }
}
