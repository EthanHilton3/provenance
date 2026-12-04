<template>
  <!-- The front page (docs/VISUAL_DIRECTION.md section 7, "The front door"; canvas board "Q6, take 3"): what a signed-out
       visitor sees. Continuity's WelcomeView in order: a top bar that stays put, the hero, How it works in three steps with
       a picture each, the three tabs, Private by default, and a closing Log in with the credits. The same content on a
       phone and a laptop; from 1024 px the layout widens (words left, the big jar right; the steps and tabs in threes).
       Everything on it is fixed sample data (lib/frontDoor.js) and it calls no server. Log in is the one green button. -->
  <div class="flex min-h-dvh flex-col bg-ground text-text" data-front-page>
    <header class="sticky top-0 z-10 border-b border-line bg-ground/90 backdrop-blur" style="padding-top: env(safe-area-inset-top, 0px)" data-top-bar>
      <div class="wrap flex min-h-16 items-center justify-between gap-4 lg:min-h-[72px]">
        <Wordmark to="/welcome" label="Provenance, the front page" />
        <Button to="/login" size="sm" data-log-in="top">Log in</Button>
      </div>
    </header>

    <main class="flex flex-1 flex-col">
      <section class="hero" aria-labelledby="hero-h" data-section="hero">
        <div class="wrap flex flex-col items-center gap-4 pb-11 pt-10 text-center lg:flex-row lg:gap-14 lg:pb-20 lg:pt-[72px] lg:text-left">
          <div class="flex w-full min-w-0 flex-col items-center gap-4 lg:order-1 lg:flex-1 lg:items-start lg:gap-5">
            <p class="eyebrow m-0 mt-1 !text-accent lg:mt-0">{{ HERO.eyebrow }}</p>
            <h1 id="hero-h" class="m-0 font-display text-[42px] font-semibold leading-[1.02] tracking-[-0.01em] lg:text-[56px] xl:text-[64px] lg:leading-none">{{ HERO.headline }}</h1>
            <p class="m-0 max-w-[520px] text-[17px] leading-normal text-muted lg:text-[19px] lg:leading-[1.55]">{{ HERO.line }}</p>
            <Button to="/login" class="main-cta mt-2.5 w-full lg:mt-2 lg:w-auto lg:px-8" data-log-in="hero">Log in</Button>
          </div>
          <!-- One jar: above the headline on a phone (it comes first in the column), right of the words on a laptop. -->
          <div class="jar order-first flex justify-center lg:order-2 lg:w-[420px] lg:flex-none" aria-hidden="true">
            <BellJar :size="128" class="h-32 w-32 lg:h-[300px] lg:w-[300px]" />
          </div>
        </div>
      </section>

      <section id="how" class="wrap flex flex-col gap-7 pb-10 pt-2 lg:gap-8 lg:pb-[72px] lg:pt-6" aria-labelledby="how-h" data-section="how">
        <div>
          <p class="eyebrow m-0 mb-1.5 lg:mb-2">{{ HOW.eyebrow }}</p>
          <h2 id="how-h" class="m-0 font-display text-[28px] font-semibold leading-[1.15] lg:text-[38px]">{{ HOW.headline }}</h2>
        </div>
        <ol class="m-0 grid list-none grid-cols-1 gap-7 p-0 lg:grid-cols-3 lg:items-start lg:gap-6">
          <li v-for="(step, i) in STEPS" :key="step.n" class="flex min-w-0 flex-col gap-3" data-step>
            <div class="flex items-center gap-2.5">
              <span class="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-accent/15 text-[13px] font-bold text-accent" aria-hidden="true">{{ step.n }}</span>
              <h3 class="m-0 text-[17px] font-semibold">{{ step.title }}</h3>
            </div>
            <p class="m-0 text-[15px] leading-normal text-muted">{{ step.text }}</p>
            <StepScan v-if="i === 0" />
            <StepCard v-else-if="i === 1" />
            <StepAddsUp v-else />
          </li>
        </ol>
      </section>

      <section class="wrap pb-10 lg:pb-10" aria-labelledby="tabs-h" data-section="tabs">
        <h2 id="tabs-h" class="sr-only">What's inside</h2>
        <ul class="m-0 grid list-none grid-cols-1 gap-3 p-0 lg:grid-cols-3 lg:gap-6">
          <li v-for="tab in TABS" :key="tab.name" class="card flex items-start gap-3.5 p-4 lg:p-[18px]" data-tab-card>
            <span class="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-accent/[.12] text-accent"><TabIcon :name="tab.icon" :size="24" /></span>
            <div class="min-w-0">
              <h3 class="m-0 text-base font-semibold">{{ tab.name }}</h3>
              <p class="m-0 mt-1 text-sm leading-normal text-muted">{{ tab.text }}</p>
            </div>
          </li>
        </ul>
      </section>

      <section class="wrap pb-10 lg:pb-16" aria-label="Privacy" data-section="private">
        <div class="flex items-start gap-3 rounded-card bg-good/[.07] p-4 shadow-[inset_0_0_0_1px_rgb(var(--good)/0.18)] lg:items-center lg:gap-3.5 lg:px-6 lg:py-5">
          <Icon name="lock" :size="22" :stroke="1.9" class="mt-px shrink-0 text-good lg:mt-0" />
          <p class="m-0 text-sm leading-normal text-text/85 lg:text-[15px]"><strong class="font-semibold text-text">{{ PRIVATE.lead }}</strong> {{ PRIVATE.text }}</p>
        </div>
      </section>
    </main>

    <footer class="border-t border-line pt-9 lg:pt-14" style="padding-bottom: calc(1.75rem + env(safe-area-inset-bottom, 0px))" data-section="closing">
      <div class="wrap flex flex-col items-center gap-5 text-center lg:gap-[22px]">
        <p class="m-0 font-display text-[26px] font-semibold lg:text-[32px]">{{ CLOSING }}</p>
        <Button to="/login" class="main-cta w-full lg:w-auto lg:px-8" data-log-in="bottom">Log in</Button>
        <div class="flex max-w-[460px] flex-col items-center gap-2 text-center" data-credits>
          <TmdbCredit class="justify-items-center" />
          <p v-for="c in CREDITS" :key="c.name" class="m-0 text-[13px] leading-normal text-muted">{{ c.lead }}
            <a :href="c.href" target="_blank" rel="noopener noreferrer" class="text-accent underline">{{ c.name }}</a>.</p>
        </div>
      </div>
    </footer>
  </div>
</template>

<script setup>
import BellJar from '../components/ui/BellJar.vue'
import Button from '../components/ui/Button.vue'
import Icon from '../components/ui/Icon.vue'
import TabIcon from '../components/ui/TabIcon.vue'
import TmdbCredit from '../components/TmdbCredit.vue'
import Wordmark from '../components/Wordmark.vue'
import StepAddsUp from '../components/welcome/StepAddsUp.vue'
import StepCard from '../components/welcome/StepCard.vue'
import StepScan from '../components/welcome/StepScan.vue'
import { CLOSING, CREDITS, HERO, HOW, PRIVATE, STEPS, TABS } from '../lib/frontDoor'
</script>

<style scoped>
/* The page's column: the phone layout centred up to 1023 px, 1160 px from 1024. The sides keep clear of a sideways phone's notch. */
.wrap {
  width: 100%; max-width: 36rem; margin-inline: auto;
  padding-left: max(1.25rem, env(safe-area-inset-left, 0px)); padding-right: max(1.25rem, env(safe-area-inset-right, 0px));
}
@media (min-width: 1024px) { .wrap { max-width: 1160px; padding-left: 2rem; padding-right: 2rem; } }
/* A soft accent glow: behind the jar at the top on a phone, around it on a laptop. */
.hero { background: radial-gradient(circle at 50% 20%, rgb(var(--accent) / 0.16) 0%, rgb(var(--ground) / 0) 55%); }
/* On a laptop the glow follows the jar (it sits in a centred column, so a spot measured on the whole page would miss it). */
.jar { position: relative; }
.jar > svg { position: relative; }
@media (min-width: 1024px) {
  .hero { background: none; }
  .jar::before { content: ''; position: absolute; inset: -35% -30%; pointer-events: none; background: radial-gradient(closest-side, rgb(var(--accent) / 0.2), rgb(var(--ground) / 0)); }
}
.main-cta { min-height: 52px; border-radius: 14px; font-size: 16px; box-shadow: var(--pv-btn-glint), 0 8px 24px rgb(var(--accent) / 0.22); }
</style>
