# Batch run C: collections, Already own it?, sets (S14, AO, S15)

Written 2026-12-04 from DESIGN.md "Build plan and daily goals" (S14, Already own it?, S15), "Data model (ERD)" and
[VISUAL_DIRECTION.md](VISUAL_DIRECTION.md), with Ethan's two answers ([record](../progress/plan-batch-c.md)):

- **A set someone makes is private** (owner-only). Ready-made checklists in the shared catalog stay readable by every
  signed-in user and are written only by the server. A made set's pieces the catalog doesn't know are private names,
  never new shared works (F7's rule).
- **Already own it?'s close-name threshold is a placeholder** (0.45, in config, marked provisional). An Eval session
  after D1's import picks the real one from Ethan's own items.

S14 and S15 are each split in two so each review sees one diff of a sensible size. Five parts, stacked in this order,
the first on `plan-batch-c` (or `main` once the plan's PR is merged):

| Part | Branch | What | Builder, reviewer | Agent h |
|---|---|---|---|---|
| S14a | `s14-collections` | Nested collections, their counts and pages; the list top and the tile; sharing by link | Opus high, Opus `/code-review high` | ~2 |
| S14b | `s14-occasions-people` | Items by Category · Occasion · Person; an occasion's and a person's page (rename, merge, delete); thank-yous | Opus high, Opus `/code-review high` | ~1.5 |
| AO | `already-own-it` | "Another copy, or the one you have?" before saving, everywhere an item is added; the "works I own" query | Opus high, Opus `/code-review high` | ~1.25 |
| S15a | `s15-sets` | Private sets; the Sets tab, its Filter and sort; New set (find in the catalog, or make your own) | Opus high, Opus `/code-review high` | ~2 |
| S15b | `s15-set-page` | A set's page and "what am I missing?"; the item page's In sets and In collections; the queue load test | Sonnet high, Opus `/code-review medium` | ~1.5 |

**Cap: $0.** No OpenAI: fakes only (fake worker, fake catalogs, `EMBEDDINGS_FAKE=true`). No live tests. No cloud push:
every migration stays local and waits for a dry run and Ethan's yes. A part that would need a paid call stops and asks.

**Before U1.** The frame (tab bar, rail, floating +) is U1's, the day after. Until then each new page is reached from
a plain link in today's top bar (Collections, Sets), Items stays at `/`, and every page's add button is the labelled
primary button beside the title (§5.2's laptop pattern) at every width. U1 makes Collections home and swaps the phone's
button for the floating +. Build the pages so U1 only moves them (no layout that assumes today's top bar).

**For every part with UI:** read [VISUAL_DIRECTION.md](VISUAL_DIRECTION.md) §1 (the two tables), §2 (tokens) and §5.1
and §5.2 (sheets, dialogs, the laptop button) plus the part's own sections named below; use the T2 to T4 components
(`Button`, `Card`, `Sheet`, `ConfirmSheet`, `Menu`, `ListRow`, `Thumb`, `Message`, `Segmented`, `Skeleton`, `Icon`);
check 390 and 1280 px in light and dark. A difference from the spec is a real finding. Text that disagrees with the
spec is fixed in the same branch and noted in the record.

## S14a: nested collections, the list top, the tile, sharing by link

Spec: §4 (icons), §6.1 The list top, §6.2 The tile, §7 "Collections, the home tab", §7 "A collection", §8 Motion.

1. **Migration (new file):** `collections.parent_id`, a same-owner FK (`(owner_id, parent_id)` → `collections (owner_id,
   id)`, on delete cascade). **Depth:** a top-level collection is depth 0 and the deepest allowed is depth 2 (Anime and
   manga › Manga › Trigun: three levels). A trigger refuses an insert or a move that would put any collection at depth
   3, counting the moved collection's own subtree (a collection with children can't go where its children would be too
   deep), and refuses a loop (a collection inside itself or its own descendant). Take a per-owner advisory lock in the
   trigger so two moves at once can't make depth 3 between them. Clear errors the API turns into plain words.
   **Cover photos:** `collection_items.cover_rank` (1 to 3, unique per collection, null otherwise) for More's "Change
   the cover photos"; with none chosen, the mosaic takes the three newest things from the collection and below.
   Update DESIGN.md "Data model (ERD)".
2. **Counts in one query:** a function under RLS (security invoker) that returns, for each of my collections,
   Subcollections · Things · Sets **counting every level below** (Things: distinct items; Sets: distinct sets any of
   those things is a piece of, through `release_works` and `set_members`; S15a extends it to private sets) and its three
   mosaic photos. Collections, a collection page and the New collection sheet's "Inside" list all use it.
3. **API:** list (top level, or one collection with what's directly inside), create (name, inside, things), rename,
   move, delete (subcollections go too, things are never deleted), add and remove things, set covers, make and stop a
   share link. Owner-only, as every private read.
4. **Components for every list** (Items and Sets reuse them): `ListTop` (title and lede, or a stat row; search; the
   square filter button with its count badge; the quiet line), `Tile` (4:5, photo, overlay, optional tag; the mosaic,
   set (meta and 5 px bar), missing-piece and no-photo variants, all built now, shown in `/kit`), `TileGrid` (2 columns
   under 1024 px, 5 from 1024), and `TickList` (a searchable list of my things, a row per thing with its 58 px `Thumb`
   and a tick, the count in the action). The spec's "the tick list (§7.8)" points to no section: fix that text to
   name `TickList` and note it in the record.
5. **Pages:** `/collections` (title, "N collections", sort: recently changed, name, most things; top-level tiles;
   **New collection** sheet: Name, Inside (Nothing, or a collection not already two deep), Pick things, "Make it · N
   things") and `/collections/:id` (back link to the parent or Collections; stat row; "Search ‹name›"; Collections
   inside, then its own Things as plain tiles, no grouping by set and no missing pieces; the **Add** menu: "Add things to
   this collection" and "New collection inside", the second gone two deep; More: Rename, Change the cover photos,
   Move, Share by link, Delete). Delete starts on Cancel and says how many collections inside go with it and that
   things are kept.
6. **Sharing by link:** More → Share by link makes the token (`new_share_token()`), copies the link and can stop
   sharing (clears it). **`/s/:token`** is public and read-only: the front door's top bar (jar, wordmark, Log in), the
   collection's name, its things as tiles with their main photo, and each collection inside as a group. A new function
   (create or replace, in a new migration) returns only catalog-safe fields as today's `get_shared_collection()` does,
   now with what's inside; never price paid, location, notes, giver or occasion. The backend signs the main photo of
   each listed thing for a short time, only for things that function returned. A wrong or cleared token shows "This
   link doesn't work any more", with no hint whether it ever did.

**Tests:** DB (depth 0 to 2 allowed, 3 refused on insert and on move, a move that drags a subtree too deep refused, a
loop refused, another owner's parent refused, the counts at every level, covers unique, the share function's fields
and nothing else, anon sees nothing without the token and nothing after it is cleared); backend (each route, the
errors' words, signed photos only for the shared things); frontend (`ListTop`, `Tile` variants, `TickList` search and
count, the menu without "New collection inside" at depth 2). **Walk:** make Anime and manga › Manga › Trigun with
things at each level, check the counts, try a fourth level (no choice offered; the API refuses it too), move, cover
photos, share and open the link signed out, stop sharing, delete the middle one.

## S14b: occasions and people as Items groupings

Spec: §6.1 (Items' Category · Occasion · Person switch), §6.3 Foldable groups, §7 Items, §7 "The item page" part 6
(the gift icon on "From" and the thank-you row), §4 (icons).

1. **Items' switch:** `Segmented` Category · Occasion · Person between the search and the quiet line, the groups
   folding as §6.3 (the folded set kept per grouping on the device). Things with no occasion or no giver are a last
   group ("No occasion", "Not a gift"). Today's category grouping keeps working; adopt `ListTop` from S14a.
2. **People API** (there is none today): list with counts, create, rename, delete (items keep, their giver cleared, as
   the FK already does). Occasions get rename and delete too.
3. **Merge:** one DB function each for occasions and people, under RLS (security invoker, owner-only rows), in a new
   migration: every item of the one merged moves to the one kept, then the merged row goes, in one transaction with a
   row lock on both. Same owner only; merging a row into itself is refused.
4. **An occasion's or a person's page** (`/occasions/:id`, `/people/:id`): title, the occasion's date, its things as
   tiles, More (Rename, Merge into…, Delete; Delete starts on Cancel and says the things are kept).
5. **Thank-yous** (moved here from S15, since it lives on these pages): on a gift occasion's page and a person's page,
   "Thank-yous to send · N", the things with a giver and no thank-you, grouped by person, each with a tick that sets
   `thank_you_sent` (the item's version check applies). The gift icon on the row.

**Tests:** DB (merge moves every item, refuses another owner's rows and a self-merge, leaves no orphan; the giver FK on
delete), backend (people routes, merge, the thank-you tick and its conflict), frontend (the switch, the fold kept per
grouping, the no-occasion group). **Walk:** group by occasion and by person, open "our wedding", tick a thank-you,
merge two people, rename and delete an occasion.

## AO: Already own it?

Spec: §7 Items (Add items: where things are added), §7 "Saved, after a review card" (unchanged by this), §4 (icons).
Read DESIGN.md "Already own it? (before saving)" under the intake flow; it is the behaviour.

1. **The check:** one DB function under RLS (security invoker), so it only ever sees my own items, returning up to 5
   of my items with how each matched, strongest first: the same release; the same barcode on an item saved without a
   release (the builder finds where an item's barcode lives today, e.g. through `items.intake_job_id`); the same work
   in another release (through `release_works`; "You have Spirited Away on DVD; this is the Blu-ray"); a close name in
   the same category (`pg_trgm` on `items.name`, already indexed). Add an `(owner_id, release_id)` index. A new
   migration.
2. **The placeholder threshold:** `OWNED_NAME_THRESHOLD = 0.45` in backend config, passed to the function, commented
   as provisional until the Eval after D1's import. Also write `scripts/owned_threshold.py`: given a labelled CSV of
   pairs (name, name, same thing or not), it prints precision and recall per threshold, so that Eval is quick. No
   network.
3. **"Works I own":** a function (or view) under RLS that S15 reuses: the works linked to any release of any of my
   items.
4. **Where it asks:** the photo card (Review), the barcode card right after a scan, each row of the group grid (a "You
   have this" mark; the row stays selected) and add by hand (when the name and category are set, and again on Save).
   **The question:** a `Message` (info) "You have this already: ‹name›, ‹how it matched›" with **Save another copy**
   and **Open the one I have**; on an intake card also **Discard this photo**. Never blocks, merges or skips for me.
5. **Two tabs:** the check runs again on Save; a match that appeared since the card was shown asks once more.

**Tests:** DB (each match kind, the order, the limit; **another user's items are never returned**, even with the same
release or barcode; the threshold parameter), backend (the route, each surface's call), frontend (the question's
three choices, the grid mark, the recheck on Save). **Walk:** with fakes, add the same release twice (photo card and
barcode), the same film on another format, a near name with no release, a different user who owns the same release
(no question).

## S15a: private sets, the Sets tab, New set

Spec: §6.1, §6.2 (the set tile), §7 Sets, §5.2 (Filter opens as a panel under its button on a laptop), §9 (the
answered question: update it).

1. **Migration (new file):** `sets.owner_id` (null: a catalog set, read by every signed-in user, written only by the
   service role; set: a private set, owner-only for read and write); `sets.source` and `sets.external_id` (unique
   together, e.g. `tmdb_collection`, for catalog sets made from a catalog). `set_members` gets a surrogate key so a
   piece can have **a name and no work** (`name`, `work_id` now nullable, at least one of them; `position` not null,
   unique per set); pieces of a catalog set must have a work. Its RLS follows its set. A private table
   `set_piece_items(owner_id, set_id, position, item_id)`: I fill a piece with one of my things by hand (for a named
   piece, or a piece whose work none of my items links). `user_sets(owner_id, set_id)`: the sets on my Sets tab (a
   private set is on it from the start). `created_by` stays hidden. Extend S14a's collection counts to count private
   sets. Update DESIGN.md "Data model (ERD)".
2. **Progress in one query:** under RLS, per set on my tab: total pieces, have (a piece with a work I own, from AO's
   "works I own", or a piece filled by hand), still need, done %, and three photos for the mosaic.
3. **The Sets tab** (`/sets`): "Sets", "N sets"; set tiles ("8 of 13 · 62%", the bar); **Filter and sort**: Show (All,
   In progress, Complete, Not started), Done (0 to 100%, two handles), Have at least and Still need at most (steppers
   from Any), Sort by (Closest to done, Fewest to go, Most to go, Name, Newest); default In progress, closest to done;
   Reset left, "Show N sets" at the bottom.
4. **New set:** **find** first: search the catalog sets and TMDB collections (through the catalog service, its cache
   and budget; fakes in tests), each result with its name and how many pieces; picking a TMDB collection makes the
   catalog set once (server-side, keyed by `external_id`, its parts as TMDB works as F5 makes them) and adds it to my
   tab. "Not here?" → **Make your own**: a name, then pieces in order (number and name), "Add a piece", and tick
   things I own to fill pieces. A typed piece is a name only; it never creates a shared work. "Make the set".

**Tests:** DB (a private set is invisible to another user, including its pieces and fills; a catalog set is read-only
to users; a catalog piece needs a work; positions unique; progress counts work-owned and hand-filled pieces once;
another user's items never fill my pieces), backend (find, make, add a catalog set twice is one set), frontend (filter
and sort, the steppers, the range). **Walk:** find the fake trilogy collection, add it, make "Trigun manga" with 13
named pieces and fill three by ticking, filter In progress and sort.

## S15b: a set's page, the item page's sections, the load test

Spec: §6.2 (the missing-piece tile), §7 "A set", §7 "The item page" parts 7 and 8, §7 "A collection" (its Sets count).

1. **A set's page** (`/sets/:id`): back link "‹ Sets", More (Rename and Delete for my own set; Remove from my sets for a
   catalog set); stat row Have · Still need · Done; "In your collections: Trigun" when its pieces are in any;
   "Search this set", "In number order"; tiles in number order, my things as item tiles and **missing pieces as
   missing tiles in their place**; a missing tile opens "Fill this piece" (the `TickList`, one choice). No add button.
2. **The item page's In sets and In collections** (U3 rebuilds the page and moves them; build them as components on
   today's item page): In sets: name, "8 of 13", the strip (this item's pieces solid accent, other owned pieces accent
   at 45%, gaps dashed), "This box is #4 to #7 · still need #1, #2, #3, #8 and #9", and "Add to a set". In collections:
   a chip per collection with its full path (Anime and manga › Manga › **Trigun**) and "Add to a collection".
3. **Load test:** the fake worker, 2 workers, 100 photos on local Supabase (`--fake`, $0): each job done once, none
   lost or claimed twice, the time taken. Results in the record and a short `docs/LOAD_TEST.md`.

**Tests:** frontend (missing tiles in place, the strip's three states, the "This box is" line with gaps, the path
chips), backend (the set page's reply). **Walk:** the trilogy with one film owned, the Trigun set with gaps, an item in
two sets and a nested collection, fill a piece from its missing tile.

## Done, for each part

CLAUDE.md G 1 to 4 and K: DB tests after `npx supabase db reset` (each part from S14a on has a migration except S15b),
backend tests, frontend `npm test` and `npm run build` (the colour check runs in it), a walk with fakes at 390 and 1280
px in light and dark, the review at the level above with real findings fixed each with a test, a record in
`progress/`, PROGRESS.md in a few lines, the DESIGN.md tick, a DEMO.md section. Timestamps per part for PROJECT_LOG.

**After the batch:** Ethan's checks (each record's list), the cloud dry run for the batch's migrations, and the Eval
for the close-name threshold once D1's import is done (Eval, ~0.5 h, $0: label 30 to 50 pairs from his own items, run
`scripts/owned_threshold.py`, write `docs/OWNED_NAME_THRESHOLD.md`, set the value).
