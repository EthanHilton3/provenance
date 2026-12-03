<template>
  <div ref="root" role="radiogroup" :aria-label="labelledby ? undefined : label" :aria-labelledby="labelledby" :class="[look === 'pill' ? 'pill-group' : 'tab-group', { flagged }]"
       :style="look === 'tabs' ? { gridTemplateColumns: `repeat(${options.length}, minmax(0, 1fr))` } : undefined">
    <!-- One choice of a few, shown side by side: 'tabs' fills the width (Sign in | Create account), 'pill' is as wide as its
         words. A real radio group: Tab reaches the chosen one, the arrow keys (and Home, End) move and choose, like iPhone's
         segmented controls and the browser's own radios. `flagged` is the AI-isn't-sure look (a dashed edge on the flag
         fill); `labelledby` names the group by a label already on the page instead of `label`. -->
    <button v-for="(o, i) in options" :key="o.value" type="button" role="radio" :aria-checked="o.value === modelValue"
            :tabindex="o.value === modelValue || (!hasChosen && i === 0) ? 0 : -1" :data-value="o.value" :disabled="disabled"
            :class="[look === 'pill' ? 'pill' : 'tab', { on: o.value === modelValue }]"
            @click="choose(o.value)" @keydown="onKey($event, i)">{{ o.label }}</button>
  </div>
</template>

<script setup>
import { computed, nextTick, ref } from 'vue'

const props = defineProps({
  modelValue: { type: String, default: '' },
  options: { type: Array, required: true }, // [{ value, label }]
  label: { type: String, default: undefined }, // the group's name for a screen reader, unless labelledby points at one
  labelledby: { type: String, default: undefined },
  look: { type: String, default: 'tabs' }, // tabs or pill
  disabled: Boolean,
  flagged: Boolean,
})
const emit = defineEmits(['update:modelValue'])

const root = ref(null)
const hasChosen = computed(() => props.options.some((o) => o.value === props.modelValue))

function choose(v) {
  if (v !== props.modelValue) emit('update:modelValue', v)
}

function onKey(e, i) {
  const n = props.options.length
  const to = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? (i + 1) % n
    : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? (i - 1 + n) % n
      : e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : -1
  if (to < 0) return
  e.preventDefault()
  choose(props.options[to].value)
  nextTick(() => root.value?.querySelectorAll('[role=radio]')[to]?.focus())
}
</script>

<style scoped>
.tab-group { display: grid; padding: 4px; border-radius: 12px; background: rgb(var(--field)); box-shadow: inset 0 0 0 1px rgb(var(--line) / 0.06); }
.tab { min-height: 38px; border-radius: 9px; font-size: 14px; font-weight: 500; color: rgb(var(--muted)); cursor: pointer; transition: background-color 0.12s ease-out, color 0.12s ease-out; }
.tab:hover { color: rgb(var(--text)); }
.tab.on { background: rgb(var(--raised)); color: rgb(var(--text)); font-weight: 600; box-shadow: inset 0 1px 0 rgb(var(--line) / 0.06); }
.pill-group { display: inline-flex; padding: 3px; border-radius: 999px; background: rgb(var(--field)); }
/* 38px pills in a 44px group, so each one is a full touch target with the group's edge. */
.pill { min-height: 38px; padding: 0 12px; border-radius: 999px; font-size: 13px; font-weight: 500; color: rgb(var(--muted)); cursor: pointer; transition: background-color 0.12s ease-out, color 0.12s ease-out; }
.pill:hover { color: rgb(var(--text)); }
.pill.on { background: rgb(var(--accent)); color: rgb(var(--on-accent)); font-weight: 600; }
.tab:disabled, .pill:disabled { opacity: 0.5; cursor: default; }
/* The AI wasn't sure: a dashed edge on the flag fill, as a flagged field has. */
.tab-group.flagged, .pill-group.flagged { background: rgb(var(--flag)); box-shadow: none; outline: 1px dashed rgb(var(--flag-line)); outline-offset: -1px; }
</style>
