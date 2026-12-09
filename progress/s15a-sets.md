## S15a: private sets, the Sets tab, New set (built, waits for Ethan's check)

Branch `s15-sets`, stacked on `already-own-it` at 7cfea79 (S14a, S14b and AO). Builds
[docs/BATCH_C_PLAN.md](../docs/BATCH_C_PLAN.md) "S15a" (batch run C, part 4 of 5), to
[VISUAL_DIRECTION](../docs/VISUAL_DIRECTION.md) §2, §4, §5.1, §5.2, §6.1, §6.2 (the set tile) and §7 "Sets".
DESIGN.md's S15 item is not ticked yet (the lead ticks it after S15b).
Migration: `20261204180000_private_sets.sql` (local only, waiting for the batch's dry run and Ethan's yes).
Intake prompt: unchanged (v4). Commit: see the branch.

### What was built

- **Private and catalog sets** (Ethan, 2026-12-04). `sets.owner_id`: null is a catalog set (every signed-in user reads
  it, only the service role writes it); set, a private set (owner-only for read and write, RLS). `sets.source` and
  `external_id`, unique together, key a catalog set made from a TMDB collection. A set keeps its owner (a trigger), and
  `created_by` is hidden by column grants (users read `id, name, description, owner_id, source, external_id,
  created_at`; they may insert and update only `name` and `description`).
- **Pieces that are names.** `set_members` has its own key (`id`), a `name`, a nullable `work_id` (at least one of the
  two), and `position` not null, positive and unique per set (old rows numbered in their order). A catalog set's pieces
  need a work (a trigger, `PT422 catalog_piece`). Its RLS follows its set: read where the set can be read, written only
  in my own set. A made set's typed pieces never become works: the API takes names only, and the function writes names.
- **My Sets tab and hand fills.** `user_sets(owner_id, set_id, added_at)`: the sets on my tab. A made set goes on it
  from the start (a trigger); only a catalog set can come off it (RLS on delete). `set_piece_items(owner_id, set_id,
  position, item_id)`: a piece filled by hand with one of my things, with same-owner keys to `user_sets` (the set is on
  my tab) and to `items` (the thing is mine; another user's items can never fill my pieces), and a key to the piece;
  owner-only RLS.
- **Progress in one query:** `set_progress(set ids)` (security invoker): each set on my tab with total, have (a piece
  whose work AO's `works_i_own()` finds, or a piece filled by hand, each piece once), still need, done % (rounded, but
  100 only when every piece is there and 0 only when none is), and three mosaic photos (photos first, by piece order).
- **Find, add, make** (`backend/app/sets.py`). `GET /api/sets` (the tab, signed mosaics, never storage paths).
  `POST /api/sets/find`: catalog sets by every word of the name (`find_catalog_sets()`, as the user; `%` and `_` are
  literal), then TMDB collections through the catalog service (`Catalog.collections()`: its cache, the shared budget,
  per-user limits; the best three, each read once for its films, cached 30 days). A collection someone has already made
  into a set is offered as that set ("In your sets" when it's on my tab). TMDB down: the catalog sets still come back,
  with a message. Searches under three letters ask only the database. `POST /api/sets/add`: a catalog set by id, or a
  TMDB collection by ref: made into a catalog set once, server-side (`catalog_set_from_collection()`, service role;
  ON CONFLICT on `(source, external_id)`, so two people adding it at once get one set), its films as shared works the
  way F5 makes them (the catalog's facts, never the client's), then put on my tab (`add_to_my_sets()`, as the user).
  `POST /api/sets`: make my own (`create_private_set()`: the set, its named pieces in order and the fills, in one
  transaction, as the user).
- **Collection counts** (`collection_summaries()`, replaced): its Sets count also counts the sets a thing fills a piece
  of by hand. RLS keeps everyone else's private sets out.
- **The Sets tab** (`/sets`, `SetsView.vue`): "Sets", "N sets", the shared `ListTop` (Search sets, the filter button
  with its badge, the quiet line "In progress · sorted by closest to done"), set tiles (`Tile` with the mosaic, "8 of 13
  · 62%" and the bar) in the `TileGrid`. Filter and sort: Show (All, In progress, Complete, Not started), Done (a range
  with two handles, `RangeSlider.vue`), Have at least and Still need at most (`Stepper.vue`, from Any), Sort by (Closest
  to done, Fewest to go, Most to go, Name, Newest); default In progress, closest to done; Reset left, "Show N sets" at
  the bottom; a sheet on a phone, a panel under its button from 1024 px (ListTop's). Both new controls are in `/kit`.
- **New set** (`NewSetSheet.vue`): find first (a search of ready-made sets, each with its name, "3 pieces · Films, from
  TMDB", TMDB's notice under TMDB results; tap to add); "Not here?" and **Make your own**: a name, the pieces in order
  (number and name), "Add a piece" (and Enter) carrying on a numbered name (Volume 2, Volume 3...), the box beside a piece
  opens "Fill piece N" (the `TickList`, one choice), "Filled: ‹thing›" under it; "Make the set · 13 pieces". Before U1
  the labelled New set button sits beside the title at every width, and Sets is a plain link in today's top bar.

### Decided here (tell me if you want it the other way)

- **Collection "Sets" counts stay "the sets any of its things belongs to"**, catalog sets included even if not on my
  tab (as S14a built it and the spec words it), plus the sets a thing fills by hand. The other way: count only sets on
  my tab.
- **A set just added or made shows at once:** after New set the search clears and the filters go to All, the whole
  range and Any (the sort stays), as "Show all sets" does (a new catalog set usually has nothing yet, and the default
  hides sets not started).
- **The filter badge counts filters that differ from the default** (In progress is the default, so no badge at first);
  sorting is not a filter. Reset goes back to In progress, closest to done.
- **Sort by is a select** (five choices are too many for a segmented row in a 380 px panel). Show is a segmented row.
- **Have at least starts at 1 after Any** ("at least 0" is Any); Still need at most starts at 0 (the complete sets).
  The steppers' top is the largest set's size.
- **Done %:** rounded, but never 100 until every piece is there, and never 0 once one is (249 of 250 is 99%).
- **Closest to done** breaks a tie in share by fewer to go; **Fewest to go** breaks a tie by more done.
- **Find:** a pause of 450 ms after three letters asks (the server asks TMDB only from three, so a shorter search would
  miss films; two before the review); at most three TMDB collections, each read once (cached 30 days), all under the
  catalog budget. A TMDB collection with no films out yet isn't offered.
- **Picking a set already on the tab** just closes the sheet (nothing is added twice).
- **Make your own starts with one piece**; Enter in a piece adds the next one; an empty row in the middle stops it
  ("Piece 2 needs a name"), empty rows at the end are dropped; a set holds 1 to 500 pieces.
- **Top bar under 430 px:** Collections, Sets, About and Sign out no longer fit beside the 19 px wordmark at 390 px, so
  About leaves the bar under 430 px until U1 (`/about` still works, and a catalog card's Credits link opens it). The
  other way would be a scrolling bar or a smaller wordmark, both against the spec. **U1 must give About a home** on a
  phone (the account sheet, say); noted in PROGRESS.md "Later".
- **Fill piece is one choice:** a tap on another thing moves the tick there (the tick list with `max` 1; found in
  review, and S15b's "Fill this piece" relies on it).
- **A catalog set made from TMDB keeps its first list of films** (a film TMDB adds later doesn't join it); its name is
  TMDB's collection name.

### Where it differs from the plan

- The plan's DB test list is all there; the tiles don't open yet (a set's page is S15b), and rename, delete, Remove from
  my sets and filling a piece after making a set are S15b's (the tables and RLS for them are here).
- `tests/db/test_collections.py`'s fixture now gives set pieces a position (now required).

### Checks

- DB 328 passed (and again after the review fixes) (25 new in `tests/db/test_sets.py`: a private set invisible to another user with its pieces, fills, tab
  row, progress and find, and not writable or addable by them, anon can't read sets; a made set on my tab from the start,
  off it only by deleting; my own pieces and fills writable; made pieces are names and make no works; bad made sets
  refused; another user's items never fill my pieces, nor can they fill mine; a fill needs the set on my tab and a real
  piece, and goes when a catalog set leaves the tab; a catalog set read-only to users, `created_by` hidden; a catalog
  piece needs a work; a set keeps its owner; positions unique, positive, required, and a name or a work; a TMDB
  collection made once, users can't call that function, works distinct; two people adding the same collection at once
  (two connections) make one set; add to my sets once, 404 for an unknown set; find by every word with `%` and `_`
  literal; find by the collections a search found; progress counts a work-owned and hand-filled piece once, two copies
  once, another user's items never, the mosaic photo first; done % never 100 early or 0 late; collection counts see a
  private set's fill and not another user's set), after `npx supabase db reset`, and again on the same database (the
  tests use their own collection ids and names: the first full run after the walk failed on the walk's leftover
  Lord of the Rings set, now fixed).
- Backend 702 passed, 15 skipped, after the review fixes too (19 new in `backend/tests/test_sets.py`: the tab's one query under RLS with signed
  mosaics and no paths; find gives catalog sets then TMDB collections with their pieces (the announced film left out),
  through the budget as the service role, and a second search from the cache with no TMDB call; a collection already
  made offered as that set; TMDB down still gives catalog sets; a short search asks only the database; adding a
  collection makes the catalog set from the catalog's facts (three works, the service role) and adds it as the user;
  adding the same collection twice is one set (no TMDB call, no second set), and a race answered by the database; a
  catalog set by id as the user; bad add bodies refused; make your own sends names in order with fills and makes no
  works; bad sets refused before the database (a `work_id` on a piece too); another user's thing refused in plain words).
- Frontend 389 passed (26 new in `src/lib/sets.test.js`, 5 of them from the review: the default, Show, the Done range, both steppers, search, the
  badge, all five sorts and the tie rule, the quiet line and words, the tile's words, stepping from Any and back, the
  handles never crossing, the find result line, pieces to send (fills, empty rows, a gap), Add a piece's numbering, the
  API client, and the pages read from source: the list top, every filter control, New set's order, the one-choice tick
  list, TMDB's notice, no work ids, the stepper and range's names, the top bar rule). `npm run build` passes, with the
  colour check (it caught a literal shadow colour in the range, fixed to a token).
- Browser walk (Claude in Chrome, local Supabase, the fake TMDB on 8003, `EMBEDDINGS_FAKE`, no model, a throwaway local
  user with 16 things, 4 with photos, and later one Lord of the Rings film): empty tab; found "The Lord of the Rings
  Collection · 3 pieces · Films, from TMDB" with TMDB's notice, added it (one catalog set, `tmdb_collection` 119, three
  films in order); searched again: the same set "In your sets", picked it again, still one set; with the film owned,
  "1 of 3 · 33%". Made "Trigun manga": Volume 1, then Enter twelve times for Volume 2 to 13; filled 2, 3 and 4 by
  ticking ("Filled: …" under each); "Make the set · 13 pieces"; the tile "3 of 13 · 23%" with the three photos. Filter
  panel under its button at 1280 px: In progress, Have at least 2 (only Trigun), Reset, Done 30% to 100% (only the
  trilogy), Sort by Name ("In progress · sorted by name"). 390 px (in same-origin frames; the window would not resize)
  in dark and light: the filter sheet, Make your own, the tiles. **Found and fixed:** the top bar scrolled sideways at
  390 px once Sets was in it (About now leaves it under 430 px). No console errors, no server errors.
- Paid runs: none ($0). No real TMDB call: the backend's TMDB URL was the fake's.

### Review (`/code-review` high): 6 findings, 5 fixed, 1 left for Ethan

No database, RLS or backend findings.

1. **The Done range stuck at 100% to 100%:** the high handle was always drawn on top and can't go higher, so neither
   handle could be dragged. Fixed: `topHandle()` puts the low handle on top once it is in the top half (the high one
   below it), and `RangeSlider.vue` raises it. Tested: `topHandle` for 100/100, 0/0, 40/60 and 70/70, and the source
   binds it; in the browser, a drag from 100% to 100% moved to 50% to 100%, and from 0% to 0% to 0% to 50%.
2. **A late search answer could fill an emptied field:** shortening the search or opening the sheet again left a search
   out, and its answer was used. Fixed: `askCounter()` numbers searches, and `stopFinding()` cancels them (and the
   spinner) when the field gets short and when the sheet opens. Tested: the counter's unit test and the source's two
   calls; in the browser, with the answer held 2.5 s, "Lord" then "Lo" left the field's hint and no results.
3. **A new set could stay hidden after New set** (a search or other filters on): fixed, `onDone` clears the search and
   sets the filters as Show all sets does (`filtersAfterAdd()`). Tested: the helper keeps a new empty set and the
   sort, and the source; in the browser, with "zzz" in the search, adding The Lord of the Rings showed its tile under
   "All sets".
4. **Find searched from two letters, TMDB only from three:** fixed, `MIN_FIND` is 3. Tested: it equals the backend's
   `MIN_CATALOG_QUERY`, read from `backend/app/sets.py`; in the browser, "Lo" asked nothing, "Lord" asked once.
5. **Fill piece couldn't change its choice** (the tick list with `max` 1 waited for the tick to come off): fixed,
   `toggleTick` with `max` 1 moves the tick, and no row waits. Tested: `toggleTick(['a'], 'b', 1)` is `['b']`, a larger
   cap still holds, and the source; in the browser, ticking one thing then another left only the second ticked.
6. **About hidden under 430 px:** left as is for Ethan (below); U1 must give it a home.

### Not checked, and not done

- A real phone, the real TMDB (only the fake and fixtures), the cloud (the migration is local).
- A set's page, rename, delete, Remove from my sets and filling a piece later: S15b.
- The 1,000-thing cap of the tick list applies to Fill as in New collection.

### Ethan's choices

- **Collection "Sets" counts.** Built: every set any of the collection's things belongs to, catalog sets included.
  **The reviewer leans the other way: count only sets on my tab,** since catalog sets are now made by other users'
  actions (a stranger adding a TMDB collection would raise my count). S15b's "In your collections" and the item page's
  "In sets" should follow whichever rule Ethan picks.
- **About off the top bar under 430 px until U1**, and where U1 puts it.

### For Ethan to check

1. New set, search a film series you own on disc: the collection shows with its piece count; add it, and the tile
   counts the films you own.
2. Make your own with ten pieces, fill two: the tile says "2 of 10 · 20%". Sign in as another account: the set is not
   there, nor in its search.
3. **Your choice:** collection "Sets" counts (all sets a thing belongs to, or only sets on your tab; the reviewer leans
   to only sets on your tab).
4. **Your choice:** About leaving the top bar under 430 px until U1.

### Later

- Fill a piece from the item page, and reorder pieces (S15b or later).

**Model:** Opus. **Hours:** 1.0: 15:19 to 16:13 MST on 2026-12-04 (builder 15:19 to 15:52, review, fixes 16:01 to 16:12), unattended agent time (session timestamps), rounded up. **OpenAI spend:** $0.
