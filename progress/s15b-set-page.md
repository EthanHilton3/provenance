## S15b: a set's page, the item page's In sets and In collections, the queue load test (built, waits for review and Ethan's check)

Branch `s15-set-page`, stacked on `s15-sets` at 315614e (S14a, S14b, AO and S15a). Builds
[docs/BATCH_C_PLAN.md](../docs/BATCH_C_PLAN.md) "S15b" (batch run C, part 5 of 5), to
[VISUAL_DIRECTION](../docs/VISUAL_DIRECTION.md) §2, §4, §5.1, §5.2, §6.1, §6.2 (the missing-piece tile), §7 "A set" and
"The item page" parts 7 and 8. **With this, S15 is complete (both halves): DESIGN.md's S15 item is ticked.**
No migration (the nested selects and the existing tables, functions and RLS from S15a are enough). Intake prompt:
unchanged (v4). Commit: see the branch.

### What was built

- **A set's page** (`/sets/:id`, `SetView.vue`): "‹ Sets" and More (**Rename** and **Delete** for my own set; **Remove from
  my sets** for a ready-made one; Delete's sheet starts on Cancel and says the things are kept), the title and the stat
  row **Have · Still need · Done**, "In your collections: Trigun" (links) when its pieces are in any, the list top ("Search
  this set", "In number order"; no filter button, since the spec gives a set no filters), and the tiles in number order: a
  piece I have is an item tile, a piece I lack is a **missing tile** (no photo, dashed edge, the number in Fraunces, the
  name; `Tile` gained `action`, so it is a button) in its place. A missing tile opens **Fill this piece**
  (`FillPieceSheet.vue`: the `TickList` with `max` 1, "#4 · Volume 4", "Fill piece 4"). No add button. (The sheet once had
  an "Empty it" button; it was dead code, since the sheet opens only from missing tiles. Removed in the review fixes:
  a hand fill is taken out from the item page, below.) The Sets tab's tiles now open it.
- **The API** (`backend/app/sets.py`, all as the user so RLS decides, no id list ever in a URL):
  `GET /api/sets/{id}` (404 when not on my tab) gives the set with have, need and done from `set_progress()` (the same
  numbers as the tab), the pieces in order, each `{position, name, state: have | missing, filled, thing}`, and the
  collections the pieces' things are in with their paths. It reads one nested select per table keyed by the set id
  (`set_members` > `works` > `release_works` > `releases` > `items` > photos and collection rows, and `set_piece_items`
  > `items`). A piece filled by hand shows that thing, else the earliest saved thing of its film; a box holding several
  pieces is **one tile** with all its numbers ("#4 to #7"). `PATCH /api/sets/{id}` renames, `DELETE /api/sets/{id}`
  deletes (404 for a catalog set or someone else's: RLS leaves no row), `DELETE /api/sets/{id}/tab` takes a catalog set
  off my tab, `PUT /api/sets/{id}/pieces/{n}` fills a piece with one of my things (update, else insert; a second tap racing
  the first updates its row) or, with `item_id` null, empties it.
- **The item page's In sets** (`ItemSets.vue`, `SetStrip.vue`, `AddToSetSheet.vue`; `GET /api/items/{id}/sets`): each set the
  thing is in (through its release's films, or a piece filled with it): the name (a link), "8 of 13", the strip (this
  thing's pieces solid accent, my other pieces at 45%, gaps dashed; every cell is named for a screen reader), and
  "This box is #4 to #7 · still need #1, #2, #3, #8 and #9" (a run of three or more is compressed for what the thing
  holds; what's still needed is spelled out and cut at eight with "and N more"). **Add to a set**: pick one of my sets with a piece
  left, then the piece; the thing fills it by hand.
- **In collections** (`ItemCollections.vue`; `GET /api/items/{id}/collections`): a chip per collection with its full path
  (Anime and manga › Manga › **Trigun**, a link) and **Add to a collection** (every collection with its full path; tap
  to add). `collection_paths()` in `collections.py` is the one place paths are built (the set page uses it too). **No
  "Remove from this collection"** (that placement is still Ethan's question). Both sections sit after the item page's
  details as components, for U3 to move.
- **The load test** (`scripts/load_test_queue.py`, [docs/LOAD_TEST.md](../docs/LOAD_TEST.md)): 100 photos, 2 fake workers,
  local Supabase, $0. See Checks for the results.

### Decided here (tell me if you want it the other way)

- **Which sets count (Ethan's open choice from S15a): for "In sets", only sets on my Sets tab.** The set's page also opens
  only for one on my tab. It is decided in one place: `sets_that_count()` in `backend/app/sets.py` (it asks
  `set_progress()`, which answers only for my tab). Counting every set a thing belongs to would mean asking for progress of
  sets off my tab there; a set's page for one not on the tab is 404 now. A test checks the function exists once and is the
  only caller. The same rule as the reviewer's lean for the collection "Sets" count; the collection count itself is
  unchanged from S15a.
- **A box holding several pieces is one tile** at its first piece, with all its numbers in its line ("#4 to #7"), rather
  than the same photo four times. The other way: one tile per piece.
- **A set's page has no filter button** (the spec lists only search and "In number order"). Search matches a piece's
  name or the name of the thing in it; a number ("4", "#4") matches that piece only.
- **A hand fill wins over the film** when both hold a piece (the explicit choice shows); both things count for "In your
  collections". Several copies of a film: the earliest saved shows.
- **Add to a set puts the thing in by hand** (a filled piece), and offers only sets with a piece left; it can't take a piece
  that something already holds.
- **Rename and delete are plain owner writes** (`PATCH`/`DELETE` on `sets` under RLS), not functions: the keys and RLS
  from S15a already cascade a delete to the pieces, fills and tab row (a DB test says so) and keep the things.
- **A thing in more than 20 sets shows the first 20 by name** (`MAX_ITEM_SETS`) and the page says "and N more sets".
- **Taking a hand-filled thing out of a set (Ethan to confirm; the spec doesn't place it):** on the item page's In sets,
  a set where this thing fills a piece by hand has a quiet **Take it out of this set** (a ConfirmSheet that starts on
  Cancel; it empties those pieces with `PUT /api/sets/{id}/pieces/{n}` and a null item; the thing itself is kept, and a
  piece its film holds stays held). Changing a fill is: take it out, then fill from the missing tile. A set's page has no
  control on a filled tile (it is an item tile that opens the item).
- **The strip stays one row at any size:** a 500-piece set draws cells 1 px apart and very thin.
- **A thing that holds non-adjacent pieces** shows only at its first piece on a set's page (one tile, all its numbers).
- **The two "which sets count" rules disagree today (pending Ethan's pick):** the item page and the set page count only
  sets on my Sets tab; S14a's collection "Sets" count counts every visible set.
- **A set's page has no filter button: a spec gap for Ethan** (§6.1 lists a set among filtered pages, §7 "A set" gives it
  no contents beyond search and number order).
- **Delete from a set's page goes back to Sets**, as does Remove from my sets.
- **The back link on the item page** is still "Items" (U3 makes it "where you came from").

### Where it differs from the plan

- The plan says "no migration expected"; there is none. It also says rename/delete/fill "go through RPCs or owner-scoped
  writes": they are owner-scoped writes under RLS.
- DEMO.md's S15a "Known rough edges" said a set's tile opens nothing and rename/delete wait for S15b: fixed in this branch.

### Checks

- DB 332 passed, unchanged by the review (4 new in `tests/db/test_set_page.py`: deleting my set takes its pieces, fills and tab row and keeps my
  things; nobody else can rename, delete or take a set off my tab, and nobody can rename or delete a catalog set; a fill
  can change to another of my things but can't move to another piece or take a stranger's thing; the nested reads the page
  makes show only my things even when someone else owns the same release), no `db reset` needed (no migration).
- Backend 745 passed, 15 skipped (43 new, 9 of them from the review: `backend/tests/test_set_page.py` 32: a set's page in number order with things in
  place and missing pieces, a box in several pieces, the earliest copy, a hand fill over a film, collections with paths,
  no photo path leaves the server, every call is the user's and none puts an id list in a URL, 404 for a set not on my tab
  and a bad id before the database, rename/delete/remove/fill/empty as owner-scoped writes with 404s in plain words, the
  racing second tap, bad fills refused, In sets with its strip states, only sets on my tab, by name, a hand-filled thing in
  a set with no film, In collections with full paths; `test_load_test_script.py` 2: the script refuses a database that isn't
  local, and its workers are fake and offline).
- Frontend 419 passed (30 new, 5 of them from the review; 25 in `src/lib/setPage.test.js`: the stat row, More for my set and a catalog set, the words,
  search, missing tiles in place, a box as one tile, number words, the "This box is" line with gaps, the strip's three
  states and its colours, chips with paths, Add to a collection's choices, the API client, and the pages read from source);
  `npm run build` passes, with the colour check.
- **Load test** (`scripts/load_test_queue.py`, local Supabase, fake workers, `OPENAI_API_KEY` and `TMDB_API_KEY` empty and the
  catalog and UPC URLs on a dead port, so nothing could leave the machine; $0). 100 photos, 2 workers: **100 of 100 jobs
  `needs_review`, each with a card, each claimed exactly once** (`attempts` 1; each job id once across the two workers'
  logs and never in both), **none lost, no "claim lost", no error**, in **4.1 to 4.7 s** (22 to 24 jobs a second; 50 and 50
  between the workers) over four runs; one worker took 6.9 s, four took 3.1 s (all passed). Details in
  [LOAD_TEST.md](../docs/LOAD_TEST.md). The local auth API answered 500 to *every* user delete, even a bare user's (nothing
  to do with this part), so the script deletes its throwaway user in the database when it can.
- **Browser walk** (Claude in Chrome, local Supabase, `EMBEDDINGS_FAKE`, the fake TMDB, no model, a seeded throwaway user:
  the trilogy with one film, a nine-film Ghibli set with a four-film box, "Trigun manga" with 13 pieces and volumes 2, 3, 4 and
  7 filled, "Movie night" with the Fellowship disc filling piece 2, and Anime and manga › Manga › Trigun): the Trigun
  page (stat row 4 · 9 · 31%, "In your collections: Trigun", 1 to 13 in order with the missing tiles in place); a missing tile
  opens Fill this piece, ticking one then another moved the tick, and filling piece 1 made it 5 · 8 · 38% with "Filled."; the
  trilogy page (one photo tile, two missing tiles, More has only Remove from my sets); the box item's page showed exactly
  "This box is #4 to #7 · still need #1, #2, #3, #8 and #9" under a nine-cell strip, and Trigun "This is #1 · still need
  #5, #6, #8..." with the paler cells; Add to a collection listed every collection with its full path, picking one made the
  chip Anime and manga › Manga › **Trigun**; Add to a set listed the sets with a piece left, then the missing pieces; Rename
  saved on Enter; Delete's sheet opened with its message right (Cancel first by the sheet's own rule, tested from source), and Delete returned to Sets with the set
  gone. 1568 px wide (dark) and **390 px in same-origin frames (the window would not resize) in dark and light**: the
  set page, the item page's strip and chips. No console errors. Found and fixed during the build: the new component's
  `.chip-link` style tripped the "no legacy chip class" test (renamed `.coll-link`).
- After the review fixes: the load test re-run once on an empty queue passed again (100 of 100, 50 and 50 between the two
  workers, 4.1 s, every check true), and the walk was repeated for fixes 1 and 2 (see the Review). The throwaway users were
  deleted, the servers stopped and the browser tab closed.
- Paid runs: none ($0). No real TMDB call (the fake's URL), no OpenAI.

### Review (`/code-review` medium): 9 findings, 9 fixed

1. **A hand fill could never be emptied or changed (important).** "Empty it" in `FillPieceSheet` was dead code: the sheet
   opens only from a missing tile, and a hand-filled piece is an item tile. Fix: the button is removed; the item page's In
   sets has **Take it out of this set** where this thing fills a piece by hand (`item_sets` now returns `hand`, the
   positions), through a ConfirmSheet that starts on Cancel, calling the existing empty route. Changing a fill is take it
   out, then fill from the missing tile. Record and DEMO wording fixed. In "Decided here" as Ethan's to confirm.
   Tested: the source test (the action only when `s.hand` has pieces, the danger sheet, the empty call, and no "Empty it"
   left), the `PUT ... {item_id: null}` client call and route tests, `hand` in the In sets response. Walk: fill a piece
   from its missing tile (0 · 3 → 1 · 2 · 33%), take it out from the item page (the card for that set goes, the set
   is 0 · 3 · 0% again), and the film-held set shows no such button.
2. **Spec order on a set's page.** "In your collections" now sits right after the stat row, before the search and "In
   number order" (§7 "A set"): `ListTop` gained an `after-stats` slot. Tested: the source order in ListTop and SetView.
   Walk: stat row, collections line, search, "In number order" at 201, 268, 306 and 366 px down the page.
3. **`strip_cells` ignored the hand-fill-wins rule.** A piece filled by hand is held by that thing alone (as in
   `piece_things`): a film-only item's cell is now `owned`, not `this`. Tested (the film holder plus a hand fill on one
   position).
4. **"#5" matched 15.** A query of digits or `#N` matches the piece number only. Tested (5, #5, " #15 ", words still
   match names, a lone `#` is no search).
5. **A thing in more than 20 sets cut them before sorting.** The list is sorted by name, then cut to `MAX_ITEM_SETS`, and
   the response is `{sets, more}` (`more` is how many were left out); the page says "and N more sets". Tested with 21
   sets (the first 20 by name come back whatever order the database gave, `more` is 1, cells are read for 20 only).
6. **`get_set` signed every copy's photo.** It signs only the shown copy's main photo (`things[0]`). Tested: two copies,
   one path signed.
7. **A database refusal on delete came out as a 500.** `delete_set`, the empty path of `fill_piece` and
   `remove_from_my_sets` go through `_db(...)`, so a 23503 is a 404 with a plain message. Tested (all three).
8. **`collection_paths` called the heavy summaries function.** It selects `id,name,parent_id` from `collections` directly
   (RLS keeps it mine). Tested (the test's mock refuses the summaries call).
9. **The load-test script's checks.** Reads call `raise_for_status`, the job limit is the photo count (not 1000), and the
   checks are a function (`evaluate`) that reports FAIL on no rows instead of crashing. Tested: no rows, one job claimed
   once, one claimed twice, and a failed read.

Notes only (no code): a thing holding non-adjacent pieces shows only at its first piece; "no filter button" on a set's
page is a spec gap for Ethan; the two "which sets count" rules disagree today (see Decided here).

### Not checked, and not done

- A real phone, the real TMDB (the fake only), the real model in the load test, the cloud (no migration here; S15a's is still
  local).
- A set page at exactly 1280 px (the page is one column of the same width at any laptop size; checked at 1568) and a very large
  set (the strip at 500 pieces).
- Reordering pieces, and filling a piece of a *catalog* set with a thing that isn't one of its films, beyond what Fill this
  piece does (it fills a piece of any set on my tab).

### For Ethan to check

1. Sets, open "Trigun manga" (or any set): the numbers, the missing tiles in their place, a tap on a missing tile, tick one of
   your things, Fill piece. The tile becomes your thing and the numbers move.
2. Open a box set you own: In sets shows the strip and "This box is #4 to #7 · still need ...". Open one thing in two sets.
3. In collections: the chip with the full path; Add to a collection.
4. **Your choice:** which sets count (all sets a thing belongs to, or only the ones on your Sets tab). Built: only your tab.
5. **Your choice:** where "Remove from this collection" goes (not built).
6. **Your choice (from S15a, still open):** About off the top bar under 430 px until U1; collection "Sets" counts.
7. The load test: `.venv\Scripts\python scripts\load_test_queue.py` with local Supabase running (about 10 s, $0).
8. **Your choice:** "Take it out of this set" on the item page is how a hand fill is undone (the spec doesn't place it).

### Later

- Reorder pieces; "Remove from this collection" (when Ethan says where); U3 moves In sets and In collections into the new item
  page (they are components); a "Show: All, Have, Missing" filter on a set's page if Ethan wants one.

**Model:** Sonnet (builder). **Hours:** 2.0: 16:13 to 16:55 MST on 2026-12-04 (builder, review and fixes, unattended agent time), plus Ethan's review and local test of the batch, 16:55 to 18:00 (CLAUDE.md K), rounded up (session timestamps). **OpenAI spend:** $0.
