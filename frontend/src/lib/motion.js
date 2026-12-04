// Whether motion is wanted: false under the device's reduced-motion setting. Gates the JS-driven motion (the progress bar's
// fill from empty); the CSS motion is stopped by the one reduced-motion rule at the end of style.css.
export function motionWanted() {
  if (typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches) return false
  return true
}

/** Where a value sits along a track, 0 to 100. */
export function percent(value, min, max) {
  if (max <= min) return 0
  return Math.min(100, Math.max(0, ((value - min) / (max - min)) * 100))
}
