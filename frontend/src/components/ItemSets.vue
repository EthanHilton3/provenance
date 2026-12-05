<template>
  <!-- In sets (docs/VISUAL_DIRECTION.md section 7, the item page part 7): each set this thing belongs to, with its name (a
       link to the set), "8 of 13", the strip (this thing's pieces solid, my other pieces at 45%, gaps dashed) and a line
       like "This box is #4 to #7 · still need #1, #2, #3, #8 and #9"; and "Add to a set". A component of its own because
       U3 rebuilds the item page and moves it. Only the sets on my Sets tab are listed (the API decides that in one place). -->
  <section class="stack" aria-labelledby="in-sets-h" data-in-sets>
    <h2 id="in-sets-h">In sets <span v-if="sets.length" class="muted small">{{ sets.length }}</span></h2>
    <Skeleton v-if="loading && !sets.length" variant="line" :count="2" label="Loading sets" />
    <Message v-else-if="error" tone="warn">
      The sets couldn't be loaded. {{ error }}
      <template #action><Button variant="quiet" size="sm" @click="load">Try again</Button></template>
    </Message>
    <template v-else>
      <p v-if="!sets.length" class="muted small m-0" data-no-sets>Not in any set yet.</p>
      <ul v-else class="m-0 grid list-none gap-3 p-0">
        <li v-for="s in sets" :key="s.id" class="card card-pad grid gap-2.5" data-set-card>
          <div class="flex items-baseline justify-between gap-3">
            <RouterLink :to="`/sets/${s.id}`" class="min-w-0 break-words text-[15px] font-semibold text-text no-underline hover:underline">{{ s.name }}</RouterLink>
            <span class="shrink-0 text-[13px] tabular-nums text-muted">{{ setCount(s) }}</span>
          </div>
          <SetStrip :set="s" />
          <p v-if="boxLine(s.cells)" class="m-0 text-[13px] leading-snug text-muted" data-box-line>{{ boxLine(s.cells) }}</p>
          <!-- Only where this thing fills a piece by hand: the way back out (a piece held by the thing's film isn't a choice). -->
          <Button v-if="s.hand?.length" variant="quiet" size="sm" class="justify-self-start" data-take-out @click="askTakeOut(s)">{{ TAKE_OUT }}</Button>
        </li>
      </ul>
      <p v-if="more" class="m-0 text-[13px] text-muted" data-more-sets>{{ moreSets(more) }}</p>
      <Button variant="soft" size="sm" class="justify-self-start" data-add-to-set @click="adding = true">
        <Icon name="plus" :size="18" :stroke="2.2" />Add to a set
      </Button>
    </template>

    <AddToSetSheet v-model="adding" :item-id="itemId" :item-name="itemName" @done="load" />
    <ConfirmSheet v-model="takingOut" :title="outSet ? takeOutTitle(outSet, itemName) : ''" :message="outSet ? takeOutMessage(outSet) : ''"
                  confirm-label="Take it out" danger :busy="busy" :error="outError" @confirm="takeOut" />
  </section>
</template>

<script setup>
import { ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import Button from './ui/Button.vue'
import ConfirmSheet from './ui/ConfirmSheet.vue'
import Icon from './ui/Icon.vue'
import Message from './ui/Message.vue'
import Skeleton from './ui/Skeleton.vue'
import AddToSetSheet from './AddToSetSheet.vue'
import SetStrip from './SetStrip.vue'
import { api } from '../lib/backend'
import { TAKE_OUT, boxLine, moreSets, setCount, takeOutMessage, takeOutTitle } from '../lib/sets'

const props = defineProps({
  itemId: { type: String, required: true },
  itemName: { type: String, default: 'this thing' },
})

const sets = ref([])
const more = ref(0)
const loading = ref(false)
const error = ref('')
const adding = ref(false)

async function load() {
  const id = props.itemId
  loading.value = true
  error.value = ''
  try {
    const out = await api.itemSets(id)
    if (id === props.itemId) { sets.value = out.sets; more.value = out.more }
  } catch (e) {
    if (id === props.itemId) error.value = e.message
  } finally {
    if (id === props.itemId) loading.value = false
  }
}
watch(() => props.itemId, () => { sets.value = []; more.value = 0; load() }, { immediate: true })

// ---- Take it out of this set: empties the pieces this thing fills by hand (a ConfirmSheet that starts on Cancel) ----
const takingOut = ref(false)
const outSet = ref(null)
const outError = ref('')
const busy = ref(false)
function askTakeOut(s) {
  outSet.value = s
  outError.value = ''
  takingOut.value = true
}
async function takeOut() {
  busy.value = true
  outError.value = ''
  try {
    for (const position of outSet.value.hand) await api.fillPiece(outSet.value.id, position, null)
    takingOut.value = false
    await load()
  } catch (e) {
    outError.value = e.message
    await load()   // some pieces may have been emptied before the failure
  } finally {
    busy.value = false
  }
}
</script>
