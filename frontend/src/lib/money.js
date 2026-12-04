/**
 * Prices (R1). What I paid is private, on my item (`price_paid`); the full price (MSRP) is a catalog fact on the
 * shared release (`msrp`, `msrp_currency`), filled once and seen by everyone who owns it. Amounts are shown in the
 * reader's own number format (Intl.NumberFormat with the browser's locale).
 *
 * An item's price paid has no currency of its own: it is taken to be in MY_CURRENCY. So the saving line ("You paid
 * $39.99 · $20.00 off (33%)") shows only when the full price is in that currency too, and only when the price paid is
 * below it.
 */

export const MY_CURRENCY = 'USD'
/** The currencies a full price can be in: USD only for now (Ethan, 2026-12-04), so the form shows no picker. */
export const CURRENCIES = ['USD']

const AMOUNT = /^\d{1,8}(\.\d{1,2})?$/
/** A full price is more than 0 and at most this (R1 review: a typo sticks for every owner, so 0 and absurd ones are refused). */
export const MAX_FULL_PRICE = 1000000

/** "$59.99" in the reader's locale; '' for no amount. */
export function formatMoney(amount, currency = MY_CURRENCY, locale = undefined) {
  const n = Number(amount)
  if (amount === null || amount === undefined || amount === '' || !Number.isFinite(n)) return ''
  try {
    return new Intl.NumberFormat(locale, { style: 'currency', currency }).format(n)
  } catch {
    return `${n.toFixed(2)} ${currency}` // a code the browser does not know
  }
}

/** A typed amount, cleaned: "$ 39.99 " -> "39.99". Blank stays ''. */
export function cleanAmount(text) {
  return String(text ?? '').trim().replace(/^\$\s*/, '')
}

/** Why a typed amount can't be saved, or '' when it can (blank is fine: no price). */
export function amountError(text) {
  const t = cleanAmount(text)
  return t === '' || AMOUNT.test(t) ? '' : 'Use an amount like 39.99.'
}

/** Why a typed full price can't be saved, or '' when it can (blank is fine: none). More than 0, at most MAX_FULL_PRICE. */
export function fullAmountError(text) {
  const plain = amountError(text)
  if (plain) return plain
  const t = cleanAmount(text)
  if (t === '') return ''
  const n = Number(t)
  if (n <= 0) return 'A full price is more than 0.'
  if (n > MAX_FULL_PRICE) return 'A full price is at most 1,000,000.'
  return ''
}

/** True when the item's release takes a typed full price: there is one, and it has none yet. */
export function fullPriceEditable(release) {
  return !!release && (release.msrp === null || release.msrp === undefined)
}

/**
 * Why a save must wait (R1 review): a price that can't be saved, or '' when none. The full price counts only while
 * its field is shown and editable (`release` as fullPriceEditable takes it), so a hidden one never blocks a save.
 */
export function priceProblem(draft, release) {
  return amountError(draft?.price_paid) || (fullPriceEditable(release) ? fullAmountError(draft?.full_price) : '')
}

/** The `full_price` a save sends for the item's release, or null (blank, or not a full price that can be saved). */
export function fullPriceOf(draft) {
  const amount = cleanAmount(draft?.full_price)
  if (!amount || fullAmountError(amount)) return null
  return { amount, currency: CURRENCIES.includes(draft.full_price_currency) ? draft.full_price_currency : MY_CURRENCY }
}

/**
 * The saving line for an item, or '' when there is none: both prices known, the full price in MY_CURRENCY, and the
 * price paid below it. The percent is rounded to the nearest whole number; below 1% reads "under 1%".
 */
export function savingLine(paid, msrp, currency, locale = undefined) {
  const p = Number(paid)
  const f = Number(msrp)
  if (paid === null || paid === undefined || paid === '' || msrp === null || msrp === undefined) return ''
  if (!Number.isFinite(p) || !Number.isFinite(f) || currency !== MY_CURRENCY || f <= 0 || p >= f) return ''
  const off = Math.round((f - p) * 100) / 100
  const exact = (off / f) * 100
  // Rounded, but never "100%" unless it was free (R1 review: 0.01 of 59.99 is not 100% off).
  const pct = p > 0 ? Math.min(99, Math.round(exact)) : 100
  const pctText = exact < 1 ? 'under 1%' : `${pct}%`
  return `You paid ${formatMoney(p, currency, locale)} · ${formatMoney(off, currency, locale)} off (${pctText})`
}

/** What the reply's `full_price` means for the person saving, or '' when there is nothing to say. */
export function fullPriceNote(fp, locale = undefined) {
  if (!fp) return ''
  if (fp.status === 'kept') {
    return `The shared catalog already had a full price for this (${formatMoney(fp.msrp, fp.msrp_currency, locale)}), so it was kept.`
  }
  if (fp.status === 'failed') return fp.message || "The full price couldn't be added to the shared catalog."
  return ''
}
