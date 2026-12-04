<template>
  <!-- The ⋯ menu on an entry (board 15): a round button that opens a short list of actions. It is a real menu button:
       Enter, Space or the down arrow open it on the first item, the up arrow on the last; the arrows, Home and End move;
       Escape closes it and puts focus back on the button; Tab or a tap outside closes it. It opens below the button, or
       above when there's no room below (near the tab bar). A `danger` item (Delete) sits last, under a line, in the warm
       color. -->
  <div ref="root" class="relative shrink-0" @focusout="onFocusOut">
    <button ref="trigger" type="button" class="flex h-11 w-11 items-center justify-center rounded-full text-faint transition-colors hover:bg-chip hover:text-text"
            :class="{ 'bg-chip !text-text': open }" :aria-label="label" aria-haspopup="menu" :aria-expanded="open"
            :aria-controls="open ? menuId : undefined" @click="toggle" @keydown="onTriggerKey">
      <Icon name="more" :size="size" />
    </button>
    <ul v-if="open" :id="menuId" ref="list" role="menu" :aria-label="label"
        class="absolute right-0 z-40 m-0 list-none rounded-[14px] bg-raised p-1.5 menu-list"
        :class="up ? 'bottom-full mb-1' : 'top-full mt-1'" @keydown="onMenuKey">
      <li v-for="(item, i) in items" :key="item.id" role="none"
          :class="{ 'mt-1 border-t border-line/10 pt-1': item.danger && i > 0 }">
        <button type="button" role="menuitem" tabindex="-1" :data-menu-item="i"
                class="flex min-h-[46px] w-full items-center gap-3 rounded-[10px] px-3 text-left text-[15px] font-medium hover:bg-line/5 focus:bg-line/[0.08] focus:outline-none"
                :class="item.danger ? 'text-warn-text' : 'text-text'" @click="choose(item.id)">
          <Icon v-if="item.icon" :name="item.icon" :size="18" />
          <span class="min-w-0 break-words">{{ item.label }}</span>
        </button>
      </li>
    </ul>
  </div>
</template>

<script setup>
import { nextTick, onBeforeUnmount, ref } from 'vue'
import Icon from './Icon.vue'
import { menuOpensUp } from '../../lib/sheet'

const props = defineProps({
  /** { id, label, icon?, danger? }: a danger item (Delete) sits last, under a line, in the warm colour. */
  items: { type: Array, required: true },
  /** The button's name: "Options for Trigun". */
  label: { type: String, required: true },
  size: { type: Number, default: 18 },
})
const emit = defineEmits(['select'])

const menuId = `menu-${Math.random().toString(36).slice(2, 8)}`
const root = ref(null)
const trigger = ref(null)
const list = ref(null)
const open = ref(false)
const up = ref(false)

const itemEls = () => [...(list.value?.querySelectorAll('[role="menuitem"]') ?? [])]
function focusItem(i) {
  const els = itemEls()
  if (!els.length) return
  els[(i + els.length) % els.length]?.focus()
}

function onDocPointer(e) {
  if (root.value && !root.value.contains(e.target)) close(false)
}

async function show(at = 'none') {
  // Room below the button, above the tab bar: the menu is about 4 rows tall. The bar's height is a CSS value (it may be a calc with
  // the safe-area inset), so it is measured on a probe, never parsed.
  const box = trigger.value?.getBoundingClientRect()
  const probe = document.createElement('div')
  probe.style.cssText = 'position:fixed;visibility:hidden;pointer-events:none;width:0;height:var(--pv-nav-h, 0px)'
  document.body.appendChild(probe)
  const nav = probe.offsetHeight
  probe.remove()
  const roomBelow = box ? window.innerHeight - box.bottom - nav : 999
  up.value = menuOpensUp(roomBelow, box?.top ?? 0, props.items.length)
  open.value = true
  document.addEventListener('pointerdown', onDocPointer, true)
  await nextTick()
  if (at === 'last') focusItem(-1)
  else focusItem(0) // a tap opens it too, so a keyboard user and a screen reader land inside it either way
}
function close(refocus = true) {
  if (!open.value) return
  open.value = false
  document.removeEventListener('pointerdown', onDocPointer, true)
  if (refocus) trigger.value?.focus()
}
const toggle = () => (open.value ? close() : void show('first'))

function choose(id) {
  close()
  emit('select', id)
}

function onTriggerKey(e) {
  if (e.key === 'ArrowDown') { e.preventDefault(); void show('first') }
  else if (e.key === 'ArrowUp') { e.preventDefault(); void show('last') }
}
function onMenuKey(e) {
  const els = itemEls()
  const at = els.indexOf(document.activeElement)
  if (e.key === 'ArrowDown') { e.preventDefault(); focusItem(at + 1) }
  else if (e.key === 'ArrowUp') { e.preventDefault(); focusItem(at - 1) }
  else if (e.key === 'Home') { e.preventDefault(); focusItem(0) }
  else if (e.key === 'End') { e.preventDefault(); focusItem(-1) }
  else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close() }
  else if (e.key === 'Tab') close(false)
}
/** Focus leaving the whole menu (Tab, or a click elsewhere) closes it without pulling focus back. */
function onFocusOut(e) {
  const next = e.relatedTarget
  if (open.value && next && root.value && !root.value.contains(next)) close(false)
}

onBeforeUnmount(() => document.removeEventListener('pointerdown', onDocPointer, true))
defineExpose({ focus: () => trigger.value?.focus() })
</script>

<style scoped>
.menu-list { width: min(232px, calc(100vw - 2rem)); box-shadow: var(--pv-shadow-pop); }
</style>
