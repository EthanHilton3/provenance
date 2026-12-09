<template>
  <!-- A development page, not part of the app: every shared component in its states. It is only added to the router when
       running `npm run dev` (router.js), so it is not in the built app. Open /kit; the colours follow the device's scheme
       (light paper or dark ledger). -->
  <div>
    <header class="space-y-3">
      <p class="eyebrow">Development only</p>
      <h1 class="page-title">Shared components</h1>
      <p class="page-lede">Buttons, cards, fields, messages, chips, segmented controls, switches, skeletons, progress bars, thumbnails, rows, menus, sheets and icons, in the scheme your device is set to.</p>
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

      <section class="space-y-3" aria-labelledby="k-msg">
        <h2 id="k-msg" class="eyebrow">Messages (an icon and words for every tone; stop is an alert)</h2>
        <Message tone="info">Barcode 0 12345 67890 5 is saved with this item.</Message>
        <Message tone="warn">The AI sees 3 things in this photo. Saving makes one item; for a shelf, use "Many items".</Message>
        <Message tone="stop">Could not save: the name is too long (300 characters at most).</Message>
        <Message tone="good" live="status">Saved.</Message>
        <Message tone="info" icon="copy">This looks like a release that is already in the shared catalog.</Message>
        <Message tone="stop" icon="wifi-off">
          No connection. Check your network, then try again.
          <template #action><Button variant="quiet" size="sm">Try again</Button></template>
        </Message>
      </section>

      <section class="space-y-3" aria-labelledby="k-status">
        <h2 id="k-status" class="eyebrow">Status chips</h2>
        <div class="flex flex-wrap items-center gap-2">
          <StatusChip tone="good">Saved</StatusChip>
          <StatusChip tone="warn">Needs a look</StatusChip>
          <StatusChip tone="neutral">Many items</StatusChip>
          <StatusChip tone="accent">Best match</StatusChip>
          <StatusChip tone="neutral" icon="clock">Waiting</StatusChip>
        </div>
      </section>

      <section class="space-y-3" aria-labelledby="k-chip">
        <h2 id="k-chip" class="eyebrow">Chips (single is a radio, multi is pressed)</h2>
        <span id="k-chip-single" class="form-row"><span>One of a few</span></span>
        <div class="flex flex-wrap gap-2" role="radiogroup" aria-labelledby="k-chip-single">
          <Chip v-for="o in ['Sealed', 'Opened', 'Not sure']" :key="o" mode="single" :selected="chipOne === o" @click="chipOne = o">{{ o }}</Chip>
        </div>
        <div class="flex flex-wrap gap-2" role="group" aria-label="Any of these">
          <Chip v-for="o in ['Gift', 'Birthday', 'Holiday']" :key="o" mode="multi" :selected="chipMany.includes(o)" @click="toggleChip(o)">{{ o }}</Chip>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          <Chip mode="add"><Icon name="plus" :size="14" />Rating</Chip>
          <Chip mode="action">Add this name</Chip>
          <Chip mode="action" dashed>Saved group</Chip>
          <Chip mode="action" tone="accent" compact>Compact</Chip>
          <Chip mode="static">Static label</Chip>
          <Chip mode="single" selected dashed>Dashed, chosen</Chip>
        </div>
      </section>

      <section class="space-y-3" aria-labelledby="k-seg">
        <h2 id="k-seg" class="eyebrow">Segmented (arrow keys move and choose)</h2>
        <Segmented v-model="segTab" label="Sign in or create an account" :options="[{ value: 'in', label: 'Sign in' }, { value: 'up', label: 'Create account' }]" />
        <Segmented v-model="segSealed" label="Sealed" :options="[{ value: 'unknown', label: 'Not recorded' }, { value: 'sealed', label: 'Sealed' }, { value: 'opened', label: 'Opened' }]" />
        <Segmented v-model="segSealed" label="Sealed, the AI is not sure" flagged :options="[{ value: 'unknown', label: 'Not recorded' }, { value: 'sealed', label: 'Sealed' }, { value: 'opened', label: 'Opened' }]" />
        <div><Segmented v-model="segPill" look="pill" label="Show" :options="[{ value: 'week', label: 'Week' }, { value: 'month', label: 'Month' }, { value: 'year', label: 'Year' }]" /></div>
        <Segmented model-value="in" disabled label="Disabled" :options="[{ value: 'in', label: 'Sign in' }, { value: 'up', label: 'Create account' }]" />
      </section>

      <section class="space-y-3" aria-labelledby="k-steppers">
        <h2 id="k-steppers" class="eyebrow">Steppers from Any and the two-handle range (Sets' Filter and sort, S15a)</h2>
        <Stepper v-model="kitHave" label="Have at least" :min="1" :max="13" />
        <Stepper v-model="kitNeed" label="Still need at most" :min="0" :max="13" />
        <RangeSlider v-model="kitDone" label="Done" />
      </section>

      <section class="space-y-3" aria-labelledby="k-switch">
        <h2 id="k-switch" class="eyebrow">Switch</h2>
        <div class="flex items-center justify-between gap-3">
          <span id="k-sw-1" class="text-sm font-semibold">Remember my last category</span>
          <Switch v-model="swOn" labelledby="k-sw-1" />
        </div>
        <div class="flex items-center justify-between gap-3">
          <span id="k-sw-2" class="text-sm font-semibold text-muted">Off</span>
          <Switch :model-value="false" labelledby="k-sw-2" />
        </div>
        <div class="flex items-center justify-between gap-3">
          <span id="k-sw-3" class="text-sm font-semibold text-muted">Disabled</span>
          <Switch :model-value="true" disabled labelledby="k-sw-3" />
        </div>
      </section>

      <section class="space-y-3" aria-labelledby="k-skel">
        <h2 id="k-skel" class="eyebrow">Skeleton (the shimmer stops under reduced motion)</h2>
        <Skeleton variant="line" :count="3" label="Loading text" />
        <Skeleton variant="thumb-row" :count="3" label="Loading your items" />
        <Skeleton variant="block" height="h-32" label="Loading a photo" />
        <Skeleton variant="card" label="Loading a card" />
        <Skeleton variant="circle" label="Loading a person" />
      </section>

      <section class="space-y-3" aria-labelledby="k-bar">
        <h2 id="k-bar" class="eyebrow">Progress bar (the fill runs once on mount; reduced motion shows the value)</h2>
        <ProgressBar :value="barValue" label="Upload" :value-text="`${barValue}%`" />
        <ProgressBar :value="100" label="Finished" glow value-text="done" />
        <ProgressBar :value="40" label="Set aside" tone="muted" value-text="40%" />
        <div class="flex gap-2.5"><Button variant="soft" size="sm" @click="barValue = Math.min(100, barValue + 20)">More</Button><Button variant="soft" size="sm" @click="barValue = 0">Reset</Button></div>
      </section>

      <section class="space-y-3" aria-labelledby="k-thumb">
        <h2 id="k-thumb" class="eyebrow">Thumbnails (58 px, radius 10; the tint and the name when there is no photo)</h2>
        <div class="flex flex-wrap items-end gap-3">
          <Thumb v-for="n in THUMB_NAMES" :key="n" :name="n" />
          <Thumb name="Broken link" src="/no-such-photo.jpg" />
          <Thumb name="Four to three" :size="96" ratio="4:3" />
          <Thumb name="Small" :size="30" />
        </div>
        <div class="flex flex-wrap items-end gap-3">
          <Thumb v-for="n in THUMB_NAMES_MORE" :key="n" :name="n" />
        </div>
        <div class="flex flex-wrap items-end gap-3">
          <div id="k-thumb-fill" class="relative aspect-[4/5] w-28 rounded-card"><Thumb fill name="Fills its box" /></div>
        </div>
        <!-- V4c (section 6.4, "Thumbnails"): a thing with a cutout shows it, framed, over its tint at 20%, as its tile does. The jar
             stands in for a cutout (its background is clear). -->
        <p class="m-0 text-[13px] text-muted">With a cutout: the default (8% in from every side), zoomed and moved, a broken cutout falling back to the photo, and 30 px as in a folded group's peek.</p>
        <div class="flex flex-wrap items-end gap-3" data-kit-thumb-cutouts>
          <Thumb name="Trigun" src="/favicon.svg" cutout="/favicon.svg" />
          <Thumb name="Akira" src="/favicon.svg" cutout="/favicon.svg" :cutout-framing="{ zoom: 1.6, x: 0, y: 0.15 }" />
          <Thumb name="Dune" src="/favicon.svg" cutout="/no-such-cutout.webp" />
          <Thumb name="Totoro" src="/favicon.svg" cutout="/favicon.svg" :size="30" />
        </div>
      </section>

      <section class="space-y-3" aria-labelledby="k-tiles">
        <h2 id="k-tiles" class="eyebrow">Tiles (4:5, radius 16): photo, no photo, collection mosaic, set with its bar, missing piece; 2 columns, 5 from 1024 px</h2>
        <TileGrid label="Tile variants">
          <li><Tile name="A photo fills it" meta="Toys · Boxed" tag="Limited" src="/favicon.svg" to="/kit" /></li>
          <li><Tile name="A cutout, framed" meta="Toys · Sealed" src="/favicon.svg" cutout="/favicon.svg" to="/kit" /></li>
          <li><Tile name="Trigun Stampede, the complete collector's edition with every disc" meta="No photo yet" /></li>
          <li><Tile name="Anime and manga" :meta="collectionMeta({ subcollections: 2, things: 9 })" :mosaic="KIT_MOSAIC" grid to="/kit" /></li>
          <li><Tile name="Mainline Zelda" :meta="setMeta(8, 13)" :mosaic="KIT_MOSAIC.slice(0, 2)" :progress="8 / 13" /></li>
          <li><Tile missing :number="9" name="Twilight Princess" /></li>
        </TileGrid>
      </section>

      <section class="space-y-3" aria-labelledby="k-listtop">
        <h2 id="k-listtop" class="eyebrow">The list top (title and lede, or a stat row; search; the filter button and its badge; the quiet line)</h2>
        <Card>
          <ListTop v-model="kitQuery" title="Collections" lede="4 collections" search-label="Search collections" :filter-count="kitFilters"
                   :quiet="{ lead: 'Sorted by', value: 'recently changed' }" show-label="Show 4 collections" @reset="kitFilters = 0">
            <template #action><Button><Icon name="plus" :size="18" :stroke="2.2" />New collection</Button></template>
            <template #filter>
              <Segmented v-model="kitSort" :options="COLLECTION_SORTS" label="Sort" />
              <Button variant="soft" block @click="kitFilters = (kitFilters + 1) % 4">Turn a filter on ({{ kitFilters }})</Button>
            </template>
          </ListTop>
        </Card>
        <Card>
          <ListTop v-model="kitQuery" title="Anime and manga" :stats="statRow({ subcollections: 2, things: 9, sets: 2 })"
                   search-label="Search Anime and manga" :quiet="{ lead: 'Sorted by', value: 'newest first' }" />
        </Card>
      </section>

      <section class="space-y-3" aria-labelledby="k-ticks">
        <h2 id="k-ticks" class="eyebrow">Tick list (search; the count goes in the action; at most 3 here)</h2>
        <TickList v-model="kitTicks" :items="KIT_THINGS" :max="3" :picture="() => ({})" :line="() => 'Anime and manga'" />
        <Button block>{{ makeLabel(kitTicks.length) }}</Button>
      </section>

      <section class="space-y-3" aria-labelledby="k-rows">
        <h2 id="k-rows" class="eyebrow">List rows and detail rows</h2>
        <Card pad="none" class="overflow-hidden">
          <ul class="m-0 list-none p-0">
            <ListRow title="Trigun Stampede" note="Today" @open="lastOpen = 'Trigun Stampede'">
              <template #leading><Thumb name="Trigun Stampede" /></template>
              Anime and manga · Sealed
            </ListRow>
            <ListRow title="Mario Kart" @open="lastOpen = 'Mario Kart'">
              <template #leading><Thumb name="Mario Kart" /></template>
              Video games · Good
            </ListRow>
            <ListRow title="No thumbnail, a long name that has to wrap onto a second line to be read in full" @open="lastOpen = 'long'" />
          </ul>
        </Card>
        <p class="m-0 text-[13px] text-muted" aria-live="polite">{{ lastOpen ? `Opened: ${lastOpen}` : 'Tap a row.' }}</p>
        <DetailList label="Details">
          <DetailRow read-only label="Condition" value="Very good" />
          <DetailRow read-only label="Notes" value="Bought at a fair. A line that is long enough to wrap across the row and keep its place." />
          <DetailRow read-only label="Signed by" />
          <DetailRow label="Where from" value="A friend" icon="pin">
            <p class="m-0 text-[13px] text-muted">The editor for this line opens right here.</p>
          </DetailRow>
          <DetailRow label="Acquired" />
        </DetailList>
      </section>

      <section class="space-y-3" aria-labelledby="k-menu">
        <h2 id="k-menu" class="eyebrow">Menu (the More button: arrows, Home, End, Escape)</h2>
        <div class="flex items-center gap-3">
          <Menu :items="MENU" label="Options for Trigun" @select="menuChoice = $event" />
          <span class="text-[13px] text-muted" aria-live="polite">{{ menuChoice ? `Chose: ${menuChoice}` : 'Open it.' }}</span>
        </div>
      </section>

      <section class="space-y-3" aria-labelledby="k-sheet">
        <h2 id="k-sheet" class="eyebrow">Sheets (a pull-up sheet under 1024 px, a centred dialog from it; swipe the handle down)</h2>
        <div class="flex flex-wrap items-center gap-2.5">
          <Button id="k-open-sheet" variant="soft" @click="sheetOpen = true">Open a sheet</Button>
          <Button id="k-open-panel" variant="soft" @click="panelOpen = true">Open the Edit panel</Button>
          <Button id="k-open-confirm" variant="danger-quiet" @click="confirmOpen = true">Delete something</Button>
          <Button id="k-open-ask" variant="soft" @click="askOpen = true">Ask a question</Button>
          <Button id="k-open-busy" variant="soft" @click="busyOpen = true">A sheet that is saving</Button>
        </div>
        <p class="m-0 text-[13px] text-muted" aria-live="polite">{{ confirmNote }}</p>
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

    <Sheet v-model="sheetOpen" title="Add to a collection" description="Pick one, or make a new one.">
      <Chip v-for="o in ['Anime and manga', 'Retro games', 'Gifts']" :key="o" mode="action" @click="sheetOpen = false">{{ o }}</Chip>
      <label class="form-row"><span>Name</span><input class="input" type="text" placeholder="A new collection" /></label>
      <Button variant="soft" block data-testid="k-nested" @click="nestedOpen = true">Discard changes (a sheet over a sheet)</Button>
      <template #footer><Button block @click="sheetOpen = false">Done</Button></template>
    </Sheet>
    <Sheet v-model="panelOpen" variant="panel" title="Edit">
      <label class="form-row"><span>Name</span><input class="input" type="text" value="Trigun Stampede" /></label>
      <label class="form-row"><span>Where from</span><input class="input" type="text" value="A friend" /></label>
      <p class="m-0 text-[13px] text-muted">From 1024 px this is a panel at the right edge, beside the page; under it, the same pull-up sheet.</p>
      <template #footer><Button block @click="panelOpen = false">Save</Button></template>
    </Sheet>
    <Sheet v-model="askOpen" title="Ask first" :close-with="'escape'" description="Escape is the only way out of this one.">
      <Button block @click="askOpen = false">Done</Button>
    </Sheet>
    <Sheet v-model="busyOpen" title="Saving" :dismissible="false" description="Escape, a tap outside and a swipe do nothing while it saves.">
      <Button block @click="busyOpen = false">Finish saving</Button>
    </Sheet>
    <ConfirmSheet v-model="nestedOpen" title="Discard changes?" confirm-label="Discard" danger message="Your edits to this collection are lost."
                  @confirm="nestedOpen = false; sheetOpen = false" />
    <ConfirmSheet v-model="confirmOpen" title="Delete “Trigun Stampede”?" confirm-label="Delete" danger :busy="confirmBusy" :error="confirmError"
                  message="The item and its 2 photos will be gone for good." @confirm="fakeDelete" @cancel="confirmError = ''; confirmNote = 'Cancelled.'" />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import Button from '../components/ui/Button.vue'
import Card from '../components/ui/Card.vue'
import Icon from '../components/ui/Icon.vue'
import TabIcon from '../components/ui/TabIcon.vue'
import ConfirmSheet from '../components/ui/ConfirmSheet.vue'
import DetailList from '../components/ui/DetailList.vue'
import DetailRow from '../components/ui/DetailRow.vue'
import ListRow from '../components/ui/ListRow.vue'
import Menu from '../components/ui/Menu.vue'
import Sheet from '../components/ui/Sheet.vue'
import Thumb from '../components/ui/Thumb.vue'
import Chip from '../components/ui/Chip.vue'
import Message from '../components/ui/Message.vue'
import ProgressBar from '../components/ui/ProgressBar.vue'
import Segmented from '../components/ui/Segmented.vue'
import Skeleton from '../components/ui/Skeleton.vue'
import StatusChip from '../components/ui/StatusChip.vue'
import Switch from '../components/ui/Switch.vue'
import Stepper from '../components/ui/Stepper.vue'
import RangeSlider from '../components/ui/RangeSlider.vue'
import { ICONS } from '../components/ui/icons'
import ListTop from '../components/ui/ListTop.vue'
import TickList from '../components/ui/TickList.vue'
import Tile from '../components/ui/Tile.vue'
import TileGrid from '../components/ui/TileGrid.vue'
import { COLLECTION_SORTS, collectionMeta, makeLabel, setMeta, statRow } from '../lib/collections'

const name = ref('')
const THUMB_NAMES = ['Zelda', 'Dune', 'Trigun', 'Mario Kart', 'Akira', 'Lego Ship']
const THUMB_NAMES_MORE = ['Totoro', 'Halo', 'Sonic', 'Cowboy Bebop', 'Fable', 'Pikmin', 'Metroid', 'Chrono']
const MENU = [{ id: 'edit', label: 'Edit', icon: 'pencil' }, { id: 'delete', label: 'Delete', icon: 'trash', danger: true }]
const lastOpen = ref('')
const menuChoice = ref('')
const sheetOpen = ref(false)
const panelOpen = ref(false)
const askOpen = ref(false)
const busyOpen = ref(false)
const nestedOpen = ref(false)
const confirmOpen = ref(false)
const confirmBusy = ref(false)
const confirmError = ref('')
const confirmNote = ref('Nothing opened yet.')
let tries = 0
// The first try fails (to show the error in the body), the second works. Nothing is deleted: it is only a page of samples.
function fakeDelete() {
  confirmBusy.value = true
  setTimeout(() => {
    confirmBusy.value = false
    if (tries++ % 2 === 0) { confirmError.value = 'Could not delete. The network went away.'; return }
    confirmError.value = ''
    confirmOpen.value = false
    confirmNote.value = 'Deleted (pretend).'
  }, 600)
}
const chipOne = ref('Opened')
const chipMany = ref(['Gift'])
const toggleChip = (o) => { chipMany.value = chipMany.value.includes(o) ? chipMany.value.filter((x) => x !== o) : [...chipMany.value, o] }
const segTab = ref('in')
const kitHave = ref(null)
const kitNeed = ref(null)
const kitDone = ref([0, 100])
const segSealed = ref('sealed')
const segPill = ref('week')
const swOn = ref(true)
const barValue = ref(60)
const TAB_NAMES = ['collections', 'items', 'sets']
const ICON_NAMES = [...Object.keys(ICONS), 'more']
const KIT_MOSAIC = [{ url: '/favicon.svg', name: 'Trigun' }, { url: null, name: 'Akira' }, { url: null, name: 'Bebop' }, { url: null, name: 'Totoro' }]
const KIT_THINGS = ['Trigun vol 1', 'Trigun vol 2', 'Akira vol 1', 'Cowboy Bebop box', 'Totoro plush'].map((name, i) => ({ id: `k${i}`, name }))
const kitQuery = ref('')
const kitSort = ref('changed')
const kitFilters = ref(1)
const kitTicks = ref(['k0'])
</script>
