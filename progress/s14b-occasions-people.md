## S14b: occasions and people as Items groupings (built, waits for Ethan's check)

Branch `s14-occasions-people`, stacked on `s14-collections` at af2ac49 (S14a). Builds [docs/BATCH_C_PLAN.md](../docs/BATCH_C_PLAN.md)
"S14b" (batch run C, part 2 of 5), to [VISUAL_DIRECTION](../docs/VISUAL_DIRECTION.md) §4, §6.1, §6.3, §7 "Items" and §7
"The item page" part 6. **With it S14 is complete:** DESIGN.md "Build plan and daily goals" S14 is ticked for both halves.
Migrations: `20261204140000_occasions_people.sql` and `20261204150000_occasions_people_review_fixes.sql` (the review's
fixes; both local only, waiting for the batch's dry run and Ethan's yes).
Intake prompt: unchanged (v4). Commit: see the branch.

### What was built

- **Items by Category · Occasion · Person:** Items adopts S14a's `ListTop` (title "Items", "N things", "Search your
  things", the filter button with Newest first / Name, the quiet line) with a `Segmented` switch between the search and
  the quiet line. By occasion, the newest occasion first; by person, by name; things with no occasion or no giver are the
  last group ("No occasion", "Not a gift"). Groups fold as §6.3 (a 48 px heading button, the chevron turning in 150 ms,
  the name 17 px 600, the count 13 px muted, three overlapping 30 px photos on a folded group); "Fold all" / "Open all"
  sits in the quiet line (`ListTop` gained a `quiet-after` slot). The folded set is kept per grouping on the device
  (`provenance.folded.<grouping>`; the category grouping takes over the folds saved before), and so is the grouping
  itself. A real occasion's or person's group has an **Open** link to its page. Logic in `frontend/src/lib/groupings.js`.
- **People API** (`backend/app/people.py`): list with counts (`people_summaries()`: things given, thank-yous to send),
  create, a person's page, rename, delete (their things are kept; the same-owner key clears the giver), merge.
  **Occasions** (`backend/app/occasions.py`) gain the page, rename, delete and merge. Shared bits in
  `backend/app/groupings.py`. All through the user's token, so RLS keeps it to the owner.
- **Merge** (`merge_occasions(keep, merged)`, `merge_people(keep, merged)`, security invoker): every item of the merged
  row moves to the kept one, then the merged row goes, in one transaction. The owner's advisory lock for that kind
  first, then both rows `for no key update` in id order (after the review; a foreign key check passes it, a rename or
  a delete waits), then for occasions the intake jobs, then the items, so two merges at once (A into B and B into A) run one
  after the other (tested with two connections). Another owner's row is "not there" (PT404) either way round; merging a
  row into itself is refused (PT422 `same`); the API says both in plain words. Merging occasions also re-points the
  owner's intake jobs (`move_intake_occasion()`, see Decided here), so nothing is left pointing at the merged row.
- **An occasion's and a person's page** (`/occasions/:id`, `/people/:id`, one view, `GroupingView.vue`): the back row
  ("‹ Items" and More: Rename, Merge into…, Delete), the title, the occasion's date ("June 15, 2024", or "About November
  2024") or the person's relationship, and how many things; the list top with search and sort; the thank-yous; then its
  things as `Tile`s in a `TileGrid` ("From ‹giver›" on an occasion's page, the occasion on a person's). Delete is the
  danger `ConfirmSheet` (focus starts on Cancel) and says the things are kept. Merge lands on the kept page and says how
  many things moved. The page's things come from `occasion_things(id)` / `person_things(id)` in one call each, with the
  main photo's path (signed by the API), the item's version and `needs_thanks`.
- **Thank-yous** (moved here from S15): "Thank-yous to send · N" with the gift icon, the things with a giver and no
  thank-you, grouped by person on an occasion's page, each row with a real checkbox (TickList's tick). A tick saves
  `thank_you_sent` with `PATCH /api/items/{id}` and the version the page loaded: a stale version shows the thing as it is
  now and says, in plain words, that nothing was saved and to tick again. A ticked row stays (ticked, "Thank-you sent")
  and the count goes down; untick works too. The item page's "From" and thank-you rows already carry the gift icon (R1).
- **"My things" is gone** (the spec's rule): the back links on the item, add, intake and scan pages say "Items", and the
  intake page's "See my things" is "Open Items". DEMO.md's older steps say Items too.

### Decided here (tell me if you want it the other way)

- **"Still wants a thank-you"** is a thing with a giver, no thank-you recorded, and an occasion that isn't an
  inheritance (kind Inherited). Any other kind, or no occasion, counts. So the section shows on any occasion's page that
  has such things, not only weddings and birthdays.
- **Merging occasions moves open intake jobs too.** Only the server writes intake jobs, so a small security definer
  function (`move_intake_occasion()`) re-points the caller's own jobs from one of the caller's occasions to another and
  checks both are theirs; after the review it works only inside `merge_occasions()` (a transaction-local flag naming the
  occasion being merged). The merge functions themselves are security invoker, as planned. Without it, merging would
  quietly clear the occasion of photos still waiting for review.
- **Merge is one sheet, not two:** Merge into… says what moves and that it can't be undone, a select picks the one to keep
  (the others by name), and Merge does it. The page you're on is the one that goes.
- **Rename only renames** (the API takes a name; the date and kind stay as they are).
- **Open links**, not a tappable name: the group heading is the fold button (§6.3), so an occasion's or person's page is
  reached by a labelled "Open" beside it, until U1.
- **Items' add button beside the title is "Add items"** (§5.2's label; it opens the type-it-in form until U2's Add items
  sheet) and the floating "+ Add item" pill is gone,
  per the plan's "Before U1" rule. The two intake cards (Add from photos, Scan a barcode) stay under the list top until
  U2's Add items sheet replaces them.
- **The grouping choice is kept on the device** as the folds are (`provenance.items.grouping`).
- **Items' sort** offers Newest first and Name (S14a's `THING_SORTS`), in the Filter and sort sheet.

### Where it differs from the plan

- Items' lede is "N things", not "N things · M limited editions": nothing records a limited edition yet.
- Grouping covers the things loaded so far (50 a page, Load more), as the category grouping always has, so **a group's
  count on Items covers the loaded pages only**; an occasion's or a person's page shows every thing it has.
- The people list (and Items' Person names) comes from one call, so it stops at PostgREST's 1,000 rows; occasions are
  read a page at a time (after the review), with no limit.

### Checks

- After the review: DB 287 passed, backend 662 passed and 15 skipped, frontend 341 passed; `npm run build` passes (each
  fix's tests are under Review below). The counts that follow are from before the review.
- DB 283 passed (15 new in `tests/db/test_occasions_people.py`: merge moves every item and drops the merged row, leaving
  nothing pointing at it; intake jobs move too; people merge; self-merge refused for both; another owner's row refused
  both ways round with nothing moved; the service role without an owner refused; closed to anon; the job helper takes only
  my own occasions; two opposite merges at once don't deadlock and end on one occasion; delete keeps the things (the giver
  FK too); people's counts; an occasion's and a person's rows (main photo, version, `needs_thanks`, not an inheritance);
  another owner's occasion shows nothing).
- Backend 661 passed, 15 skipped (16 new in `backend/tests/test_occasions_people.py`: people list and create, rename and
  delete for both, both pages with signed photos and no storage paths, 404s, merge keeps the one picked, its refusals in
  plain words, the thank-you tick with its version and the stale tick's 409 with the item as it is).
- Frontend 340 passed (21 new in `src/lib/groupings.test.js`: the switch, by occasion and by person with the last group,
  the category grouping as before, the folds kept per grouping (and the old key), Fold all / Open all, the pages' words,
  merge choices, thank-yous grouped and ticked, the conflict's words, and the views' wiring); `npm run build` passes, with
  the colour check.
- Browser walk (Claude in Chrome, local Supabase, a throwaway local user with 10 things, 3 occasions, 4 people, 5 photos;
  no model, no catalogs): grouped by occasion (newest first, No occasion last) and by person (Not a gift last); folded
  "Our wedding" (three small photos), its fold kept; opened "Our wedding" (date, 5 things, thank-yous by person, tiles);
  ticked a thank-you (count 3 → 2); a tick after the thing was changed elsewhere showed the conflict message and the thing
  as it is; merged Grandma Jo into Grandma (landed on Grandma, "1 thing moved here", 3 things); renamed and deleted the
  yard sale (Delete opened on Cancel; its thing moved to No occasion). 390 px (in iframes, the window would not resize)
  and the full-width laptop view, light and dark; no sideways scroll at 390.
  **Found and fixed in the walk:** after a stale tick the hidden checkbox stayed ticked though the row showed unticked, so
  the next tap would have sent "not sent"; the box now goes back to what is saved (tested in `groupings.test.js`; re-walked:
  the tick after a conflict saved and the count went down).
- Paid runs: none ($0).

### Review (`/code-review` high): 6 findings, 6 fixed

1. **Important: a merge and an item save at once could deadlock** (the reviewer reproduced it twice). The merges locked
   both rows `for update` before moving the items; a save holding an item (or a review card's confirm holding its intake
   job) that then pointed a thing at that occasion or person needed `for key share` for its foreign key check, which
   `for update` blocks: 40P01, "Database error". Fixed in `20261204150000_occasions_people_review_fixes.sql`: both rows
   are locked `for no key update` in id order (rename and delete still wait; the advisory lock still runs merges one after
   the other), occasions move the intake jobs before the items, then the items, then the delete. The first migration's
   header can't be corrected (migrations are never edited); the new one's header says what changed. Tested: DB, three
   two-connection cases (an occasion with B holding an item; an occasion with B holding an intake job and then saving a
   thing on the merged occasion, as a confirm does; a person with B holding an item): no 40P01, both commit, nothing left
   on the merged row, no thing left with no occasion or giver, the job on the kept occasion. All three fail with 40P01
   against the old functions.
2. **A stale thank-you tick patched the row with what the page had** (its occasion kind and giver could be out of date).
   Fixed: a conflict reads the page again, then sets the box to what is saved and says what happened. Tested: frontend
   (the wiring and `conflictSays()`); re-walk, a thing whose giver was changed elsewhere moved under its new giver after
   the tick, unticked, with the message.
3. **`move_intake_occasion()` was callable directly** by any signed-in user. Fixed: it refuses (42501) unless
   `merge_occasions()` has set the transaction-local flag `provenance.merging` to that occasion, and the merge clears it
   after. Tested: DB, a direct call and a call with the flag naming another occasion are refused and move nothing; the
   merge still moves the job and leaves the flag empty; inside a merge it still checks both occasions are the caller's.
4. **Items' Occasion and Person groups said "An occasion" / "Someone" when the names failed to load, and occasions
   stopped at 500.** Fixed: a stop message for the grouping on screen ("Your occasions' names didn't load…", with the
   reason) and Try again, which asks again; `GET /api/occasions` reads every page of 1,000. Tested: frontend
   (`namesProblem()` and the wiring), backend (2,001 occasions over three pages); re-walk, with the people call failing
   the Person grouping showed the message, and Try again brought the names back.
5. **DEMO.md said "No search or filter on Items"** after S14b added search. Fixed: "No filter on Items beyond sort".
   Tested: by reading it.
6. **The spec's label is "Add items"** (§5.2), not "Add item". Fixed, and pinned in the view-wiring test. Tested:
   frontend; re-walk, the button says Add items.

### Not checked, and not done

- A real phone, the cloud, the real model and real catalogs (none used here).
- **No screen sets a giver yet**: not the add form, Edit or a review card (the confirm function takes `giver_id`, the app
  never sends it). Givers come from the D1 import or the API, which is how the walk made them. See Later.
- The laptop width was checked at the browser's full width (1920), not exactly 1280; the layout is the same single column.
- An item edit that picks an occasion at the very moment it is merged away fails with a database error (the occasion is
  gone); the merge itself is never half done.
- A review card draft saved on the device before a merge may still hold the merged occasion; confirming it fails until
  the occasion is picked again.

### For Ethan to check

1. Items → Occasion, then Person: the groups, "No occasion" / "Not a gift" last; fold one, switch away and back: still folded.
2. Open your wedding occasion: thank-yous by person; tick one, reload: still ticked, the count one less.
3. Merge two people (a duplicate spelling): every gift lands on the one kept.
4. Rename and delete an occasion: Delete starts on Cancel; the things stay, under "No occasion".
5. **Your choice:** an inheritance (kind Inherited) never asks for a thank-you; every other kind does. Right?

- Re-walk after the review: the conflict tick, the names message and Try again, the Add items label, and both merges
  through the API (Sam into Grandma, Christmas 2025 into Our wedding) with the new functions; not the merge sheet again.

### Later

- Limited editions in the Items lede (nothing records one yet); also in PROGRESS.md "Later".
- A "From" picker (giver, and a new person) on the add form, Edit and the review card, so givers can be set in the app.
- Occasion date and kind editing on its page (rename only today).

**Model:** Opus. **Hours:** 1.0: 13:40 to 14:32 MST on 2026-12-04, builder, review and fixes, unattended agent time (session timestamps), rounded up. **OpenAI spend:** $0.
