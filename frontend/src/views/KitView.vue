<template>
  <!-- A development page, not part of the app: every shared component in its states. It is only added to the router when
       running `npm run dev` (router.js), so it is not in the built app. Open /kit; the colours follow the device's scheme
       (light paper or dark ledger). -->
  <main class="page-col">
    <header class="space-y-3">
      <p class="eyebrow">Development only</p>
      <h1 class="page-title">Shared components</h1>
      <p class="page-lede">Buttons, cards, fields and icons, in the scheme your device is set to.</p>
    </header>

    <div class="mt-8 space-y-8">
      <section class="space-y-3" aria-labelledby="k-btn">
        <h2 id="k-btn" class="eyebrow">Buttons</h2>
        <div class="flex flex-wrap items-center gap-2.5">
          <Button>Add item</Button>
          <Button variant="soft">Choose photos</Button>
          <Button variant="quiet">Discard</Button>
          <Button variant="danger">Delete</Button>
          <Button variant="danger-quiet">Delete this card</Button>
          <Button disabled>Disabled</Button>
          <Button busy>Saving…</Button>
          <Button size="sm">Small</Button>
          <Button variant="soft" size="sm"><Icon name="camera" :size="18" />Take photo</Button>
        </div>
        <Button block>Block button</Button>
      </section>

      <section class="space-y-3" aria-labelledby="k-card">
        <h2 id="k-card" class="eyebrow">Cards</h2>
        <Card><p class="m-0 text-sm text-muted">A card: lifted by a faint edge, no border.</p></Card>
        <Card outline="accent"><p class="m-0 text-sm text-muted">The one being edited.</p></Card>
        <Card outline="warn"><p class="m-0 text-sm text-warn-text">A card that needs you.</p></Card>
        <Card lift as="a" href="#k-card" class="block no-underline"><p class="m-0 text-sm text-text">A card you open rises a little under a mouse.</p></Card>
        <div class="card card-pad text-sm text-muted">The old class names, <code>.card .card-pad</code>, look the same.</div>
      </section>

      <section class="space-y-3" aria-labelledby="k-field">
        <h2 id="k-field" class="eyebrow">Fields and labels</h2>
        <Card class="space-y-4">
          <label class="form-row"><span>Name</span><input v-model="name" class="field" placeholder="e.g. Blue enamel pin" /></label>
          <label class="form-row"><span>Condition</span>
            <select class="field"><option>Like new</option><option>Good</option></select></label>
          <label class="form-row"><span>Acquired</span><input class="field" type="date" /></label>
          <label class="form-row"><span>Notes</span><textarea class="field" rows="3" placeholder="Anything about where it came from" /></label>
          <label class="form-row"><span>The old class, <code>.input</code></span><input class="input" placeholder="looks the same" /></label>
          <div class="flagged"><label class="form-row"><span>A value the AI is not sure of</span><input class="input" value="Maybe 1994" /></label></div>
        </Card>
      </section>

      <section class="space-y-3" aria-labelledby="k-tab">
        <h2 id="k-tab" class="eyebrow">Tab icons, resting and active, then with the plus badge</h2>
        <div class="flex flex-wrap gap-4" data-kit="tab-icons">
          <div v-for="n in TAB_NAMES" :key="n" class="flex items-center gap-2">
            <span class="flex h-12 w-12 items-center justify-center rounded-card bg-ground text-muted ring-1 ring-inset ring-line/10"><TabIcon :name="n" :size="30" /></span>
            <span class="flex h-12 w-14 items-center justify-center rounded-full bg-accent/15 text-accent"><TabIcon :name="n" active :size="30" /></span>
          </div>
        </div>
        <div class="flex flex-wrap gap-4" data-kit="badged">
          <span v-for="n in ['items', 'collections']" :key="n" class="flex h-12 w-12 items-center justify-center rounded-card bg-card text-text lit"><TabIcon :name="n" badge :size="30" /></span>
        </div>
      </section>

      <section class="space-y-3" aria-labelledby="k-icons">
        <h2 id="k-icons" class="eyebrow">Icons (24 grid, stroke 1.8)</h2>
        <div class="grid grid-cols-4 gap-2 sm:grid-cols-6" data-kit="icons">
          <div v-for="n in ICON_NAMES" :key="n" class="flex flex-col items-center gap-1.5 rounded-xl bg-chip p-2 text-center text-xs text-muted">
            <span class="text-text"><Icon :name="n" :size="24" /></span>{{ n }}
          </div>
        </div>
        <p class="text-xs text-faint">tag and gift are not drawn in the visual direction yet: placeholders.</p>
      </section>
    </div>
  </main>
</template>

<script setup>
import { ref } from 'vue'
import Button from '../components/ui/Button.vue'
import Card from '../components/ui/Card.vue'
import Icon from '../components/ui/Icon.vue'
import TabIcon from '../components/ui/TabIcon.vue'
import { ICONS } from '../components/ui/icons'

const name = ref('')
const TAB_NAMES = ['collections', 'items', 'sets']
const ICON_NAMES = [...Object.keys(ICONS), 'more']
</script>
