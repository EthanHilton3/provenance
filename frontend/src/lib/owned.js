/**
 * Already own it? (AO): before a card saves, which of my own items look like the thing on it.
 *
 * Every place an item is added asks the same way: the photo card, the barcode card (right after the scan), each row
 * of the group grid (a "You have this" mark; the row stays selected) and add by hand (once the name and category are
 * set). The server compares only my own items (owned_matches() under RLS). The answer is a question, never a block:
 * "Save another copy" saves, "Open the one I have" opens it in a new tab (the card stays as it is), and on an intake
 * card "Discard this photo". Nothing is merged or skipped for me.
 *
 * Two tabs: the check runs again on Save, and a match that was never shown on this card (another tab saved it since)
 * asks once more. A match already shown doesn't ask again. A check that fails never stops a save (it is advisory).
 */
import { computed, getCurrentScope, onScopeDispose, ref, watch } from 'vue'

const KIND_WORD = { movie: 'film', tv: 'show', book: 'book', game: 'game', album: 'album' }

/**
 * What a card knows so far, as the API takes it. Blank values are left out. `excludeJob`: a review card's own intake
 * job, whose already-saved items (an earlier row of the same photo, or this card saved in another tab) aren't asked about.
 */
export function candidateOf({ draft = null, releaseId = null, barcode = null, workRefs = [], excludeJob = null } = {}) {
  const out = {}
  const name = (draft?.name || '').trim()
  if (name) out.name = name.slice(0, 300)
  if (draft?.category_id) out.category_id = draft.category_id
  const rel = releaseId ?? draft?.release_id ?? null
  if (rel) out.release_id = rel
  const code = barcode ?? draft?.attributes?.barcode ?? null
  if (code) out.barcode = String(code)
  const refs = [...new Set((workRefs || []).filter((r) => /^(tmdb_movie|tmdb_tv|ol_work):[A-Za-z0-9]{1,40}$/.test(r)))]
  if (refs.length) out.work_refs = refs.slice(0, 20)
  if (excludeJob) out.exclude_job = excludeJob
  return out
}

/** Whether a candidate has anything to compare: a release, a barcode, a picked film, or a name with its category. */
export const canAsk = (c) => !!(c && (c.release_id || c.barcode || c.work_refs?.length || (c.name && c.category_id)))

/** The catalog films a card picked (CatalogMatch's v-model), as refs: one film, or a box's ticked films. */
export function pickedRefs(catalog) {
  if (!catalog) return []
  if (catalog.parts?.length) return catalog.parts
  const c = catalog.choice
  return typeof c === 'string' && c !== 'none' ? [c] : []
}

const same = (a, b) => String(a || '').trim().toLowerCase() === String(b || '').trim().toLowerCase()

/**
 * The question's line for one match. `format` is this card's format (its release's, or the format field), for "You
 * have Spirited Away on DVD; this is the Blu-ray".
 */
export function matchLine(m, format = '') {
  if (!m) return ''
  if (m.match === 'work' && m.work_title) {
    if (m.release_format && format && !same(m.release_format, format)) {
      return `You have ${m.work_title} on ${m.release_format}; this is the ${format}.`
    }
    if (m.release_format) return `You have ${m.work_title} on ${m.release_format} already: ${m.name}.`
    return `You have this already: ${m.name}, the same ${KIND_WORD[m.work_kind] || 'title'} in another release.`
  }
  const how = {
    release: 'the same release',
    barcode: 'the same barcode',
    name: 'a close name in the same category',
  }[m.match] || 'a match'
  return `You have this already: ${m.name}, ${how}.`
}

/** The matches among `next` never shown on this card. */
export const unseen = (next, seen) => (next || []).filter((m) => !seen.has(m.item_id))

/** One candidate checked by the API: its matches, or [] when it has nothing to compare. Throws on a failed call. */
export async function checkOne(api, candidate) {
  if (!canAsk(candidate)) return []
  const { matches } = await api.checkOwned([candidate])
  return matches?.[0] || []
}

/**
 * The question for one card. `candidate` is a getter for what the card knows; `enabled` a getter that is true once
 * the card is ready to ask. It checks (after a short pause while typing) whenever the candidate changes.
 *   matches   the latest matches (strongest first)
 *   asking    the question shows: there are matches and "Save another copy" wasn't tapped for them
 *   anotherCopy()  hides it (the caller then saves)
 *   beforeSave()   the check on Save: true to go on, false when a match never shown here came up (it now asks)
 *   nudge     when Save last asked (ms since 1970), for the question to scroll into view
 *   reset()   a new card in the same view
 */
export function useOwnedCheck(api, candidate, { enabled = () => true, wait = 450 } = {}) {
  const matches = ref([])
  const dismissed = ref(false)
  const nudge = ref(0)   // when Save last asked (ms), so the question can scroll into view
  const seen = new Set()
  let seq = 0
  let timer = null

  function show(found) {
    if (unseen(found, seen).length) dismissed.value = false
    for (const m of found) seen.add(m.item_id)
    matches.value = found
  }

  async function check() {
    const my = ++seq
    const c = candidate()
    if (!canAsk(c)) {
      matches.value = []
      return
    }
    try {
      const found = await checkOne(api, c)
      if (my === seq) show(found)
    } catch { /* advisory: a failed check asks nothing and never stops a save */ }
  }

  watch(() => (enabled() ? JSON.stringify(candidate()) : null), (key, before) => {
    clearTimeout(timer)
    if (key === null) {   // not ready, or no longer asking (add by hand lost its name): nothing shows, nothing lands
      seq++
      matches.value = []
      return
    }
    // The first check (the card just opened) goes at once; typing waits for a pause.
    if (before === null || before === undefined) check()
    else timer = setTimeout(check, wait)
  }, { immediate: true })

  // The check on Save has its own sequence: a live check started while it waits (seq) never turns it into a "go", and
  // what counts as new is what this card had shown when Save was tapped (AO review).
  let saveSeq = 0
  async function beforeSave() {
    clearTimeout(timer)
    seq++                          // a live check still on its way is dropped
    const my = ++saveSeq
    const shown = new Set(seen)
    let found
    try {
      found = await checkOne(api, candidate())
    } catch {
      return true
    }
    if (my !== saveSeq) return false   // a later Save is asking; this one stops
    const fresh = unseen(found, shown)
    show(found)
    if (fresh.length) nudge.value = Date.now()
    return fresh.length === 0
  }

  /** A new card in the same view (the scan page's next scan): nothing shown yet. */
  function reset() {
    clearTimeout(timer)
    seq++
    seen.clear()
    matches.value = []
    dismissed.value = false
  }

  function stop() {
    clearTimeout(timer)
    seq++
    saveSeq++
  }
  if (getCurrentScope()) onScopeDispose(stop)   // the card is gone: no timer, no late answer

  return {
    matches,
    nudge,
    reset,
    asking: computed(() => matches.value.length > 0 && !dismissed.value),
    anotherCopy: () => { dismissed.value = true },
    beforeSave,
    stop,
  }
}

/**
 * The group grid's check: one call for every row (each row a candidate), the answers back by row key. Rows with
 * nothing to compare are not sent.
 */
export async function checkRows(api, rows, candidateFor) {
  const asked = rows.map((r) => [r.key, candidateFor(r)]).filter(([, c]) => canAsk(c))
  if (!asked.length) return {}
  const out = {}
  for (let i = 0; i < asked.length; i += 100) {   // the API takes 100 at a time
    const part = asked.slice(i, i + 100)
    const { matches } = await api.checkOwned(part.map(([, c]) => c))
    part.forEach(([key], j) => { out[key] = matches?.[j] || [] })
  }
  return out
}

/**
 * The group grid's live check, cached by each row's candidate: an edit to one row sends that row only. `fetch(rows)`
 * is checkRows for those rows. Returns {key: matches} for every row that can ask.
 */
export async function checkRowsCached(cache, rows, candidateFor, fetch) {
  const keyed = rows.map((r) => [r, JSON.stringify(candidateFor(r))])
  const missing = keyed.filter(([r, k]) => canAsk(candidateFor(r)) && !cache.has(k)).map(([r]) => r)
  if (missing.length) {
    const got = await fetch(missing)
    for (const r of missing) cache.set(JSON.stringify(candidateFor(r)), got[r.key] || [])
  }
  const out = {}
  for (const [r, k] of keyed) if (cache.has(k)) out[r.key] = cache.get(k)
  return out
}
