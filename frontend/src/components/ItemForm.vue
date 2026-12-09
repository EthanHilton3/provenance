<!-- The fields you fill in by hand, shared by Add and Edit. The category's own fields come from CategoryFields.
     R1: "Price paid" (private, on the item) and beside it "Full price" for the item's shared release (`release`): typed
     while the release has none, read-only once it has ("Full price · $59.99, from the shared catalog"), hidden when
     the item has no release.
     G1: with `from`, the From picker (who gave it: people and groups, as many as gave it); `edit` adds "Who was in it for
     this gift" under a picked group. -->
<template>
  <div class="stack">
    <label class="form-row" :class="{ flagged: flags.name }">
      <span>Name</span>
      <input class="input" :value="draft.name" required maxlength="300" placeholder="e.g. Spirited Away, 4K steelbook"
        @input="patch({ name: $event.target.value })" />
      <span v-if="flags.name" class="flag-note">{{ flags.name }}</span>
      <span v-if="errors.name" class="field-error" role="alert">{{ errors.name }}</span>
    </label>

    <CategoryPicker :model-value="draft.category_id" @update:model-value="patch({ category_id: $event })" />

    <CategoryFields v-if="draft.category_id" :category-id="draft.category_id" :model-value="draft.attributes" :errors="errors"
      :flags="flags" editable @update:model-value="patch({ attributes: $event })" @fields="$emit('fields', $event)" />

    <!-- On every item, whatever the category: columns, not category fields. Open when one is already filled in. -->
    <details class="more" :open="moreOpen" @toggle="moreOpen = $event.target.open">
      <summary><Icon name="chevron-right" :size="18" class="chev" />More details <span class="muted small">franchise, brand, signed by</span></summary>
      <div class="stack more-body">
        <label class="form-row" :class="{ flagged: flags.franchise }">
          <span>Franchise / series</span>
          <input class="input" :value="draft.franchise || ''" maxlength="300" placeholder="e.g. Zelda, Star Wars"
            @input="patch({ franchise: $event.target.value })" />
          <span v-if="errors.franchise" class="field-error" role="alert">{{ errors.franchise }}</span>
        </label>
        <label class="form-row" :class="{ flagged: flags.brand }">
          <span>Brand / maker</span>
          <input class="input" :value="draft.brand || ''" maxlength="300" placeholder="e.g. Nintendo, LEGO, Pyrex"
            @input="patch({ brand: $event.target.value })" />
          <span v-if="errors.brand" class="field-error" role="alert">{{ errors.brand }}</span>
        </label>
        <label class="form-row">
          <span>Signed by</span>
          <input class="input" :value="draft.signed_by || ''" maxlength="300" placeholder="Who signed it, if anyone"
            @input="patch({ signed_by: $event.target.value })" />
          <span v-if="errors.signed_by" class="field-error" role="alert">{{ errors.signed_by }}</span>
        </label>
      </div>
    </details>

    <!-- U3: condition as chips (VISUAL_DIRECTION section 7, the item page's Edit). Tapping the chosen one again clears it. -->
    <div class="form-row">
      <span :id="`${uid}-cond`" class="label">Condition</span>
      <div class="flex flex-wrap gap-2" role="radiogroup" :aria-labelledby="`${uid}-cond`" data-condition-chips>
        <Chip v-for="[v, label] in CONDITIONS" :key="v" mode="single" :selected="draft.condition_grade === v"
              @click="patch({ condition_grade: draft.condition_grade === v ? '' : v })">{{ label }}</Chip>
      </div>
    </div>

    <!-- Three answers, because "not recorded" is real: the AI often can't tell, and a guess must not become a fact. -->
    <div class="form-row">
      <span :id="`${uid}-sealed`" class="label">Sealed?</span>
      <Segmented :model-value="sealedChoice" :labelledby="`${uid}-sealed`" :flagged="!!flags.sealed" :options="SEALED"
        @update:model-value="patch({ sealed: SEALED_VALUE[$event] })" />
      <span v-if="flags.sealed" class="flag-note">{{ flags.sealed }}</span>
    </div>

    <div class="two">
      <label class="form-row">
        <span>Acquired</span>
        <input class="input" type="date" :value="draft.acquired_on || ''" @input="patch({ acquired_on: $event.target.value })" />
      </label>
      <label class="form-row">
        <span>Where from</span>
        <input class="input" :value="draft.source || ''" maxlength="300" placeholder="Gift, eBay, Target…"
          @input="patch({ source: $event.target.value })" />
        <span v-if="errors.source" class="field-error" role="alert">{{ errors.source }}</span>
      </label>
    </div>

    <FromPicker v-if="from" :model-value="draft.givers || []" :edit="edit" :saved="savedGivers" @update:model-value="patch({ givers: $event })" />

    <div class="two">
      <label class="form-row">
        <span class="with-icon"><Icon name="tag" :size="16" class="faint-icon" />Price paid</span>
        <input class="input" :value="draft.price_paid ?? ''" inputmode="decimal" maxlength="14" placeholder="e.g. 39.99"
          :aria-invalid="!!paidError" @input="patch({ price_paid: $event.target.value })" />
        <span class="muted small">Only you see this.</span>
        <span v-if="paidError" class="field-error" role="alert">{{ paidError }}</span>
      </label>
      <div v-if="release && hasFullPrice" class="form-row">
        <span class="with-icon"><Icon name="tag" :size="16" class="faint-icon" />Full price</span>
        <p class="ro">{{ formatMoney(release.msrp, release.msrp_currency) }}, from the shared catalog</p>
      </div>
      <div v-else-if="release" class="form-row">
        <label :for="`${uid}-full`" class="with-icon label"><Icon name="tag" :size="16" class="faint-icon" />Full price</label>
        <div class="money">
          <input :id="`${uid}-full`" class="input" :value="draft.full_price ?? ''" inputmode="decimal" maxlength="14"
            placeholder="e.g. 59.99" :aria-invalid="!!fullError" @input="patch({ full_price: $event.target.value })" />
        </div>
        <span class="muted small">The price new, in US dollars, shared with everyone who has this release.</span>
        <span v-if="fullError" class="field-error" role="alert">{{ fullError }}</span>
      </div>
    </div>

    <label class="form-row">
      <span>Notes</span>
      <textarea class="input" :value="draft.notes || ''" maxlength="5000" @input="patch({ notes: $event.target.value })" />
      <span v-if="errors.notes" class="field-error" role="alert">{{ errors.notes }}</span>
    </label>
  </div>
</template>

<script setup>
import Segmented from './ui/Segmented.vue'
import Chip from './ui/Chip.vue'
import Icon from './ui/Icon.vue'
import { computed, ref } from 'vue'
import { CONDITIONS, MORE_DETAILS } from '../lib/item'
import { amountError, formatMoney, fullAmountError } from '../lib/money'
import CategoryFields from './CategoryFields.vue'
import CategoryPicker from './CategoryPicker.vue'
import FromPicker from './FromPicker.vue'

// errors: the API's validation errors by field name (lib/api.js fieldErrorsOf), shown next to the input.
// flags: values the AI proposed but may have wrong, keyed the same way (lib/intake.js); each shows why.
const props = defineProps({
  draft: { type: Object, required: true },
  errors: { type: Object, default: () => ({}) },
  flags: { type: Object, default: () => ({}) },
  /** R1: the item's shared release ({msrp, msrp_currency}), or null when it has none (no Full price field). */
  release: { type: Object, default: null },
  /** G1: the From picker (the add form, Edit and the review card). */
  from: Boolean,
  /** G1: Edit, so a picked group shows "Who was in it for this gift". */
  edit: Boolean,
  /** G1 review: in Edit, the item's picks as saved (a group ticked again comes back with who was in it then). */
  savedGivers: { type: Array, default: () => [] },
})
const emit = defineEmits(['update:draft', 'fields'])
const uid = `if${Math.random().toString(36).slice(2, 8)}`
const SEALED = [{ value: 'unknown', label: 'Not recorded' }, { value: 'sealed', label: 'Sealed' }, { value: 'opened', label: 'Opened' }]
const SEALED_VALUE = { unknown: null, sealed: true, opened: false }
const sealedChoice = computed(() => (props.draft.sealed === true ? 'sealed' : props.draft.sealed === false ? 'opened' : 'unknown'))
const patch = (changes) => emit('update:draft', { ...props.draft, ...changes })

const hasFullPrice = computed(() => props.release?.msrp !== null && props.release?.msrp !== undefined)
const paidError = computed(() => amountError(props.draft.price_paid) || props.errors.price_paid || '')
const fullError = computed(() => fullAmountError(props.draft.full_price) || props.errors.full_price || '')

const moreOpen = ref(MORE_DETAILS.some((k) => String(props.draft[k] ?? '').trim()))
</script>

<style scoped>
.more { border-top: 1px solid rgb(var(--line) / var(--pv-hairline-a)); border-bottom: 1px solid rgb(var(--line) / var(--pv-hairline-a)); padding: 4px 0; }
.more summary { min-height: 44px; display: flex; align-items: center; gap: 8px; font-weight: 600; cursor: pointer; list-style: none; }
.more summary::-webkit-details-marker { display: none; }
/* the chevron turns when the section opens */
.chev { color: rgb(var(--muted)); transition: transform 0.15s; }
.more[open] .chev { transform: rotate(90deg); }
.more-body { padding: 4px 0 16px; }
.with-icon { display: inline-flex; align-items: center; gap: 6px; }
.faint-icon { color: rgb(var(--faint)); }
.money { display: grid; }
.ro { margin: 0; min-height: 44px; display: flex; align-items: center; color: rgb(var(--muted)); overflow-wrap: anywhere; }
/* Side by side only when there is room: a phone's date picker is wider than half the screen.
   minmax(0, 1fr) lets a column shrink below its content instead of spilling into the next one. */
.two { display: grid; gap: 16px; grid-template-columns: minmax(0, 1fr); }
@media (min-width: 520px) { .two { grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); } }
</style>
