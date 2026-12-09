# Provenance: visual direction (V3)

Status: **locked 2026-12-03** after V1 and six V2 rounds. The T and U sessions, S14 and S15 build exactly this. A
change to anything here is a new decision for Ethan, recorded in this file.

The mockups are on a private design canvas owned by Ethan (link in [the V2 record](../progress/v2-direction.md)). The
canonical boards are on its first page, "V2: one system": the **phone board** (14 screens), the **laptop board** (4 pages)
and the **icons board**. Older pages are history. Where this file and the canvas disagree, this file wins.

Read with:
- [03-design-system.md](sister-app/03-design-system.md): Continuity's design system (§1) and the Ledger palette (§5.3).
  Everything not named here follows Continuity (sizes, radii, shadows, motion, components).
- [04-ux-navigation.md](sister-app/04-ux-navigation.md): the screen-by-screen UX (its tab names are superseded below).

## 1. What was decided

| Question | Decision | When |
|---|---|---|
| Direction | **D, Showcase:** photo-first, dark by default, the photo fills each tile with the name on it | V1 round 2 |
| Item photo frame | **3b:** the photo's own colours, blurred far behind it (Continuity's ArtTint recipe) | V1 round 5 |
| Theme | **Ledger only for now**, in light and dark (following the device, as today). Continuity's six themes are Later | V2 round 2 |
| Logo | **The bell jar with a gem inside** | V2 round 2 |
| Tabs | **Collections · Items · Sets**, home is Collections. No Add tab | V2 rounds 4, 6 |
| Tab icons | **Curio cabinet** (Collections), **keepsake box** (Items), **checklist** (Sets), drawn in Continuity's TabIcon recipe | V2 round 6 |
| Adding | A floating **+** on each main phone page; a labelled button beside the title on a laptop | V2 round 6 |
| Edit an item | A **pull-up sheet** over the item page (a panel on the right on a laptop) | V2 round 2 |
| Lists | **The same top on every list** (title, search, filter button, one quiet line) and **one tile everywhere** | V2 round 4 |
| Collections | Your own groups only, **nested at most two deep**; counts include every level below; things shown loose | V2 rounds 3 to 5 |
| Sets | **Their own page and tab.** Missing pieces show only on the Sets pages, never inside a collection | V2 rounds 4, 5 |
| Occasions and people | Stay on **Items**, as its grouping switch (decided Dec 2) | V2 round 3 |
| Review (photos waiting) | A line at the top of **Items**; the laptop rail keeps a notice | V2 round 6 |

**Changed 2026-12-03, after batch B** (Ethan's answers; mockups on the private canvas "Provenance: batch B look
questions"; built in batch run B2, [plan](BATCH_B2_PLAN.md)):

| Question | Decision |
|---|---|
| Sheet header | **Continuity's:** title left, a round close button at the right, the action at the bottom (§5.1). Was "Cancel left, title centred" |
| Edit panel on a laptop | **Blurs and dims the page behind**, like every sheet (§5.2) |
| Faint text | **A touch darker,** so it passes 4.5 : 1 on every fill including `raised` (§2.1) |
| Thumbnails in Items | **58 px** as specified (§2.3), until U4's tiles replace the rows |
| Tag and gift icons | Kept: **tag** on the price rows, **gift** on "From" and the thank-you row (§4, the item page) |
| Full price | **Kept on the shared release;** the item page shows what you saved (the item page) |
| Adding | **Take a photo** stays first; **Scan a barcode** says "Most exact, if it has one"; both show today's count against the daily limit (Items) |
| Front door | **A front page and a log-in page in Continuity's pattern, before Dec 10** (§7 "The front door") |
| Long titles | **Always shown in full** (they wrap; never cut) |

**Changed 2026-12-09, V4 "Items and Collections that wow"** (Ethan picked row E, "Today's spec, plus the changes you
kept", on the private canvas linked in [the V4 record](../progress/v4-wow-mockups.md)). Three far-apart directions and
a Lightbox idea were tried and dropped; E is today's spec plus these. **No token changes.**

| Question | Decision |
|---|---|
| Cutouts | **The background can be taken off any photo**, chosen per photo; the main photo is on by default. Made on the owner's computer by a free local model, one photo at a time, after saving; the item page shows the progress (§6.4) |
| Framing | **Zoom and position are saved per photo**, separately for the cutout and the photo as taken, as numbers, never a new file. They frame tiles and covers; the item page always shows the whole photo (§6.4, Adjust) |
| Opening things | **A tile grows into what it opens:** an item tile into the item page's photo, a collection tile into its page's cover band, and back (§8) |
| Item photos | **Any number of photos as slides:** swipe on a phone, arrows on a laptop, dots and a thumbnail row that follows; a "Cut out · As taken" switch on photos that have a cutout (the item page) |
| Colour wash | **The item's tint washes the top of the item page** (the item page) |
| Just added | **A row at the top of Items** (Items). Not on Collections |
| Collection meta | **"15 things"** (every level below), with " · 3 limited" once limited editions are recorded. "2 inside" was unclear and is gone from the tile; the page's stat says **Collections inside** (§6.2, A collection) |
| Dropped | Display covers (things arranged as a shelf), press and hold for a quick look, the hover flip, Lightbox, the other directions |

**Changed 2026-12-09 (later), V5 "Photo editing and press and hold"** (Ethan picked A3, C and D on the private canvas
"Provenance: photo editing and press and hold", linked in [the V5 record](../progress/v5-photos-hold-mockups.md)).
**No token changes.**

| Question | Decision |
|---|---|
| Edit's photos | **A grid you drag to reorder; the first photo is always the main one**, marked with a star. No Main, Turn, Cut out, Adjust or Delete buttons on the photos (§6.5) |
| One photo's tools | **Tap a photo in Edit: a full-screen viewer** (A3) with Turn, Cut out and Adjust at the bottom and Make main and Delete at the top (§6.5) |
| Press and hold on a collection's page | **Both:** hold and let go opens a **quick menu** (D); hold and slide **selects**, adding every tile the finger passes over, then a bar acts on them all (C) (§6.6) |
| Deleting from a collection | **Never on a collection's page.** Hold, select and the bar only move things or take them out of the collection; a thing is deleted from its own page |
| Main photo on the item page | Set **only by the order in Edit**; the item page's Make main is gone |
| Dropped | A2 (a sheet per photo), B (a ⋯ menu on each photo), A4 (tools popping up under a photo) |

## 2. Tokens

### 2.1 Colour: Ledger

The values are [03 §5.3](sister-app/03-design-system.md#53-the-proposed-provenance-palette-ledger) exactly, both
schemes; T1 puts them in `frontend/src/theme/schemes.css` (draft in 03 §6.1). Every pair there passes 4.5:1 and the
colour check runs in the build. Roles used by the screens below: `ground`, `side` (the laptop rail), `card`, `field`,
`chip`, `raised`, `text`, `muted`, `faint`, `line` (hairlines), `accent`, `accent-deep`, `on-accent`, `good`, `warn`,
and `flag` / `flag-line` (a field the AI isn't sure of, on review cards).

**Faint, changed 2026-12-03:** light `#5E645C` (was `#61675F`), dark `#9795A1` (was `#8E8C98`), so faint passes 4.5 : 1
on `raised` too (4.57 and 4.60) and the colour check needs no exemption.

Photo overlays are not themed: white text on `rgba(0,0,0,.78)` fading to transparent, and the small tags on photos are
white on `rgba(0,0,0,.55)`. They sit on photos in both schemes.

### 2.2 Type

Continuity's ([03 §1.3](sister-app/03-design-system.md#13-typography)): **Fraunces** for page titles, sheet titles,
the wordmark, big numbers and empty-slot numbers; **Inter** for everything you tap or read in rows. Page title 34 px
(38 from 1024), lede 15 px `muted`, row text 15 px, captions 13, tab labels 12, eyebrows 11 uppercase. Numbers that
count use `tabular-nums`. No third font (IBM Plex Mono was only in direction E).

### 2.3 Shape and space

Continuity's radii and spacing ([03 §1.4, §1.5](sister-app/03-design-system.md#14-spacing-layout-and-breakpoints)),
plus Provenance's own:

| Thing | Value |
|---|---|
| Tile | radius 16, aspect **4:5** everywhere |
| Item photo frame | radius 22 |
| Thumbnails | 58 px, radius 10 |
| Search field and filter button | 44 px high, radius 14 |
| Floating + | 56 px, radius 18 |
| Grid gaps | 10 px on a phone (2 columns), 16 px on a laptop (5 columns) |

## 3. The logo

The bell jar with a gem, on a 64 grid, three tones, the lit part in the accent. One SVG, colours from the theme:

```html
<svg viewBox="0 0 64 64" aria-hidden="true">
  <circle cx="32" cy="7" r="4" fill="none" stroke="var(--accent)" stroke-width="3"/>        <!-- knob -->
  <path d="M13 52 V31 a19 19 0 0 1 38 0 V52 Z" fill="var(--raised)"/>                        <!-- glass -->
  <path d="M18 50 V31.5 a14 14 0 0 1 28 0 V50 Z" fill="var(--accent)"/>                      <!-- lit inside -->
  <rect x="21.5" y="26" width="3.5" height="11" rx="1.75" fill="#FFFFFF" opacity=".45"/>     <!-- glint: 48 px and up only -->
  <path d="M25 37 H39 L42 41 L32 48.5 L22 41 Z" fill="var(--on-accent)" opacity=".85"/>     <!-- the gem -->
  <rect x="9" y="52" width="46" height="7" rx="3.5" fill="var(--accent-deep)"/>              <!-- base -->
</svg>
```

- **Small version** (32 px and under, the favicon): the same without the glint.
- **Wordmark:** the jar beside "Provenance" in Fraunces 600, -0.01em: 19 px in the phone bar, 21 px in the rail
  (Continuity's sizes).
- **Favicon and app icon:** the small version on `side`. The glass is drawn in `raised`, which is faint on light
  grounds; T1 checks the mark on both Ledger schemes and gives the glass a 1 px `line` edge where it disappears.
- The sparkle was rejected: a four-point sparkle reads as an AI-help button.

## 4. Icons

**Tab icons follow Continuity's `TabIcon.vue` recipe:** one real object each, 24 grid, stroke 1.8, round caps and
joins, `fill="none"`. Resting: lines in `muted`. Active: lines in `accent` plus a 30% fill (`fill="currentColor"
fill-opacity=".3"`) on the shapes marked *fill* below, inside a pill (56 × 30, `accent` at 15%). The word always sits
under the icon.

```html
<!-- Collections: curio cabinet (arched) -->
<path d="M5 21V9a7 7 0 0 1 14 0v12z" FILL/><path d="M5 14h14"/>
<path d="M10.4 9.6h3.2l.8 1.6-2.4 2.3-2.4-2.3z"/><rect x="7.6" y="16.4" width="2.6" height="4.6" rx=".5"/>
<circle cx="15" cy="18.6" r="1.9"/><path d="M4 21h16"/>

<!-- Items: keepsake box -->
<rect x="3" y="5" width="18" height="4.5" rx="1.2" FILL/>
<path d="M4.5 9.5V19a1.5 1.5 0 0 0 1.5 1.5h12a1.5 1.5 0 0 0 1.5-1.5V9.5" FILL/>
<rect x="9" y="12.5" width="6" height="3.5" rx=".8"/>

<!-- Sets: checklist -->
<rect x="4.5" y="3.5" width="15" height="18.5" rx="2" FILL/><rect x="9" y="2" width="6" height="3.2" rx="1"/>
<path d="M7.5 9.5l1.3 1.3 2.4-2.4M13.2 9.8h3.8M7.5 14l1.3 1.3 2.4-2.4M13.2 14.3h3.8M13.2 18.7h3.8"/>
<rect x="7.6" y="17.2" width="3" height="3" rx=".6"/>
```

`FILL` is the active fill attribute pair, absent when resting.

**Badged icons** (in the collection's + menu): the box and the cabinet with a plus badge at the top right: a circle at
(19, 5), r 4.6, filled with the button's own background so the icon's lines stop at its edge, and a plus
`M19 2.9v4.2M16.9 5h4.2` at stroke 2. "Add things to this collection" uses the badged box; "New collection inside"
the badged cabinet.

**The floating +** is a plain plus (`M12 6v12M6 12h12`, stroke 2.2, 28 px) in `on-accent` on the accent rounded square.

Other icons (search, filter, back, more, camera, photos, barcode, pencil) are plain 24-grid line icons at 1.8, as
Continuity's `Icon.vue`. **Tag** (a price tag) marks the price rows; **gift** (a wrapped box) marks "From" and the
thank-you row (2026-12-03). **Group** (two figures, G1 2026-12-04) marks a group of people:
`<circle cx="9" cy="8" r="3"/><circle cx="16.5" cy="9" r="2.5"/><path d="M3.5 19c.5-3.5 2.8-5 5.5-5s5 1.5 5.5 5M14.5 14.2c2.8-.6 5.4.8 6 4.8"/>`.

## 5. The frame

### 5.1 Phone (under 1024 px)

- **App bar**, on every signed-in page, as Continuity's `AppHeader.vue`: 52 px plus the top safe area, fixed, `ground`
  at 90% with a blur, a `line` hairline under it. Left: the wordmark (a tap goes to Collections). Right: the account
  initial (opens the Account sheet). Middle: the page's name, which **fades in (150 ms) once the page's big title has
  scrolled under the bar**; `aria-hidden`, since the page heading already names it.
- **Tab bar**, as Continuity's `BottomNav.vue`: three equal tabs, Collections · Items · Sets, 56 px plus the bottom
  safe area, the 150 ms bounce on tap.
- **Back row**, on pages opened from a list (a collection, a set, an item): 44 px under the bar. Left: "‹ Parent name"
  (back to where you came from). Right: the page's buttons (Edit on an item, then More ⋯).
- **Floating +**, on Collections, Items, Sets and inside a collection; never on a set's page or an item page. Bottom
  right, 18 px in, 16 px above the tab bar; accent, a soft shadow (`0 10px 24px rgb(0 0 0 / .35)`). It **slides away
  (200 ms) while you scroll down and comes back when you scroll up or stop**. Under reduced motion it stays put. Its
  `aria-label` names what it does ("New collection", "Add items", "New set", "Add to this collection").
- **Sheets** follow Continuity's `Sheet.vue` (pull-up, grab handle, **the title left in Fraunces and a round close
  button at the right** (44 px, `chip`, the close icon), the action at the bottom; changed 2026-12-03). A sheet that is
  saving shows no close button.

### 5.2 Laptop (1024 px and up)

- **Rail** (Continuity's `SideRail.vue`, 248 px, `side`): the wordmark, the three pages with the same icons, then the
  **review notice** when photos are waiting ("2 photos waiting for you", a dot, "Review them"; opens Review), and the
  account at the foot. No sets or other lists in the rail.
- **No floating +.** A labelled primary button beside each page's title: **New collection** (Collections), **Add** with a
  chevron that opens the same menu (inside a collection), **Add items** (Items), **New set** (Sets).
- Back is a "‹ Parent name" link above the title.
- Sheets become centred dialogs (Continuity's rule), except **Edit**, which opens as a 480 px panel at the right edge
  **with the page behind it dimmed and blurred** like any sheet (2026-12-03), and **Filter**, which opens as a panel
  under its button.

## 6. Shared components

### 6.1 The list top

Every list page (Collections, a collection, Items, Sets, a set) starts the same way:

1. The page title (Fraunces) and a lede (15 px, `muted`). A collection or a set has a **stat row** instead of a lede.
2. **Search and filter:** the search field ("Search collections", "Search Anime and manga", "Search your things",
   "Search sets", "Search this set") and a square filter button beside it. When filters are on, the button carries a
   small accent badge with how many.
3. **One quiet line** (13 px, `muted`, the current choice in `text` 600): "Sorted by recently changed", "Sorted by newest
   first · Fold all", "In progress · sorted by closest to done", "In number order".

Items adds its **Category · Occasion · Person** switch (Segmented) between 2 and 3.

The filter button opens a **Filter and sort** sheet (Reset left, "Show N …" at the bottom). Its contents per page are
in §7.

### 6.2 The tile

One tile for everything that can be opened from a list. 4:5, radius 16, the photo filling it (`object-fit: cover`) over
the item's tint at 35% on `field` while it loads. At the bottom, an overlay (transparent to `rgba(0,0,0,.78)`, padding
34 / 12 / 11) with the name (15 px, 600, white) and one meta line (12 px, white at 82%). An optional tag top left
("Limited"), white on `rgba(0,0,0,.55)`, 24 px, 11 px 600.

Variants, same frame:
- **Collection or set tile:** a mosaic of three of its things inside (a 1.4fr | 1fr grid, two rows, 3 px gaps, the first
  spanning both rows). The meta line: "2 inside · 9 things" for a collection, "8 of 13 · 62%" for a set, which also gets
  a 5 px progress bar (accent on white at 30%) under the meta line.
  **Changed 2026-12-04 (Ethan's batch C check, canvas board 1):** a collection's cover is either **a photo uploaded for
  it**, filling the tile, or **up to four things chosen from anywhere inside it** (its subcollections too) as a 2 × 2 grid
  (3 px gaps); with none chosen, the four newest from it and below. A set tile keeps the three-photo mosaic.
  **Changed 2026-12-09 (V4):** a collection's meta line is **"15 things"**, counting every level below (no "2 inside"),
  and " · 3 limited" is added once limited editions are recorded.
- **A thing whose main photo has a cutout** (V4, 2026-12-09; §6.4): the cutout, framed by its saved zoom and position,
  over the item's tint at 20% on `field` instead of the photo filling the tile; `drop-shadow(0 10px 14px rgb(0 0 0 /
  .35))`. The same in a collection's 2 × 2 cover and in Just added.
- **Missing piece** (a set's page only): no photo; a 1.5 px dashed border (`faint` at 70%), the piece's number in
  Fraunces 36 `faint` and its name in 12 px `muted`, centred.
- **No photo yet:** the tint block with the name, as today's placeholder.

Grids: 2 columns on a phone (gap 10), 5 on a laptop (gap 16).

### 6.3 Foldable groups

When a list is grouped (Items by category, occasion or person), each group heading is a button (48 px): a chevron that
turns 90° when open (150 ms), the name (17 px 600) and the count (13 px `muted`). A folded group shows three small photos
(30 px, overlapping) at the right of its heading. **Fold all** and **Open all** are two buttons in the quiet line
(changed 2026-12-04; it was one word that flipped). The folded set is kept
per grouping on the device.

### 6.4 Cutouts and framing (added 2026-12-09, V4)

**Choosing.** Wherever photos are added (a review card, the add form, Edit), each photo has a **Cut out** switch; the
main photo's starts on, the others off. Edit can turn it on or off for any photo later, with the viewer's **Cut out** tool (§6.5). Turning it off shows the photo
as taken everywhere; the cutout file is kept, so turning it back on is instant.

**Making them.** A cutout is made after the item is saved (on confirm, for a review card), by a worker on the owner's
computer running the open-source **BiRefNet** model (`birefnet-general` through rembg, MIT, about 42 s a photo on a
laptop CPU, no per-photo cost, no OpenAI). One photo at a time, the main photo first. The original is never changed;
the cutout is its own file beside it (WebP with transparency, trimmed to the object, about 70 to 120 KB), private to
the owner like every photo. A worker may write a cutout and its status, nothing else: no facts about the item (§1).

**Progress, on the item page.** While any of its photos wait or are being cut out, a line under the photo frame: a 4 px
bar (accent on `chip`) and "Cutting out 3 of 5 · about 2 min left" (13 px `muted`; the estimate counts 42 s a photo).
The bar moves a step per photo. The thumbnail being cut out pulses gently (opacity 1 to .6, 1.2 s); waiting ones carry
a small `faint` dot. When one is done its photo **cross-fades to the cutout** (250 ms), unless "As taken" is showing.
If nothing has moved for two minutes the line says **"Waiting for the cutout worker"**. A failed one says "Couldn't
cut this one out" with **Try again**. The item can be used all the while; tiles show the photo as taken until its
cutout is done.

**Adjust (framing).** In Edit, the viewer's **Adjust** tool (§6.5) opens a sheet showing the photo in a 4:5 tile frame, a
**Cut out · As taken** switch (on a photo with a cutout) choosing which version is being framed, pinch and drag on a
phone, drag and a zoom slider on a laptop (100% to 300%), **Reset**, and **Done**. Each version keeps its own zoom
and position (numbers on the photo, not a new file). The framing shows wherever that photo is the tile's picture:
tiles, collection covers, Just added. The default framing for a cutout fits the object inside the tile with room for
the name (4% from each side, 6% from the top, 20% from the bottom, centred); for a photo as taken, `cover` as today.


### 6.5 Edit's photos and the photo viewer (added 2026-12-09, V5)

**The grid.** Edit's photos are a grid of squares (3 columns, gap 10, radius 14; 3 columns in the laptop panel too),
then the dashed **Add** square. Over it, "Photos" (15 px 600) with "6 photos" (13 px `muted`), and one line (13 px
`muted`): "Drag to change the order. The first is the main photo. Tap a photo to turn it, cut it out, adjust it or
delete it." **The first photo is the main one:** a 2 px accent ring (with a 2 px gap in the sheet's colour) and a tag
top left, "Main" with a filled star (white text on `rgba(0,0,0,.6)`, 24 px, 11 px 600; the star `#F5C451`, a photo
overlay colour like the others in §2.1, not a token). A photo set to be cut out carries a small scissors badge bottom
right (24 px, white on `rgba(0,0,0,.6)`). Nothing else sits on the photos.

**Dragging.** On a phone, press and hold a photo (250 ms) to lift it; with a mouse, a drag starts after 4 px. The lifted
photo scales to 1.06 with a shadow and follows the finger; the others slide aside (200 ms). Over the first place, that
slot shows as a dashed outline with a star, and a line under the grid says **"Let go here to make it the main photo"**.
By keyboard: Space picks the focused photo up, the arrow keys move it, Space puts it down, Esc puts it back; each move
is announced ("Photo 3, now first, the main photo"). The order is saved with Save, as one change.

**The viewer (A3).** Tapping a photo (or Enter on it) opens it full screen on black, over Edit:
- **Top** (under the status bar): a round close button left (44 px, white icon on white at 10%), "3 of 6" centred
  (14 px 500 `muted`), and on the right **Make main** (an outlined star; on the first photo it is filled `#F5C451`
  and says "Main photo" to screen readers, doing nothing) and **Delete** (a trash can), both the same round buttons.
  Make main moves the photo to the front of the grid. Delete asks first ("Delete this photo?") and deletes at once,
  as Edit does today; the viewer then shows the next photo, or closes if none are left.
- **The photo,** whole (`contain`), across the width on `card`, 480 px high on a phone; the cutout when Cut out is on
  and the cutout is ready. Swipe sideways for the item's other photos (the order of the grid).
- **A strip of the photos** under it (36 px squares, radius 8, gap 6, centred), the shown one ringed in `text`, the
  rest at 55%; tapping one jumps to it.
- **Tools at the bottom,** three round buttons (56 px, white at 10%) with a label under each (12 px 500): **Turn** (a
  quarter turn clockwise, 200 ms), **Cut out** (a switch: on, the circle is `accent` with an `on-accent` icon and the
  label `accent` 600; a photo whose cutout isn't made yet says "Cut out after you save" under the tools, 13 px
  `muted`), and **Adjust** (the framing sheet, §6.4).
- Turn, Cut out and Make main change the grid as they go and are saved with Save; closing the viewer returns to the
  grid with the shown photo focused. On a laptop the viewer fills the window, with the item page's arrow buttons and
  the arrow keys; Esc closes it. Swipe down closes it on a phone.

### 6.6 Press and hold on a collection's page (added 2026-12-09, V5)

On a collection's page, on its **things** and its **Collections inside** (not on the cover band, and not in a link
shared with others). A tap still opens the tile (§8's grow).

**The hold.** A finger that stays on a tile for 450 ms without moving more than 10 px. Moving sooner is a scroll and
nothing happens. When the hold fires, the tile lifts (scale 1.04 and a shadow, 150 ms) and the phone gives a short
buzz where it can. With a mouse, holding the button down does the same, and a right-click opens the quick menu.

**Hold and let go: the quick menu (D).** The page blurs and dims behind (as behind a sheet), the tile stays lifted, and
a menu card (`raised`, radius 18, rows 46 px, 15 px, each with its icon) opens under it, or over it near the bottom:
- On a thing: **Edit** (its Edit sheet), **Move to another collection**, **Remove from ‹this collection›**, **Select
  several**.
- On a collection inside: **Rename**, **Move to…**, **Change the cover**, **Remove from ‹this collection›**, **Select
  several**.
No Delete. Tapping outside, Esc or Back closes it.

**Hold and slide: selecting (C).** Moving the finger after the hold fires turns on selecting, with the held tile
chosen and every tile the finger then passes over added; near the top or bottom of the screen the page scrolls. After
that, a tap chooses or un-chooses one tile (it doesn't open it); on a laptop, a click does, Shift-click chooses a run,
and dragging across adds. **Select several** in the menu starts the same mode with that tile chosen.
- A chosen tile has a 3 px accent ring inside its edge and a 28 px accent circle with an `on-accent` tick top right;
  the others have an empty circle (2 px white on `rgba(0,0,0,.35)`).
- The top bar becomes **Cancel · "3 selected" · Select all** (the page title dims to 50%), with the hint "Keep your
  finger down and drag across more to add them" until a second tile is chosen.
- A bar floats at the bottom (`raised`, radius 20, a shadow; centred on a laptop) with **Move to…** and **Remove from
  ‹this collection›**, each an icon over a label on a phone. No Delete. Move to… opens the collection picker (Add to a
  collection's); Remove asks first ("Take 3 things out of Nintendo? They stay in your things."). Both act on everything
  chosen, then selecting ends.
- On a collection inside, Remove moves it out to where this collection sits (the top level, or this collection's
  parent); Move keeps the two-deep rule (§7 A collection), and the picker greys out places that would break it.
- Cancel, Esc or Back ends selecting.

## 7. Screens

Built from the parts above; the phone board's numbers in brackets.

### Collections, the home tab [1, 2, 6]

- Title "Collections", lede "N collections" (top level only). List top; sort: recently changed (default), name, most
  things.
- Tiles: the top-level collections (mosaic tiles).
- **+ → New collection** sheet: **Name**; **Inside** (Nothing, top level, or a collection that is not already two deep);
  **Pick things**, the tick list (`TickList`: a searchable list of my things, a row per thing with its 58 px thumbnail
  and a tick, the count in the action; Add things uses it too). "Make it · N things".

### A collection [3, 4, 5]

- Back row "‹ Collections" (or "‹ parent name") and More (rename, change the cover photos, move, share by link,
  delete).
- **Cover band** (V4, 2026-12-09): under the back row, the collection's cover across the page, radius 22, 150 px high
  on a phone and 220 on a laptop: the uploaded cover photo filling it, or the cover things side by side (3 px gaps),
  each shown whole (`contain`, its cutout when it has one) over its tint. Tapping a collection tile **grows the tile
  into this band** (§8); Back shrinks it home.
- Title; **stat row: Collections inside · Things · Sets** (renamed from Subcollections 2026-12-09), each **counting
  every level below** (Anime and manga: 2, 9, 2). "Sets" counts the sets that any of those things belongs to.
- List top ("Search Anime and manga", "Sorted by newest first").
- **Show: By collection · Everything inside** (Segmented, under the stat row; added 2026-12-04, board 3). By collection
  is the layout below. Everything inside lists every thing at every level in one grid, each tile tagged top left with
  the collection it is in ("Manga › Trigun"). Its **Filter and sort** sheet: **Arrange by** Collection, Category or Item
  (Collection and Category group the things under foldable headings, §6.3; Item is one list) and **Order** A to Z, Z to
  A, Newest or Oldest (the groups and the things in each). It is the same sheet as Items' and Sets'; U4's filters join
  it later.
- **Change the cover photos** (More; board 1): a sheet with **Upload a photo · Choose things**; Choose things is the
  tick list over everything inside, each row saying where the thing is ("In Manga › Trigun"), up to 4, in the order
  picked.
- **Press and hold** a thing or a collection inside: let go for the quick menu, or slide to select several (§6.6,
  added 2026-12-09). Nothing is deleted from this page.
- **Collections inside:** tiles of the collections directly inside it.
- **Things:** the things in this collection itself, as plain tiles. **No grouping by set, and no missing pieces.**
- **+ → a menu sheet:** "Add things to this collection" (badged box) and "New collection inside" (badged cabinet).
  **Nesting stops at two deep** (Anime and manga › Manga › Trigun): inside a collection two deep, the second choice is
  gone and the + goes straight to adding things.
- **Shared by link** (`/s/<token>`, public, read-only; confirmed and changed 2026-12-04, boards 2a and 2b): the front
  door's top bar (the jar and wordmark left, Log in right, or Open Provenance when signed in), the eyebrow "Shared by
  link · read only", then **the same layout as a collection's page**: title, the stat row, the Show switch (By
  collection · Everything inside) with its Filter and sort, "Collections inside" as tiles that open inside the link
  (back row "‹ parent name"), then its own things. Names, photos and catalog details only; never prices, places,
  notes, givers or occasions. A link that doesn't work says "This link doesn't work any more".

### Items [7, 8]

- Title "Items", lede "N things · M limited editions".
- The **Review line** when photos are waiting: a 44 px row on `accent` at 16% over `card`, a dot, "2 photos waiting for
  you", "Review" (underlined). It opens Review (today's intake page).
- **Just added** (V4, 2026-12-09), under the search and above the Category · Occasion · Person switch: a heading (17 px
  600) and one sideways row of the 8 newest things as tiles (128 px wide on a phone, 176 on a laptop, gaps 10 and 16,
  snapping), the meta line saying when ("Today", "Yesterday", "Dec 3"). Hidden while searching or filtering, and when
  there is nothing.
- List top with the Category · Occasion · Person switch and foldable groups (§6.3). An occasion's or a person's page is
  as decided on Dec 2 (its items, rename, merge, delete, thank-yous to send).
  **Changed 2026-12-04 (boards 5a, 5b):** the page shows **every thing** of the occasion or person as tiles; the
  thank-yous are a separate section above them. **Thank-yous are opt-in:** an occasion has a "Thank-yous for this
  occasion" switch (on from the start for weddings, showers and graduations, off for every other kind), and an item has
  "Needs a thank-you" (follows its occasion; can be turned off for one thing, or on for a gift at any occasion). Only a
  thing with a giver ever asks. The section is two foldable groups, **Thank-yous to send · N** and **Sent · N** (folded
  by default, a record with each date). **Select** ticks several to send at once. Marking sent, or undoing it, asks
  first in a sheet that starts on Cancel, with **Sent on** (today unless changed); undo clears the date. Occasion kinds
  gain **graduation** and **shower**. **Merge into…** starts with nothing chosen.
- **Several givers and groups (G1, 2026-12-04, boards 1 to 5; [plan](G1_PLAN.md)):** the **From picker** (add form,
  Edit, review card) shows the chosen givers as chips, a search "Find or add a person or group", then **Groups** (each
  with who is in it) and **People** as tick rows, and **New person** and **New group…**; under them "Pick as many as
  gave it. Each gets their own thank-you." Items' **Person** grouping gives a group its own heading (the group icon);
  a thing shows under every heading it belongs to. **A group's page** (`/groups/<id>`): eyebrow "Group", the name,
  "6 people · 4 things from the group", the members as chips and **Change who's in it**, then the thank-yous section
  (a row per person and thing) and the things as tiles. **Who's in it** is a sheet (take out, add someone) that says
  "The 4 gifts so far stay as they were". **A person's page** says which groups they are in, shows "From ‹name›"
  first, then a foldable "With ‹group› · N" per group, and lists their thank-yous for the group's gifts too.
- **+ → Add items** sheet: **Take a photo** (primary, large), then **Choose photos** (from the library, several at once),
  **Scan a barcode** (looks the product up), **Type it in** (the add-an-item form). One line under them: "Photos are read
  for you and come back as cards to check, under Review."
  Added 2026-12-03: under Take a photo, "Front and back is enough to identify it. Add detail photos later, on the
  card."; under Scan a barcode, "Most exact, if it has one."; and under each, today's count ("Photos read today: 150 of
  200", "Barcode lookups today: 10 of 20"). A barcode is also read off photos when one shows. While stacking, the
  camera says "2 of 4 · front and back is enough"; a review card's Add photo slot says "Add up to 15. These
  are for you; they aren't sent to the AI." (Changed 2026-12-04: a card holds 15 added photos, so the hint gives the number.)
  **Changed 2026-12-09 (Ethan's check of batch U):** after **Upload and read** the sheet closes and **Review** opens,
  where the photos show as being read (it was Items, with its Review line). A review card's slot is **Add photos** and
  takes several at once, up to the 15. Under the AI's question on a review card, **Add a photo and read again** (a soft
  small button with the camera icon) and the line "The AI reads the card again from every photo (up to 4; N more fit).
  Changes you made on this card are replaced; photos you added stay." The card then shows as being read until the new
  card is ready.

### Sets [10, 11, 12, 13]

- Title "Sets", lede "N sets" (no pieces total). List top; tiles are set tiles (mosaic, "8 of 13 · 62%", the bar).
- **Filter and sort:** **Show** (All, In progress, Complete, Not started); **Done**, a range from 0% to 100% with two
  handles and tick marks with labels at 0, 25, 50, 75 and 100% (added 2026-12-04, board 4); **Have at least** and
  **Still need at most** (steppers, starting at Any); **Sort by** (Closest to done, Fewest to go, Most to go, Name,
  Newest). Default: **All**, closest to done (changed 2026-12-04; it was In progress).
- **+ → New set:** first **find** a ready-made checklist in the shared catalog (search; each result shows its name and
  how many pieces); under the results, "Not here?" and **Make your own**: a name, then the pieces in order (number and
  name), "Add a piece", and you can tick things you own to fill pieces in. "Make the set".
- **A set someone makes is private** (owner-only; Ethan, 2026-12-04). Ready-made checklists in the shared catalog are
  read by everyone and written only by the server; a made set's pieces the catalog doesn't know are private names.

### A set [14]

- Back row "‹ Sets" and More. Title; **stat row: Have · Still need · Done** (3, 2, 60%). A line "In your collections:
  Trigun" when its pieces are in any.
- List top ("Search this set", "In number order").
- Tiles in number order: owned pieces as item tiles, **missing pieces as missing tiles in their place**. This page and
  the Sets list are the only places gaps appear. No +.

### The item page [9], one for every list

The same page whichever list it was opened from:

1. **The photo frame (3b):** radius 22, `card`, a `line` hairline, shadow `0 10px 28px rgb(0 0 0 / .18)`; the photo area
   280 px high on a phone, 470 on a laptop, `isolation: isolate`. Inside: a copy of the main photo, `inset: -20%`,
   `filter: blur(48px) saturate(1.3)`, opacity .55; over it a gradient from `field` at 10% to `field` at 55%; then the
   photo itself, `object-fit: contain`, at most 84% wide and 88% high, `drop-shadow(0 10px 14px rgb(0 0 0 / .35))`. A
   tag top left: "Main photo · 1 of 2" (or the selected photo's name). Two small round buttons on the photo, bottom
   right, white icons on `rgba(0,0,0,.55)`, 44 px tap targets: **Turn** (a quarter turn clockwise each tap, 200 ms;
   only for this view, forgotten on leaving the page) and **Full screen**. Tapping the photo itself also opens full
   screen.
   **Changed 2026-12-09 (V4):** the frame holds **every photo as a slide** (the recipe above on each). On a phone,
   swipe sideways (scroll snap); on a laptop, two round **arrow buttons** at mid-height, left and right (44 px, white
   icon on `rgba(0,0,0,.55)`, faded to 30% at the first and last photo), and the arrow keys. The tag says "Main photo ·
   1 of 8" or "Photo 3 of 8". On a photo with a cutout, a small **Cut out · As taken** switch top right (28 px
   segments, white on `rgba(0,0,0,.55)`; for this view only, like Turn); the cutout shows whole, with the same drop
   shadow. Under the frame, **dots** (6 px, white at 25%, the current one accent and a touch larger; they wrap), then
   the cutout progress line when there is one (§6.4).
   **The colour wash:** behind the top of the page (560 px, full width), a radial gradient of the item's tint at 45%
   fading to nothing by 72%, as on the canvas.
2. **Thumbnails:** every photo (58 px), the shown one ringed in accent, then an add-photo slot (dashed). Selecting
   another shows **Make main**. **Changed 2026-12-09 (V5):** no Make main here; the main photo is the first in Edit's
   order (§6.5). **Changed 2026-12-09 (V4):** the row scrolls sideways and keeps the shown photo in view;
   tapping a thumbnail slides the frame to it.
3. **Full screen:** the photo on black, as large as the screen allows (`object-fit: contain`), pinch and double-tap to
   zoom on a phone, swipe or arrow keys between the item's photos, "2 of 5" at the top, Turn (this view only, as in 1)
   and a close button (Esc on a laptop; swipe down on a phone).
4. **Turning a photo for good:** in **Edit**, the viewer's Turn (§6.5; was a Turn button on each photo); saving keeps the turn for every view,
   tile and thumbnail, and for the AI if the photo is read again. The file in storage is never rewritten: the turn is
   stored with the photo (0, 90, 180 or 270), so it can be undone. That means a migration, decided and reviewed in U3.
5. **Title** (Fraunces 24 on a phone, 36 on a laptop) and a subline (category · format).
6. **Details:** every recorded field, two columns (label 12 px `muted`, value 15 px 600). Box sets also list what is in
   the box. Prices (2026-12-03): "Price paid" (private) and "Full price" (from the shared release), with the tag icon,
   and when both are known "You paid 39.99 · 20.00 off (33%)" in `good`. "From" and the thank-you row carry the gift
   icon.
   **Changed 2026-12-04 (G1, board 1):** "From" is a row of chips, one per giver; a group shows by its own name with
   the group icon and opens its page. The thank-yous are a card with **one row per person** (Mark sent, or the date
   and Undo); a group's people fold under one row, "Aunts and Uncles · 4 of 6 sent". In Edit, under a group: "Who was
   in it for this gift" (ticks; board 5).
7. **In sets:** each set it belongs to: name, "8 of 13", a 13-cell strip (this item's pieces solid accent, other owned
   pieces accent at 45%, gaps dashed), "This box is #4 to #7 · still need #1, #2, #3, #8 and #9", and "Add to a set".
8. **In collections:** a chip per collection, its full path when nested (Anime and manga › Manga › **Trigun**), and
   "Add to a collection". **Added 2026-12-04 (Ethan's answer for C2):** each chip has a quiet **Remove from this
   collection**, which asks first, as a set's piece can be taken out.

Back row: "‹ where you came from", **Edit** and More (Delete lives there). **Changed 2026-12-09 (Ethan's check of
batch U):** More lists **Edit** first, then Delete, so Edit is found from either place. **Edit** opens the pull-up sheet with the same
fields as the add form (photos as the grid and viewer of §6.5, title, category, the category's fields, condition as chips, where it came
from); swiping down with changes asks first. On a laptop the page is two columns (the frame and thumbnails 420 px on
the left, parts 5 to 8 on the right) and Edit is a panel on the right.

### The front door (added 2026-12-03)

Canvas board "Q6, take 3". A signed-out visitor lands on a **front page**, in the order of Continuity's
`WelcomeView.vue`: a top bar (the small jar and wordmark left, **Log in** right) that **stays at the top while
scrolling**; the hero (the big bell jar, an eyebrow, a Fraunces headline, one line, **Log in**); "How it works" in three
numbered steps, each with a picture made of real-looking cards (a front-and-back stack with "Barcode read", a box set's
card with its films ticked, set progress and an occasion's thank-yous); a card for each tab (Collections, Items,
Sets); "Private by default"; and "Ready when you are." with Log in and the catalog credits. **Log in is the same green
primary button everywhere.** Phone and laptop have **the same content**; on a laptop the words sit left and the big
jar (about 300 px) right, the steps and tab cards in rows of three. The **log-in page:** the wordmark top left (back to
the front page), the jar (80 px) over "Welcome back" and the form; Create account stays on it. On a laptop, a panel
with the big jar beside the form.

### Saved, after a review card

As D's board: "Saved" with a check fades in; the item's frame (3b) is **dealt in** (from 60 px below, scaled .82,
turned -9°, overshooting slightly, 900 ms); a line rises under it ("First thing in Toys and building sets", "2 photos
still waiting for you"); **Next photo** (primary) and **View item**.

## 8. Motion

Continuity's rules and table ([03 §1.7](sister-app/03-design-system.md#17-motion)) apply as they are: motion only marks a
change, 100 to 250 ms except one celebration, plain CSS, and **everything stops under `prefers-reduced-motion`**
(information never depends on it). Provenance adds:

| Motion | Spec |
|---|---|
| Bar title | fades in 150 ms once the big title scrolls under the bar |
| Tab tap | Continuity's bounce (1 → .86 → 1.08 → 1, 150 ms) |
| Floating + | slides out of view on scroll down, back on scroll up or stop, 200 ms ease-out; stays put under reduced motion |
| Group fold | chevron 90°, 150 ms; the group's tiles appear without animating height |
| Saved | the deal-in above (900 ms, the one long motion); "Saved" fades 1.1 s; the line rises 600 ms after a 900 ms delay |
| Set progress | Continuity's ProgressBar fill (600 ms from 0 on mount) |
| Tile press | scales to .97 while pressed, 150 ms ease-out (V4) |
| Item opens (V4) | **the tile grows into the item page's photo frame**, in every list (Items in any grouping, Just added, a collection's things, a set, an occasion or a person), 320 ms, `cubic-bezier(.2,.8,.2,1)`; Back shrinks it into its tile and restores the scroll |
| Collection opens (V4) | **the tile grows into the cover band** (§7 A collection), 320 ms, the same curve, clipped to radius 16 while it moves; Back reverses it |
| Cutout arrives (V4) | the photo cross-fades to its cutout, 250 ms |
| Cutout working (V4) | its thumbnail pulses, opacity 1 to .6, 1.2 s, while it is being cut out |
| Photo drag (V5) | the lifted photo scales to 1.06 with a shadow; the others slide aside, 200 ms ease-out (§6.5) |
| Viewer (V5) | fades in over Edit, 200 ms; Turn 200 ms as on the item page |
| Hold (V5) | the tile lifts (scale 1.04, a shadow), 150 ms; the menu fades and scales in from .96, 150 ms; a tick pops in, 150 ms; the bottom bar slides up, 200 ms |

**The two grows (V4)** are View Transitions (`document.startViewTransition`, one shared `view-transition-name` on the
tile and its target at a time). They are the second exception to 100 to 250 ms, after Saved, because the movement is
the point. Where View Transitions are missing, or under reduced motion, the page simply changes.

## 9. Open, and later

- ~~**S15:** are sets made by users shared or private?~~ Private (Ethan, 2026-12-04; [batch C plan](BATCH_C_PLAN.md)):
  owner-only, its typed pieces private names, never shared works; ready-made checklists are shared catalog sets, written
  only by the server. Built in S15a ([record](../progress/s15a-sets.md)).
- **Later:** Continuity's six themes in an Appearance picker (light versions of them were only derived for the canvas);
  catalog cover art as an optional extra picture; a mascot.
- **Rejected along the way:** a sheet per photo, a ⋯ menu on each photo, and tools popping up under a photo (V5);
  deleting things from a collection's page (V5); tile shapes that follow the object (one tile wins); a Show-missing switch inside
  collections; sets in the laptop rail; the sparkle logo; an Add tab.
