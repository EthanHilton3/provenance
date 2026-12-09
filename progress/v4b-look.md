## V4b: the look (built, waits for Ethan's check)

Branch `v4b-look`, from main at ad736bc (V4a merged). Builds the V4 look in `docs/VISUAL_DIRECTION.md` §6.4 and the
rows it changes in §3 and §6.2 (this batch run's V4b part).
Migration: none. Intake prompt: unchanged. V4a's `20261209120000_photo_cutouts.sql` was pushed to the cloud on Ethan's yes on
2026-12-09 (the dry run showed only that one migration), so the cloud is up to date.
Commit: see the log (`git log --oneline v4b-look`). No PR yet.

### What was built

- **Grows:** a tile (an Items tile or row thumbnail, Just added, a collection tile) grows into the item page's photo frame or
  a collection page's cover band with a View Transition, 320 ms `cubic-bezier(.2,.8,.2,1)`, clipped to radius 16, and
  reverses on Back to the same tile (the list's scroll restored first). Plain change under reduced motion or without
  support. `lib/grow.js` (pure planning: `planGrow`, `pickCandidate`, `supported`; runtime: `installGrow(router)` in
  `main.js`), `style.css`' no-preference block, `data-grow-target` on the frame and the band, `data-tile` and
  `data-thumb` on the sources. `lib/scrollRestore.js` gained `scrollIdle()`.
- **Tile press:** `scale(.97)` over 150 ms in `Tile.vue`, no-preference only.
- **Slides:** `ItemPhotos.vue` rewritten as a scroll-snap row of slides (swipe on a phone, arrows and arrow keys on a
  laptop), the tag "Main photo · 1 of 8" / "Photo 3 of 8", dots, a thumbnail row that scrolls to follow, Turn and Full
  screen per slide. V4a's progress line, pulse and cross-fade are kept. Pure logic in `lib/slides.js`.
- **Cut out · As taken:** a switch top right of the frame, this view only (not saved), on photos with a cutout.
- **Colour wash:** 560 px radial gradient of the item's tint, 45% fading to nothing by 72% (`tintWash` in `lib/thumb.js`).
- **Just added:** the eight newest on Items, tiles 128 px (176 on a laptop), "Today" / "Yesterday" / "Dec 3"; hidden while
  searching or with nothing to show. `components/JustAdded.vue`, `lib/justAdded.js`.
- **Cover band:** `components/CoverBand.vue` on a collection page, radius 22, 150 px (220 on a laptop): the uploaded
  cover, or the cover things side by side each whole on its tint, or the tint alone.
- **Wording:** a collection's meta is "15 things" (" · N limited" only once recorded); the stat is "Collections
  inside". Old text fixed in PROGRESS.md, DEMO.md, DESIGN.md (twice) and the `collections.py` comment.
- **Adjust in Edit:** `components/item/AdjustSheet.vue`: per photo, a 4:5 tile preview, a Cut out · As taken switch
  (when it has a cutout), drag and pinch, a 100 to 300% slider on a laptop (mouse wheel and arrow keys too), Reset, Done.
  The maths (`clampFraming`, `dragFraming`, `pinchFraming`, `framingToSave`, `photoLook`) is in `lib/cutouts.js`; it is
  saved with Edit's Save through the existing `PATCH /photos/{id}` framing fields (`api.setPhotoFraming`). Tiles, the
  cover cache (`lib/photos.js` `coverPicture`) and the item frame draw the framing.

### Decided here (tell me if you want it the other way)

- **Dots are not tappable;** the thumbnails are the way to jump. Their colour is the text colour at 25% (white vanished
  on the light theme).
- **Closing Adjust any way but Done discards;** Done holds the change until Edit's Save (so Cancel on Edit drops it).
- **The Adjust slider shows only on a laptop;** on a phone pinch, drag and (for a mouse) the wheel and keys do it.
- **Pan limits:** the thing can't be dragged past its edge: a photo as taken stays covering the tile; a cutout may move
  up to half a tile off centre.
- **Just added hides only while searching.** Sorting or grouping is not a filter, so the row stays.
- **A grow never freezes the page more than 1.2 s;** if its target hasn't appeared by then, the page changes plainly.
- **Back reverses only to the list the grow came from.** Arriving by a link, a reload or a different route is a plain
  change.
- **"N limited" is wired but nothing feeds it yet** (limited editions aren't recorded), so the line says "15 things".
- **Slides keep the blur and cutout layers only for the current slide and its neighbours** (cost on a long strip).
- **The cover band shows the cover things whole, without their saved framing,** and skips a cover thing with no photo.
- **The item page frame still shows the whole photo** (contain), as before; framing shows on tiles and thumbnails.
- **Items rows stay 58 px;** a row grows from its thumbnail.
- **Two small layout fixes beyond the brief:** `.stack` and `.item-page` are one `minmax(0,1fr)` column (an unconstrained
  grid let the thumbnail row widen the whole page on a phone).

### Review fixes (a fresh medium review of 6737784, no spec differences)

1. **A Back grow with no tile.** A `router.replace` (Delete from More, a 404) is no longer planned as a grow (`planGrow`
   takes `replace`; `installGrow` notes `router.replace` and push-with-replace and clears the note after every
   navigation), and Back looks for its tile once and settles at once if it isn't there (`waitsForTarget`).
2. **A deleted main photo's cutout on tiles.** `setCover` always rewrites `coverLooks` (null-safe), and a failed read in
   `pump` deletes it.
3. **Just added's "Today".** `now` is a ref refreshed on `visibilitychange` and window focus.
4. **Adjust's stale fingers.** The pointers and the gesture start are cleared when the sheet opens or closes, and
   `lostpointercapture` ends a touch like `pointercancel`.
5. **Links that don't grow.** `growableClick` skips `target` other than `_self`, `download`, `rel="external"` and clicks
   already prevented.
6. **`sameFraming` with its version.** `photoChanges` compares each side under its own clamp.

Review fixes' run: DB 476 passed, backend 930 passed (14 skipped), frontend 634 passed, `npm run build` passes. The fixes
are covered by unit and source tests; the replace and Back cases were not re-walked in the browser.

### Where it differs from the plan

Nothing known. The collection tile's meta change (§2 of the brief) was already partly there; only the wording moved.

### Checks

- Frontend: 634 passed after the review fixes (626 at the first commit; 8 new for the fixes), `npm run build` passes (includes the colour check). Backend: 930 passed, 14 skipped (none new). DB: 476 passed (none new).
  The 2 tests that failed on the CRLF working tree before this part (`giversReview`, `uCheck`) pass once the files I edit are LF.
- Browser walk (local, fakes, Chrome): laptop width and 390 px (two iframes, since the window would not resize). Grows
  forward and back from Items, a row, a collection tile and a nested collection, with the list's scroll restored; slides
  by arrows, keys, thumbnails and scrolling; Cut out · As taken; Just added (and its search hiding); the wash; the
  cover band (150 px phone); Adjust drag, wheel, slider, Reset, Done, Save, and the tile showing it. It found and I
  fixed: the arrows showing on a phone, a narrow Adjust switch, the frame widening on a laptop and the page
  scrolling sideways on a phone (both the unconstrained grid column).
- Paid runs: none. OpenAI spend $0.

### Not checked, and not done

- A real phone; pinch with real fingers (maths tested, not the gesture); the real cutout model and the cloud.
- The last tidy of the photo section's class (`photos`, same rules as before) was built and tested but not re-walked in the browser.
- Reduced motion was read in the CSS and tested as source, not toggled in the system.
- A browser without View Transitions was not tried.
- No code review was run (a separate reviewer does it).

### For Ethan to check

1. Items, tap a Just added tile: it grows into the photo frame; Back: it shrinks to the tile, the list where it was.
2. The same from a list row's thumbnail and from a collection's tile into the cover band.
3. An item with several photos on your phone: swipe through; the tag, dots and thumbnails follow; Turn and Full screen on
   a later photo. On the laptop: the arrows and the arrow keys.
4. Cut out · As taken on the frame; leaving and returning resets it.
5. Edit, Adjust under a photo: pinch and drag with fingers; Done, Save; the tile and thumbnails show the framing.
6. Hold a tile down: it shrinks a little. Turn on reduce motion in the system: no grow, no press.

### Later

Tappable dots; the band showing framing; the limited-edition count once recorded.

**Model:** Sonnet (batch part). **Hours:** 1.25 (12:58 to 14:06, unattended build, review and fixes; the cloud push ran inside that time; no pauses) (from session timestamps, pauses over 15 minutes removed). **OpenAI spend:** $0.
