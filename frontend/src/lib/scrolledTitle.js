// The page name the phone's top bar shows once the page's big title has scrolled under it (docs/VISUAL_DIRECTION.md section 5.1).
// Each page marks its big title with data-page-title. A page can change it (a collection's name arrives after it loads), so the
// title element is looked up again whenever the page's content changes.
import { onBeforeUnmount, onMounted, ref } from 'vue'

/** Out of sight above the bar (not below the screen, which a short page never is). */
export const titleGone = (isIntersecting, top, barHeight) => !isIntersecting && top < barHeight

/** The name once the big title has gone under `bar`, '' while it still shows. */
export function useScrolledTitle(bar) {
  const title = ref('')
  let watched = null
  let seen = null
  let changes = null

  function track() {
    const el = document.querySelector('[data-page-title]')
    if (el === watched) {
      if (el && title.value) title.value = el.textContent?.trim() ?? ''
      return
    }
    seen?.disconnect()
    watched = el
    title.value = ''
    if (!el || typeof IntersectionObserver === 'undefined') return
    const top = bar.value?.offsetHeight || 52
    seen = new IntersectionObserver(([entry]) => {
      title.value = entry && titleGone(entry.isIntersecting, entry.boundingClientRect.top, top) ? (el.textContent?.trim() ?? '') : ''
    }, { rootMargin: `-${top}px 0px 0px 0px` })
    seen.observe(el)
  }

  let queued = false
  function soon() {
    if (queued) return
    queued = true
    requestAnimationFrame(() => { queued = false; track() })
  }

  onMounted(() => {
    track()
    const app = document.getElementById('app')
    if (app && typeof MutationObserver !== 'undefined') {
      changes = new MutationObserver(soon)
      changes.observe(app, { childList: true, subtree: true, characterData: true })
    }
  })
  onBeforeUnmount(() => { seen?.disconnect(); changes?.disconnect() })
  return title
}
