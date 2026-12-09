<template>
  <!-- Edit (VISUAL_DIRECTION sections 5.1, 5.2 and 7, the item page): a pull-up sheet over the item page, a 480 px panel at
       the right on a laptop with the page dimmed and blurred behind it. The add form's fields (ItemForm: title, category,
       its fields, condition as chips, where it came from, who gave it) under the photos, each with Main, Turn and (V4a) Cut out.
       Closing it with changes (a swipe down, Escape, the close button, a tap outside, Cancel) asks first; while saving it
       can't be closed. Saving sends the item's changes with its version (a 409 shows the ConflictPanel here, inside the
       sheet), then each photo's turn, Cut out switch and framing (Adjust, V4b) and the main one, each a small write of its own (lib/itemPage.js photoChanges).
       Deleting a photo asks first and is at once, as before. -->
  <Sheet :model-value="modelValue" title="Edit" variant="panel" :dismissible="!saving" @update:model-value="onSheet">
    <template v-if="draft">
      <section v-if="photos.length" class="grid gap-2" aria-labelledby="edit-photos-h" data-edit-photos>
        <h3 id="edit-photos-h" class="label m-0">Photos</h3>
        <ul class="m-0 flex list-none flex-wrap gap-3 p-0">
          <li v-for="(p, i) in ordered" :key="p.id" class="grid justify-items-center gap-1.5" :data-edit-photo="p.id">
            <Thumb :src="p.url" :turn="pd.turns[p.id] ?? p.turn ?? 0" :name="draft.name || item.name" :size="88" />
            <div class="flex items-center gap-1">
              <span v-if="i === 0" class="main-tag" data-main-tag>Main</span>
              <button v-else type="button" class="mini" :disabled="saving" :aria-label="`Make photo ${i + 1} the main photo`" data-edit-main @click="pd.main = p.id">Main</button>
              <button type="button" class="mini icon" :disabled="saving" :aria-label="`Turn photo ${i + 1} a quarter clockwise`" data-edit-turn
                      @click="pd.turns[p.id] = nextTurn(pd.turns[p.id] ?? p.turn)"><Icon name="turn" :size="18" /></button>
              <button type="button" class="mini icon" :disabled="saving" :aria-label="`Delete photo ${i + 1}`" data-edit-delete
                      @click="photoToDelete = p"><Icon name="trash" :size="18" /></button>
            </div>
            <!-- V4b (section 6.4): Adjust, the photo's zoom and position on tiles and covers; saved with the sheet. -->
            <button type="button" class="mini" :disabled="saving || !p.url" :aria-label="`Adjust photo ${i + 1}`" data-edit-adjust @click="adjusting = p">Adjust</button>
            <!-- V4a (section 6.4): Cut out, for any photo; saved with the sheet. -->
            <div class="flex items-center gap-2" data-edit-cut-out>
              <span :id="`edit-cut-${p.id}`" class="text-[13px] font-semibold text-text">Cut out<span class="sr-only">, photo {{ i + 1 }}</span></span>
              <Switch :model-value="!!pd.cutouts[p.id]" :labelledby="`edit-cut-${p.id}`" :disabled="saving" @update:model-value="(on) => (pd.cutouts[p.id] = on)" />
            </div>
          </li>
        </ul>
        <p class="m-0 text-[13px] text-muted">A turn is kept for every view and tile, and for the AI. The photo itself is never changed, so it can be turned back.</p>
        <p class="m-0 text-[13px] text-muted">Cut out takes the background off, after saving. Turned off, the cutout is kept, so turning it on again is instant.</p>
      </section>

      <ItemForm v-model:draft="draft" :errors="fieldErrors" :release="release" from edit :saved-givers="savedPicks" />

      <ConflictPanel v-if="conflict" :base="base" :current="conflict" :draft="draft" :label-for="(k) => labels[k]"
        :busy="saving" @reload="useTheirs" @overwrite="save(conflict)" />
      <Message v-if="saveError" tone="stop">{{ saveError }}</Message>
    </template>

    <template v-if="draft && !conflict" #footer>
      <div class="grid grid-cols-2 gap-2.5">
        <Button variant="soft" block :disabled="saving" data-edit-cancel @click="onSheet(false)">Cancel</Button>
        <Button block :busy="saving" :disabled="!draft.name.trim() || !draft.category_id || !!priceProblem(draft, release)" data-edit-save @click="save()">
          {{ saving ? 'Saving…' : 'Save' }}
        </Button>
      </div>
    </template>
  </Sheet>

  <!-- Adjust: the sheet over Edit; Done keeps the framing here, and Save writes it with the rest. -->
  <AdjustSheet :model-value="!!adjusting" :photo="adjusting" :name="draft?.name || item.name" :turn="adjusting ? (pd.turns[adjusting.id] ?? adjusting.turn ?? 0) : 0"
               :framings="adjusting ? pd.framings[adjusting.id] : undefined" :cutout-on="adjusting ? !!pd.cutouts[adjusting.id] : false"
               @update:model-value="(v) => { if (!v) adjusting = null }" @done="onAdjusted" />

  <ConfirmSheet v-model="asking" title="Discard your changes?" message="What you changed here isn't saved yet." confirm-label="Discard"
                cancel-label="Keep editing" danger @confirm="discard" />

  <ConfirmSheet :model-value="!!photoToDelete" title="Delete this photo?" confirm-label="Delete" :busy="deletingPhoto" :error="deleteError"
    :return-focus="photoFocusTarget" @cancel="photoToDelete = null; deleteError = ''" @confirm="removePhoto"
    danger message="It can't be brought back." />
</template>

<script setup>
import { computed, nextTick, reactive, ref, watch } from 'vue'
import Button from '../ui/Button.vue'
import ConfirmSheet from '../ui/ConfirmSheet.vue'
import AdjustSheet from './AdjustSheet.vue'
import Icon from '../ui/Icon.vue'
import Message from '../ui/Message.vue'
import Sheet from '../ui/Sheet.vue'
import Switch from '../ui/Switch.vue'
import Thumb from '../ui/Thumb.vue'
import ConflictPanel from '../ConflictPanel.vue'
import ItemForm from '../ItemForm.vue'
import { ConflictError } from '../../lib/api'
import { api } from '../../lib/backend'
import { categoryFields, cleanDraft } from '../../lib/categories'
import { picksFromGivers } from '../../lib/givers'
import { loadGroups } from '../../lib/groups'
import { asksBeforeClosing, draftOrder, photoChanges, photoDraft, photoSaveSays, savePhotoChanges } from '../../lib/itemPage'
import { loadPeople } from '../../lib/people'
import { buildPatch, draftFrom, keepNames } from '../../lib/item'
import { fullPriceNote, priceProblem } from '../../lib/money'
import { nextTurn } from '../../lib/turn'

const props = defineProps({
  modelValue: Boolean,
  /** The item as the page shows it. */
  item: { type: Object, required: true },
  /** Its shared release ({id, msrp, msrp_currency}) or null. */
  release: { type: Object, default: null },
  /** Its photos ({id, url, turn}), the main one first. */
  photos: { type: Array, default: () => [] },
})
// saved: {item, fullPrice} after the item's row changed; photos-changed: read the photos again; notice: a line for the page.
const emit = defineEmits(['update:modelValue', 'saved', 'photos-changed', 'notice', 'not-found'])

// ---- Editing, with optimistic locking: `base` is the item as loaded, and its version goes with the save.
const base = ref(null)
const draft = ref(null)
const pd = reactive({ main: null, turns: {}, cutouts: {}, framings: {} })
const saving = ref(false)
const saveError = ref('')
const fieldErrors = ref({})
const conflict = ref(null) // the current row after a 409
const savedPicks = computed(() => picksFromGivers(base.value?.givers))
const ordered = computed(() => draftOrder(props.photos, pd))

// Field labels for the conflict panel, from every category this item has been in during the edit.
const labels = ref({})
function learnLabels(fields) {
  for (const f of fields) labels.value[f.key] = f.label
}
const learnCategory = (id) => categoryFields(id).then(learnLabels).catch(() => {})

function start() {
  base.value = props.item
  draft.value = draftFrom(props.item)
  Object.assign(pd, photoDraft(props.photos))
  conflict.value = null
  saveError.value = ''
  fieldErrors.value = {}
  learnCategory(props.item.category_id)
}
watch(() => props.modelValue, (open) => { if (open) start() }, { immediate: true })
watch(() => draft.value?.category_id, (id) => { if (id) learnCategory(id) })

// ---- Closing asks first when something would be lost.
const asking = ref(false)
function onSheet(open) {
  if (open) return
  if (asksBeforeClosing({ base: base.value, draft: draft.value, photos: props.photos, photoDraft: pd, saving: saving.value })) {
    asking.value = true
    return
  }
  finish()
}
function discard() {
  asking.value = false
  finish()
}
function finish() {
  emit('update:modelValue', false)
  conflict.value = null
}

/** Saves the draft. With `onto` (the current row after a 409) only your changed fields go, on their version. */
async function save(onto) {
  saveError.value = ''
  fieldErrors.value = {}
  // R1 review: a price that can't be saved holds the save (its field says why), so nothing is dropped silently.
  if (priceProblem(draft.value, props.release)) {
    saveError.value = 'Some details need fixing. See the messages next to the fields.'
    return
  }
  const patch = buildPatch(base.value, await cleanDraft(draft.value), onto || base.value)
  // After a 409 the item is the conflict's row (G1 review: it carries the givers now), so a save that doesn't send
  // givers shows theirs, not the ones this page loaded.
  const shown = onto ? keepNames(onto, props.item) : props.item
  const notes = []
  let itemSaved = false
  saving.value = true
  try {
    if (patch) {
      const { full_price: fp, ...row } = await api.updateItem(props.item.id, patch)
      const saved = keepNames(row, shown) // the save's row has no occasion name (nor givers, unless it sent them)
      emit('saved', { item: saved, fullPrice: fp })
      base.value = saved          // saved: a second Save (after a photo failed) sends only what is left
      draft.value = draftFrom(saved)
      itemSaved = true
      notes.push(fullPriceNote(fp))
    } else if (onto) {
      emit('saved', { item: shown, fullPrice: null })
      base.value = shown
      draft.value = draftFrom(shown)
    }
    conflict.value = null
    const { gone } = await savePhotos()
    emit('notice', ['Saved.', photoSaveSays({ gone }), ...notes].filter(Boolean).join(' '))
    finish()
  } catch (e) {
    if (e instanceof ConflictError) {
      // Someone saved after we loaded (or, on "save on top", saved again in between): show what they changed.
      // `base` stays the row you loaded, so "your changes" never include fields only they touched.
      conflict.value = e.current
      learnCategory(e.current.category_id)
      // The panel sits under a long form: bring it on screen, or on a phone the Save tap looks like it did nothing.
      await nextTick()
      document.querySelector('.conflict')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    } else if (e.photos) {
      // Review: a photo write failed after the item's fields (if any) were saved: say what is saved, keep the rest here.
      saveError.value = photoSaveSays({ error: e, itemSaved })
      if (itemSaved) emit('notice', ['The details are saved.', ...notes].filter(Boolean).join(' '))
    } else if (e.status === 404) {
      emit('not-found')
      finish()
    } else {
      saveError.value = e.message
      fieldErrors.value = e.fields || {}
      // G1 review: givers refused (someone was deleted or merged, or a group emptied, elsewhere). Nothing was saved, so
      // the page keeps its version; the picker's lists are read again so the next pick is from who is there now.
      if (e.status === 422 && e.body?.detail?.reason) { loadPeople({ fresh: true }); loadGroups({ fresh: true }) }
    }
  } finally {
    saving.value = false
  }
}

/** The photos' turns, then the main one: each its own small write (no version: the last turn chosen is the one wanted).
 *  A photo deleted elsewhere is skipped (counted in `gone`); any other failure is marked as the photos' and thrown. */
async function savePhotos() {
  const changes = photoChanges(props.photos, pd)
  if (!changes.main && !changes.turns.length && !changes.cutouts.length && !changes.framings.length) return { gone: 0 }
  try {
    return await savePhotoChanges(changes, api)
  } catch (e) {
    if (e && typeof e === 'object') e.photos = true
    throw e
  } finally {
    emit('photos-changed') // whatever was saved shows; what wasn't stays in the sheet to save again
  }
}

function useTheirs() {
  emit('saved', { item: keepNames(conflict.value, props.item), fullPrice: null })
  emit('notice', 'Showing the latest saved version. Your edits were discarded.')
  finish()
}

// ---- Adjust (V4b): a photo's framing, kept in the sheet and saved with it.
const adjusting = ref(null)
function onAdjusted({ id, framings }) {
  if (id) pd.framings[id] = framings
}

// ---- Deleting a photo (asks first; at once, as the old viewer's Delete did).
const photoToDelete = ref(null)
// The deleted photo's own buttons are gone when its confirm closes: focus goes to the first photo's Turn, else Save.
const photoFocusTarget = () => document.querySelector('[data-edit-photos] [data-edit-turn]') || document.querySelector('[data-edit-save]')
const deletingPhoto = ref(false)
const deleteError = ref('')
async function removePhoto() {
  deletingPhoto.value = true
  deleteError.value = ''
  try {
    await api.deletePhoto(photoToDelete.value.id)
    delete pd.turns[photoToDelete.value.id]
    delete pd.cutouts[photoToDelete.value.id]
    delete pd.framings[photoToDelete.value.id]
    if (pd.main === photoToDelete.value.id) pd.main = null
    photoToDelete.value = null
    emit('photos-changed')
  } catch (e) {
    deleteError.value = e.message
  } finally {
    deletingPhoto.value = false
  }
}

// Review: closed from outside (the page opened another item), its own confirms go too.
watch(() => props.modelValue, (open) => {
  if (open) return
  asking.value = false
  adjusting.value = null
  if (!deletingPhoto.value) { photoToDelete.value = null; deleteError.value = '' }
})
</script>

<style scoped>
.main-tag {
  display: inline-flex; min-height: 44px; align-items: center; border-radius: 999px; padding: 0 12px; font-size: 13px; font-weight: 600;
  background: rgb(var(--accent) / 0.15); color: rgb(var(--accent));
}
.mini {
  display: inline-flex; min-height: 44px; min-width: 44px; align-items: center; justify-content: center; border: 0; border-radius: 999px;
  padding: 0 12px; background: rgb(var(--chip)); color: rgb(var(--text)); font-size: 13px; font-weight: 600; cursor: pointer;
}
.mini.icon { padding: 0; width: 44px; }
.mini:hover { background: rgb(var(--raised)); }
.mini:disabled { opacity: 0.5; cursor: default; }
.mini:focus-visible { outline: 2px solid rgb(var(--accent)); outline-offset: 2px; }
</style>
