/**
 * S14b: Items grouped by Category · Occasion · Person (docs/VISUAL_DIRECTION.md sections 6.1, 6.3 and 7 "Items"), the
 * folded groups kept per grouping on this device, and an occasion's or a person's page: its words, its merge choices,
 * and (CK2) its thank-yous to send and sent, and the item page's "Needs a thank-you".
 */
import { plural } from './collections.js'
import { giversWords, personHeadings } from './givers.js'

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
 * order; people and groups go by name; categories by their path. The things with no occasion (or no giver) are the
 * last group. A real occasion's, person's or group's heading has `to`, its page.
 *
 * G1: by person, a group that gave is a heading of its own (`icon: 'group'`), and a thing shows under every heading it
 * belongs to: once under each group it came from, once under each person who gave it on their own.
 */
export function groupItems(items, by, { categoryById = {}, occasions = [], people = [], groups = [] } = {}) {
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
  const rows = by === 'occasion' ? occasions : [...people, ...groups.map((g) => ({ ...g, id: `g:${g.id}` }))].sort(byName)
  const order = new Map(rows.map((r, i) => [r.id, i]))
  const named = new Map(rows.map((r) => [r.id, r.name]))
  const map = new Map()
  for (const it of items) {
    const keys = by === 'occasion' ? [it.occasion_id ?? NONE] : (personHeadings(it).length ? personHeadings(it) : [NONE])
    for (const id of keys) {
      if (!map.has(id)) map.set(id, [])
      map.get(id).push(it)
    }
  }
  const heading = (id, list) => {
    if (id === NONE) return { id, name: LAST[by], items: list, last: true }
    if (by === 'occasion') return { id, name: named.get(id) ?? 'An occasion', items: list, to: `/occasions/${id}` }
    if (id.startsWith('g:')) return { id, name: named.get(id) ?? 'A group', items: list, to: `/groups/${id.slice(2)}`, icon: 'group' }
    return { id, name: named.get(id) ?? 'Someone', items: list, to: `/people/${id}` }
  }
  return [...map].map(([id, list]) => heading(id, list))
    .sort((a, b) => (a.last ? 1 : 0) - (b.last ? 1 : 0)
      || (order.get(a.id) ?? Infinity) - (order.get(b.id) ?? Infinity)
      || byName(a, b))
}

/** How many things the headings hold: each thing once, though by person it can sit under several (G1 review). */
export const countThings = (groups = []) => new Set(groups.flatMap((g) => g.items.map((it) => it.id))).size

/** What to say when the current grouping's names couldn't be loaded (null when they're fine, or not needed). */
export function namesProblem(by, { occasions = '', people = '', groups = '' } = {}) {
  if (by === 'occasion' && occasions) return `Your occasions' names didn't load, so the groups can't say which is which. ${occasions}`
  if (by === 'person' && (people || groups)) return `The names of the people who gave things didn't load, so the groups can't say who. ${people || groups}`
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

/** A tile's meta line: on an occasion's page who gave it (G1: every giver, a group by its name); elsewhere the occasion. */
export function tileMeta(kind, t) {
  if (kind === 'occasion') return giversWords(t.givers)
  return t.occasion_name || ''
}

/**
 * V4c: an Items tile's meta line: its category (unless the page is grouped by category, where the heading says it), its
 * condition and "Sealed". `condition` is the condition's words (lib/item.js display).
 */
export function itemTileMeta(it, by, categoryName = '', condition = '') {
  return [by !== 'category' && categoryName, condition, it?.sealed && 'Sealed'].filter(Boolean).join(' · ')
}

/** What a group's tile grid is called for a screen reader: "Games › Nintendo Switch", or the name. */
export const groupLabel = (g) => (g?.parent ? `${g.parent} › ${g.name}` : g?.name ?? '')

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
    : `The ${plural(count, 'thing')} they gave ${count === 1 ? 'is' : 'are'} kept; they just won't be one of the givers. They leave any group they are in.`
}

// ---- thank-yous (CK2: opt-in per occasion, dated, several at once) ----
//
// Whether a giver's thank-you is still to send is the server's rule (needs_thank_you() in the database, sent as each
// giver's `to_send`; G1 made it one row per giver). The page never works it out for itself; after a change it reads
// the page again. The rows, lines and sheets are in lib/givers.js.

/**
 * The occasion's switch shows on an occasion's page when it is on, or when any thing there has a giver (only a gift
 * ever asks), so a birthday's can be turned on. Never on a person's or a group's page: it belongs to the occasion.
 */
export const showSwitch = (kind, row, things) => kind === 'occasion' && Boolean(row?.thank_yous || things.some((t) => t.givers?.length))

/** "December 1, 2026" for a YYYY-MM-DD date. */
export const longDate = (iso) => occasionDate({ occurred_on: iso })

/** Today on this device's calendar, YYYY-MM-DD (what "Sent on" starts at). */
export function todayIso(now = new Date()) {
  const p = (n) => String(n).padStart(2, '0')
  return `${now.getFullYear()}-${p(now.getMonth() + 1)}-${p(now.getDate())}`
}

// ---- the item page ----

/**
 * The item page's "Needs a thank-you" (CK2), or null when it has no giver (only a gift ever asks; G1: any giver). `on` mirrors the
 * server's rule for this one item, for the switch: its own choice, else its occasion's switch. `line` says which.
 */
export function itemThanks(item) {
  if (!item?.givers?.length) return null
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
