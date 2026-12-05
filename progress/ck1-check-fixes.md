## CK1: check fixes, set counts, covers from inside, merge and Sets defaults (built and reviewed, waits for Ethan's check)

Branch `c-check-fixes`, from main at fb23fa5. Builds [BATCH_C2_PLAN.md](../docs/BATCH_C2_PLAN.md) part CK1 (batch run C2,
part 1), the fixes from Ethan's check of batch C ([record](plan-c-check.md)).
Migrations: `20261204190000_check_fixes.sql` and `20261204193000_check_fixes_review.sql` (local only). Intake prompt: unchanged.
Commit: see the branch (one local commit), PR not opened.

### What was built

- **A TMDB collection's set counts the films you own.** The cause is below ("Where it differs from the plan"). Adding a
  film series from New set now makes or finds each film by its `tmdb_movie:<id>`, through the same function a box uses
  (`works_of_facts()` in `backend/app/releases.py`, called by `sets.add` and `catalog_works`), so the Lord of the Rings
  4K box's three films and the collection's three pieces are the same works: "3 of 3". The database now refuses a
  `tmdb_collection` set piece whose work isn't a TMDB film (`set_members_check()`, detail `collection_piece`), and
  `repair_tmdb_collection_sets()` (service role only, run once by the migration) relinks a broken set's pieces to the
  films by their ids, read from the cached collection, then deletes the no-ref works nothing else uses.
- **Merge into… starts with nothing chosen** ("Choose an occasion" / "Choose a person", Merge disabled until a pick;
  `GroupingView.vue`).
- **Sets opens on All, closest to done**, and Reset goes back to that (`defaultFilters` in `lib/sets.js`); an empty tab
  says "No sets yet."
- **The Done range has ticks** at 0, 25, 50, 75 and 100% with labels under the track (`RangeSlider`'s new `ticks`
  prop); the handles still stop on any whole percent (step 1).
- **Fold all and Open all are two buttons** on Items ("Fold all · Open all"; `foldAllWord` is gone).
- **An Items link in the top bar** before Collections (Items stays at `/`). Under 430 px it steps out, as About does,
  and the wordmark (which goes to `/`) is the way to Items (see Decided here), so the bar fits at 360 and 390 px.
- **Covers have their own table** (`collection_covers`: rank 1 to 4, one row per thing, same-owner keys, owner-only
  select, written only through `set_collection_covers()`, which is now security definer, takes the per-owner lock and
  refuses more than four, a thing twice, or a thing that isn't in the collection or a collection inside it). The old
  `collection_items.cover_rank` values were moved over and the column dropped. `collection_inside()` and
  `GET /collections/{id}/inside` list everything inside with where it is, for the cover sheet ("In Manga › Trigun").
  Collection tiles are a **2 × 2 mosaic** (Tile's `grid` prop); sets keep three.
- **A collection's Sets count only counts sets on my Sets tab** (`collection_summaries()`).
- **Remove from this collection** on the item page's In collections chips: a × on each chip opens a ConfirmSheet that
  starts on Cancel ("It leaves this collection only…") and calls `remove_collection_items()`; the chip goes, the thing
  stays in its other collections.

### Decided here (tell me if you want it the other way)

- **Chosen covers come first, then the newest fill to four.** With two chosen, the tile shows those two, then the two
  newest other things (with photos first). With none chosen, the four newest show, as the plan says.
- **A cover that leaves the collection stops being a cover.** The first build only hid it at read time and kept the row;
  the review showed it came back, unchosen, when the thing was put back below, so now its row is deleted (review 2).
- **The repair only relinks where the film already exists** as a work, matched by title from the cached collection, one
  match only. Anything else is left with a notice in the migration's output (on Ethan's local data: a test "Studio
  Ghibli films" set from the S15b walk, with no cache, stays as it is).
- **The trigger only guards `tmdb_collection` sets.** Other catalog sources keep the old rule (a piece needs a work).
- **The Done handles move by 1%**, not 5, so "anywhere" really is anywhere; the ticks only mark and label.
- **The × on the chip** is the Remove control (44 px tap area, labelled "Remove from this collection: ‹path›"), not a
  menu: it is one action and the chip already names the collection.
- **On a phone, the Items link is the wordmark until U1.** With Items added, Sign out ran 36 px past a 390 px screen (50
  px at 360), and tighter link padding can't win that back without taps under 44 px. Under 430 px the Items link steps
  out of the bar, the way About already does; the wordmark (the jar beside "Provenance", 19 px, as VISUAL_DIRECTION 3
  and 5.1 say) already goes to `/`, so Items stays one tap away. From 430 px up the bar shows Items. (The first build
  hid the word instead; the review found that breaks the spec's wordmark.)
- **"Upload a photo" as a cover** is left for CK3, as the plan splits it.

### Where it differs from the plan

- **The set bug was in seeded data, not the app's add path.** The plan expected `sets.add` to make new works by title.
  It already made them by `tmdb_movie` id. The S15b walk had seeded catalog sets straight into the database under real
  TMDB collection ids (the Lord of the Rings collection among them), with pieces that were new works with no catalog
  ref and short titles. `/sets/add` reuses any set already keyed by its source and id, and nothing required a TMDB
  collection's pieces to be TMDB films, so Ethan's add put the seeded set on his tab and it matched none of his box's
  films. The fix still routes both paths through one function (as the plan asked) and adds the guard and the repair.
  On Ethan's local data before the reset, the repair relinked the Lord of the Rings set to the three films (3 of 3)
  and deleted the three duplicate works. `npx supabase db reset` then wiped local data, as the batch allows.
- **Covers live in `collection_covers`, not in `collection_items`**, as the plan says; `collection_things` was rebuilt
  without `cover_rank`.

### Checks

- DB 341 passed at the build, 344 after the review (new: a collection added after a box counts the box's films; a TMDB collection's piece must be one of
  its films; the repair relinks by id; only my tab's sets count; covers from anywhere inside up to four; covers written
  only through the function and only by the owner; a cover that leaves stops showing; old ranks moved; everything
  inside with where it is; remove from one collection leaves the others and refuses another owner), backend 749 and 15
  skipped (new: adding a collection finds a box's films by id; both paths share one function; the inside route, its
  404 and sign-in), frontend 426 (new or changed: covers, 2 × 2, the cover sheet, the fold buttons, merge with nothing
  chosen, Sets defaults and Reset, ticks, the Items link and the narrow bar, Remove on the chips); `npm run build`
  passes.
- Browser walk, local, fakes only (fake TMDB on 8003, `EMBEDDINGS_FAKE=true`), a throwaway user seeded through the API
  (Trigun Deluxe 1 and Trigun Maximum Deluxe 1 to 5 as one set, The Hobbit as a book, the Lord of the Rings 4K box with
  its films, Anime and manga › Manga › Trigun). At 1280 px dark: the 2 × 2 tiles; the cover sheet lists everything
  inside with "In Manga › Trigun", two picks lead the tile and the newest fill; Sets opens on "All sets · sorted by
  closest to done"; New set → the Lord of the Rings collection → "3 of 3 · 100%" with no new works; the ticks, a handle
  moved by keys to 7%, Reset back to All and Any; Fold all and Open all; Merge into… starts on "Choose an occasion"
  with Merge disabled; the chips' ×, the sheet focused on Cancel, Remove took the Trigun chip away and left Manga. At
  390 and 360 px (in frames): the top bar overflowed by 36 px; after the review fix (Items steps out under 430 px) the
  bar is the wordmark, Collections, Sets and Sign out, with no sideways scroll at 360 or 390, and 1280 shows Items. At 390 px light:
  Collections' 2 × 2 tiles, the item page's chip with ×, the Sets filter sheet with the ticks; at 1280 px light the bar
  with the wordmark and Items.
- Paid runs: none. $0.

### Review (`/code-review` high): 3 findings, 3 fixed

Fixed in `20261204193000_check_fixes_review.sql` and the top bar's CSS; DB 344 passed (3 new), backend 749 and 15
skipped, frontend 426, `npm run build` passes.

1. **Important (a difference from VISUAL_DIRECTION):** hiding the word "Provenance" under 430 px broke the spec's
   wordmark (the jar beside "Provenance", 19 px in the phone bar). The wordmark is back at every width; under 430 px the
   Items link steps out instead, as About does, and the wordmark (to `/`) is the way to Items until U1. Tested: the
   narrow-bar test checks the wordmark markup, no `.brand-word`, and Items and About hidden under 430 px; walked at 360,
   390 (no sideways scroll) and 1280 (Items shows).
2. **Nit: stale cover rows came back.** A cover thing taken out (the chip's ×) kept its `collection_covers` row, so
   putting it back in a collection below made it the cover again, unchosen. Now statement triggers on
   `collection_items` (delete) and `collections` (a changed place, delete) call `prune_collection_covers()` for the
   owners touched, which deletes the covers, in a collection and the ones above, whose thing is no longer anywhere
   inside; so remove, move, delete and a direct delete under RLS all prune. It takes no lock of its own (the callers
   hold the owner's lock; taking it after rows would invert S14a's lock order). Tested: a cover set through a child,
   removed, re-added: not a cover, and the mosaic leads with another thing; a cover still inside another way stays; a
   move out and back, a delete and a direct delete each take the cover off the collection above (both tests fail with
   the triggers off).
3. **Nit: a piece the repair left could never be renumbered.** `set_members_check()` checked the TMDB-film rule on any
   update. Now only on insert or when the piece's work (or set) changes. Tested: renumbering such a piece works;
   giving it another work that isn't a film is still refused (`collection_piece`); a film is accepted.

### Not checked, and not done

- A real phone (the narrow widths were frames in a desktop browser), real TMDB, the cloud, the real model.
- Light mode was checked by switching the dark rules off inside the frames, not by the system setting.
- The person merge sheet (only the occasion one was walked; both share the code).
- Cloud: the migration is local only and waits for the C2 dry run and Ethan's yes. On the cloud the repair runs once
  too; it only changes sets it can fix by id and prints a notice for the rest.
- A broken TMDB collection set with no cached collection stays broken (the repair can't place its pieces), and
  `/sets/add` keeps reusing it. Local only: the cloud has no such set. Its pieces can now be renumbered (review 3).

### For Ethan to check

1. The top bar on your phone: the wordmark, Collections · Sets · Sign out, nothing scrolls sideways; the wordmark goes
   to Items. On the laptop: Items · Collections · Sets · About · Sign out.
2. New set → the Lord of the Rings collection with the 4K box saved: "3 of 3 · 100%".
3. A collection's More → Change the cover photos: everything inside is listed with where it is; pick two from a
   collection inside it; the tile leads with them and fills to four with the newest.
4. An item's In collections: tap × on a chip, the sheet starts on Cancel, Remove; the thing stays in the others.
5. Sets opens on All; Filter: the Done ticks, Reset; Items: Fold all, Open all; an occasion's Merge into… starts empty.

### Later

**Model:** Opus (builder), Opus (review). **Hours:** 2026-12-04 19:01 to 19:57 (build, review, fixes; unattended agent time, CLAUDE.md K): **1.0 h**.
**OpenAI spend:** $0.
