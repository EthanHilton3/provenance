// The floating + (docs/VISUAL_DIRECTION.md sections 5.1 and 8): it slides away while you scroll down and comes back when you
// scroll up or stop. Under reduced motion it stays put. The rule is here so a test can run it without a browser.

/** A scroll smaller than this many px either way is a tremor, not a direction. */
export const SCROLL_STEP = 6
/** Not hidden within this many px of the top: the page has barely begun. */
export const TOP_ZONE = 48
/** Stopped scrolling this long (ms): it comes back. */
export const SETTLE_MS = 160

/**
 * Whether the + is hidden after the page scrolled from `from` to `to` (px from the top), given whether it was hidden before.
 * Down hides it, up shows it, a tremor changes nothing, and near the top (or under reduced motion) it is always shown.
 */
export function plusHidden(hidden, from, to, { reduced = false } = {}) {
  if (reduced || to <= TOP_ZONE) return false
  const d = to - from
  if (d >= SCROLL_STEP) return true
  if (d <= -SCROLL_STEP) return false
  return hidden
}
