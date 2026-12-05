/**
 * S14b: Items grouped by Category · Occasion · Person (docs/VISUAL_DIRECTION.md sections 6.1, 6.3 and 7 "Items"), the
 * folded groups kept per grouping on this device, and an occasion's or a person's page: its words, its merge choices,
 * and (CK2) its thank-yous to send and sent, and the item page's "Needs a thank-you".
 */
import { plural } from './collections.js'

export const GROUPINGS = [
  { value: 'category', label: 'Category' },
  { value: 'occasion', label: 'Occasion' },
  { value: 'person', label: 'Person' },
]

/** The last group's id: things with no occasion, or not a gift. Never a real id (those are UUIDs). */
export const NONE = '~none'
const LAST = { occasion: 'No occasion', person: 'Not a gift' }

const byName = (a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: 'base', numeric: true })

/**
 * Items in groups, in the order the page shows them. `occasions` come newest first from the server and keep that
 * order; people go by name; categories by their path. The things with no occasion (or no giver) are the last group.
 * A real occasion's or person's group has `to`, its page.
 */
export function groupItems(items, by, { categoryById = {}, occasions = [], people = [] } = {}) {
  if (by === 'category') {
    const map = new Map()
    for (const it of items) {
      if (!map.has(it.category_id)) map.set(it.category_id, [])
      map.get(it.category_id).push(it)
    }
    return [...map].map(([id, list]) => {
      const c = categoryById[id]
      const parent = c?.parent_id ? categoryById[c.parent_id]?.name : null
      return { id, name: c?.name ?? 'Unknown category', parent, sort: `${parent ?? c?.name ?? '~'} ${parent ? c.name : ''}`, items: list }
    }).sort((a, b) => a.sort.localeCompare(b.sort)).map(({ sort, ...g }) => g)
  }
  const key = by === 'occasion' ? 'occasion_id' : 'giver_id'
  const rows = by === 'occasion' ? occasions : [...people].sort(byName)
  const order = new Map(rows.map((r, i) => [r.id, i]))
  const named = new Map(rows.map((r) => [r.id, r.name]))
  const map = new Map()
  for (const it of items) {
    const id = it[key] ?? NONE
    if (!map.has(id)) map.set(id, [])
    map.get(id).push(it)
  }
  const base = by === 'occasion' ? '/occasions/' : '/people/'
  return [...map].map(([id, list]) => (id === NONE
    ? { id, name: LAST[by], items: list, last: true }
    : { id, name: named.get(id) ?? (by === 'occasion' ? 'An occasion' : 'Someone'), items: list, to: `${base}${id}` }))
    .sort((a, b) => (a.last ? 1 : 0) - (b.last ? 1 : 0)
      || (order.get(a.id) ?? Infinity) - (order.get(b.id) ?? Infinity)
      || byName(a, b))
}

/** What to say when the current grouping's names couldn't be loaded (null when they're fine, or not needed). */
export function namesProblem(by, { occasions = '', people = '' } = {}) {
  if (by === 'occasion' && occasions) return `Your occasions' names didn't load, so the groups can't say which is which. ${occasions}`
  if (by === 'person' && people) return `The names of the people who gave things didn't load, so the groups can't say who. ${people}`
  return null
}

// ---- the folded groups, per grouping, on this device ----

const LEGACY = 'provenance.collapsed'          // before S14b: the category groups' folds
export const foldKey = (by) => `provenance.folded.${by}`

/** The ids folded away in this grouping. The category grouping takes over the folds saved before S14b. */
export function readFolded(by, store = globalThis.localStorage) {
  try {
    const raw = store?.getItem(foldKey(by)) ?? (by === 'category' ? store?.getItem(LEGACY) : null)
    const ids = JSON.parse(raw || '[]')
    return Array.isArray(ids) ? ids.filter((x) => typeof x === 'string') : []
  } catch {
    return []
  }
}

export function writeFolded(by, ids, store = globalThis.localStorage) {
  try { store?.setItem(foldKey(by), JSON.stringify([...ids])) } catch { /* private mode: kept for this visit only */ }
}


// ---- an occasion's or a person's page ----

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']

/** "December 25, 2025", or "About December 2019" when the date is a guess. */
export function occasionDate(o) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(o?.occurred_on ?? '')
  if (!m) return ''
  const [, y, mo, d] = m
  return o.date_is_approximate ? `About ${MONTHS[+mo - 1]} ${y}` : `${MONTHS[+mo - 1]} ${+d}, ${y}`
}

/** The page's lede: the occasion's date (or the person's relationship) and how many things. */
export function pageLede(kind, row, count) {
  const first = kind === 'occasion' ? occasionDate(row) : row?.relationship || ''
  return [first, kind === 'person' ? `${plural(count, 'thing')} given` : plural(count, 'thing')].filter(Boolean).join(' · ')
}

/** A tile's meta line: on an occasion's page who gave it; on a person's page the occasion. */
export function tileMeta(kind, t) {
  if (kind === 'occasion') return t.giver_name ? `From ${t.giver_name}` : ''
  return t.occasion_name || ''
}

/** The others of the same kind, by name, for Merge into… */
export function mergeChoices(list, selfId) {
  return list.filter((r) => r.id !== selfId).sort(byName)
}

export function mergeSays(kind, name, row = null, into = null) {
  if (kind !== 'occasion') return `Everything “${name}” gave moves to the person you pick, then “${name}” goes. This can't be undone.`
  const says = `Everything from “${name}” moves to the occasion you pick, then “${name}” goes. This can't be undone.`
  // Review (CK2): the two switches differ, so which gifts need a thank-you changes; say so before the merge.
  if (!row || !into || Boolean(row.thank_yous) === Boolean(into.thank_yous)) return says
  return `${says} Its things will follow “${into.name}”'s thank-yous: ${into.thank_yous ? 'on' : 'off'}, unless one is set on its own page.`
}

export function deleteSays(kind, count) {
  if (!count) return 'Nothing else is deleted.'
  return kind === 'occasion'
    ? `The ${plural(count, 'thing')} from it ${count === 1 ? 'is' : 'are'} kept; ${count === 1 ? 'it just won\'t have' : 'they just won\'t have'} an occasion.`
    : `The ${plural(count, 'thing')} they gave ${count === 1 ? 'is' : 'are'} kept; ${count === 1 ? 'it just won\'t say' : 'they just won\'t say'} who gave ${count === 1 ? 'it' : 'them'}.`
}

// ---- thank-yous (CK2: opt-in per occasion, dated, several at once) ----
//
// Whether a thing needs a thank-you is the server's rule (needs_thank_you() in the database, sent as
// `needs_thank_you`): it has a giver, and its own choice, else its occasion's switch, is on. The page never works it
// out for itself; after a change it reads the page again.

const byGiverThenName = (a, b) => (a.giver_name || '').localeCompare(b.giver_name || '', undefined, { sensitivity: 'base' })
  || a.name.localeCompare(b.name, undefined, { sensitivity: 'base', numeric: true })

/** Thank-yous to send: things that need one, not sent yet. By giver, then name. */
export const thanksToSend = (things) => things.filter((t) => t.needs_thank_you && !t.thank_you_sent).sort(byGiverThenName)

/**
 * Sent, a record: every gift whose thank-you was sent, whatever its switch says now (review: turning an occasion's
 * switch off never hides a dated one or its Undo). Newest date first; an undated one, marked before dates, last.
 */
export const thanksSent = (things) => things.filter((t) => t.giver_id && t.thank_you_sent)
  .sort((a, b) => (b.thank_you_sent_on || '').localeCompare(a.thank_you_sent_on || '') || byGiverThenName(a, b))

/** The thank-yous section shows when any thing needs one, or any gift's thank-you was sent (the record). */
export const anyThanks = (things) => things.some((t) => t.needs_thank_you || (t.giver_id && t.thank_you_sent))

/**
 * The occasion's switch shows on an occasion's page when it is on, or when any thing there has a giver (only a gift
 * ever asks), so a birthday's can be turned on. Never on a person's page: it belongs to the occasion.
 */
export const showSwitch = (kind, row, things) => kind === 'occasion' && Boolean(row?.thank_yous || things.some((t) => t.giver_id))

/** "December 1, 2026" for a YYYY-MM-DD date. */
export const longDate = (iso) => occasionDate({ occurred_on: iso })

/** Today on this device's calendar, YYYY-MM-DD (what "Sent on" starts at). */
export function todayIso(now = new Date()) {
  const p = (n) => String(n).padStart(2, '0')
  return `${now.getFullYear()}-${p(now.getMonth() + 1)}-${p(now.getDate())}`
}

/** A row's grey line: who gave it (or, on a person's page, the occasion), and for a sent one the date. */
export function thanksLine(kind, t) {
  const from = kind === 'occasion' ? (t.giver_name ? `From ${t.giver_name}` : '') : t.occasion_name || ''
  if (!t.thank_you_sent) return from
  const when = t.thank_you_sent_on ? `Sent ${longDate(t.thank_you_sent_on)}` : 'Sent'
  return [when, from].filter(Boolean).join(' · ')
}

/** The sheet that asks first, for marking sent (one or several) or undoing one: {title, message, confirm}. */
export function markSays(list, sent) {
  const one = list.length === 1
  if (sent) {
    return {
      title: one ? `Mark the thank-you for “${list[0].name}” sent?` : `Mark ${list.length} thank-yous sent?`,
      message: one ? 'It moves to Sent, with the date below.' : 'They move to Sent, each with the date below.',
      confirm: one ? 'Mark sent' : `Mark ${list.length} sent`,
    }
  }
  const t = list[0]
  // One that no longer needs a thank-you (its switch was turned off since) just stops being marked sent.
  const back = t.needs_thank_you ? 'It goes back to Thank-yous to send' : 'It is no longer marked sent'
  return {
    title: one ? `Undo the thank-you for “${t.name}”?` : `Undo ${list.length} thank-yous?`,
    message: one
      ? (t.thank_you_sent_on ? `${back}, and its date (${longDate(t.thank_you_sent_on)}) is cleared.` : `${back}.`)
      : 'They go back to Thank-yous to send.',
    confirm: 'Undo',
  }
}

/** What the page says after a mark saved. */
export function markedSays(list, sent) {
  if (sent) return list.length === 1 ? `Marked the thank-you for “${list[0].name}” sent.` : `Marked ${list.length} thank-yous sent.`
  if (list.length !== 1) return `${list.length} thank-yous are back to send.`
  return list[0].needs_thank_you ? `“${list[0].name}” is back in Thank-yous to send.` : `“${list[0].name}” is no longer marked sent.`
}

/** What a sheet sends for the things picked: their ids and the versions this page read. */
export const markBody = (list) => list.map((t) => ({ id: t.id, version: t.version }))

// ---- the item page ----

/**
 * The item page's "Needs a thank-you" (CK2), or null when it has no giver (only a gift ever asks). `on` mirrors the
 * server's rule for this one item, for the switch: its own choice, else its occasion's switch. `line` says which.
 */
export function itemThanks(item) {
  if (!item?.giver_id) return null
  const occ = item.occasion?.name || ''
  const occOn = Boolean(item.occasion?.thank_yous)
  const own = item.thank_you_needed !== null && item.thank_you_needed !== undefined
  const on = own ? Boolean(item.thank_you_needed) : occOn
  let line
  if (!own) line = occ ? `As “${occ}”` : 'It has no occasion'
  else if (!occ) line = on ? 'On for this one' : 'Off for this one'
  else line = `${on ? 'On' : 'Off'} for this one; “${occ}” has thank-yous ${occOn ? 'on' : 'off'}`
  return { on, own, line }
}

/**
 * What a flip of the item's switch saves: back to following (null) when that gives what was picked, else its own
 * choice. So turning one back to match its occasion follows the occasion again.
 */
export function nextNeeded(item, on) {
  return on === Boolean(item?.occasion?.thank_yous) ? null : on
}
