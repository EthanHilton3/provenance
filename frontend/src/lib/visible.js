// v-visible: runs a function once, the first time an element comes near the screen (200 px ahead), so a long list asks
// for its thumbnails only as they scroll into view. Without IntersectionObserver (a test, an old browser) it runs at once.
const observer = typeof IntersectionObserver !== 'undefined'
  ? new IntersectionObserver((entries) => {
      for (const e of entries) {
        if (e.isIntersecting) {
          e.target._onVisible?.()
          observer.unobserve(e.target)
        }
      }
    }, { rootMargin: '200px' })
  : null

export const vVisible = {
  mounted(el, { value }) {
    if (!observer) return value()
    el._onVisible = value
    observer.observe(el)
  },
  unmounted(el) { observer?.unobserve(el) },
}
