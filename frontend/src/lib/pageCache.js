// The last thing a list page showed, kept in memory (V4 check, fix 2). Going back to Collections, a collection or Items draws
// what it showed last at once, then asks again and replaces it. So Back can shrink into its tile in the first frames instead
// of waiting, frozen, for the list to load, and the page doesn't flash a skeleton. Nothing is kept across a reload.

const MAX = 40
const store = new Map()

/** The value last kept under `key`, or undefined. */
export function recall(key) {
  return store.get(key)
}

/** Keep `value` under `key` (the newest MAX keys are kept). */
export function remember(key, value) {
  store.delete(key)
  store.set(key, value)
  while (store.size > MAX) store.delete(store.keys().next().value)
  return value
}

/** Forget one key, or everything (signing out). */
export function forget(key) {
  if (key === undefined) store.clear()
  else store.delete(key)
}

/**
 * Items' first page, asked again over a list kept from before: when the kept list was one page or less, the fresh page is
 * the list; when more pages had been loaded, the fresh page leads and the kept ones after it stay (without repeats), with
 * their own `next`, so going back doesn't cut the list short under the scroll that is being put back.
 */
export function firstPageAgain(fresh = [], freshNext = null, kept = [], keptNext = null, pageSize = 50) {
  if (kept.length <= pageSize) return { items: fresh, next: freshNext }
  const seen = new Set(fresh.map((x) => x.id))
  return { items: [...fresh, ...kept.slice(pageSize).filter((x) => !seen.has(x.id))], next: keptNext }
}

/** Its name, if a collection's page was seen in this visit (the item page's back link says "‹ Nintendo", not "‹ Collection"). */
export function collectionName(id) {
  return recall(`collection:${id}`)?.collection?.name ?? ''
}
