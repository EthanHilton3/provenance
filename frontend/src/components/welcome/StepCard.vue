<template>
  <!-- Step 2's picture: the review card of a box set, its films ticked, Edit and Save. Decoration: the buttons are not
       real, so nothing here can be pressed or reached by Tab. -->
  <div class="card card-pad grid gap-3" aria-hidden="true" data-step-picture="card">
    <div class="flex items-center gap-3">
      <div class="h-[60px] w-12 shrink-0 rounded-lg bg-gradient-to-br from-flag-line to-mark-body"></div>
      <div class="min-w-0">
        <p class="m-0 text-[15px] font-semibold leading-snug">{{ CARD.title }}</p>
        <p class="m-0 mt-0.5 text-[13px] text-muted">{{ CARD.meta }}</p>
      </div>
    </div>
    <ul class="m-0 grid list-none gap-2 rounded-xl bg-field p-0 px-3 py-2.5">
      <li v-for="film in CARD.films" :key="film" class="flex items-center gap-2.5 text-[13px]">
        <span class="flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-[5px] bg-accent text-on-accent"><Icon name="check" :size="12" :stroke="3" /></span>
        {{ film }}
      </li>
    </ul>
    <div class="flex gap-2">
      <span class="flex min-h-11 flex-1 items-center justify-center rounded-xl bg-chip text-sm font-semibold">{{ CARD.edit }}</span>
      <span class="flex min-h-11 flex-[2] items-center justify-center rounded-xl bg-accent text-[15px] font-semibold text-on-accent">{{ CARD.save }}</span>
    </div>
  </div>
</template>

<script setup>
import Icon from '../ui/Icon.vue'
import { CARD } from '../../lib/frontDoor'
</script>
