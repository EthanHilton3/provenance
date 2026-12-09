/**
 * G1: several givers on one thing, and groups that give (docs/G1_PLAN.md; VISUAL_DIRECTION.md section 7 "Items" and
 * "The item page" part 6). Pure rules, no screen: the From picker's choice, the item page's chips and thank-you rows,
 * the occasion's, person's and group's thank-you rows, the person page's sections, and Items by Person's headings.
 *
 * An item's givers come from the server in order, a group's people together:
 *   [{person, name, group, group_name, sent, sent_on, to_send}]
 * The picker's choice ("picks") is what the API takes: [{person} | {group} | {group, people}].
 * `to_send` is the server's rule (needs_thank_you() in the database); the screens never work it out.
 */
import { plural } from './collections.js'
import { longDate } from './groupings.js'

const byName = (a, b) => (a.name || '').localeCompare(b.name || '', undefined, { sensitivity: 'base', numeric: true })

// ---- the From picker --------------------------------------------------------------------------------------------

/**
 * The picks an item's givers came from: each group once (with exactly the people in it for this gift), and each person
 * who gave on their own, in the order the item lists them.
 */
export function picksFromGivers(givers = []) {
  const out = []
  const groups = new Map()
  for (const g of givers || []) {
    if (g.group) {
      if (!groups.has(g.group)) {
        const pick = { group: g.group, people: [] }
        groups.set(g.group, pick)
        out.push(pick)
      }
      groups.get(g.group).people.push(g.person)
    } else {
      out.push({ person: g.person })
    }
  }
  return out
}

/** The body the API takes. A group pick with `people` null gives the group's members as they are now. */
export const picksBody = (picks = []) => (picks || []).map((p) => (p.person
  ? { person: p.person }
  : (Array.isArray(p.people) ? { group: p.group, people: [...p.people] } : { group: p.group })))

const pickKey = (p) => (p.person ? `p:${p.person}` : `g:${p.group}`)

/** Whether two choices save the same givers (same order, same people in each group). */
export function samePicks(a = [], b = []) {
  return JSON.stringify(picksBody(a)) === JSON.stringify(picksBody(b))
}

export const isPicked = (picks, kind, id) => (picks || []).some((p) => (kind === 'group' ? p.group === id : p.person === id))

/**
 * Ticks a person or a group on or off. A group goes in with all its members (people: null), except in Edit when the
 * item as saved (`saved`, its picks) had that group: then it comes back with the people who were in it for this gift,
 * so taking a chip out and ticking it again changes nothing (their thank-yous stay; G1 review).
 */
export function togglePick(picks = [], kind, id, saved = []) {
  if (isPicked(picks, kind, id)) return picks.filter((p) => pickKey(p) !== `${kind === 'group' ? 'g' : 'p'}:${id}`)
  if (kind !== 'group') return [...picks, { person: id }]
  const was = (saved || []).find((p) => p.group === id && Array.isArray(p.people) && p.people.length)
  return [...picks, { group: id, people: was ? [...was.people] : null }]
}

/** A group with no one in it gives nothing, so the picker shows it greyed and it can't be picked (G1 review). */
export const emptyGroup = (g) => !(g?.members || []).length

/** "Who was in it for this gift": the people ticked under a picked group. Null `people` means all its members now. */
export function groupPeople(pick, group) {
  return Array.isArray(pick?.people) ? pick.people : (group?.members || []).map((m) => m.person)
}

/** Ticks one person in or out of a picked group's gift (never the last one: a group gift has someone in it). */
export function toggleGroupPerson(picks, groupId, personId, group) {
  return picks.map((p) => {
    if (p.group !== groupId) return p
    const now = groupPeople(p, group)
    const next = now.includes(personId) ? now.filter((x) => x !== personId) : [...now, personId]
    return next.length ? { group: groupId, people: next } : p
  })
}

/**
 * The people shown under a picked group in Edit: its members now, then anyone who was in it for this gift and isn't
 * any more (a gift keeps who was in it when it was saved). [{person, name}].
 */
export function whoCouldBeIn(pick, group, peopleById = {}) {
  const out = (group?.members || []).map((m) => ({ person: m.person, name: m.name }))
  for (const id of Array.isArray(pick?.people) ? pick.people : []) {
    if (!out.some((m) => m.person === id)) out.push({ person: id, name: peopleById[id]?.name || 'Someone' })
  }
  return out
}

/** The chosen givers as chips: {key, kind, id, name}. */
export function pickChips(picks = [], { peopleById = {}, groupsById = {} } = {}) {
  return (picks || []).map((p) => (p.person
    ? { key: pickKey(p), kind: 'person', id: p.person, name: peopleById[p.person]?.name || 'Someone' }
    : { key: pickKey(p), kind: 'group', id: p.group, name: groupsById[p.group]?.name || 'A group' }))
}

/** The picker's lists for a search: groups (each with who is in it) then people, by name. */
export function pickerLists(query, groups = [], people = []) {
  const q = (query || '').trim().toLocaleLowerCase()
  const hit = (s) => !q || (s || '').toLocaleLowerCase().includes(q)
  return {
    groups: [...groups].filter((g) => hit(g.name) || (g.members || []).some((m) => hit(m.name))).sort(byName),
    people: [...people].filter((p) => hit(p.name)).sort(byName),
  }
}

/** A group's grey line: who is in it. "Aunt Sue, Uncle Bob and 4 more". */
export function membersLine(members = []) {
  const names = (members || []).map((m) => m.name)
  if (!names.length) return 'No one yet'
  if (names.length <= 3) return names.length === 1 ? names[0] : `${names.slice(0, -1).join(', ')} and ${names.at(-1)}`
  return `${names.slice(0, 2).join(', ')} and ${names.length - 2} more`
}

// ---- the item page ----------------------------------------------------------------------------------------------

/** "From" as chips, one per giver: a group once, by its name (it opens the group's page), each lone person by theirs. */
export function fromChips(givers = []) {
  const out = []
  const seen = new Set()
  for (const g of givers || []) {
    if (g.group) {
      if (seen.has(g.group)) continue
      seen.add(g.group)
      out.push({ key: `g:${g.group}`, kind: 'group', name: g.group_name || 'A group', to: `/groups/${g.group}` })
    } else {
      out.push({ key: `p:${g.person}`, kind: 'person', name: g.name || 'Someone', to: `/people/${g.person}` })
    }
  }
  return out
}

/** "From Aunt Sue", "From Aunts and Uncles and Cousin Al", "From A, B and 2 more" (a tile's meta line). */
export function giversWords(givers = []) {
  const names = fromChips(givers).map((c) => c.name)
  if (!names.length) return ''
  if (names.length <= 3) return `From ${names.length === 1 ? names[0] : `${names.slice(0, -1).join(', ')} and ${names.at(-1)}`}`
  return `From ${names.slice(0, 2).join(', ')} and ${names.length - 2} more`
}

/** A thank-you's state for its row: "Sent December 1, 2026", "Sent" (marked before dates) or "Not sent yet". */
export const sentWords = (g) => (g.sent ? (g.sent_on ? `Sent ${longDate(g.sent_on)}` : 'Sent') : 'Not sent yet')

/**
 * The item page's thank-yous card: one row per person; a group's people fold under one row, "Aunts and Uncles · 4 of 6
 * sent". Entries in the item's order: {kind: 'person', giver} or {kind: 'group', id, name, givers, sent, total, line}.
 * Only the rows that ask (to send) or are a record (sent) show; a gift whose thank-yous are off and none sent has none.
 */
export function itemThankRows(givers = []) {
  const shown = (givers || []).filter((g) => g.to_send || g.sent)
  const out = []
  const groups = new Map()
  for (const g of shown) {
    if (g.group) {
      if (!groups.has(g.group)) {
        const row = { kind: 'group', id: g.group, name: g.group_name || 'A group', givers: [] }
        groups.set(g.group, row)
        out.push(row)
      }
      groups.get(g.group).givers.push(g)
    } else {
      out.push({ kind: 'person', giver: g })
    }
  }
  for (const row of groups.values()) {
    row.sent = row.givers.filter((g) => g.sent).length
    row.total = row.givers.length
    row.line = `${row.name} · ${row.sent} of ${row.total} sent`
  }
  return out
}

// ---- an occasion's, a person's and a group's thank-yous ---------------------------------------------------------

/**
 * One row per person and thing, for the page's thank-yous: on an occasion's page every giver's, on a person's page
 * theirs, on a group's page the group's people's. Each: {key, id (the thing), name (the thing's), person, person_name,
 * group, group_name, sent, sent_on, to_send, wants (the thing wants thank-yous at all), version, photo_url, photo_turn,
 * photo_cutout_url, photo_cutout_framing, photo_framing (V4c), occasion_name}.
 */
export function thankRows(kind, pageId, things = []) {
  const out = []
  for (const t of things || []) {
    for (const g of t.givers || []) {
      if (kind === 'person' && g.person !== pageId) continue
      if (kind === 'group' && g.group !== pageId) continue
      out.push({
        key: `${t.id}:${g.person}`, id: t.id, name: t.name, version: t.version, photo_url: t.photo_url, photo_turn: t.photo_turn ?? 0,
        // V4c: the main photo's cutout and framings, so the row's thumbnail shows what the thing's tile does.
        photo_cutout_url: t.photo_cutout_url ?? null, photo_cutout_framing: t.photo_cutout_framing ?? null, photo_framing: t.photo_framing ?? null,
        occasion_name: t.occasion_name, person: g.person, person_name: g.name, group: g.group,
        group_name: g.group_name, sent: g.sent, sent_on: g.sent_on, to_send: g.to_send, wants: t.needs_thank_you,
      })
    }
  }
  return out
}

const byPersonThenThing = (a, b) => (a.person_name || '').localeCompare(b.person_name || '', undefined, { sensitivity: 'base' })
  || a.name.localeCompare(b.name, undefined, { sensitivity: 'base', numeric: true })

/** Thank-yous to send: by person, then thing. */
export const rowsToSend = (rows) => rows.filter((r) => r.to_send).sort(byPersonThenThing)
/** Sent, a record (CK2): every one marked sent, newest date first; one marked before dates last. */
export const rowsSent = (rows) => rows.filter((r) => r.sent)
  .sort((a, b) => (b.sent_on || '').localeCompare(a.sent_on || '') || byPersonThenThing(a, b))

/** A row's grey line. On a person's page the occasion (and the group it came with); elsewhere who it is to. */
export function rowLine(kind, r) {
  const parts = []
  if (r.sent) parts.push(r.sent_on ? `Sent ${longDate(r.sent_on)}` : 'Sent')
  if (kind === 'person') {
    if (r.group_name) parts.push(`With ${r.group_name}`)
    if (r.occasion_name) parts.push(r.occasion_name)
  } else {
    parts.push(`To ${r.person_name || 'someone'}`)
    if (kind === 'occasion' && r.group_name) parts.push(`With ${r.group_name}`)
    if (kind === 'group' && r.occasion_name) parts.push(r.occasion_name)
  }
  return parts.join(' · ')
}

/** The sheet that asks first (CK2's, per person now): {title, message, confirm}. */
export function rowMarkSays(list, sent) {
  const one = list.length === 1
  const r = list[0]
  const whose = r ? `${r.person_name || 'their'}${r.person_name ? '’s' : ''}` : ''
  if (sent) {
    return {
      title: one ? `Mark ${whose} thank-you for “${r.name}” sent?` : `Mark ${list.length} thank-yous sent?`,
      message: one ? 'It moves to Sent, with the date below.' : 'They move to Sent, each with the date below.',
      confirm: one ? 'Mark sent' : `Mark ${list.length} sent`,
    }
  }
  // One whose thing no longer wants thank-yous (its switch was turned off since) just stops being marked sent.
  const back = r.wants ? 'It goes back to Thank-yous to send' : 'It is no longer marked sent'
  return {
    title: one ? `Undo ${whose} thank-you for “${r.name}”?` : `Undo ${list.length} thank-yous?`,
    message: one
      ? (r.sent_on ? `${back}, and its date (${longDate(r.sent_on)}) is cleared.` : `${back}.`)
      : 'They go back to Thank-yous to send.',
    confirm: 'Undo',
  }
}

/** What the page says after a mark saved. */
export function rowMarkedSays(list, sent) {
  if (list.length !== 1) return sent ? `Marked ${list.length} thank-yous sent.` : `${list.length} thank-yous are no longer marked sent.`
  const r = list[0]
  return sent ? `Marked ${r.person_name || 'the'}${r.person_name ? '’s' : ''} thank-you for “${r.name}” sent.`
    : `${r.person_name || 'The'}${r.person_name ? '’s' : ''} thank-you for “${r.name}” is no longer marked sent.`
}

/** What the call sends: each (thing, person) with the thing's version as this page read it. */
export const rowsBody = (list) => list.map((r) => ({ item: r.id, person: r.person, version: r.version }))

/** The thank-yous section shows when a row asks or one was sent (the record). */
export const anyRows = (rows) => rows.some((r) => r.to_send || r.sent)

// ---- a person's page --------------------------------------------------------------------------------------------

/**
 * A person's things in sections: "From ‹name›" (their own gifts, alone or beside other people) first, then one
 * "With ‹group›" per group they gave with, by name. {own, groups: [{id, name, things}]}.
 */
export function personSections(personId, things = []) {
  const own = []
  const groups = new Map()
  for (const t of things || []) {
    const mine = (t.givers || []).find((g) => g.person === personId)
    if (!mine) continue
    if (!mine.group) { own.push(t); continue }
    if (!groups.has(mine.group)) groups.set(mine.group, { id: mine.group, name: mine.group_name || 'A group', things: [] })
    groups.get(mine.group).things.push(t)
  }
  return { own, groups: [...groups.values()].sort(byName) }
}

/** The person page's lede: their relationship, then "1 thing from them · 4 with a group". */
export function personLede(row, things = []) {
  const { own, groups } = personSections(row?.id, things)
  const withGroup = groups.reduce((n, g) => n + g.things.length, 0)
  const counts = [`${plural(own.length, 'thing')} from them`]
  if (withGroup) counts.push(`${withGroup} with a group`)
  return [row?.relationship || '', counts.join(' · ')].filter(Boolean).join(' · ')
}

// ---- a group's page ---------------------------------------------------------------------------------------------

/** "6 people · 4 things from the group". */
export function groupLede(group, thingsCount = group?.things ?? 0) {
  return `${plural(group?.people ?? (group?.members || []).length, 'person', 'people')} · ${plural(thingsCount, 'thing')} from the group`
}

/** What Delete says: its gifts stay, from each person who was in it. */
export function deleteGroupSays(count) {
  if (!count) return 'No gifts came from it. The people in it are kept.'
  return `Its ${plural(count, 'gift')} ${count === 1 ? 'stays, as a gift' : 'stay, as gifts'} from each person who was in it. The people are kept.`
}

/** Who's in it: what a change does to the gifts so far ("The 4 gifts so far stay as they were"). */
export function whoSays(count) {
  if (!count) return 'Gifts from the group from now on will be from the people ticked here.'
  return `The ${plural(count, 'gift')} so far ${count === 1 ? 'stays as it was' : 'stay as they were'}. Gifts from now on are from the people ticked here.`
}

// ---- Items by Person --------------------------------------------------------------------------------------------

/**
 * The headings a thing belongs under, from its list row's givers ([{person_id, via_group_id}]): each group it came
 * from once, and each person who gave it on their own. Keys: 'g:<id>' or the person's id.
 */
export function personHeadings(item) {
  const out = []
  for (const g of item?.givers || []) {
    const key = g.via_group_id ? `g:${g.via_group_id}` : g.person_id
    if (!out.includes(key)) out.push(key)
  }
  return out
}
