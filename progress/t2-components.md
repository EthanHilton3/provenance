## T2: Continuity's component layer, Icon, Button, Card, page-col and /kit (built, waits for Ethan's check)

Branch `t2-components`, stacked on `t1-tailwind` (batch run D). Builds [00-SYNTHESIS](../docs/sister-app/00-SYNTHESIS.md) T2 =
[03-design-system](../docs/sister-app/03-design-system.md) S21 steps 1 to 7, to [VISUAL_DIRECTION](../docs/VISUAL_DIRECTION.md)
§2.3 (shape and space) and §4 (icons).
Migration: none. Intake prompt: unchanged (v4).
Commit: see the branch. PR: none yet.

### What was built

- **Continuity's `@layer components` block in `style.css`** (03 §6.1) replaces the legacy `.btn*`, `.card`, `.input` and label
  rules, so every button, card and field restyles with no template edits: `.btn` (46 px, 44 px for `.btn-sm`, `no-underline`),
  `.btn-primary` (glint from `--pv-btn-glint`), `.btn-soft`, `.btn-quiet`, `.btn-danger`, `.btn-danger-quiet`, `.btn-sm`,
  `.btn-block`; `.lit`, `.lit-accent`, `.lit-warn`, `.lift`; `.card` is `lit rounded-card` (the edge is still drawn once, by
  the shadow) and `.card-pad` is `p-4`; `.field` with `.input` as its alias (ring field, 48 px, date and select rules);
  `.form-row` (8 px gap) with its label span as `text-sm font-semibold text-text/85`; `.eyebrow`, `.page-col`,
  `.page-col-wide`, `.page-title`, `.page-lede`. The elevation values are the scheme's `--pv-shadow-*` tokens, none written
  inline; `schemes.css` gained `--pv-shadow-top` (the lit edge the two ringed cards keep).
- **Pages:** `App.vue`'s `<main>` is `page-col` (`page-col-wide` on the review route); every page `h1` is `.page-title`
  (34 px, 38 from 1024, Fraunces), the sign-in and Items sublines are `.page-lede`; the Items screen's "Add from photos" card
  uses `lit-accent` when photos are waiting (the scoped border rule is gone). The top bar and the floating button line up
  with the column through `--pv-col-edge`.
- **Icons:** `components/ui/icons.js` (the stroke glyphs: status, controls, plus camera, photos, barcode, box, tag, gift),
  `Icon.vue` (default stroke 1.8), and `TabIcon.vue` with the three tab icons exactly as §4 draws them (curio cabinet, keepsake
  box, checklist; resting lines, active 30% fill) and the plus badge for the box and the cabinet. Every inline SVG (the
  camera, photos and barcode buttons, the Items rows, the empty state) and every text chevron (back links, Items rows and
  group headers, "More details", the category path lines) is now an `Icon`.
- **`Button.vue` and `Card.vue`** (03 §6.3, in plain JS; Button also takes `danger-quiet`), for new code.
- **`/kit`:** `views/KitView.vue`, added to the router only under `import.meta.env.DEV`: the button looks and states, cards
  (and the old class names), fields (text, select, date, textarea, `.input`, a flagged one), the tab icons resting, active and
  badged, and every icon.
- **Tests:** `lib/components.test.js` (5: the classes exist; every button look is at least 44 px by its rule; every icon a
  template names exists; no text chevron or inline svg outside the logo and the icon components; `/kit` is dev-only).
  `lib/classes.test.js` now also counts what Tailwind generates (utilities the templates use and the component classes), so a
  misspelt utility is caught, and its hand-kept utility list shrank to the router's classes and two markers.

### Decided here (tell me if you want it the other way)

- **Page titles are 34 px everywhere** (`.page-title` on every `h1`), per §2.2. A long item name takes three lines on a phone.
  The item page is the one place this may feel big; U3 redesigns it.
- **`tag` and `gift` are drawn by me** (simple line shapes) because 03 lists them and the spec does not draw them. Nothing uses
  them yet. See the question below.
- **`.form-row > span:not(.muted)`** is the label rule: a hint under a field is a span with `muted`, and the plain rule would
  make it bold like a label (it already did, since T1). Hints are now plain muted lines.
- **`.fab` keeps its own legacy rule** (round, the old shadow, 52 px); the floating + is U1's. The page's bottom padding stays
  96 px under the legacy `.page-col` line so the Items list clears it.
- **The kit's cards for the tab icons draw the badge in `fill-card`** (a prop, `badgeFill`, so a menu on another surface can
  pass its own).
- **Category paths stay text** ("Video Games › Games" in `categories.js`, `categorySearch.js` and so in the name fields' words,
  and the iPhone instructions string in `BarcodeScanner`): they are data and prose, not chevrons. The decorative ones next to
  them (the parent name in Items and the category picker) are icons.
- **Back links** are `<Icon chevron-left> Back` and `margin-left: -18px` (was -12) so the arrow lines up with the column edge.
- **Legacy `.chip`, `.seg`, `.notice*`, `.check` stay** (T3 replaces them). Continuity's `.chip`, `.bar` and `.bubble*` were
  not copied.

### Where it differs from the plan

- 03 S21 step 5 says to copy Continuity's four tab icons and glyph stroke 2; the spec's three icons and stroke 1.8 are built
  instead, and 03's step 5 and gap-table row are corrected in this branch.
- The page column is 672 px wide below 1024 (Continuity's `max-w-2xl`), not the legacy 640, and 920 px from 1024 (1040 for
  the review screens), which was 640 and 1040 before.

### Checks

- Backend 529 passed, 15 skipped (no network); frontend `npm test` 151 passed (139 + 5 new + 7 in the review fix); `npm run build` passes
  (check_colors ok: 2 schemes, 52 source files). DB tests not run: no database or Python change.
- **Browser walk** (local Supabase, the existing fake-worker data, nothing paid; Chrome at 1568 px, 390 px and 1280 px as
  same-origin iframes, light by turning off the dark media rule, dark by the device): `/kit` top to bottom in both schemes;
  Items (390 light and dark, 1280 light); Add from photos (empty); a game card and a film card with the AI's question and
  flagged field (390 both, the game also at 1280 dark); an item page; Add item (the lower half); Scan; Sign in (both
  schemes). Buttons: measured every `button`, `.btn`, `summary` and label button on Items, Add item, Scan, Add from photos,
  About, an item page and a review card: none under 44 px (46 and 44 as designed). Sign-in inputs are 48 px.
- Found and fixed in the walk: the hint under a field (a `muted` span in a `.form-row`) showed as a bold label (see above).

### Review

Fresh Opus reviewer, medium effort (`/kit` confirmed dev-only): 10 findings, 9 fixed (each with a test or a browser check), 1
accepted.

1. **Important:** `.form-row > span:not(.muted)` (0,2,1) beat `.field-error` and `.flag-note`, so errors and flag notes rendered
   as labels. The label rule is now `.form-row > span:first-child`. Test: `components.test.js` (the selector, and that every
   form-row in ItemForm and CategoryFields starts with its name span).
2. **Important:** `.btn` had lost the legacy `min-width: var(--tap)`, so the Remove "✕" was about 42 px wide. `.btn` has
   `min-w-11`; the three "✕" buttons (IntakeGrid, IntakeStacks, UploadList) are `<Icon name="close">` with their aria-labels.
   Test: the `.btn` rule has the min width; no template has "✕".
3. **Important:** `page-col-wide` is only 672 px below 1024, but the review screens went two columns from 900. Both
   (`IntakeCard`, `IntakeGrid`) now switch at 1024. Test: no 900 px query in either. Browser: at 1000 px the card is one 624 px
   column, at 1100 px two of 476 px, at 390 px one of 343 px.
4. (Nit) The IntakeGrid save bar used `50vw - 504px`; it uses `var(--pv-col-edge)` (66 px at 1100 wide, on the column).
   Test: the rule and no 504. Browser: the variable's value on `.app.wide` was measured, but no group job existed to show the
   bar itself.
5. (Nit) `/kit` was a second `<main>` inside the app's main; it is a `div`. Test.
6. (Nit) `.btn` lost the pointer cursor (a `label.btn` showed an I-beam); `cursor-pointer` added. Test.
7. (Nit) The flagged field rules named only `.input`; they now also name `.field`, with the focus ring. Test.
8. (Nit) `Button` with `to` ignored `disabled` and `busy`; it now sets `aria-disabled`, leaves the tab order and takes
   `pointer-events-none opacity-40`. Test (source check).
9. (Nit) `.lift:hover` replaced the whole shadow, so a ringed card lost its ring; `.lit-accent.lift:hover` and
   `.lit-warn.lift:hover` keep it. Test.
10. (Nit, pre-existing) `--pv-col-edge` uses `50vw`, which includes the scrollbar, so on Windows the top bar sits about 8 px
    off the column. Accepted; under Later.

Also seen, not in the review: the stack tile's Remove button (`IntakeStacks .remove`) sets `min-height: 32px` in its own
scoped style, over the photo; it predates T2 and is left.

### Not checked, and not done

- Add from photos with photos picked, stacked and with waiting cards (P1's stack tiles), and the shared-catalog set choice
  (F5): no new photos were uploaded in this run; those screens use the same `.btn`, `.card`, `.chip` and `.input` classes
  (seen on the film card and the empty Add from photos), and their scoped styles were not edited. Worth a look by hand.
- The empty Items screen (the box icon at 56 px), the item page's edit mode, and Sign in at 320 and 1280 px.
- A real phone, iPhone Safari, the tunnel; the date field's native look on iOS (the Continuity date rule is copied, not
  tried there).
- The `/kit` page was not looked at at 1280 px, and the hover lift was not tried with a real pointer.

### For Ethan to check

1. `Set-Location frontend; npm run dev`, open http://localhost:5174/kit (signed out or in): buttons, cards, fields, tab icons
   and the icon grid, in your light and dark. Do the three tab icons look as you drew them (cabinet, box, checklist, and the
   box and cabinet with the plus badge)?
2. Items, an item, Add item, Add from photos, a card: buttons are rounder and have the new fills, cards have a ring not a
   border, fields are 48 px with a ring, and every page title is the big serif.
3. Question: should `tag` and `gift` stay (placeholders), be redrawn, or be dropped until something needs them?
4. Question: is a 34 px title right for a long item name on the item page, or should that page use a smaller one until U3?

### Later

- The top bar and the floating button are about 8 px off the column on a device with a classic scrollbar (`--pv-col-edge`
  uses `50vw`); U1's frame replaces both.
- T3: Message, Chip, Segmented and the rest (they replace `.notice`, `.chip`, `.seg`). U1: the frame, the floating +, the
  tab bar (it will use `TabIcon`).

**Model:** Sonnet. **Hours:** 0.5: agent time 14:28 to 14:45 on 2026-12-03, batch run B part 4, rounded up. **OpenAI spend:** $0.
