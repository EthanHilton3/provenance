## V4: Items and Collections that wow (done)

Branch `v4-wow-mockups`, from main at d5f3c63. Plan session (mockups only, no app code). Migration: none. Intake prompt:
unchanged.

### What was built

- **A private design canvas** owned by Ethan and not shared:
  <https://claude.ai/artifact/1sBGnJ8pzjCf1CroYLDkha>. Its top row, **E, "Today's spec, plus the changes you kept
  (round 2)"**, phone and laptop, is the result and is what the spec now says. The rows under it are history: T
  (today's spec as built), A (Shelf), B (Gallery, fixed after a broken first render), C (Lightbox, replaced), D (the
  cutouts row).
- **Ethan's own item photos** on the canvas (uploaded to the private canvas only; none in the repo). Each was checked
  for hands, labels and places, and their metadata stripped.
- **Background removal tried for real:** rembg with `birefnet-general` (MIT) on 55 photos, on the laptop CPU, about
  42 s a photo, $0. Every cutout was then re-framed (trimmed to the object, fitted and centred), which made wide things
  about 18% bigger (the Yu-Gi-Oh! tin, a game mat) and left tall ones as they were.
- **Research:** how about 50 well-designed sites and apps show collections and products (photo-first tiles, cut-out
  objects on soft colour, shared-element transitions, restraint with motion), brought back as principles for the rows.
- **[docs/VISUAL_DIRECTION.md](../docs/VISUAL_DIRECTION.md), changed 2026-12-09:** §1's V4 table; §6.2 (collection
  meta "15 things", a tile showing a cutout); a new §6.4 (cutouts: choosing, making, progress, Adjust); §7 A collection
  (the cover band, "Collections inside"), Items (Just added), the item page (slides, arrows, dots, the switch, the
  wash, thumbnails that follow, Edit's Cut out and Adjust); §8 (tile press, the two grows, the cutout fade and pulse).
  No token changes.
- **CLAUDE.md E:** the one exception to "the model never writes to the database" (the cutout worker).

How the rounds went:

1. **Three directions** (A Shelf, B Gallery, C Lightbox), phone and laptop. Ethan: not Lightbox; he wants to scroll
   down through every collection; B had rendered badly (fixed).
2. **Research and cutouts:** the 50-site findings, real cutouts tried, D mocked, A to C redone with cutouts. Ethan liked
   A most but it was too close to today; he loved the cutouts; the hover flip was too much (it fires while scrolling,
   and phones have no hover).
3. **E, round 1:** today's spec beside seven changes (grow into the item page, swipe photos, Just added, display
   covers, press and hold, clearer meta, the colour wash).
4. **E, round 2:** kept the grow (and added one for collections), photos as slides for any number (swipe and arrows),
   Just added moved to Items, display covers and press and hold dropped, "15 things · 3 limited", the wash, bigger
   cutouts.
5. **Locked:** choose per photo which get a cutout, the bigger local model even though it's slow, a progress line on
   the item page, and crop and zoom per photo for the cutout and the original separately.

### Decided here (tell me if you want it the other way)

- **Cutouts are stored trimmed to the object and framed when shown**, with the drop shadow in CSS, so Adjust only
  stores numbers. (The mockups baked the framing and a contact shadow into each file.)
- **Framing shows on tiles, covers and Just added only;** the item page always shows the whole photo, so nothing is
  ever hidden there.
- **"Cut out · As taken" on the item page is for that view only**, like Turn. The saved choice is the Cut out switch in
  Edit; turning it off keeps the cutout file, so turning it on again is instant.
- **The main photo is cut out first**, one photo at a time; "Waiting for the cutout worker" after two minutes with no
  change.
- **The worker may save a cutout and its status** (Ethan asked for the photo to be cut out, the original is kept and
  "As taken" switches back), never facts about the item. Written into CLAUDE.md E.
- **The two grows run 320 ms**, a second exception to Continuity's 100 to 250 ms (the first is Saved), because the
  movement is the point; none under reduced motion.
- **Just added is the 8 newest things**, hidden while searching or filtering.
- **" · 3 limited" waits** until limited editions are recorded (PROGRESS.md "Later" already notes nothing records one).
- **The build is two sessions,** cutouts first so Ethan can run them on his demo photos soonest: **V4a** (the data,
  the worker, the switch, the progress line, tiles with cutouts) from main, now that batch U's item page is merged; then **V4b** (the grows, slides, wash, Just added, the cover band, the meta wording, Adjust), no
  migration.

### Checks

- The canvas logic was run in Node (the canvas can't be rendered here): collection metas, the collection grow names
  on open and close, the tin's 8 slides and its switch, Metroid's 15 slides and dots, Back restoring the screen and the
  scroll.
- Paid runs: none. OpenAI $0. Background removal ran locally at no cost.
- A version of the canvas appeared that this session didn't make (`1796834026-d4bd`, likely from the photo uploads);
  the E boards were replaced over it. Ethan told about it.

### Not checked, and not done

- The canvas wasn't looked at on a real phone by this session; Ethan viewed it.
- No app code. The rembg model (973 MB, in the user's home folder) stays, for V4a's worker.

### For Ethan to check

1. Read VISUAL_DIRECTION §1's V4 table and §6.4: they say what you picked.
2. Run V4a, then V4b (or both as one batch run), never alongside batch run D: they share the local database
   and edit the same pages.

### Later

- A faster, smaller model as a choice if 42 s a photo is too slow, or running the big one on a GPU.

**Model:** Opus. **Hours:** 2.0 (1 h 47 min; a 40-minute wait for the model download is left out, as a pause) (from session timestamps, pauses over 15 minutes removed). **OpenAI spend:** $0.

**Hours, adjusted 2026-12-09:** 1.25 in the log (was 2.0). 64 minutes ran at the same time as U-check, so that time is split with that row. See [the overlap audit](log-overlap-audit.md).
