<template>
  <!-- G1: the From picker (docs/VISUAL_DIRECTION.md section 7 "Items", board 2), on the add form, Edit and the review card.
       The chosen givers as chips (each with a quiet close button); in Edit, under a picked group, "Who was in it for this
       gift" (board 5); a search, "Find or add a person or group"; then Groups (each with who is in it) and People as tick
       rows; New person and New group…; and under them "Pick as many as gave it. Each gets their own thank-you."
       v-model is the picks, as the API takes them: [{person} | {group, people}] (`people` null: everyone in it now). -->
  <div class="form-row" data-from-picker>
    <span :id="`${uid}-h`" class="with-icon label"><Icon name="gift" :size="16" class="faint-icon" />From</span>

    <ul v-if="chips.length" class="m-0 flex list-none flex-wrap gap-2 p-0" aria-label="Who it was from">
      <li v-for="c in chips" :key="c.key" class="giver-chip" data-giver-chip>
        <span class="giver-name"><Icon v-if="c.kind === 'group'" name="group" :size="16" class="shrink-0 text-muted" />{{ c.name }}</span>
        <button type="button" class="giver-remove" :aria-label="`Take out ${c.name}`" :title="`Take out ${c.name}`" data-take-out
                @click="emitPicks(togglePick(picks, c.kind, c.id, saved))"><Icon name="close" :size="16" /></button>
      </li>
    </ul>

    <!-- Edit (board 5): a gift keeps who was in the group when it was saved; change it here for this gift only. -->
    <template v-if="edit">
      <div v-for="p in groupPicks" :key="p.group" class="grid gap-2" data-who-was-in>
        <p class="m-0 text-[13px] font-semibold text-muted">Who was in it for this gift · {{ groupsById[p.group]?.name || 'A group' }}</p>
        <PeopleTicks :people="whoCouldBeIn(p, groupsById[p.group], peopleById).map((m) => ({ id: m.person, name: m.name }))"
                     :model-value="groupPeople(p, groupsById[p.group])" :keep="1" :searchable="false"
                     :label="`Who was in ${groupsById[p.group]?.name || 'the group'} for this gift`"
                     @update:model-value="setGroupPeople(p.group, $event)" />
      </div>
    </template>

    <label class="relative block">
      <span class="sr-only">Find or add a person or group</span>
      <Icon name="search" :size="18" class="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-faint" />
      <input v-model="query" type="search" placeholder="Find or add a person or group" autocomplete="off" enterkeyhint="search"
             class="h-11 w-full rounded-[14px] bg-field pl-10 pr-3 text-[15px] text-text ring-1 ring-inset ring-line/10 placeholder:text-faint focus:outline-none focus:ring-2 focus:ring-accent"
             data-from-search />
    </label>

    <p v-if="people.error || groups.error" class="m-0 text-[13px] text-muted">Your people didn't all load. {{ people.error || groups.error }}</p>

    <div class="lists grid gap-2">
      <template v-if="lists.groups.length">
        <p class="eyebrow m-0">Groups</p>
        <ul class="lit m-0 list-none overflow-hidden rounded-card p-0" aria-label="Groups">
          <li v-for="g in lists.groups" :key="g.id" class="pick-item">
            <!-- A group with no one in it gives nothing: greyed, and it can't be picked (only taken out, if it was). -->
            <label class="pick-row" :class="{ off: emptyGroup(g) && !isPicked(picks, 'group', g.id) }" :data-empty-group="emptyGroup(g) || null">
              <Icon name="group" :size="20" class="shrink-0 text-muted" />
              <span class="min-w-0 flex-1">
                <span class="block break-words text-[15px] font-semibold leading-snug">{{ g.name }}</span>
                <span class="mt-0.5 block break-words text-[13px] leading-snug text-muted">{{ membersLine(g.members) }}</span>
              </span>
              <input type="checkbox" class="sr-only" :checked="isPicked(picks, 'group', g.id)" :disabled="emptyGroup(g) && !isPicked(picks, 'group', g.id)" data-pick-group @change="emitPicks(togglePick(picks, 'group', g.id, saved))" />
              <span class="tick" :class="{ on: isPicked(picks, 'group', g.id) }" aria-hidden="true"><Icon v-if="isPicked(picks, 'group', g.id)" name="check" :size="16" :stroke="2.6" /></span>
            </label>
          </li>
        </ul>
      </template>
      <template v-if="lists.people.length">
        <p class="eyebrow m-0">People</p>
        <ul class="lit m-0 list-none overflow-hidden rounded-card p-0" aria-label="People">
          <li v-for="p in lists.people" :key="p.id" class="pick-item">
            <label class="pick-row">
              <span class="min-w-0 flex-1">
                <span class="block break-words text-[15px] font-semibold leading-snug">{{ p.name }}</span>
                <span v-if="p.relationship" class="mt-0.5 block break-words text-[13px] leading-snug text-muted">{{ p.relationship }}</span>
              </span>
              <input type="checkbox" class="sr-only" :checked="isPicked(picks, 'person', p.id)" data-pick-person @change="emitPicks(togglePick(picks, 'person', p.id, saved))" />
              <span class="tick" :class="{ on: isPicked(picks, 'person', p.id) }" aria-hidden="true"><Icon v-if="isPicked(picks, 'person', p.id)" name="check" :size="16" :stroke="2.6" /></span>
            </label>
          </li>
        </ul>
      </template>
      <p v-if="query.trim() && !lists.groups.length && !lists.people.length" class="m-0 text-[15px] text-muted">No one called “{{ query.trim() }}” yet.</p>
    </div>

    <div class="flex flex-wrap gap-2">
      <Button variant="soft" size="sm" data-new-person @click="startPerson"><Icon name="plus" :size="18" :stroke="2.2" />{{ query.trim() ? `New person “${query.trim()}”` : 'New person' }}</Button>
      <Button variant="soft" size="sm" data-new-group @click="startGroup"><Icon name="plus" :size="18" :stroke="2.2" />New group…</Button>
    </div>
    <p class="m-0 text-[13px] text-muted">Pick as many as gave it. Each gets their own thank-you.</p>

    <Sheet v-model="addingPerson" title="New person" :dismissible="!busy">
      <label class="form-row"><span>Name</span>
        <input v-model="personName" class="field" maxlength="120" data-autofocus autocomplete="off" placeholder="e.g. Aunt Sue" @keydown.enter.prevent="addPerson" /></label>
      <label class="form-row"><span>Relationship <span class="muted">optional</span></span>
        <input v-model="relationship" class="field" maxlength="120" autocomplete="off" placeholder="e.g. Aunt, Friend" /></label>
      <Message v-if="sheetError" tone="stop">{{ sheetError }}</Message>
      <template #footer><Button block :busy="busy" :disabled="!personName.trim()" data-add-person @click="addPerson">Add them</Button></template>
    </Sheet>

    <Sheet v-model="addingGroup" title="New group" :dismissible="!busy" description="People who give together, as one. Each still gets their own thank-you.">
      <label class="form-row"><span>Name</span>
        <input v-model="groupName" class="field" maxlength="60" data-autofocus autocomplete="off" placeholder="e.g. Aunts and Uncles" data-group-name /></label>
      <p class="m-0 text-[15px] font-semibold text-text">Who's in it</p>
      <PeopleTicks v-model="groupMembers" :people="people.list.map((p) => ({ id: p.id, name: p.name, line: p.relationship || '' }))"
                   label="Who's in the group" empty-text="Add the people first, with New person." />
      <Message v-if="sheetError" tone="stop">{{ sheetError }}</Message>
      <template #footer>
        <Button block :busy="busy" :disabled="!groupName.trim() || !groupMembers.length" data-make-group @click="addGroup">
          {{ groupMembers.length ? `Make it · ${plural(groupMembers.length, 'person', 'people')}` : 'Make it' }}
        </Button>
      </template>
    </Sheet>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import Button from './ui/Button.vue'
import Icon from './ui/Icon.vue'
import Message from './ui/Message.vue'
import Sheet from './ui/Sheet.vue'
import PeopleTicks from './PeopleTicks.vue'
import { api } from '../lib/backend'
import { plural } from '../lib/collections'
import {
  emptyGroup, groupPeople, isPicked, membersLine, pickChips, pickerLists, togglePick, whoCouldBeIn,
} from '../lib/givers'
import { groups, loadGroups } from '../lib/groups'
import { loadPeople, people } from '../lib/people'

const props = defineProps({
  modelValue: { type: Array, default: () => [] },
  /** Edit: under a picked group, "Who was in it for this gift". */
  edit: Boolean,
  /** Edit: the item's picks as saved, so a group taken out and ticked again comes back with who was in it then. */
  saved: { type: Array, default: () => [] },
})
const emit = defineEmits(['update:modelValue'])
const uid = `fp${Math.random().toString(36).slice(2, 8)}`

onMounted(() => { loadPeople(); loadGroups() })

const picks = computed(() => props.modelValue || [])
const peopleById = computed(() => Object.fromEntries(people.list.map((p) => [p.id, p])))
const groupsById = computed(() => Object.fromEntries(groups.list.map((g) => [g.id, g])))
const chips = computed(() => pickChips(picks.value, { peopleById: peopleById.value, groupsById: groupsById.value }))
const groupPicks = computed(() => picks.value.filter((p) => p.group))
const query = ref('')
const lists = computed(() => pickerLists(query.value, groups.list, people.list))

const emitPicks = (next) => emit('update:modelValue', next)
const setGroupPeople = (groupId, ids) => emitPicks(picks.value.map((p) => (p.group === groupId ? { group: groupId, people: ids } : p)))

// ---- New person and New group… ----
const busy = ref(false)
const sheetError = ref('')
const addingPerson = ref(false)
const personName = ref('')
const relationship = ref('')
const addingGroup = ref(false)
const groupName = ref('')
const groupMembers = ref([])

function startPerson() {
  personName.value = query.value.trim()
  relationship.value = ''
  sheetError.value = ''
  addingPerson.value = true
}
function startGroup() {
  groupName.value = ''
  groupMembers.value = []
  sheetError.value = ''
  addingGroup.value = true
}

async function addPerson() {
  if (busy.value || !personName.value.trim()) return
  busy.value = true
  sheetError.value = ''
  try {
    const p = await api.createPerson({ name: personName.value.trim(), ...(relationship.value.trim() ? { relationship: relationship.value.trim() } : {}) })
    people.list = [...people.list, p]
    emitPicks(togglePick(picks.value, 'person', p.id))
    query.value = ''
    addingPerson.value = false
  } catch (e) {
    sheetError.value = e.fields?.name || e.message
  } finally {
    busy.value = false
  }
}

async function addGroup() {
  if (busy.value || !groupName.value.trim() || !groupMembers.value.length) return
  busy.value = true
  sheetError.value = ''
  try {
    const g = await api.createGroup(groupName.value.trim(), groupMembers.value)
    await loadGroups({ fresh: true })
    if (!groups.list.some((x) => x.id === g.id)) groups.list = [...groups.list, g]
    emitPicks(togglePick(picks.value, 'group', g.id))
    query.value = ''
    addingGroup.value = false
  } catch (e) {
    sheetError.value = e.fields?.name || e.message
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.with-icon { display: inline-flex; align-items: center; gap: 6px; }
.faint-icon { color: rgb(var(--faint)); }
/* A chosen giver: as the item page's collection chips, the name then a quiet close button. */
.giver-chip { @apply inline-flex max-w-full items-stretch rounded-full bg-chip; }
.giver-name { @apply inline-flex min-h-[44px] min-w-0 items-center gap-1.5 break-words py-1.5 pl-4 pr-1 text-sm font-medium text-text; }
.giver-remove { @apply inline-flex min-h-[44px] w-11 shrink-0 items-center justify-center rounded-r-full border-0 bg-transparent text-muted transition-colors; cursor: pointer; }
.giver-remove:hover { @apply bg-raised text-text; }
.giver-remove:focus-visible { @apply outline-none ring-2 ring-inset ring-accent; }
/* The lists stay in reach: long ones scroll inside the form. */
.lists { max-height: 360px; overflow-y: auto; }
.pick-row { @apply flex min-h-[56px] w-full cursor-pointer items-center gap-3 border-t border-line px-3.5 py-2 text-text transition-colors; }
.pick-item:first-child > .pick-row { @apply border-t-0; }
@media (hover: hover) and (pointer: fine) {
  .pick-row:hover { @apply bg-field; }
}
.pick-row:has(input:focus-visible) { @apply relative z-[1] ring-2 ring-inset ring-accent; }
.tick { @apply flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-on-accent ring-2 ring-inset ring-line/25 transition-colors; }
.tick.on { @apply bg-accent ring-0; }
.pick-row.off { @apply cursor-default opacity-40; }
@media (hover: hover) and (pointer: fine) {
  .pick-row.off:hover { @apply bg-transparent; }
}
</style>
