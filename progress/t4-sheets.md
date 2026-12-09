## T4: sheets, menus, rows and thumbnails, Sheet, ConfirmSheet, Menu, ListRow, DetailList and Thumb (built, waits for Ethan's check)

Branch `t4-sheets`, stacked on `t3-feedback` (batch run B). Builds [00-SYNTHESIS](../docs/sister-app/00-SYNTHESIS.md) T4 =
[03-design-system](../docs/sister-app/03-design-system.md) S23, to [VISUAL_DIRECTION](../docs/VISUAL_DIRECTION.md) §5 (the frame:
sheets, the laptop dialog and panel), §6 (the tile and thumbnails), §2.3 (58 px, radius 10) and §8 (motion).
Migration: none. Intake prompt: unchanged (v4).
Commit: see the branch. PR: none yet.

### What was built

- **`Sheet`** (`components/ui/Sheet.vue`, with `lib/sheet.js`), copied from Continuity in plain JS. A pull-up sheet with a grab
  handle; a real modal dialog: focus goes in (to `data-autofocus`, else the first thing in the content), Tab wraps inside, Escape
  closes **only the top** sheet (one shared stack), focus goes back to the opener, the page behind is locked. A tap outside or a
  swipe down on the handle and header closes it: **110 px, or 40 px or more at 0.6 px/ms**; less springs back, and a parent that
  declines to close ("Discard changes?") sees it spring back instead of hang off the screen. `dismissible` off (saving) turns
  off Escape, the outside tap, the swipe and the close button; `closeWith="escape"` leaves only Escape. From **1024 px** it is a 560 px
  centred dialog (no handle, no swipe). `variant="panel"` is what U3's Edit needs: from 1024 px a 480 px panel at the right
  edge, full height, sliding in from the side. Motion is the 03 §1.7 table (250 ms up, 200 ms on a laptop) and stops under
  reduced motion.
- **`ConfirmSheet`** (`components/ui/`) replaces the old one. `v-model`, a `message` line (read out with the title), `danger`, `busy`,
  and the `error` prop as `<Message tone="stop" live="none">` in the body (it is already an alert dialog). **A `danger`
  confirm starts on Cancel**; otherwise on the confirm. All six uses (discard a card, a photo (twice), delete an item, delete
  a photo) are `danger` with a `message`.
- **`Menu`** (the More button): Enter, Space or the down arrow opens on the first item, the up arrow on the last; arrows, Home
  and End move; Escape closes it and puts focus back (and does not reach a sheet under it); Tab or a tap outside closes it; a
  `danger` item sits last under a line. **On the item page** it is the ⋯ on the back row: Edit, and Delete (its confirm opens
  with focus on Cancel; focus returns to the ⋯ on cancel).
- **`ListRow`** (a `leading` slot, a title, a grey second line, a note; a button or, with `to`, a link) and **`DetailList` /
  `DetailRow`** (a row that opens its editor in place, or `read-only`). **Items' rows** are `ListRow` with a `Thumb`; **the item
  page's fields** (the category's and the basics) are a `DetailList` of read-only rows (it was a `dl`).
- **`Thumb`** (adapted from Poster): 58 px square by default (or 4:3, or any size), radius 10, the hairline ring over the photo,
  `var(--pv-shadow-thumb)`; with no photo, or one that fails to load, the name in Fraunces on one of six tints made from the
  scheme's roles (`lib/thumb.js`: the same name always gets the same tint). `fill` is for the tile's picture (U4).
- **`/kit`** shows thumbnails (every tint, a broken link, 4:3, 30 px), rows and detail rows, the menu, and sheets: a sheet over
  which a confirm opens, the Edit panel, an Escape-only sheet, a saving sheet that can't be dismissed, and a danger confirm with
  a failing first try (stop message in the body) then a working one. Nothing is deleted there.
- **Tests:** `lib/sheet.test.js` (8: the swipe rule, Tab wrapping, the tint and shapes) and `lib/sheets.test.js` (12: the dialog
  parts, the swipe wiring, the 560 px and panel and header, motion, the confirm, every use is `danger` and the `ui` one, no
  legacy `.sheet`/`.scrim` rule, the menu's keys, the item page's menu, Thumb's spec values, the row swaps, `/kit`).
  `classes.test.js` and the colour check still pass.

### Decided here (tell me if you want it the other way)

- **Sheet's header was the spec's then: Cancel at the left, the title centred** (§5.1), with Continuity's title-left and round close
  button kept as `header="plain"`. **Changed in T5 (Ethan, 2026-12-03): the header is Continuity's;** `header`, `closeLabel` and the
  bar are gone, and ConfirmSheet just leaves the close button off (`show-close` false: its own Cancel is right below).
- **Thumb's radius is 10, not 6.** `rounded-thumb` in the shared preset is Continuity's poster radius; Provenance overrides it
  in `tailwind.config.js` (§2.3). Nothing else used it.
- **ConfirmSheet's buttons are stacked, the yes on top and Cancel below,** as Continuity's (the old one was side by side, Cancel
  left). Every one is `danger`, so each starts on Cancel.
- **The item page keeps its bottom Edit button** (primary) and the Delete button is gone, moved into the ⋯ menu with Edit also
  in it. §7 wants the back row to have an Edit button and More ⋯ with Delete; U3 builds that page, so this is the plain swap.
- **The item page's fields are a `DetailList` inside the old card** (a `field`-coloured box in a `card`), including the
  category's own fields (`CategoryFields` read mode). It reads fine in both schemes; U3 redesigns the page.
- **Items' rows are 58 px thumbnails now** (were 48 px), as T3's skeleton assumed; the row grows to 74 px. The names in a
  thumbnail wrap anywhere (`overflow-wrap`), so a long word breaks mid-word in a 10 px label.
- **A thumbnail under 40 px shows the tint and no name** (a 30 px one cannot hold it).
- **Menu opens down, or up when there is no room,** as Continuity's; it uses `--pv-nav-h` (0 until U1's tab bar) in the room
  sum. Its shadow is `--pv-shadow-pop`, not written inline.
- **Edit panel keeps the blurred scrim** (like the dialog) rather than leaving the page clear beside it. §5.2 says the panel is
  "beside the photo"; whether the page stays sharp is U3's call.
- **The saving sheet regains focus** (new): a button that was focused and then disabled drops focus to the page; when the
  sheet is dismissible again focus goes back in. Continuity's does not.
- **A synthetic pointer is tolerated** in the swipe (`setPointerCapture` in a try), so a walk with emulated events works.
- **Class names with a comma in an arbitrary value** (`pb-[max(1.25rem,env(...))]`, `w-[min(...)]`) are scoped rules
  (`.sheet-pad`, `.menu-list`, `.sheet-dialog`), as T3 found `classes.test.js` cannot see them.

### Where it differs from the plan

- 03 S23 says `rounded-thumb` (6 in the preset); the spec's 10 wins (03 §1.5 and S23 now say so).
- 03 S23 says copy Continuity's Sheet; the header was the spec's Cancel-left, title-centred then (changed to Continuity's in T5; 03's S23 text says so).
- 03 S23 says to add a `leading` slot to ListRow; Continuity's already has one. Added `to` (a link) so the Items swap is plain.
- 03 S23 says "check the poster tints in light mode": checked (below).
- Not built, because they are other sessions': the top bar, tabs, rail, floating +, list top and foldable groups (U1, U4), the
  Filter panel under its button, Edit's content as a sheet (U3), the Account sheet (U1), "swiping down with changes asks first"
  (U3 wires it; the spring-back is ready).

### Checks

- Backend 529 passed, 15 skipped (unchanged); frontend `npm test` 186 passed (166 before; 20 new: 8 in `sheet.test.js`, 12 in
  `sheets.test.js`); `npm run build`
  passes (check_colors ok: 2 schemes, 68 source files). DB tests not run: no database change.
- **Browser walk** (local Supabase, `EMBEDDINGS_FAKE`, backend 8001 and frontend 5174, nothing paid, no worker; Chrome at 1920,
  and a 390 px same-origin iframe, light with `data-scheme="light"`, dark by the device):
  - `/kit` thumbnails and rows in light (tints readable, the 4:3, the broken link, the 30 px one) and dark.
  - At 1920: a sheet is a 560 px centred dialog (handle hidden, radius 28); Tab 6 times from the first chip stayed inside and
    wrapped to Cancel, Shift+Tab went to Done; a confirm opened over it (two panels, roles dialog and alertdialog), **Escape
    closed only the top** (focus back on the button that opened it), the second Escape closed the sheet and focus returned to
    its opener; the page scroll lock came off. The Edit panel was 480 px at the right edge, full height, focus on its first
    field, a tap outside closed it. The saving sheet ignored an outside tap and Escape and had no Cancel; the Escape-only
    sheet ignored an outside tap and closed on Escape. The danger confirm started on Cancel; its first try showed the busy
    button (Cancel disabled), then the error as a stop message in the body (not a second alert).
  - At 390: a bottom sheet (radius 28 on top only, handle shown); with emulated pointer events a **60 px slow drag sprang
    back, 109 px slow stayed open, 50 px in 40 ms (a flick) closed it, 110 px closed it**.
  - The menu by keyboard (ArrowDown opened on Edit, End went to Delete, Escape closed it and focus returned to the trigger).
  - Real item page: Items with Thumb rows, an item with the ⋯ menu (Enter, Down, Enter chose Delete: a confirm, role
    alertdialog, **focus on Cancel**); Escape cancelled and focus went back to the ⋯; Enter, Enter chose Edit (the form);
    Cancel; then a **throwaway item I made (through the API) was deleted** through the menu and the confirm (Shift+Tab to
    Delete, Enter): back on Items, the scroll lock released. The menu open in light at 390.
  - Reduced motion: the stylesheet has the reduce rules for `*` and for every sheet transition (read in the browser's
    stylesheets); the setting itself was not switched on.
- Found and fixed in the walk: the item page's lone Edit button took half the row (now the whole row); a saving sheet lost
  keyboard focus when its Cancel was disabled (now regained).
- Review: done, see Review below.

### Review

Fresh Opus reviewer, medium effort (the six confirms, delete paths, Escape, swipe and Menu roles held): 8 findings, 7 fixed, 1 not
a defect. Frontend `npm test` 191 passed (186 + 5 new), build passes.

1. **Important:** `Thumb fill` did nothing: the root was always `relative`, which Tailwind emits after `.absolute`, and the size
   style was `{}`, so it drew 0 by 0. The root is `absolute inset-0` or `relative`, never both. `/kit` has a filled sample (a 4:5
   box; measured 112 by 140 in the browser). Test: the root classes and the sample.
2. **Important:** closing a confirm and the sheet under it in one tick could restore focus to a button inside the leaving sheet,
   and focus fell to the page. Focus is now restored after the redraw (`nextTick`), and only if the opener is on the page and not
   inside a sheet that is leaving (`canRestoreFocus` in `lib/sheet.js`, which looks for the Transition's `sheet-leave-active`).
   Walked on `/kit` (Discard changes, Discard): focus went to "Open a sheet". Test: `canRestoreFocus` with fakes and the source.
3. **Important (latent until U1):** `parseFloat` of `--pv-nav-h` is NaN once it is a `calc(...)`, so a menu would open under the tab
   bar. Menu now measures a probe element (`height: var(--pv-nav-h, 0px)`) and `menuOpensUp` (in `lib/sheet.js`) decides. Walked with
   `--pv-nav-h` set to a calc: the probe read 56 px and the menu opened up near the bottom. Test: `menuOpensUp` cases and the source.
4. (Nit) after Delete photo the viewer's button is gone, so Cancel or Escape lost focus. Sheet and ConfirmSheet take a
   `returnFocus` function; the photo confirm returns to that photo's thumbnail (`data-photo-id`), else the first. Test: the props and
   the wiring (source). Not walked in the browser: it needs a photo, and none was uploaded.
5. (Nit) DetailRow's label was `shrink-0` with no cap (the old `dl` was `minmax(110px, 38%)`): `max-w-[45%] break-words`. Test: the class.
6. (Nit) the read value was `whitespace-pre-line`, which collapses spaces (a note had `pre-wrap` before): `whitespace-pre-wrap`. Test: the class.
7. (Nit) a read-only row with no value showed the editable "Add" placeholder: it is a dash now. Test: the template.
8. (Nit) "delete the unused `.text`, `.name`, `.sub` rules in ItemsView": **not a defect.** The two intake cards at the top of
   the page (Add from photos, Scan a barcode) use `class="text"`, `"name"` and `"sub"`, and `.intake.pending .sub`. I removed the
   old row's `.item`, `.thumb` and `.blank` rules and kept these three. Nothing changed.

### Not checked, and not done

- A real phone and iPhone Safari: the real touch swipe (only emulated pointer events), the keyboard pushing the sheet up
  (`100dvh`), the bottom safe area, VoiceOver and the modal announcement.
- The Edit panel as Edit: only the kit's sample. The Filter panel under its button.
- A Sheet opened from a Menu item on a phone beside U1's tab bar (there is none yet).
- Reduced motion switched on in the device (only the rules were read).
- The delete of a photo (the photo viewer's own overlay is not a Sheet and was left as it was), the Intake discard confirms
  (same component, not clicked), the 320 px width, a sheet taller than the screen (the body scrolls; not tried with real content).
- The item page's focus ring on a DetailRow link (none exist yet).

### For Ethan to check

1. `Set-Location frontend; npm run dev`, open http://localhost:5174/kit in light and dark: thumbnails (the tints), rows,
   the menu (arrow keys, Escape), then each sheet. (Answered after this check: Continuity's title left and a round close
   button, built in T5.)
2. Open an item: the ⋯ menu, Delete (it starts on Cancel; Enter on it cancels), Edit. On a phone, swipe a sheet's handle down
   (a short drag springs back).
3. Items: the rows are 58 px thumbnails with the tinted name when there is no photo.
4. (Answered after this check: the Edit panel keeps the blur and dim, as built.)

### Later

- U3: Edit as the pull-up sheet / right panel with "Discard changes?" on a swipe or Cancel with changes; the back row's Edit
  button and More.
- U1: the Account sheet, and `--pv-nav-h` for the Menu's room sum. U4: the tile (4:5, `Thumb fill`), foldable groups with 30 px
  thumbnails, the Filter panel.
- The photo viewer on the item page is its own overlay (not a Sheet): it has no Tab trap or focus return.

**Model:** Sonnet. **Hours:** 1.25: agent time 15:04 to 15:24 on 2026-12-03 (with the batch's log and report), batch run B part 6, plus Ethan's review of the report, 15:24 to 16:15; rounded up. **OpenAI spend:** $0.

**Hours, adjusted 2026-12-09:** 0.75 in the log (was 1.25). The transcripts show no activity from 15:24 to 16:15; Ethan was photographing the demo items then (D1 part 3), so that time is split with that row. See [the overlap audit](log-overlap-audit.md).
