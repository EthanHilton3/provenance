## CK3: collection views and the shared link (built and reviewed, waits for Ethan's check)

Branch `c-check-views`, stacked on `c-check-thanks` (CK2) at 9dd7f27. Builds [BATCH_C2_PLAN.md](../docs/BATCH_C2_PLAN.md)
part CK3 (batch run C2, part 3), to [VISUAL_DIRECTION](../docs/VISUAL_DIRECTION.md) §6.2 (an uploaded cover) and §7 "A
collection" (the Show switch, Filter and sort, the cover sheet's Upload, the shared page; changed 2026-12-04).
Migrations: `20261204210000_collection_views.sql` and the review's `20261204213000_collection_views_review.sql` (local only, waits for the C2 dry run and Ethan's yes). Intake prompt:
unchanged. Commits: see the branch (the build and the review fixes), PR not opened.

### What was built

- **An uploaded cover:** `collections.cover_path`, one per collection. `POST /api/collections/{id}/cover-photo` cleans
  the upload exactly as an item photo (`photos.read_clean()`, now shared: the 15 MB cap, then `images.clean_photo()`:
  upright, at most 2048 px, JPEG, no EXIF, GPS or XMP), stores it as me at `<my id>/covers/<uuid>.jpg` in the private
  bucket, sets it through `set_collection_cover_photo()` and deletes the old file; a refused set deletes the new file.
  `DELETE .../cover-photo` takes it off and deletes the file; deleting a collection deletes its and its subcollections'
  cover files after the rows (`delete_collection()` returns their paths, read under the owner's lock). A file storage
  won't take is a 502, "Could not save the photo, try again.", as for item photos. While set, the tile (Collections, Collections inside, the shared link) shows the photo
  filling it (`collectionPicture()`); removing it brings the chosen things or the newest four back. The cover sheet is
  **Upload a photo · Choose things** (a Segmented): a preview tile, Choose a photo / Choose another photo, Use this photo,
  Remove the photo; Choose things says the photo shows while it is set.
- **Everything inside:** `CollectionBody.vue`, used by a collection's page and the shared link: the list top, the Show
  switch (By collection · Everything inside) under the stat row, Filter and sort with **Arrange by** (Collection,
  Category, Item; only shown for Everything inside) and **Order** (A to Z, Z to A, Newest, Oldest; also orders By
  collection's own things), the quiet line ("Sorted by newest first", "Arranged by category · A to Z"), foldable
  headings (§6.3: 48 px, chevron, count, three 30 px peeks when folded) with Fold all · Open all, and every tile tagged
  top left with where the thing is (§7; one line, 24 px, cut with an ellipsis, the whole path in its title). The choices are kept per collection on the device (`provenance.collection-view.<id>`), the folds
  per collection and arrangement. The owner's page reads everything inside from `GET /collections/{id}/inside` (CK1's)
  when it is first shown and again after any change.
- **The shared link like a collection:** `shared_collection_tree(token, collection id)` (replaces and drops
  `get_shared_collection`). Its columns: `collection_id, collection_name, parent_id, depth, has_cover, sets,
  mosaic_item_ids, item_id, item_name, category, release_title, edition, format, condition_grade, sealed, newest_rank`;
  never price paid, location, notes, giver, occasion, created_by, the owner, any path or any date: `newest_rank` is one
  number per thing over the shared tree (1 the newest), enough for Newest and Oldest. `GET /api/shared/{token}` and
  `/api/shared/{token}/{collection id}` build the page from it (stat row, children with cover or mosaic, own things,
  everything inside with places, the way back up inside the link) and sign, for ten minutes, only the main photos of
  things it returned under the collection shown and the covers of the collections directly inside it
  (`shared_collection_photos`, new `shared_collection_covers`, service role only). The page (`/s/:token/:cid?`): the
  front door's bar, a back row "‹ parent" inside the link, the eyebrow "Shared by link · read only", then
  `CollectionBody`. A collection outside the link, a malformed id, a wrong or cleared token: the same 404, "This link
  doesn't work any more".

### Decided here (tell me if you want it the other way)

- **No new storage policy.** The bucket's own-folder policies (read, insert, delete where the first folder is my id)
  already cover `<my id>/covers/...`; the migration adds a check tying `cover_path` to that folder and `unique`. The plan
  said "the column and storage policy": this is the policy side, done by the check.
- **An uploaded cover doesn't count as "recently changed"**, as chosen covers don't (S14a): the touch trigger now fires
  only for name, description, share_token and parent_id.
- **The cover sheet opens on Upload a photo when a photo is set**, else on Choose things. Saving chosen things while a
  photo is set is allowed; they show once it is removed.
- **Remove the photo doesn't ask first.** It deletes the app's copy only; the person's own photo is untouched, and the
  chosen things come straight back.
- **A thing in two collections inside shows once, under its first place** (this collection itself first, then by
  name, as the cover sheet orders places); its tag names that place.
- **Newest and Oldest** go by when the thing was put in the collection (for a thing in two places, the latest; on the
  shared page by its rank, which follows the same times);
  groups follow their newest or oldest thing. Reset puts Arrange by and Order back to Collection and Newest and leaves
  the Show switch.
- **The shared page keeps its own view per collection** (`provenance.collection-view.shared.<id>`), so the owner's
  choices and a visitor's don't mix on one device.
- **The shared Sets count** is in the stat row as on the owner's page (sets on the owner's Sets tab that any thing in it
  belongs to); it is a count only, no set names.
- **The share sheet's words** now say the collections' cover photos are shared too.
- **The Show switch is capped at 440 px wide** on a laptop so it doesn't stretch across the page.

### Where it differs from the plan

- The storage policy is the column's check (above), not a new bucket policy.
- The first build differed from the spec, and the review caught it: it left tiles untagged under Arrange by Collection
  and let a long tag wrap. §7 tags every tile in Everything inside and §6.2 makes the tag 24 px, 11 px 600, so every
  tile is now tagged and the tag is one line, cut with an ellipsis (fixed in the review commit). VISUAL_DIRECTION is
  unchanged. DEMO.md's S14a step 7 (the shared page with groups) now points
  to the CK3 section.

### Checks

- DB 376 passed (new or changed in `tests/db/test_collections.py`: the tree function's columns and nothing else, its
  per-collection sets and mosaics, an id inside the link gives the tree and one above it, another of the owner's,
  another owner's or a made-up one gives nothing, anon nothing without the token or after it is cleared and the old
  function gone, an empty shared collection, paths and covers for the service role only, the cover set and cleared only
  through its function and only in my covers folder, not "recently changed", the link says which collections have a
  cover and signs only theirs; `test_rls` reads the new function).
- Backend 782 passed, 15 skipped (new in `backend/tests/test_collections.py`: the upload cleaned, in my covers folder,
  replacing and deleting the old file; a refused upload leaves no file; not a photo never reaches storage; remove;
  delete removes the covers of it and below only; the tile's signed cover URL; the share page laid out like a
  collection, signing only what was returned and shown; a collection inside the link with its way back, signing only
  under it; an id outside the link, a non-id, and a function answer without it, all "This link doesn't work any more").
- Frontend 447 passed (12 new in `src/lib/collectionViews.test.js`: the switch, Arrange by and Order and their words,
  ordering and grouping, tags, the view kept per collection, the quiet line, CollectionBody's wiring, the cover sheet,
  the API calls, the shared page's navigation and back row; older tests follow the new markup); `npm run build` passes.
- Browser walk (Claude in Chrome, local Supabase, fakes only, external catalogs pointed at a dead local port; a
  throwaway user seeded through the API: Trigun Deluxe 1 and Trigun Maximum Deluxe 1 to 5 as one set, The Hobbit in
  Books, Akira 1, a poster with no photo, Anime and manga › Manga › Trigun, Books): uploaded a generated shelf image as
  Trigun's cover through the sheet (file input), Manga's tile showed it; removed it (file and column gone in storage),
  uploaded twice (one file left, PNG stored as JPEG); Everything inside on Anime and manga with all 12 Arrange by ×
  Order pairs (groups and tiles in the expected order, tags as above), the view kept after a reload; folds with peeks.
  Shared link signed out (after signing out): Log in in the bar, the cover signed, Anime and manga → Manga → Trigun and
  back by the back row, Everything inside there; Books' id, a non-id and a wrong token all "This link doesn't work any
  more"; `curl` with no sign-in: no price, place, note, owner or path in the reply. 390 px (frames) and the laptop
  width (a 1280 px frame and the full window), dark and light (light by switching the dark rules off in the frames).
- Paid runs: none. $0.

### Review

Review (`/code-review` high): 9 findings, 9 fixed. Migration `20261204213000_collection_views_review.sql` (the first
CK3 migration is untouched).

1. **Important: the shared link gave anon when each thing was put in** (`added_at`). The function now returns
   `newest_rank` (row_number over the latest time in the tree, item id as tiebreak) and the shared page orders Newest
   and Oldest by it (`recency()`). Tests: DB, no time or date column or value is returned and the ranks follow the
   times, one per thing; backend, no `added_at` or `created_at` key anywhere in the reply; frontend, ordering and
   grouping by rank.
2. **Important: deleting a collection read its covers outside the owner's lock.** `delete_collection()` now collects
   the subtree's cover paths under the lock, deletes, and returns them; the route deletes exactly those files. Tests:
   DB, it returns only the deleted subtree's paths (a child moved out first keeps its cover), `{}` for none, PT404 for
   another owner's; backend, the route removes exactly what the function returned.
3. **Nit, spec difference: tags** (see "Where it differs"). Every tile in Everything inside is tagged; the tag is one
   line at 24 px with an ellipsis and its whole text in `title`. Tests: the tag on both grids, the Tile's markup and rule.
4. **Nit: the shared page could show an older answer that arrived last.** `latestOnly()` in `load()` and the refresh.
   Test: two loads answered out of order keep the later one and its loading state; the page's wiring.
5. **Nit: Everything inside could be refilled by an older read** and lose its loading state early. The same guard in
   `loadInside()`. Test: as 4, and the wiring.
6. **Nit: groups were keyed by their words**, merging a collection's own things with a child of the same name. Keyed by
   the place's path (and the category's id), the label kept apart. Test: "Zelda" inside "Zelda" stays apart, as do two
   categories with one name.
7. **Nit: heading ids could collide for names that differ only by accents.** Ids now come from the group's index.
   Test: the wiring, and "Pokémon" and "Pokémón" as two groups.
8. **Nit: a file storage refused was a bare 500.** `photos.store_file()` turns it into a 502, "Could not save the photo,
   try again.", for covers and item photos. Tests: one each, nothing set when the cover won't store.
9. **Nit: `storage.py`'s docstring named the dropped function.** Now names `shared_collection_tree()` and the covers.

After the fixes: DB 378 passed; backend 784 passed, 15 skipped; frontend 452 passed; `npm run build` passes. No
browser re-walk (the fixes are covered by the tests above; the walk before review stands for the rest).

### Not checked, and not done

- A real phone, the cloud, real catalogs, the real model (none used). HEIC covers (the backend path is the item
  photos' one; not uploaded in the walk). Light mode by the system setting.
- A shared page left open past ten minutes (the refetch is S14a's, unchanged, and now one wiring through CollectionBody).

### For Ethan to check

1. A collection inside another: More → Change the cover photos → Upload a photo, a photo from your phone: its tile on
   the parent's page is the photo. Open the sheet again, Remove the photo: the things come back.
2. Anime and manga → Everything inside: each Arrange by (Collection, Category, Item) and Order; Fold all, Open all;
   leave and come back: your choices are kept.
3. Share a collection with collections inside, open the link signed out on your phone: the stat row, the switch,
   open a collection inside and come back with the back row.
4. Change the id at the end of a shared link to another collection of yours: "This link doesn't work any more".

### Later

- A thing in two places could carry a "+1" on its tag.

**Model:** Opus (builder), Opus (review). **Hours:** 2026-12-04 20:47 to 21:50 (build, review, fixes; unattended agent time, CLAUDE.md K): **1.25 h**.
**OpenAI spend:** $0.
