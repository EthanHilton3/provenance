## AO: Already own it? (built, waits for Ethan's check)

Branch `already-own-it`, stacked on `s14-occasions-people` at a1e5a76 (S14a and S14b). Builds
[docs/BATCH_C_PLAN.md](../docs/BATCH_C_PLAN.md) "AO: Already own it?" (batch run C, part 3 of 5) and DESIGN.md "Already
own it? (before saving)", to [VISUAL_DIRECTION](../docs/VISUAL_DIRECTION.md) §2, §4, §5.1, §5.2 and §7 Items (Add items);
§7 "Saved, after a review card" is unchanged. DESIGN.md "Build plan and daily goals" **Already own it?** is ticked.
Migrations: `20261204160000_already_own_it.sql` and `20261204170000_already_own_it_review_fixes.sql` (the review's
fixes; both local only, waiting for the batch's dry run and Ethan's yes).
Intake prompt: unchanged (v4). Commit: see the branch.

### What was built

- **The check** (`owned_matches()`, security invoker, plpgsql, stable): up to 5 of my own items that look like a card's
  thing, each once at its strongest match, strongest first: `release` (the same release, or an item whose release has
  the card's barcode), `barcode` (the same barcode on an item saved without a release: `attributes.barcode`, which the
  scan miss, the photo card and add by hand keep, or its intake job's `barcode`), `work` (the same film, show or book in
  another release, through `release_works`: the card's release's works, or the catalog refs the card picked), `name` (a
  close name in the same category, pg_trgm similarity at or above `p_threshold`, only for a card with no release and no
  picked film, after the review). `p_exclude_job` leaves out items saved from the card's own intake job. RLS and an explicit
  `owner_id = auth.uid()`: another user's items are never compared or returned. Both spellings of a UPC-A are tried.
  A new `items (owner_id, release_id)` index. It only reads.
- **Works I own** (`works_i_own(p_work_ids uuid[] default null)`, security invoker): every work linked to any release of
  any of my items, with how many of my items hold it; `p_work_ids` narrows it. S15's "what am I missing?" anti-joins a
  set's members against it.
- **The route** (`backend/app/owned.py`): `POST /api/items/owned` with `{candidates: [...]}` (1 to 100: a card is one, a
  group grid one per row), each `{name, category_id, release_id, barcode, work_refs}`; the answer is one list of matches
  per candidate, in order. One RPC per candidate through the user's token, six at a time; a candidate with nothing to
  compare (a name with no category, say) calls nothing. Barcodes go through `gtin.parse()` (canonical; a bad check digit
  is a 422); work refs must be single films, shows or books. Everything travels in the POST body, never a URL.
- **The placeholder threshold:** `OWNED_NAME_THRESHOLD` (config `owned_name_threshold`, default 0.45), commented as
  provisional until the Eval after D1's import, passed to the function on every call.
- **`scripts/owned_threshold.py`:** a labelled CSV (`name_a,name_b,same`) in, every pair's similarity and precision and
  recall per threshold (0.20 to 0.90) out. It computes pg_trgm's similarity itself (no database, no network); a DB test
  checks it against Postgres on seven pairs (punctuation, accents, underscores, one-letter words).
- **The question** (`frontend/src/components/OwnedQuestion.vue`, logic in `frontend/src/lib/owned.js`): a `Message`
  (info, the keepsake-box icon) "You have this already: ‹name›, ‹the same release / the same barcode / a close name in
  the same category›", or for a film in another release "You have Spirited Away on Blu-ray; this is the DVD." Any other
  matches follow as "Also: …" links. **Save another copy** (primary), **Open the one I have** (soft, a new tab), and on
  the photo card **Discard this photo** (danger-quiet, opening the card's own Discard sheet). It never blocks: Save
  stays enabled throughout.
- **Where it asks:** the photo card (Review; the used barcode hit's release, the barcode kept on the card, the picked
  catalog film, the name and category), the barcode card right after a scan (above the form, so it helps in a store),
  each row of the group grid (a "You have this" mark in the row's chip line; tapping it opens the question in the row;
  the row stays selected) and add by hand (once the name and category are set, above the form). The check runs when the
  card opens and again after a short pause while typing.
- **Two tabs:** every Save runs the check again. A match this card never showed (another tab saved it since) asks once
  more and scrolls the question into view; one it already showed doesn't ask again. On the grid, the rows with a new
  match get the mark, the first opens, and a line says "Since this list opened, one of these turned up among your
  things. Check the marked row, then save again." A check that fails never stops a save.

### Decided here (tell me if you want it the other way)

- **Open the one I have opens a new tab**, everywhere, so the card's unsaved work is never lost (the scan page and add
  by hand keep nothing on the device; the review cards do, but one rule is simpler). A line under the buttons says so.
- **A group grid row offers Keep it in the list and Leave this one out** (unticks the row) instead of Save another copy
  and Discard this photo, since the row only stays ticked and discarding the photo would throw away every row; the
  grid's own Discard is still at the bottom.
- **On a scan miss the question has no first choice**, only Open the one I have: Photograph the box and Add by hand
  are the ways on, and each asks again on its own card.
- **The grid's mark is a full-size Chip (44 px)**, not compact: the review asked for compact at 36 px or more, but
  T3's rule (a test) keeps every tappable chip in the grid at 44 px.
- **Tapping Save while the question shows saves** (it is the same as Save another copy): the question is advisory.
  Save another copy is disabled while the card can't save (after the review).
- **A barcode that names a release I own counts as the same release**, even when the card has no release yet (one
  barcode is one release).
- **The name match computes `similarity()` on my items in that category** (the `(owner_id, category_id)` index) rather
  than the trigram index's `%` operator, which would need the threshold set per transaction. One owner's one category is
  small; revisit if a category passes a few thousand things.
- **The grid asks only when the mark is tapped** (and on Save for a new match), so a shelf with several things I own
  doesn't open a stack of questions at once.
- **Add by hand's question sits above the form** (first built below it; in the walk it was off-screen while typing the
  name).

### Where it differs from the plan

- None in behaviour. The plan's "Discard this photo on an intake card" is on the photo card; the group grid uses Keep it
  in the list and Leave this one out (Decided here). The scan page's miss asks too (the review's finding 5).

### Checks

- After the review: DB 303 passed, backend 683 passed (15 skipped), frontend 363 passed, `npm run build` passes (the
  counts below are from the first build).
- DB 301 passed (14 new in `tests/db/test_already_own_it.py`: each match kind, a barcode naming my release, both UPC
  spellings, a box set's films, a close name only in the same category, the threshold parameter and its bounds, strongest
  first and each item once, the limit, another user's items never returned for any kind, no user and anon see nothing,
  works I own (and another user's film is not mine), the index, the script's similarity against pg_trgm).
- Backend 682 passed, 15 skipped (20 new: `tests/test_owned.py`, the route and each surface's call, the threshold from
  config, nothing called for a candidate with nothing to compare, the grid in row order, bad requests; and
  `tests/test_owned_threshold.py`, the script on a made-up CSV).
- Frontend 355 passed (14 new in `src/lib/owned.test.js`: the candidate, the line's words, the live check and the check
  on Save, two tabs, a failed check, the grid's batched check, the question's three choices, the grid's mark, each
  surface's recheck); `npm run build` passes, with the colour check.
- Browser walk (Claude in Chrome, local Supabase, fake worker, fake TMDB and UPCitemdb, `EMBEDDINGS_FAKE=true`, two
  throwaway local users): scanned 826663208511 and saved; scanned it again: "You have this already: Nausicaa …, the same
  release", Open the one I have links `/items/<id>` in a new tab; saved a copy through the API as a second tab, then Save
  another copy asked once more ("Also: …") and the next tap saved. Photo card: saved the first green photo as a shared
  Blu-ray; the second asked "You have Spirited Away on Blu-ray already" and, after picking DVD, "You have Spirited Away
  on Blu-ray; this is the DVD."; Discard this photo opened "Discard this card?" (cancelled). Group grid: the Spirited
  Away row got "You have this" and stayed ticked; its question offered Leave this one out; a Super Mario Odyssey saved
  through the API meanwhile made Save ask ("Since this list opened, one of these turned up…") and the second Save saved
  6 items. Add by hand: "Two slice toaster, chrome" in Kitchen › Appliances asked about the shelf's "Two-slice toaster";
  Save another copy saved and opened the item. The second user saw no match for the release before saving one, and
  afterwards only their own; the first user's answer never listed it. 390 px (in iframes; the window would not resize)
  in light and dark, and the laptop width in dark; no sideways scroll at 390. No console errors.
  **Found and fixed in the walk:** add by hand's question was below the long form; it is above it now.
- Re-walk after the review (same setup, fresh database): Toy Story 3's card asked nothing with Toy Story 2 owned; the
  scan card's Save another copy disabled with the name cleared, the question kept; a scan miss asked "Unlabelled box
  set, the same barcode" above the two ways on, and Add by hand from it asked at once; a shelf row showed the 44 px
  "You have this" chip, stayed ticked, and offered Keep it in the list. No console errors; servers stopped.
- Paid runs: none ($0).

### Review

### Review (`/code-review` high): 8 findings, 8 fixed

1. **Important:** the close name ran even when the card knew its release or its film, so Toy Story 3 asked about Toy
   Story 2 (0.71). `20261204170000_already_own_it_review_fixes.sql`: the name branch runs only when the card has no
   release (its own or one its barcode names) and no works. Tested (DB: Toy Story 2 owned, a card with Toy Story 3's
   release, its ref or its barcode asks nothing; a name alone still asks; the order test updated). Re-walked: scanning
   Toy Story 3 asks nothing.
2. **Important:** Save another copy hid the question and then saved nothing when the card couldn't save (no name, a
   price to fix). The button is disabled while the card can't save (`canSave`), and each surface's `saveAnother()`
   checks the guards before dismissing. Tested (frontend). Re-walked: clearing the name on the scan card disabled it
   and the question stayed.
3. **Important:** the check on Save went ahead when a live check bumped the sequence during the Save request. Save
   has its own sequence, drops any live check on its way, and counts as new what the card had shown when Save was
   tapped (the grid the same). Tested (frontend, a live check landing while Save waits: it asks).
4. When the card stopped asking (add by hand lost its name), an old question stayed and a late answer could land.
   Now the matches clear and the sequence moves on. Tested (frontend, both).
5. A scan that missed the catalog never asked, though the code may be on something I kept; add by hand needed a name
   and category even with a barcode. The miss asks by its barcode above Photograph the box and Add by hand (only Open
   the one I have), and add by hand asks on anything it can compare. Tested (frontend). **Found in the re-walk:** the
   miss's answer was compared with `result.value === r`, which is never true (Vue's proxy), so it was always dropped;
   now it compares the code. Tested. Re-walked: the miss asked "the same barcode", and Add by hand asked at once.
6. An item saved from the card's own intake job (an earlier row of the same photo) was asked about. `p_exclude_job`
   (null leaves nothing out), sent by the photo card and the grid. Tested (DB, backend, frontend). The first try left
   out every item with no job when none was given; the DB tests caught it.
7. A grid row's first button said Save another copy but only kept the row ticked. It says **Keep it in the list**
   (`another-label`). Tested. Re-walked.
8. The grid's mark was a hand-rolled 32 px pill; it is a `Chip` (accent, full 44 px: T3's test forbids compact chips
   in the grid). `useOwnedCheck` stops its timer and drops late answers when its scope ends (`onScopeDispose`); the
   grid clears its timer on unmount; the grid's live check caches each row's answer by its candidate, so an edit sends
   that row only (Save always asks the server). Tested (frontend: no check after the scope stops, only the edited row
   sent).

### Not checked, and not done

- A real phone, the real model, real catalogs, the cloud (the migration is local).
- The threshold is a placeholder: the Eval after D1's import labels pairs from Ethan's own items and sets it.
- Laptop width in light was not looked at separately (the same components and tokens as the 390 light check).

### For Ethan to check

1. Scan a barcode you've already saved: the card says "You have this already: ‹name›, the same release" right under
   the found line, with Save another copy and Open the one I have.
2. Review a photo of a film you own on another format, pick its format: "You have ‹film› on ‹format›; this is the
   ‹format›."
3. A shelf photo with something you own: its row shows "You have this" and stays ticked; tap the mark for the question.
4. Add by hand a near name in the same category: the question appears above the form once the category is set.
5. Two tabs: open the same card in both, save in one, then Save in the other: it asks once more, then saves.

### Later

- The Eval for the close-name threshold (after D1's import): label 30 to 50 pairs, run `scripts/owned_threshold.py`,
  write `docs/OWNED_NAME_THRESHOLD.md`, set `OWNED_NAME_THRESHOLD`.

**Model:** Opus. **Hours:** 1.0: 14:32 to 15:19 MST on 2026-12-04, builder, review and fixes, unattended agent time (session timestamps), rounded up. **OpenAI spend:** $0.
