<!--
  Films in this box (F7): a box set with no TMDB collection, or "None of these" picked for one. Built from what is
  printed on the box (the card's bundle_contents, extras such as discs and booklets left out), in the box's order.
  Each title is looked up alone with the catalog search (cached, TMDB's own budget). A strong match is listed ticked;
  so is the one film the box names exactly with a prefix left off ("The Two Towers"); a weak one is a question, its
  top films and Skip, never chosen for the owner; nothing found is said and not linked.
  "Add a film" looks up one the box lists but the AI missed, at the end of the list.
  Emits `update` with {refs, open, loading} (lib/catalog.js boxState): the ticked films in order, the questions still
  open, and the titles still being looked up. Saving sends the refs as the release's films, or none.
-->
<template>
  <section class="box-films" aria-label="Films in this box">
    <p class="label">Films in this box</p>
    <p class="muted small">From what is printed on the box. Each ticked film is linked to the release, in this order.</p>
    <p v-if="!rows.length" class="muted small">The box lists no films. Add the ones in it, or share the release with none.</p>

    <ol v-else class="rows">
      <li v-for="row in rows" :key="row.key" class="row">
        <p v-if="row.status === 'loading'" class="muted small" role="status">Looking up “{{ row.text }}”…</p>

        <label v-else-if="row.status === 'strong'" class="film">
          <input v-model="row.ticked" type="checkbox" />
          <span class="text">
            <span>{{ candidateLine(row.candidates[0]) }}</span>
            <span v-if="differs(row)" class="muted small">On the box: {{ row.text }}</span>
          </span>
        </label>

        <fieldset v-else-if="row.status === 'question'" class="question">
          <legend class="sr-only">Not sure. On the box: “{{ row.text }}”. Which film is it?</legend>
          <p class="ask small" aria-hidden="true">
            <StatusChip tone="warn">Not sure</StatusChip>
            <span>On the box: “{{ row.text }}”. Which film is it?</span>
          </p>
          <label v-for="c in row.candidates" :key="c.ref" class="film">
            <input v-model="row.pick" type="radio" :name="`box-${uid}-${row.key}`" :value="c.ref" />
            <span class="text">
              <span>{{ candidateLine(c) }}</span>
              <span v-if="c.detail" class="muted small">{{ c.detail }}</span>
            </span>
          </label>
          <label class="film">
            <input v-model="row.pick" type="radio" :name="`box-${uid}-${row.key}`" value="skip" />
            <span>Skip: not linked</span>
          </label>
        </fieldset>

        <p v-else class="muted small">
          “{{ row.text }}”: {{ row.status === 'none' ? 'not found in the catalog' : "couldn't be looked up right now" }}.
          It isn't linked.
        </p>
      </li>
    </ol>

    <form class="again" @submit.prevent="add">
      <label class="form-row">
        <span>Add a film</span>
        <input v-model="adding" class="input" enterkeyhint="search" maxlength="300" placeholder="A film the box lists" />
      </label>
      <button class="btn btn-soft" :disabled="!adding.trim() || rows.length >= MAX">Add</button>
    </form>

    <p class="muted small" role="status">{{ summary }}</p>
  </section>
</template>

<script setup>
import StatusChip from './ui/StatusChip.vue'
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '../lib/backend'
import { boxRow, boxState, candidateLine, normFilm } from '../lib/catalog'

const MAX = 50

const props = defineProps({
  contents: { type: Array, default: () => [] },   // the box's film titles (lib/catalog.js filmTitles)
})
const emit = defineEmits(['update'])

const uid = Math.random().toString(36).slice(2, 8)
let next = 0
const rows = ref([])
const adding = ref('')

const differs = (row) => normFilm(row.text) !== normFilm(row.candidates[0]?.title)

async function lookUp(key) {
  const row = rows.value.find((r) => r.key === key)
  let answer
  try {
    answer = await api.searchCatalog({ title: row.text, kind: 'movie' })
  } catch {
    answer = { status: 'unavailable', candidates: [] }
  }
  const i = rows.value.findIndex((r) => r.key === key)
  if (i >= 0) rows.value[i] = { key, ...boxRow(row.text, answer) }
}

function push(text) {
  const key = next++
  rows.value.push({ key, text, status: 'loading', candidates: [], pick: null, ticked: false })
  return key
}

onMounted(async () => {
  const keys = props.contents.slice(0, MAX).map(push)
  for (const key of keys) await lookUp(key)   // one at a time: TMDB's per-minute budget is shared
})

async function add() {
  const text = adding.value.trim()
  if (!text || rows.value.length >= MAX) return
  adding.value = ''
  await lookUp(push(text))
}

const state = computed(() => boxState(rows.value))
watch(state, (s) => emit('update', s), { immediate: true, deep: true })

const summary = computed(() => {
  const { refs, open, loading } = state.value
  if (loading) return 'Looking up the films on the box…'
  const linked = refs.length ? `${refs.length} film${refs.length === 1 ? '' : 's'} ticked.` : 'No film ticked: the release is shared with no films.'
  return open ? `${linked} Pick or skip ${open === 1 ? 'the film' : `the ${open} films`} marked Not sure.` : linked
})
</script>

<style scoped>
.box-films { display: grid; gap: 8px; min-width: 0; border: 1px solid rgb(var(--line) / var(--pv-hairline-a)); border-radius: 10px; padding: 10px 12px; }
.rows { list-style: none; margin: 0; padding: 0; display: grid; gap: 4px; }
.row { min-width: 0; }
.film { display: flex; gap: 10px; align-items: center; min-height: var(--tap); cursor: pointer; overflow-wrap: anywhere; }
.film input { width: 20px; height: 20px; margin: 0; flex: none; }
.text { display: grid; min-width: 0; }
.question { border: 1px dashed rgb(var(--flag-line)); border-radius: 10px; margin: 4px 0; padding: 8px 12px; display: grid; gap: 2px; min-width: 0; }
.ask { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin: 2px 0; overflow-wrap: anywhere; }
.again { display: grid; grid-template-columns: 1fr auto; gap: 8px; align-items: end; }
</style>
