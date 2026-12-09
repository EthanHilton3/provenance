<template>
  <!-- New set (docs/VISUAL_DIRECTION.md section 7 "Sets"). First **find** a ready-made checklist: a search of the shared
       catalog's sets and TMDB's film collections, each result with its name and how many pieces; picking one puts it on
       the Sets tab (a TMDB collection becomes a catalog set the first time anyone adds it). Under the results, "Not here?"
       and **Make your own**: a name, then the pieces in order (number and name), "Add a piece", and a tick for a thing I
       own to fill a piece. "Make the set". A set someone makes is private, and its pieces are names: it never adds to the
       shared catalog. -->
  <Sheet :model-value="modelValue" :title="stage === 'find' ? 'New set' : 'Make your own'" :dismissible="!busy"
         @update:model-value="emit('update:modelValue', $event)">
    <template v-if="stage === 'make'" #leading>
      <button type="button" class="back" aria-label="Back to find a set" :disabled="busy" data-back @click="stage = 'find'">
        <Icon name="chevron-left" :size="20" :stroke="2.2" />
      </button>
    </template>

    <!-- Find -->
    <template v-if="stage === 'find'">
      <label class="relative block">
        <span class="sr-only">Search ready-made sets</span>
        <Icon name="search" :size="18" class="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-faint" />
        <input v-model="query" type="search" placeholder="Search ready-made sets" autocomplete="off" enterkeyhint="search" data-autofocus
               data-find class="h-11 w-full rounded-[14px] bg-field pl-10 pr-3 text-[15px] text-text ring-1 ring-inset ring-line/10 placeholder:text-faint focus:outline-none focus:ring-2 focus:ring-accent"
               @keydown.enter.prevent="findNow" />
      </label>

      <p v-if="!searched && !finding" class="m-0 text-[15px] text-muted">A series or a box set: The Lord of the Rings, Pokémon.</p>
      <Skeleton v-else-if="finding && !results.length" variant="thumb-row" :count="2" label="Looking for sets" />
      <p v-else-if="searched && !results.length && status === 'ok'" class="m-0 text-[15px] text-muted" data-no-results>Nothing ready-made called “{{ searched }}”.</p>

      <Message v-if="status === 'unavailable' && message" tone="warn">{{ message }}</Message>

      <ul v-if="results.length" class="lit m-0 list-none overflow-hidden rounded-card p-0" aria-label="Ready-made sets" data-results>
        <ListRow v-for="r in results" :key="r.id ?? r.ref" :title="r.name" :note="adding === (r.id ?? r.ref) ? 'Adding…' : (r.on_tab ? '' : 'Add')"
                 :data-result="r.kind" @open="add(r)">
          <template #leading><span class="set-mark"><TabIcon name="sets" :size="24" /></span></template>
          {{ resultLine(r) }}
        </ListRow>
      </ul>
      <TmdbCredit v-if="results.some((r) => r.source === 'tmdb')" />

      <div class="grid gap-2 border-t border-line pt-4">
        <p class="m-0 text-[15px] text-muted">Not here?</p>
        <Button variant="soft" data-make-own @click="stage = 'make'">Make your own</Button>
      </div>
    </template>

    <!-- Make your own -->
    <template v-else>
      <label class="form-row">
        <span>Name</span>
        <input v-model="name" class="field" maxlength="120" placeholder="e.g. Trigun manga" autocomplete="off" data-autofocus data-set-name />
      </label>
      <div class="form-row">
        <span id="pieces-label">Pieces, in order<template v-if="filledCount(pieces)"> · {{ filledCount(pieces) }} filled</template></span>
        <ol class="m-0 grid list-none gap-2 p-0" aria-labelledby="pieces-label" data-pieces>
          <li v-for="(p, i) in pieces" :key="p.key" class="grid gap-1">
            <div class="piece">
              <span class="w-8 shrink-0 text-right font-display text-lg font-semibold tabular-nums text-faint" aria-hidden="true">{{ i + 1 }}</span>
              <input v-model="p.name" class="field min-w-0 flex-1" maxlength="200" :placeholder="`Piece ${i + 1}`" :aria-label="`Piece ${i + 1}: name`"
                     autocomplete="off" :data-piece="i + 1" @keydown.enter.prevent="addPiece(i)" />
              <button type="button" class="fill" :class="{ on: p.itemId }" :aria-pressed="Boolean(p.itemId)"
                      :aria-label="p.itemId ? `Piece ${i + 1}: filled with ${thingName(p.itemId)}; change` : `Piece ${i + 1}: tick one you own`"
                      :data-fill="i + 1" @click="openFill(i)">
                <Thumb v-if="p.itemId" v-visible="() => wantCover(p.itemId)" :src="covers[p.itemId]" :turn="coverTurns[p.itemId]" :name="thingName(p.itemId)" fill />
                <Icon v-else name="box" :size="20" />
              </button>
              <button v-if="pieces.length > 1" type="button" class="remove" :aria-label="`Remove piece ${i + 1}`" @click="removePiece(i)">
                <Icon name="close" :size="16" :stroke="2.2" />
              </button>
            </div>
            <p v-if="p.itemId" class="m-0 pl-10 text-[13px] text-muted" :data-filled="i + 1">Filled: <span class="font-semibold text-text">{{ thingName(p.itemId) }}</span></p>
          </li>
        </ol>
        <Button variant="quiet" size="sm" class="justify-self-start" data-add-piece @click="addPiece(pieces.length - 1)">
          <Icon name="plus" :size="18" :stroke="2.2" />Add a piece
        </Button>
        <p class="m-0 text-[13px] text-muted">Only you see this set. Its pieces are names you type; tick the box beside one to fill it with a thing you own.</p>
      </div>
      <Message v-if="problem" tone="stop">{{ problem }}</Message>
    </template>

    <Message v-if="error" tone="stop">{{ error }}</Message>

    <template v-if="stage === 'make'" #footer>
      <Button block :busy="busy" :disabled="!name.trim()" data-make-set @click="make">{{ makeSetLabel(pieces) }}</Button>
    </template>
  </Sheet>

  <!-- Fill a piece: the tick list, one choice. -->
  <Sheet v-model="filling" :title="fillTitle">
    <TickList v-model="fillPick" :items="things" :loading="thingsLoading" :max="1" label="Your things" :line="line"
              empty-text="Nothing catalogued yet." />
    <p v-if="more" class="m-0 text-[13px] text-muted">{{ moreThings() }}</p>
    <template #footer>
      <div class="flex items-center gap-2">
        <Button variant="quiet" data-fill-clear @click="useFill(null)">Leave it empty</Button>
        <Button class="flex-1" :disabled="!fillPick.length" data-fill-use @click="useFill(fillPick[0])">Fill piece {{ fillIndex + 1 }}</Button>
      </div>
    </template>
  </Sheet>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import Button from './ui/Button.vue'
import Icon from './ui/Icon.vue'
import ListRow from './ui/ListRow.vue'
import Message from './ui/Message.vue'
import Sheet from './ui/Sheet.vue'
import Skeleton from './ui/Skeleton.vue'
import TabIcon from './ui/TabIcon.vue'
import Thumb from './ui/Thumb.vue'
import TickList from './ui/TickList.vue'
import TmdbCredit from './TmdbCredit.vue'
import { api } from '../lib/backend'
import { categoryPath, loadCategories } from '../lib/categories'
import { allItems, moreThings } from '../lib/collections'
import { coverTurns, covers, wantCover } from '../lib/photos'
import {
  FIND_DELAY_MS, MIN_FIND, askCounter, filledCount, makeSetLabel, newPiece, nextPieceName, piecesToSend, resultLine, startPieces,
} from '../lib/sets'
import { vVisible } from '../lib/visible'

const props = defineProps({ modelValue: Boolean })
const emit = defineEmits(['update:modelValue', 'done'])

const stage = ref('find')
const query = ref('')
const searched = ref('')
const finding = ref(false)
const results = ref([])
const status = ref('ok')
const message = ref('')
const adding = ref(null)
const error = ref('')
const name = ref('')
const pieces = ref(startPieces())
const problem = ref('')
const saving = ref(false)
const busy = computed(() => saving.value || adding.value !== null)

// ---- Find ----

let timer = null
const asks = askCounter()
// Too short to search, or the sheet opened again: no search waits, and one still out can't fill the field.
function stopFinding() {
  clearTimeout(timer)
  asks.cancel()
  finding.value = false
}
watch(query, (q) => {
  clearTimeout(timer)
  if (q.trim().length < MIN_FIND) {
    stopFinding()
    results.value = []
    searched.value = ''
    status.value = 'ok'
    return
  }
  timer = setTimeout(findNow, FIND_DELAY_MS)
})
onBeforeUnmount(() => clearTimeout(timer))

async function findNow() {
  clearTimeout(timer)
  const q = query.value.trim()
  if (q.length < MIN_FIND || q === searched.value) return
  const mine = asks.next()
  finding.value = true
  error.value = ''
  try {
    const out = await api.findSets(q)
    if (!asks.current(mine)) return   // a later search, a short field or a reopened sheet came after it
    results.value = out.results
    status.value = out.status
    message.value = out.message ?? ''
    searched.value = q
  } catch (e) {
    if (asks.current(mine)) error.value = e.message
  } finally {
    if (asks.current(mine)) finding.value = false
  }
}

async function add(r) {
  if (busy.value) return
  adding.value = r.id ?? r.ref
  error.value = ''
  try {
    const out = await api.addSet(r.kind === 'set' ? { setId: r.id } : { ref: r.ref })
    emit('done', out.set_id)
    emit('update:modelValue', false)
  } catch (e) {
    error.value = e.message
  } finally {
    adding.value = null
  }
}

// ---- Make your own ----

function addPiece(after) {
  const prev = pieces.value[after]?.name ?? ''
  pieces.value.splice(after + 1, 0, newPiece(nextPieceName(prev)))
  problem.value = ''
  nextTick(() => document.querySelector(`[data-piece="${after + 2}"]`)?.focus())
}
function removePiece(i) {
  pieces.value.splice(i, 1)
}

async function make() {
  if (!name.value.trim() || saving.value) return
  const { pieces: send, problem: why } = piecesToSend(pieces.value)
  problem.value = why
  if (why) return
  saving.value = true
  error.value = ''
  try {
    const out = await api.createSet({ name: name.value.trim(), pieces: send })
    emit('done', out.id)
    emit('update:modelValue', false)
  } catch (e) {
    error.value = e.message
  } finally {
    saving.value = false
  }
}

// ---- Fill a piece with a thing I own ----

const filling = ref(false)
const fillIndex = ref(0)
const fillPick = ref([])
const things = ref([])
const thingsLoading = ref(false)
const thingsLoaded = ref(false)
const more = ref(false)
const line = (t) => categoryPath(t.category_id)
const fillTitle = computed(() => {
  const p = pieces.value[fillIndex.value]
  return `Fill piece ${fillIndex.value + 1}${p?.name.trim() ? `: ${p.name.trim()}` : ''}`
})
const thingName = (id) => things.value.find((t) => t.id === id)?.name ?? 'a thing'

async function loadThings() {
  if (thingsLoaded.value || thingsLoading.value) return
  thingsLoading.value = true
  try {
    const [page] = await Promise.all([allItems(api), loadCategories()])
    things.value = page.items
    more.value = page.more
    thingsLoaded.value = true
  } catch (e) {
    error.value = e.message
  } finally {
    thingsLoading.value = false
  }
}

function openFill(i) {
  fillIndex.value = i
  fillPick.value = pieces.value[i].itemId ? [pieces.value[i].itemId] : []
  filling.value = true
  loadThings()
}
function useFill(id) {
  pieces.value[fillIndex.value].itemId = id
  filling.value = false
}

// ---- Each time it opens, it starts fresh ----

watch(() => props.modelValue, (open) => {
  if (!open) return
  stopFinding()
  stage.value = 'find'
  query.value = ''
  searched.value = ''
  results.value = []
  status.value = 'ok'
  message.value = ''
  error.value = ''
  name.value = ''
  pieces.value = startPieces()
  problem.value = ''
}, { immediate: true })
</script>

<style scoped>
.back { @apply flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-chip text-text transition-colors hover:bg-raised; }
.piece { @apply flex items-center gap-2; }
.fill { @apply relative flex h-11 w-11 shrink-0 items-center justify-center overflow-hidden rounded-[12px] bg-chip text-muted ring-1 ring-inset ring-line/10 transition-colors; }
.fill:hover { @apply bg-raised text-text; }
.fill.on { @apply bg-transparent p-0 ring-2 ring-accent; }
.fill:focus-visible, .remove:focus-visible { @apply outline-none ring-2 ring-accent; }
.remove { @apply flex h-11 w-9 shrink-0 items-center justify-center rounded-full text-faint transition-colors hover:text-text; }
.set-mark { @apply flex h-[58px] w-[58px] shrink-0 items-center justify-center rounded-[10px] bg-chip text-muted; }
</style>
