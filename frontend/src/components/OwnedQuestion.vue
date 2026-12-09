<!--
  Already own it? (AO): "You have this already: ‹name›, ‹how it matched›", asked before a card saves (lib/owned.js).
  Never a block: Save another copy saves (disabled while the card can't save), Open the one I have opens my item in a
  new tab (so this card stays as it is, unsaved work and all), and on an intake card Discard this photo throws the card
  away (its own confirm sheet). A group grid row has no photo of its own, so its first choice is Keep it in the list and
  it offers Leave this one out (unticks the row) instead.
-->
<template>
  <Message ref="root" tone="info" icon="box" live="status">
    <div class="grid gap-2.5">
      <p class="font-semibold">{{ matchLine(first, format) }}</p>
      <p v-if="rest.length" class="text-[13px] text-muted">
        Also:
        <template v-for="(m, i) in rest" :key="m.item_id"><RouterLink :to="`/items/${m.item_id}`" target="_blank"
          rel="noopener" class="font-semibold">{{ m.name }}</RouterLink>{{ i < rest.length - 1 ? ', ' : '' }}</template>
      </p>
      <div class="flex flex-wrap gap-2">
        <Button v-if="anotherLabel" variant="primary" size="sm" :disabled="busy || !canSave" @click="$emit('another')">{{ anotherLabel }}</Button>
        <Button variant="soft" size="sm" :to="`/items/${first.item_id}`" target="_blank" rel="noopener">Open the one I have</Button>
        <Button v-if="intake" variant="danger-quiet" size="sm" :disabled="busy" @click="$emit('discard')">Discard this photo</Button>
        <Button v-if="row" variant="quiet" size="sm" :disabled="busy" @click="$emit('leave')">Leave this one out</Button>
      </div>
      <p class="text-[13px] text-muted">Open the one I have opens a new tab, so this card stays as it is.</p>
    </div>
  </Message>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import Button from './ui/Button.vue'
import Message from './ui/Message.vue'
import { matchLine } from '../lib/owned'

const props = defineProps({
  matches: { type: Array, required: true },   // strongest first
  format: { type: String, default: '' },      // this card's format, for "on DVD; this is the Blu-ray"
  intake: Boolean,                            // a photo card: offers Discard this photo
  row: Boolean,                               // a group grid row: offers Leave this one out
  busy: Boolean,
  /** The card can save now. If not (no name, a price to fix), Save another copy waits, disabled, rather than hiding
      the question and saving nothing (AO review). */
  canSave: { type: Boolean, default: true },
  /** The first choice's words: "Keep it in the list" on a grid row (it only keeps the row ticked); empty for none (the
      scan page's miss, where Photograph the box and Add by hand carry on). */
  anotherLabel: { type: String, default: 'Save another copy' },
  nudge: { type: Number, default: 0 },        // when Save last asked (ms): scroll the question into view
})
defineEmits(['another', 'discard', 'leave'])

const first = computed(() => props.matches[0])
const rest = computed(() => props.matches.slice(1))

// Only when Save asks, never while typing (that would pull the page away from the field).
const root = ref(null)
// The question may be mounted by that same ask (it was hidden), so this runs on mount too, for a fresh ask only.
function reveal(at) {
  if (!at || Date.now() - at > 1500) return
  const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  root.value?.$el?.scrollIntoView?.({ block: 'center', behavior: reduce ? 'auto' : 'smooth' })
}
onMounted(() => reveal(props.nudge))
watch(() => props.nudge, reveal, { flush: 'post' })
</script>
