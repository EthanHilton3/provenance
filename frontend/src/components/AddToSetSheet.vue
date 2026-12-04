<template>
  <!-- Add to a set (the item page): pick one of my sets that still has a piece to fill, then which piece this thing fills.
       The thing is put in that piece by hand (a piece filled by hand holds one of my things; the set's own films don't
       change). Only sets on my Sets tab are offered. -->
  <Sheet :model-value="modelValue" :title="stage === 'sets' ? 'Add to a set' : 'Which piece?'" :dismissible="!busy"
         :description="stage === 'sets' ? `Put ${itemName} in one of your sets.` : `${chosen?.name}: pick the piece ${itemName} fills.`"
         @update:model-value="emit('update:modelValue', $event)">
    <template v-if="stage === 'piece'" #leading>
      <button type="button" class="back" aria-label="Back to your sets" :disabled="busy" data-back @click="stage = 'sets'">
        <Icon name="chevron-left" :size="20" :stroke="2.2" />
      </button>
    </template>

    <Skeleton v-if="loading" variant="thumb-row" :count="2" label="Loading your sets" />
    <template v-else-if="stage === 'sets'">
      <p v-if="!open.length && !error" class="m-0 text-[15px] text-muted" data-no-open-sets>
        {{ sets.length ? 'Every one of your sets is complete.' : 'You have no sets yet.' }} Make or add one on the Sets page.
      </p>
      <ul v-else class="lit m-0 list-none overflow-hidden rounded-card p-0" aria-label="Your sets" data-pick-sets>
        <ListRow v-for="s in open" :key="s.id" :title="s.name" :note="`${s.need} to go`" data-pick-set @open="pickSet(s)">
          <template #leading><span class="set-mark"><TabIcon name="sets" :size="24" /></span></template>
          {{ setCount(s) }}
        </ListRow>
      </ul>
    </template>
    <template v-else>
      <ul class="lit m-0 list-none overflow-hidden rounded-card p-0" aria-label="Pieces still to fill" data-pick-pieces>
        <ListRow v-for="p in pieces" :key="p.position" :title="p.name" :note="saving === p.position ? 'Adding…' : ''" data-pick-piece
                 @open="fill(p)">
          <template #leading><span class="num font-display tabular-nums" aria-hidden="true">{{ p.position }}</span></template>
          Piece {{ p.position }}
        </ListRow>
      </ul>
    </template>
    <Message v-if="error" tone="stop">{{ error }}</Message>
  </Sheet>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import Icon from './ui/Icon.vue'
import ListRow from './ui/ListRow.vue'
import Message from './ui/Message.vue'
import Sheet from './ui/Sheet.vue'
import Skeleton from './ui/Skeleton.vue'
import TabIcon from './ui/TabIcon.vue'
import { api } from '../lib/backend'
import { missingPieces, setCount } from '../lib/sets'

const props = defineProps({
  modelValue: Boolean,
  itemId: { type: String, required: true },
  itemName: { type: String, default: 'this thing' },
})
const emit = defineEmits(['update:modelValue', 'done'])

const stage = ref('sets')
const sets = ref([])
const chosen = ref(null)
const pieces = ref([])
const loading = ref(false)
const saving = ref(null)
const error = ref('')
const busy = computed(() => loading.value || saving.value !== null)
const open = computed(() => sets.value.filter((s) => (s.need ?? 0) > 0))

watch(() => props.modelValue, async (isOpen) => {
  if (!isOpen) return
  stage.value = 'sets'
  chosen.value = null
  error.value = ''
  loading.value = true
  try {
    sets.value = await api.listSets()
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})

async function pickSet(s) {
  error.value = ''
  loading.value = true
  try {
    const out = await api.getSet(s.id)
    chosen.value = s
    pieces.value = missingPieces(out.pieces)
    stage.value = 'piece'
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

async function fill(p) {
  error.value = ''
  saving.value = p.position
  try {
    await api.fillPiece(chosen.value.id, p.position, props.itemId)
    emit('update:modelValue', false)
    emit('done', { set: chosen.value, piece: p })
  } catch (e) {
    error.value = e.message
  } finally {
    saving.value = null
  }
}
</script>

<style scoped>
.back { @apply flex h-11 w-11 shrink-0 items-center justify-center rounded-full text-text transition-colors hover:bg-chip; }
.set-mark { @apply flex h-[58px] w-[58px] shrink-0 items-center justify-center rounded-[10px] bg-chip text-muted; }
.num { @apply flex h-[58px] w-[58px] shrink-0 items-center justify-center rounded-[10px] bg-field text-[26px] font-semibold text-faint; }
</style>
