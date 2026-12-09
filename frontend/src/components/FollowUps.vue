<!--
  The one-tap follow-up: the AI's own question as it wrote it (it may ask anything, so it's shown, not answered
  automatically), then tap-to-answer questions built in code from what the card is missing (lib/intake.js followUps).
-->
<template>
  <section v-if="aiQuestion || questions.length" class="followups" aria-label="Questions about this item">
    <p v-if="aiQuestion" class="ai"><span class="who">The AI asks</span> {{ aiQuestion }}</p>
    <!-- Under the AI's question: "Add a photo and read again" (the review card's, Ethan 2026-12-09). -->
    <slot v-if="aiQuestion" name="after-question" />
    <div v-for="q in questions" :key="q.key" class="q">
      <span :id="`${uid}-${q.key}`" class="label">{{ q.question }}</span>
      <div class="flex flex-wrap gap-2" role="group" :aria-labelledby="`${uid}-${q.key}`">
        <Chip v-for="o in q.options" :key="o.label" mode="action" @click="$emit('answer', q.key, o.value)">{{ o.label }}</Chip>
      </div>
    </div>
  </section>
</template>

<script setup>
import Chip from './ui/Chip.vue'

const uid = `fu${Math.random().toString(36).slice(2, 8)}`
defineProps({
  aiQuestion: { type: String, default: '' },
  questions: { type: Array, default: () => [] },
})
defineEmits(['answer'])
</script>

<style scoped>
.followups { display: grid; gap: 12px; padding: 14px; border-radius: 12px; background: rgb(var(--accent) / 0.12); }
.ai { font-weight: 500; }
.who { display: block; font-size: 0.8rem; font-weight: 600; color: rgb(var(--muted)); text-transform: uppercase; letter-spacing: 0.04em; }
.q { display: grid; gap: 6px; }
</style>
