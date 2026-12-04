<template>
  <!-- TMDB's terms ask for its notice and one of its approved logos, unmodified, less prominent than the app's own name
       (public/tmdb.svg is their "blue short" logo as published). The About page and the front page both show it. -->
  <div class="grid gap-2" data-tmdb-credit>
    <a href="https://www.themoviedb.org" target="_blank" rel="noopener noreferrer" class="inline-flex min-h-11 items-center self-start sm:min-h-0">
      <img src="/tmdb.svg" alt="TMDB" class="h-3 w-auto" />
    </a>
    <p class="m-0 text-[13px] leading-normal text-muted">Film and TV data come from TMDB. This product uses TMDB and the TMDB APIs but is not endorsed,
      certified, or otherwise approved by TMDB.</p>
  </div>
</template>
