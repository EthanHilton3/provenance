## V4c: items as tiles everywhere, cutouts in thumbnails too (built, waits for Ethan's check)

Branch `v4c-items-tiles`, stacked on `v4b-look` at 7f5bf9b (V4b was not merged yet; Ethan chose to stack, in its own git
worktree so V4b's session kept its checkout). Builds DESIGN.md "Build plan" V4c (from the session prompt).
Migration: none. Intake prompt: unchanged.

Hours: 2026-12-09, 14:00 to 14:40, no pauses: **0.75 h** (40 min, rounded up to the quarter).

**Hours, adjusted 2026-12-09:** 0.5 in the log (was 0.75). 32 minutes ran at the same time as the V4 check fixes, so that time is split with that row. See [the overlap audit](log-overlap-audit.md).

### What was built

- **Items' groups are tiles:** each group's things are `Tile`s in the `TileGrid` (2 columns on a phone, 5 on a laptop),
  bound to `coverPicture(id)` (lib/photos.js), so a cutout shows framed as on every tile. The heading keeps §6.3's
  button, count and Open link, now on the page with a hairline under it (as a collection's Everything inside). Loading
  is four tile-shaped blocks. `ListRow` is gone from Items (`views/ItemsView.vue`).
- **The tile's meta line on Items:** `itemTileMeta()` (lib/groupings.js): the category (left out when grouped by
  Category), the condition and "Sealed". `groupLabel()` names each grid for a screen reader.
- **Thumb takes a tile's picture:** `src`, `turn`, `cutout`, `cutoutFraming`, `framing`, so callers pass
  `tilePicture(t)` or `coverPicture(id)`. A cutout shows over the tint at 20% on `field`, in a box 8% in from every side
  (`THUMB_CUTOUT_BOX`, lib/cutouts.js), moved and zoomed by its saved framing, with a smaller drop shadow; a broken
  cutout falls back to the photo; a photo as taken is framed by its own numbers. `data-thumb` now says which version it
  shows (grow.js still finds `[data-thumb]`).
- **Every small picture of a thing passes the cutout:** the folded peeks (Items, a collection's Everything inside, a
  person's "With ‹group›"), the thank-you rows (`thankRows()` now carries the cutout and framings), `TickList` (one
  `picture` function in place of `photo` and `turn`; New collection, Add things, cover picks, Fill this piece) and New
  set's piece picker. The item page's and Edit's photo strips, and a review's photos, stay photos.
- **/kit:** thumbnails with a cutout (default, zoomed, broken, 30 px) and a cutout tile.
- **Docs:** a dated V4c change in VISUAL_DIRECTION (§1, §2.3, §6.2, §6.3, §6.4 "Thumbnails", §7 Items); U4 trimmed in
  00-SYNTHESIS to search and filters (4 to 2.5 h; the U total to 24 h); DESIGN.md's V4c item; a DEMO.md section.

### Decided here (tell me if you want it the other way)

- **A thumbnail's cutout box is 8% from every side**, not the tile's 4 / 6 / 20 / 4: a thumbnail has no name over its
  bottom. The saved framing moves and zooms it from there, so a framed cutout sits about 7% lower in a thumbnail than on
  its tile (the review raised it; kept, as it mirrors the tile).
- **The thumbnail's drop shadow is scaled down** to `0 3px 4px` (the tile's `0 10px 14px` would swamp 58 and 30 px).
- **Items' meta line** is category · condition · Sealed; the row's "source" (where it was bought) is gone from Items.
- **Groups sit on the page, not in cards**, as a collection's grouped things do; tiles in a card looked nested.
- **U4 is now 2.5 plan hours** (server search with `pg_trgm`, the filters with the badge, filters in the address).

### Where it differs from the plan

- Stacked on V4b instead of branching from main after its merge (Ethan's choice). Merge V4b first.
- **Merged with main before the PR**, which by then had V4b (#70) and V4's check fixes (#71). Only PROGRESS.md and
  PROJECT_LOG.md conflicted (both sides kept; the Total is 71.0). One fix where the two met: #71 hands a tapped tile's
  picture to the item page and marked a cutout by `[data-tile-cutout]` only, so a thank-you row's cutout thumbnail would
  have stood in as a full photo; `picturesOf()` (lib/growHandoff.js) now reads `[data-thumb-cutout]` too (tested in
  v4Check.test.js). After the merge: frontend 655 passed, the build passes, and an Items tile into the item page and the
  in-app Back link were walked again (local, fakes). #71 changed no backend or database code, so those suites were not
  re-run.

### Checks

- DB 476 passed, backend 929 passed (15 skipped), frontend 645 passed (11 new in `itemsTiles.test.js`, 4 updated);
  `npm run build` passes.
- Browser walk: local Supabase, a throwaway local user, the fake cutout worker, Chrome at 1920 px and a 390 px frame.
  Items by Category and by Occasion (tiles, meta lines, Open), Fold all (peeks with cutouts), a tile into the item page
  and Back (the list where it was), an occasion's thank-you rows, New collection's tick list, a collection's Everything
  inside peeks and cover picks, New set's piece picker, /kit. No console errors.
- Paid runs: none. $0.
- Not this session's: two frontend tests (`giversReview`, `uCheck`) fail on a checkout whose files are CRLF (they slice
  source on `\n`); one already fails that way in the V4b checkout. With LF files all pass.

### Review (`/code-review` medium): 4 findings, 3 fixed

1. (Pre-existing) **Tiles stayed blank once their signed links ran out** (an hour). `retryCover()` asks for the cover
   again on a tile's `photo-error`, at most every five minutes per item (`retryDue`); Items and Just added use it. Tested.
2. (Nit) A thumbnail's framing differs from the tile's box: kept, see Decided here.
3. (Nit) The record was missing when DESIGN.md was ticked: written (this file).
4. (Nit) 00-SYNTHESIS's U total still said 25.5 h: now 24 h, the total 42.5.

### Not checked, and not done

- A real phone, real cutouts (BiRefNet) on Ethan's photos, the cloud, a page left open past an hour (the re-ask is
  tested, not walked), a person's "With ‹group›" peek and a group's page (same binding, not opened), reduced motion.

### For Ethan to check

1. Items on the phone and the laptop: the tiles, with real cutouts; Fold all and the peeks.
2. An occasion with thank-yous: the rows' thumbnails.
3. New collection's Pick things and a set's piece picker: the cutouts in the rows.
4. A thing framed in Adjust: its thumbnail next to its tile (it sits a little lower; say if that bothers you).
