## T3: feedback primitives, Message, StatusChip, Chip, Skeleton, ProgressBar, Segmented and Switch (built, waits for Ethan's check)

Branch `t3-feedback`, stacked on `t2-components` (batch run D). Builds [00-SYNTHESIS](../docs/sister-app/00-SYNTHESIS.md) T3 =
[03-design-system](../docs/sister-app/03-design-system.md) S22, to [VISUAL_DIRECTION](../docs/VISUAL_DIRECTION.md) §6 (shared
components, as far as chips, messages, skeletons, progress, segmented controls and switches) and §8 (motion).
Migration: none. Intake prompt: unchanged (v4).
Commit: see the branch. PR: none yet.

### What was built

- **The seven primitives** in `components/ui/`, copied from Continuity in plain JS (03 §6.3): `Message` (tones info, warn, stop,
  good; an icon for every tone; a stop message is `role="alert"` unless told otherwise; an `action` slot for "Try again"),
  `StatusChip` (good, warn, neutral, accent), `Chip` (modes single = radio with `aria-checked`, multi = `aria-pressed`, add,
  action, static; 44 px tall, `compact` 36), `Skeleton` (line, block, circle, card, and the new **`thumb-row`**: a 58 px
  thumbnail at radius 10 and two lines, VISUAL_DIRECTION §2.3; one spoken label, shapes hidden), `ProgressBar` (fills from empty
  on mount, 600 ms; `aria-valuetext`), `Segmented` (a radiogroup: Tab reaches the chosen one, arrows, Home and End move and
  choose) and `Switch` (`role="switch"`). `lib/motion.js` has `motionWanted()` (false under reduced motion) and `percent()`.
- **Every `.notice` is a `<Message>`** (all 37 uses, error to stop, warn to warn, info to info). Existing `role="status"` stays as
  `live="status"`; every stop is an alert now, including ones that had no role (CategoryFields, ConfirmSheet, the photo error, the
  catalog's "unavailable" is a warn). "Try again" buttons moved into the `action` slot. The conflict panel and the duplicate
  prompt keep their own content inside a Message (alert; the duplicate prompt takes the `copy` icon). "Save without sharing"
  sits in the action slot of its warning. The two form-level lines in "Add from photos" ("One item goes with a barcode", "Only
  photos of one item stack") are Messages (stop), not `.field-error` lines.
- **Tag pills are `StatusChip`s:** "Many items", the stack label and the occasion on a waiting photo (neutral); "Best match" in
  the catalog choice (accent). The photo overlay tags (Main, "N photos") are photo tags per §2, not chips, and stay.
- **"Loading…" is a Skeleton** with a spoken label: Items (thumb rows inside the list card), the item page, the review page, the
  category list, "Preparing the card/list" (intake card, grid, scan) and "Searching TMDB". "Load more" shows the Button's
  spinner (`busy`) instead of "Loading…". "Checking…" (polling, `aria-live`) and "Looking up {code}…" are status lines, not
  loading placeholders, and stay.
- **The upload bar is `ProgressBar`** (label "Uploading name.jpg", value text "40%").
- **Segmented:** sign in | create account (was `.tabs`), Sealed? on the item form (three choices; `flagged` gives it the AI's
  dashed edge), and "Each photo shows" in Add from photos (disabled while uploading or with a barcode).
- **Chips:** the AI's follow-up answers and the grid's Sealed/Opened are `Chip mode="action"` in a `group` named by their
  question. CatalogMatch's candidate radios and its tickable films stay native radios and checkboxes (a multi-select, not
  chips).
- **Legacy rules deleted:** `.notice*`, `.seg*`, `.chip*`, `.chips`, the scoped `.tag`, `.chip.sm`, `.upload-bar`, `.tabs`.
  `pv-shimmer` is the one new keyframe. The reduced-motion rule is the one T1 left, and it covers the shimmer, the bar fill, the
  switch and the chip hover.
- **`/kit`** has a section for each, in every state (a message of each tone and one with an action, chips of every mode, the
  segmented looks and states, the switch off, on and disabled, every skeleton, the bar with Reset and More buttons).
- **Tests:** `lib/feedback.test.js` (10): no legacy class or rule or "Loading…" anywhere; every Skeleton has a label; every
  Message has a known tone and an icon that exists, and a stop is never given a quieter role; chips, segmented and switch
  report state and have the keys; sets of chips sit in a radiogroup; the three Segmented uses; the upload bar's label and value
  text; reduced motion; `motionWanted` and `percent`; `/kit` shows all seven.

### Decided here (tell me if you want it the other way)

- **The info Message's default icon is `info`** (a circled i), not Continuity's `refresh` (which 03 copies); the spec says
  nothing about it.
- **Segmented's track is `field`, not `card`** (Continuity's), because sign-in and the item form put it on a card, where `card`
  on `card` vanishes. It adds `flagged`, `disabled` and `labelledby` props that Continuity's does not have.
- **Sign in | Create account is a radiogroup now,** not a tablist (Continuity's Segmented is radios). Same keys, and it reads
  "radio, checked" to a screen reader, not "tab, selected".
- **The follow-up and Sealed/Opened chips are `action` chips in a `group`** (changed in the review): a tap answers at once and the
  question goes away, so there is no checked state and no radio. All are 44 px; the grid's pair may wrap at 390 px.
- **The Switch is built and shown in `/kit` but used nowhere.** A boolean category field and the Sealed? choice are form values
  saved with the card, not settings that apply at once, so they stay native checkboxes and the Segmented. `.check` stays.
- **`ProgressBar` has no `segments` variant** (Continuity's season pieces); nothing here needs it. The bar's track is `line` at
  10%, as Continuity's `.bar`.
- **`Switch` uses `transition-all`,** not `transition-[left,background-color]`: `classes.test.js` cannot see a comma inside a
  Tailwind class (it escapes it) and reports it as missing.
- **`motion.js` has `motionWanted` but no `data-animations` switch,** since there is no animation setting in Provenance.
- **The conflict panel's text is `text`, not the warning colour,** inside its Message, so the diff reads as before; its heading
  keeps the warn Message's tint around it.
- **The photo-picking and stack screens (U2's) were only touched where they used the legacy classes.** The stack tile's `.check`
  mark and the photo strip are unchanged.

### Where it differs from the plan

- 03 S22 says to replace the `.tag` pills with StatusChip; the photo overlay tags stay as photo tags (VISUAL_DIRECTION §2, §6.2).
- 03 S22 says `Chip mode="single"` in a radiogroup for the legacy chips; the one-tap answers are `action` chips (no checked state to
  report), and the tickable films and candidate choices stay native (above).
- `thumb-row` is 58 px (spec) while Items' real thumbnails are 48 px until U4's list rows, so the Items skeleton is a little
  taller than the list it stands for.

### Checks

- Backend 529 passed, 15 skipped (unchanged, no Python change); frontend `npm test` 166 passed (151 + 15 new, 5 in the review fix); `npm run build`
  passes (check_colors ok: 2 schemes, 60 source files). DB tests not run: no database change.
- **Browser walk** (local Supabase, fake worker and fake catalog, `EMBEDDINGS_FAKE`, nothing paid; Chrome at 1920 dark, then
  390 and 1280 px same-origin iframes, light by turning off the dark media rule, dark by the device): `/kit` top to bottom (390
  light, 1280 dark, 390 dark messages); a failed sign-in (stop message with its icon, alert); Create account by keyboard
  (ArrowRight on the Segmented moved and chose it, and made an account); Add item with a 320-character name (the stop message
  and its alert), Sealed? as a Segmented (flagged look on `/kit`); Add from photos: two photos stacked, then "Many items" (stop
  message, the arrow key moved the mode back); a photo upload with the request held back (the ProgressBar at 0 with its label,
  then it finished); Items and the item page with fetch delayed (the Skeletons, with their spoken labels); a film card (Tab to a
  chip and Enter answered "Opened" and the Segmented followed; "Best match" chip; "Searching TMDB" skeleton); a shelf card (the
  Sealed/Opened chips, 36 px); the conflict panel (a stale save, light and dark); the review card at 1280 light.
  Reduced motion: with `matchMedia` forced to "reduce" and the media rule applied, the shimmer's `animation-name` was `none`,
  the bar showed its 60% at once and its transition was 0 s; without it the fill ran 0 to 205 px over about 0.5 s.
- Found and fixed in the walk: the conflict panel's whole body took the warning colour (now `text`); the catalog's search
  skeleton drew thumbnails where the real choices have none (now two blocks); the grid's Sealed/Opened chips wrapped at 44 px
  (compact); the item page's loading skeleton had a second empty status (now hidden).
- Review: pending (fresh reviewer).

### Review

Fresh Opus reviewer, medium effort (the swaps kept their behaviour): 8 findings, 7 fixed (each with a test or a source check),
1 the lead's (hours).

1. **Important:** the follow-up and Sealed/Opened chips were `single` chips in a `radiogroup` with nothing ever checked: a false
   radio group. They are `mode="action"` chips (no role) in a `role="group"` with the same `aria-labelledby`. Test: no radio role
   or `mode="single"` there; the clicks still emit the answer and patch the row.
2. (Nit) The grid's Sealed/Opened chips were `compact` (36 px), under 44. Now full size; the row may wrap at 390 px. Test: no
   compact chip in either file.
3. (Nit) The upload bar lost the processing pulse. While `processing` it is labelled "Processing name", its value text is
   "Processing", and it pulses (`animate-pulse motion-reduce:animate-none`). Test: the label, value text and class.
4. (Nit) ProgressBar's fill was 600 ms always. 600 ms is now only the first fill from empty (`first` class); a later change is
   150 ms (03 section 1.7). Test: both rules and the watch that clears `first`.
5. (Nit) Every stop Message was an alert, including ones present on load or inside an alert dialog. `live="none"` on sign-in's
   "Supabase isn't set up", the category-fields load error, the photo error and ConfirmSheet's error. Test: those four.
6. (Nit) A filled `role="status"` may not be announced. Skeleton's container is `aria-busy="true"`; the spoken label stays.
   (A change of the live text would need a mounted live region; noted, not built.) Test: the attribute.
7. (Nit) Segmented's arrow focus used the `v-for` ref array (order not guaranteed). It now queries its own root for the radios.
   Test: the source.
8. Hours: the lead's.

The test for "a stop is never quieter" now forbids `status` and lists the four `none` cases above.

### Not checked, and not done

- The Message with an icon and the action slot on a real network failure (a failed Items load, the review page's "Try again"):
  only built and read in the code, plus `/kit`. The catalog's "unavailable" warning and "already saved" Message were not
  triggered in the walk.
- The duplicate prompt (Message with the `copy` icon) was not triggered (needs two near-identical releases).
- Reduced motion was emulated (forced `matchMedia` and the media rule applied as a plain rule), not set in the device.
- A real phone and iPhone Safari; `Chip`s with VoiceOver; screen-reader speech of the Skeleton labels and the bar's value text.
- The grid and the card at 320 px; the Switch in a real setting (none yet).
- After a follow-up chip is tapped, its button is removed and focus drops to the page (as before T3). A keyboard user loses
  their place; moving focus to the next chip or the form would fix it.

### For Ethan to check

1. `npm run dev`, open http://localhost:5174/kit in your light and dark: Messages (an icon on every tone), chips, the
   segmented controls (try the arrow keys), the switch, the skeletons and the bar (Reset then More). Do the tones read right,
   in particular **good** (it is the scheme's blue in dark) and the **stop** edge?
2. A wrong password on Sign in, a name over 300 characters on Add item, and a stack with "Many items" chosen: each shows a
   message with an icon.
3. Sign in with the Create account tab by keyboard. Add from photos: the "Each photo shows" control is the segmented look.
4. Question: is a 58 px thumb-row skeleton right for Items now (the list still has 48 px thumbnails until U4)?

### Later

- U4 (list rows and thumbnails) makes Items' real thumbnails 58 px; U2 restyles the stack tiles and the photo strip.
- Move focus after a follow-up chip is answered.
- `Switch` has its first real use in S14/S15 settings, if any; otherwise it stays in `/kit`.

**Model:** Sonnet. **Hours:** 0.5: agent time 14:45 to 15:04 on 2026-12-03, batch run B part 5, rounded up. **OpenAI spend:** $0.

**Hours, adjusted 2026-12-09:** 0.25 in the log (was 0.5). All of its agent time ran while Ethan was photographing the demo items (D1 part 3), so it is split with that row. See [the overlap audit](log-overlap-audit.md).
