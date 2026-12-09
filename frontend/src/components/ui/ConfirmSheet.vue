<template>
  <!-- A question that needs a yes or a no, as a pull-up sheet in thumb reach (a centred dialog on a laptop). The yes comes
       first and the safe choice is the second, quieter button. A delete or a discard passes `danger` (the warm button), and
       then focus starts on Cancel, so a stray Enter can't delete anything; `startOnCancel` does the same without the warm
       button (marking a thank-you sent, CK2). While `busy` the sheet can't be walked away from.
       The parent closes it when the work is done (v-model), because only the parent knows whether it worked; a failure goes
       in `error`, shown in the body (not announced a second time: the sheet is already an alert dialog). Escape, a tap
       outside and a swipe are a cancel. -->
  <Sheet :model-value="modelValue" :title="title" :description="message" role="alertdialog" :show-close="false"
         :dismissible="!busy" :return-focus="returnFocus" @update:model-value="onUpdate">
    <slot />
    <Message v-if="error" tone="stop" live="none">{{ error }}</Message>
    <label v-if="dontAsk !== undefined" class="flex min-h-11 items-center gap-2.5 text-[15px] text-text">
      <input type="checkbox" class="h-5 w-5 accent-accent" :checked="dontAsk" @change="emit('update:dontAsk', $event.target.checked)" />
      Don't ask again
    </label>
    <template #footer>
      <div class="flex flex-col gap-2.5">
        <Button :variant="danger ? 'danger' : 'primary'" block :busy="busy" :data-autofocus="onCancel ? undefined : ''" @click="emit('confirm')">{{ confirmLabel }}</Button>
        <Button variant="soft" block :disabled="busy" :data-autofocus="onCancel ? '' : undefined" data-cancel @click="cancel">{{ cancelLabel }}</Button>
      </div>
    </template>
  </Sheet>
</template>

<script setup>
import { computed } from 'vue'
import Button from './Button.vue'
import Message from './Message.vue'
import Sheet from './Sheet.vue'

const props = defineProps({
  modelValue: Boolean,
  title: { type: String, required: true },
  /** The one line that says what happens ("The photo is deleted and nothing is saved."). */
  message: { type: String, default: '' },
  confirmLabel: { type: String, required: true },
  cancelLabel: { type: String, default: 'Cancel' },
  danger: Boolean,
  /** Focus starts on Cancel, as for `danger`, with the plain primary button. */
  startOnCancel: Boolean,
  busy: Boolean,
  /** Where focus goes after, when what opened it is going away (see Sheet). */
  returnFocus: { type: Function, default: undefined },
  /** What went wrong, shown in the body as a stop message. */
  error: { type: String, default: '' },
  /** Pass a boolean (v-model:dont-ask) to offer "Don't ask again"; leave it out for no checkbox. */
  dontAsk: { type: Boolean, default: undefined },
})
const emit = defineEmits(['update:modelValue', 'update:dontAsk', 'confirm', 'cancel'])
const onCancel = computed(() => props.danger || props.startOnCancel)

function cancel() {
  if (props.busy) return
  emit('update:modelValue', false)
  emit('cancel')
}
/** Escape, a tap outside and a swipe all come here as "close": they are a cancel. */
function onUpdate(open) {
  if (!open) cancel()
  else emit('update:modelValue', true)
}
</script>
