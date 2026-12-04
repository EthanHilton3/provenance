<!--
  About and credits. TMDB's terms ask for its notice and one of its approved logos, unmodified, in an About or
  Credits section, less prominent than the app's own name (public/tmdb.svg is their "blue short" logo as published).
-->
<template>
  <div class="stack">
    <div class="row">
      <RouterLink to="/" class="btn btn-quiet btn-sm back" aria-label="Back to my things"><Icon name="chevron-left" :size="18" />Back</RouterLink>
    </div>
    <h1 class="page-title">About Provenance</h1>
    <p>Provenance catalogs the things you own, down to the edition. Your items, photos and notes are private.
      Works and releases are a shared catalog that everyone's scans and confirmations build up.</p>

    <section class="card card-pad stack">
      <h2>Credits</h2>
      <TmdbCredit />
      <p class="small">Book data come from <a href="https://openlibrary.org" target="_blank" rel="noopener noreferrer">Open Library</a>, the Internet Archive's open catalog.</p>
      <p class="small">Barcode lookups use <a href="https://www.upcitemdb.com" target="_blank" rel="noopener noreferrer">UPCitemdb</a>.</p>
    </section>
  </div>
</template>

<script setup>
import Icon from '../components/ui/Icon.vue'
import TmdbCredit from '../components/TmdbCredit.vue'
</script>

<style scoped>
.back { margin-left: -18px; }
</style>
