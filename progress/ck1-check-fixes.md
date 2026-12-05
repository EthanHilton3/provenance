## CK1: check fixes, set counts, covers from inside, merge and Sets defaults (built, waits for review and Ethan's check)

Branch `c-check-fixes`, from main at fb23fa5. Builds [BATCH_C2_PLAN.md](../docs/BATCH_C2_PLAN.md) part CK1 (batch run C2,
part 1), the fixes from Ethan's check of batch C ([record](plan-c-check.md)).
Migration: `20261204190000_check_fixes.sql` (local only). Intake prompt: unchanged.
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
- **An Items link in the top bar** before Collections (Items stays at `/`). Under 430 px the word "Provenance" steps out
  of sight and the jar stays (see Decided here), so the bar fits at 360 and 390 px.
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
- **A cover that leaves the collection stops showing at once** (the read joins covers to what is inside), and its row
  stays until the next save rewrites the covers. Pruning on every remove and move would touch three functions for no
  visible gain.
- **The repair only relinks where the film already exists** as a work, matched by title from the cached collection, one
  match only. Anything else is left with a notice in the migration's output (on Ethan's local data: a test "Studio
  Ghibli films" set from the S15b walk, with no cache, stays as it is).
- **The trigger only guards `tmdb_collection` sets.** Other catalog sources keep the old rule (a piece needs a work).
- **The Done handles move by 1%**, not 5, so "anywhere" really is anywhere; the ticks only mark and label.
- **The × on the chip** is the Remove control (44 px tap area, labelled "Remove from this collection: ‹path›"), not a
  menu: it is one action and the chip already names the collection.
- **Under 430 px the top bar shows the jar without the word "Provenance"** (screen readers still read it; the tap area is
  44 px). With Items added, Sign out ran 36 px past a 390 px screen (50 px at 360), and tighter link padding can't win
  that back without shrinking taps under 44 px. The word stays 19 px wherever it shows; U1's app bar replaces this bar.
  The other way would be icons for the three links under 430 px. **This is a look choice for Ethan.**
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

- DB 341 passed (new: a collection added after a box counts the box's films; a TMDB collection's piece must be one of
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
  390 and 360 px (in frames): the top bar overflowed by 36 px, fixed as above, then no sideways scroll. At 390 px light:
  Collections' 2 × 2 tiles, the item page's chip with ×, the Sets filter sheet with the ticks; at 1280 px light the bar
  with the wordmark and Items.
- Paid runs: none. $0.

### Review (`/code-review` high): pending

(The batch's reviewer fills this in.)

### Not checked, and not done

- A real phone (the narrow widths were frames in a desktop browser), real TMDB, the cloud, the real model.
- Light mode was checked by switching the dark rules off inside the frames, not by the system setting.
- The person merge sheet (only the occasion one was walked; both share the code).
- Cloud: the migration is local only and waits for the C2 dry run and Ethan's yes. On the cloud the repair runs once
  too; it only changes sets it can fix by id and prints a notice for the rest.

### For Ethan to check

1. The top bar on your phone: the jar without the word under 430 px, Items · Collections · Sets · Sign out, nothing
   scrolls sideways. Keep it, or icons for the links instead?
2. New set → the Lord of the Rings collection with the 4K box saved: "3 of 3 · 100%".
3. A collection's More → Change the cover photos: everything inside is listed with where it is; pick two from a
   collection inside it; the tile leads with them and fills to four with the newest.
4. An item's In collections: tap × on a chip, the sheet starts on Cancel, Remove; the thing stays in the others.
5. Sets opens on All; Filter: the Done ticks, Reset; Items: Fold all, Open all; an occasion's Merge into… starts empty.

### Later

**Model:** Opus (builder). **Hours:** 2026-12-04T19:01:50-07:00 to the end time in the batch report (the lead logs it).
**OpenAI spend:** $0.
