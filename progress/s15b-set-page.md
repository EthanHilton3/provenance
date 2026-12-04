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
  (`FillPieceSheet.vue`: the `TickList` with `max` 1, "#4 · Volume 4", "Fill piece 4"; a piece filled by hand also has
  "Empty it"). No add button. The Sets tab's tiles now open it.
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
  name, the name of the thing in it, or its number ("4", "#4").
- **A hand fill wins over the film** when both hold a piece (the explicit choice shows); both things count for "In your
  collections". Several copies of a film: the earliest saved shows.
- **Add to a set puts the thing in by hand** (a filled piece), and offers only sets with a piece left; it can't take a piece
  that something already holds.
- **Rename and delete are plain owner writes** (`PATCH`/`DELETE` on `sets` under RLS), not functions: the keys and RLS
  from S15a already cascade a delete to the pieces, fills and tab row (a DB test says so) and keep the things.
- **A thing in more than 20 sets shows 20** (`MAX_ITEM_SETS`); nobody has that.
- **The strip stays one row at any size:** a 500-piece set draws cells 1 px apart and very thin.
- **Delete from a set's page goes back to Sets**, as does Remove from my sets.
- **The back link on the item page** is still "Items" (U3 makes it "where you came from").

### Where it differs from the plan

- The plan says "no migration expected"; there is none. It also says rename/delete/fill "go through RPCs or owner-scoped
  writes": they are owner-scoped writes under RLS.
- DEMO.md's S15a "Known rough edges" said a set's tile opens nothing and rename/delete wait for S15b: fixed in this branch.

### Checks

- DB 332 passed (4 new in `tests/db/test_set_page.py`: deleting my set takes its pieces, fills and tab row and keeps my
  things; nobody else can rename, delete or take a set off my tab, and nobody can rename or delete a catalog set; a fill
  can change to another of my things but can't move to another piece or take a stranger's thing; the nested reads the page
  makes show only my things even when someone else owns the same release), no `db reset` needed (no migration).
- Backend 736 passed, 15 skipped (34 new: `backend/tests/test_set_page.py` 32: a set's page in number order with things in
  place and missing pieces, a box in several pieces, the earliest copy, a hand fill over a film, collections with paths,
  no photo path leaves the server, every call is the user's and none puts an id list in a URL, 404 for a set not on my tab
  and a bad id before the database, rename/delete/remove/fill/empty as owner-scoped writes with 404s in plain words, the
  racing second tap, bad fills refused, In sets with its strip states, only sets on my tab, by name, a hand-filled thing in
  a set with no film, In collections with full paths; `test_load_test_script.py` 2: the script refuses a database that isn't
  local, and its workers are fake and offline).
- Frontend 414 passed (25 new in `src/lib/setPage.test.js`: the stat row, More for my set and a catalog set, the words,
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
- Paid runs: none ($0). No real TMDB call (the fake's URL), no OpenAI.

### Review

(lead adds after review)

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

### Later

- Reorder pieces; "Remove from this collection" (when Ethan says where); U3 moves In sets and In collections into the new item
  page (they are components); a "Show: All, Have, Missing" filter on a set's page if Ethan wants one.

**Model:** Sonnet (builder). **Hours:** pending (lead measures). **OpenAI spend:** $0.
