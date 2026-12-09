// Just added (V4b; VISUAL_DIRECTION section 7, "Items"): a sideways row of the 8 newest things under Items' search, each a tile
// whose meta line says when it was added ("Today", "Yesterday", "Dec 3"). Hidden while searching and when there is nothing.

export const JUST_ADDED_COUNT = 8

/** The things Just added shows: the newest 8 (by when they were added), none while a search is on. */
export function justAdded(items = [], { query = '', limit = JUST_ADDED_COUNT } = {}) {
  if (String(query).trim()) return []
  return [...items]
    .filter((it) => it?.created_at)
    .sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at) || String(b.id).localeCompare(String(a.id)))
    .slice(0, limit)
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

const dayNumber = (d) => Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86400000)

/** When a thing was added, in words, by the local calendar: "Today", "Yesterday", "Dec 3" (with the year when it isn't this one). */
export function whenWords(iso, now = new Date()) {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  const gap = dayNumber(now) - dayNumber(d)
  if (gap === 0) return 'Today'
  if (gap === 1) return 'Yesterday'
  const day = `${MONTHS[d.getMonth()]} ${d.getDate()}`
  return d.getFullYear() === now.getFullYear() ? day : `${day}, ${d.getFullYear()}`
}

/** The tile width on a phone and on a laptop, and the gaps (section 7): 128 and 176 px, gaps 10 and 16. */
export const JUST_ADDED_TILE = Object.freeze({ phone: 128, laptop: 176 })
export const JUST_ADDED_GAP = Object.freeze({ phone: 10, laptop: 16 })
