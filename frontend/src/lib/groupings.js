/**
 * S14b: Items grouped by Category · Occasion · Person (docs/VISUAL_DIRECTION.md sections 6.1, 6.3 and 7 "Items"), the
 * folded groups kept per grouping on this device, and an occasion's or a person's page: its words, its merge choices,
 * and the thank-yous still to send, grouped by person.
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

/** "Fold all" while any group is open, "Open all" once every one is folded. */
export function foldAllWord(groups, folded) {
  return groups.length && groups.every((g) => folded.has(g.id)) ? 'Open all' : 'Fold all'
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

export function mergeSays(kind, name) {
  return kind === 'occasion'
    ? `Everything from “${name}” moves to the occasion you pick, then “${name}” goes. This can't be undone.`
    : `Everything “${name}” gave moves to the person you pick, then “${name}” goes. This can't be undone.`
}

export function deleteSays(kind, count) {
  if (!count) return 'Nothing else is deleted.'
  return kind === 'occasion'
    ? `The ${plural(count, 'thing')} from it ${count === 1 ? 'is' : 'are'} kept; ${count === 1 ? 'it just won\'t have' : 'they just won\'t have'} an occasion.`
    : `The ${plural(count, 'thing')} they gave ${count === 1 ? 'is' : 'are'} kept; ${count === 1 ? 'it just won\'t say' : 'they just won\'t say'} who gave ${count === 1 ? 'it' : 'them'}.`
}

/**
 * The thank-yous still to send: things with a giver and no thank-you (and not an inheritance; the server says which,
 * `needs_thanks`), plus any ticked on this visit, so a tick doesn't make its row jump away. Grouped by person, by name.
 */
export function thanksGroups(things, tickedHere = new Set()) {
  const map = new Map()
  for (const t of things) {
    if (!t.giver_id || !(t.needs_thanks || tickedHere.has(t.id))) continue
    if (!map.has(t.giver_id)) map.set(t.giver_id, { id: t.giver_id, name: t.giver_name || 'Someone', items: [] })
    map.get(t.giver_id).items.push(t)
  }
  return [...map.values()].sort(byName)
}

/** How many still want one: the number in "Thank-yous to send · N". */
export const thanksLeft = (things) => things.filter((t) => t.needs_thanks).length

/** A thing after its tick saved (the item row the server sent back). */
export function afterTick(t, row) {
  const sent = Boolean(row.thank_you_sent)
  const giver = 'giver_id' in row ? row.giver_id : t.giver_id
  return { ...t, version: row.version, giver_id: giver, thank_you_sent: sent, needs_thanks: !sent && Boolean(giver) && t.occasion_kind !== 'inherited' }
}

/** What a tick that met a newer version says (the page is read again, so the row shows as it is now). */
export function conflictSays(name) {
  return `“${name}” was changed somewhere else since this page opened, so nothing was saved. It shows as it is now: tick it again if it still needs a thank-you.`
}
