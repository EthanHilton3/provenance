## S14a: nested collections, the list top, the tile, sharing by link (built, waits for Ethan's check)

Branch `s14-collections`, from main at be9c557. Builds [docs/BATCH_C_PLAN.md](../docs/BATCH_C_PLAN.md) "S14a" (batch
run C, part 1 of 5), to [VISUAL_DIRECTION](../docs/VISUAL_DIRECTION.md) §4, §6.1, §6.2, §7 "Collections" and "A
collection", §8.
Migrations: `20261204120000_nested_collections.sql` and `20261204130000_collections_review_fixes.sql` (the review's
fixes; both local only, waiting for the batch's dry run and Ethan's yes).
Intake prompt: unchanged (v4). Commit: see the branch.

### What was built

- **Nesting, two deep at most:** `collections.parent_id` (same-owner key, on delete cascade) and
  `collections_check_nesting()`, a trigger that refuses depth 3 on insert and on a move (counting the moved collection's
  own subtree) and a loop, after a per-owner `pg_advisory_xact_lock`, so two moves at once can't make depth 3 between them
  (tested with two connections). Errors are `PT422` with detail `too_deep` or `loop`; the API returns them as plain words.
  `updated_at` (for "recently changed") is touched by a rename or move, by things going in or out, and by a collection
  made or moved inside, all the way up.
- **Counts in one query:** `collection_summaries()` (security invoker): every collection of mine with its depth,
  Subcollections, Things (distinct items), Sets (distinct sets through `release_works` and `set_members`), all counted
  over every level below, and its three mosaic photos (the chosen covers, then the newest things from it and below,
  photos before none). Collections, a collection's page and the Inside / Move pickers all use it.
- **Covers:** `collection_items.cover_rank` (1 to 3, unique per collection) and `set_collection_covers()` (locks the
  collection row, checks each is one of its own things).
- **API** (`backend/app/collections.py`): list (`scope=top` with signed mosaics, `scope=all` for pickers), one collection
  (path up, children, its own things with main photos, its link), create (name, inside, things, one transaction through
  `create_collection()`), rename, move, delete, add things (`add_collection_items()`), remove things, covers, share
  (`share_collection()`, keeps an existing token) and stop sharing. Owner-only through the user's token.
- **Sharing by link:** `get_shared_collection(token)` replaced: the shared collection and the ones inside it, the same
  catalog-safe fields as before (never price paid, location, notes, giver, occasion or owner). `GET /api/shared/{token}`
  needs no sign-in: it calls that as anon, then `shared_collection_photos(token)` (service role only) for the main photo
  of exactly those things, signed for ten minutes. A malformed, wrong or cleared token gets the same 404, "This link
  doesn't work any more", and a malformed one never reaches the database. `Cache-Control: no-store`.
- **Components for every list:** `ListTop` (title and lede or a stat row, the add button beside the title, 44 px search,
  the square filter button with its count badge, the quiet line; Filter and sort as a sheet under 1024 px and a panel
  under its button from 1024), `Tile` (4:5, radius 16, overlay, tag; photo, no-photo, mosaic, set with its 5 px bar and
  missing-piece variants), `TileGrid` (2 columns / 10 px, 5 / 16 px from 1024) and `TickList` (search, 58 px `Thumb`, a
  real checkbox per row, order kept for covers, `max`, locked rows "Already in this collection"). All in `/kit`.
- **Pages:** `/collections` (title, "N collections", three sorts, mosaic tiles, New collection), `/collections/:id` (back
  row with More: Rename, Change the cover photos, Move, Share by link, Delete; stat row; "Search ‹name›"; Collections
  inside, then its own things as plain tiles; Add menu with the badged box and cabinet, gone to plain Add two deep;
  delete starts on Cancel and says how many collections inside go with it) and `/s/:token` (the front door's bar,
  public). `NewCollectionSheet` serves both pages. Before U1, Collections is a link in today's top bar and every add
  button is the labelled one beside the title.

### Decided here (tell me if you want it the other way)

- **Share by link asks once before making the link.** The sheet says what a link shares, then "Make the link and copy
  it"; after that it shows the link, Copy link and Stop sharing. The plan had More make and copy it at once; one tap more
  so nobody makes a public link by accident.
- **Re-sharing keeps the same link** (`share_collection()` keeps an existing token); Stop sharing clears it for good.
- **Covers come from the collection's own things** (the plan's `cover_rank` is on `collection_items`), so a collection
  whose things are all inside its subcollections shows the newest three from below and its sheet says why.
- **The mosaic:** chosen covers first, then the newest by when they were added, things with a photo before things
  without. An empty collection gets the no-photo tile (its name on the tint), not three empty slots.
- **"Recently changed"** counts things in or out and collections made, moved or renamed, up the tree; a cover change does not.
- **The Add menu is a sheet** (a centred dialog on a laptop) with the two badged choices; two deep, Add opens Add things.
- **The back row** (‹ parent, and More at the right) sits above the title at every width until U1.
- **Things' meta line** is the category's name and the format; on the shared page the same.
- **The tick list loads up to 1,000 of my things** and says so past that.
- **The old top bar tightens under 480 px** (smaller padding and type) so Collections, About and Sign out fit at 390 px
  without scrolling sideways (found in the walk).
- **The six tints moved to `lib/thumb.js`** so `Thumb` and `Tile` draw the same ones.
- **Spec text fixed:** VISUAL_DIRECTION §7 "Collections" said "the tick list (§7.8)", a section that doesn't exist; it now
  names `TickList` and what it is (the lead's note).
- **Spec text fixed after the review, for Ethan to confirm:** §7 "A collection" now lists "share by link" in More, and
  has a short entry for the public shared page (the front door's bar, the name, its things' tiles, each collection inside
  as a group), as built.
- **One lock order for collections (review):** moves, deletes and things in or out go through functions that take the
  owner's lock before any row; `authenticated` lost the privilege to update `parent_id` directly, so `move_collection()`
  is security definer and checks the owner itself (the same-owner key still refuses another owner's parent). Rename and
  Stop sharing stay plain updates. The API's PATCH takes a rename or a move, not both at once.
- **A shared page's failed photo fetches fresh links** only when the ones shown are at least a minute old: a batch of
  expired links fetches once, and a photo that is really broken doesn't fetch again and again.
- **The 1,000-thing note** says the same in New collection and Add things: "Showing your newest 1,000 things; older ones
  can't be picked here yet." (It used to promise the collection page, which has the same cap.)
- **The narrow top bar** keeps the 19 px wordmark and 14 px links, and takes the room from the links' padding (7 px a side
  under 480 px). It fits from 390 px; at 360 px it still scrolls about 23 px sideways until U1 replaces the bar.

### Where it differs from the plan

- Share by link: one confirming tap before the link is made (above).
- Remove things: the API has it; no button in the app yet (S15b's item page "In collections" is the natural place).

### Checks

- After the review: DB 268 passed, backend 645 passed and 15 skipped, frontend 319 passed; `npm run build` passes (each
  fix's tests are listed under Review below). The counts that follow are from before the review.
- DB 262 passed (19 new in `tests/db/test_collections.py`: depth 0 to 2, depth 3 on insert and on move, a dragged
  subtree, loops, another owner's parent, two moves at once, counts at every level, mine only, mosaic order and covers,
  covers unique and from its own things, create in one step, delete keeps things, recently changed up the tree, the share
  function's columns, anon with no token / a wrong one / after clearing, an empty shared collection, photo paths for the
  service role only and only for shared things, functions closed to anon; `test_rls`'s share test reads the new columns).
- Backend 644 passed, 15 skipped (21 new in `backend/tests/test_collections.py`: each route's calls, the refusals' words,
  a 404 for another owner's parent, the share page signing only listed things at 600 s with no sign-in, the same answer
  for malformed, wrong and cleared links, photos failing softly).
- Frontend 313 passed (19 new in `src/lib/collections.test.js`; `sheets.test.js` reads the tints from `lib/thumb.js`);
  `npm run build` passes, with the colour check.
- Browser walk (Claude in Chrome, local Supabase, a throwaway local user with 7 items and 6 photos, no model, no
  catalogs): made Anime and manga › Manga › Trigun from the pages (New collection, Add → New collection inside twice,
  tick list search), counts 2 · 5 · 0 at the top; at Trigun, Add goes straight to Add things; a fourth level and a
  subtree move too deep refused by the API in plain words, a loop too; cover photo on Trigun leads its mosaic; Move to
  Shelf and back; Share by link made and copied the link, the shared page showed Manga and Trigun with signed photos (and
  `curl` with no sign-in got no prices or places); Stop sharing, then the link said "This link doesn't work any more";
  delete Manga said its collection inside goes too, landed on Anime and manga, every item kept. 390 px (in an iframe, the
  window would not resize) and 1280 px, light and dark. Found and fixed: the top bar scrolled sideways at 390 px; the
  filter panel's "Recently changed" wrapped (panel 340 → 380 px); "The 1 collection inside it goes" reworded; an empty
  collection's blank mosaic; the cover sheet's order now matches the page.
- Paid runs: none ($0).

### Review (`/code-review` high): 10 findings, 10 fixed

1. **A collection with a few hundred things wouldn't open, and removing many failed** (`item_id=in.(...)` in a GET URL;
   about 210 ids pass 8 KB, so the request got a 414). Fixed: `collection_things(id)` returns its own things with their
   main photo paths in one call, and removing goes through `remove_collection_items()` with the ids in the body.
   Tested: backend, a fake PostgREST that refuses any GET URL over 8 KB opens a collection of 300 things and removes 300;
   DB, `collection_things` with 300 items and the first photo of each.
2. **The 1,000-thing cap:** Add things now shows the same note as New collection, and New collection no longer promises
   the collection page. Tested: frontend, both sheets show `moreThings()` and neither says "from the collection's page".
3. **Deadlock (reviewer verified):** a plain update of `parent_id` took the row's lock and then waited for the owner's
   lock in the trigger, while a collection made inside it held that lock and waited for the row. Fixed: moves, deletes
   and things in or out go through functions that take the owner's lock first, and `parent_id` can no longer be updated
   directly. Tested: DB, the reviewer's case with two connections (no 40P01, one after the other, P ends under Q with its
   child two deep), a plain update of `parent_id` refused, every move test through `move_collection()`, and the API's
   PATCH calls the function.
4. **Spec text:** §7 "A collection" More list gains "share by link", and the shared page gets a short entry. In "Decided
   here" for Ethan to confirm. Tested: by reading it.
5. **The wordmark shrank to 17 px and the links to 13 px under 480 px.** Fixed: 19 px and btn-sm's 14 px stay, and the
   links' padding gives the room. Tested: frontend, the narrow rule sets no font size and doesn't touch `.brand`; browser,
   the bar fits at 390 px (wordmark 19 px, links 14 px).
6. **Deleting a collection inside another didn't change the ones above it.** Fixed: an after-delete trigger touches the
   old parent's chain. Tested: DB, deleting Trigun freshens Manga and Anime and manga, not Shelf.
7. **A shared page's lazy photos could outlive their ten-minute links.** Fixed: a tile's failed photo says so
   (`photo-error`), and the page fetches fresh links once a batch, when the ones shown are a minute old. Tested: frontend,
   the staleness rule and the wiring; browser, a photo broken within the first minute fetched nothing, and one broken
   after it fetched once and the earlier broken photo came back.
8. **A tile's failed mosaic slots stayed failed when its mosaic changed.** Fixed: they are cleared when the mosaic
   changes. Tested: frontend.
9. **Move could show the last choices while the new ones loaded.** Fixed: they are cleared before the fetch, and a failed
   fetch shows its error instead of "nowhere else it can go". Tested: frontend.
10. **The shared page offered Log in to someone signed in.** Fixed: "Open Provenance" (to Collections) when signed in.
    Tested: frontend; browser, signed in it shows Open Provenance.

Kept as they are, by the lead: the shared page's signed URLs (the reviewer found the owner's id in the path harmless: a
random UUID that opens nothing), and no "Remove from this collection" button (Ethan's question below).

### Not checked, and not done

- A real phone, the cloud, the real model and real catalogs (none used here). The shared page opened signed in in the
  walk (the API itself was checked signed out with `curl`).
- Sets counts are 0 everywhere in the walk (no shared sets locally); the DB tests cover them.
- Remove things from a collection has no button yet.
- The top bar at 360 px still scrolls about 23 px sideways (fits from 390 px, the spec's phone); U1 replaces the bar.
- The deadlock fix covers everything the app does; a thing deleted at the same moment its collection is deleted can still
  meet a deadlock, which Postgres detects and aborts (one of the two is refused and can be retried).
- Re-walk after the review: the shared page signed in (Open Provenance, the photo refresh), a 300-thing collection only
  in tests, Move to the top level through the new function, the top bar at 390 px. Add things' 1,000 note only in tests.

### For Ethan to check

1. Make a collection two deep with things at each level: the counts on each page count everything below.
2. Share a collection, open the link in a private window on your phone: names, photos and catalog details only.
3. Stop sharing and reload the link: "This link doesn't work any more".
4. **Your choice:** the shared page's photo URLs are Supabase signed URLs, whose path starts with your account's id (a
   random UUID; nothing can be done with it, and the review found it harmless). Hiding it would mean the backend passing
   the photo bytes through itself. Fine as is, or proxy them?
5. **Your choice:** where "Remove from this collection" goes (S15b's item page "In collections", or on the collection page too).
6. **Confirm the spec text** added to VISUAL_DIRECTION §7 "A collection" (share by link in More; the shared page).

### Later

- Rate-limit `/api/shared/{token}` before the app is public (tokens are 144 bits, so guessing is not the worry; load is).

**Model:** Opus. **Hours:** 1.25: 12:38 to 13:40 MST on 2026-12-04, builder, review and fixes, unattended agent time (session timestamps), rounded up. **OpenAI spend:** $0.

**Hours, adjusted 2026-12-09:** 0.75 in the log (was 1.25). The release-database batch (RDB3 to RDB6, open PRs #59 to #62) ran at the same time, so the shared time is split with those rows. See [the overlap audit](log-overlap-audit.md).
