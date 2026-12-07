<template>
  <!-- An address that is nothing (U1): said plainly, with the way home, in place of the silent redirect to Items. -->
  <div class="grid gap-4" data-not-found>
    <h1 class="page-title" data-page-title>Nothing here</h1>
    <p class="page-lede">There is no page at this address. It may have been typed a little wrong, or the thing may have been deleted.</p>
    <div><Button to="/">Go to Collections</Button></div>
  </div>
</template>

<script setup>
import Button from '../components/ui/Button.vue'
</script>
