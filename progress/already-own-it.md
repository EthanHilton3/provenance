## AO: Already own it? (built, waits for Ethan's check)

Branch `already-own-it`, stacked on `s14-occasions-people` at a1e5a76 (S14a and S14b). Builds
[docs/BATCH_C_PLAN.md](../docs/BATCH_C_PLAN.md) "AO: Already own it?" (batch run C, part 3 of 5) and DESIGN.md "Already
own it? (before saving)", to [VISUAL_DIRECTION](../docs/VISUAL_DIRECTION.md) §2, §4, §5.1, §5.2 and §7 Items (Add items);
§7 "Saved, after a review card" is unchanged. DESIGN.md "Build plan and daily goals" **Already own it?** is ticked.
Migration: `20261204160000_already_own_it.sql` (local only, waiting for the batch's dry run and Ethan's yes).
Intake prompt: unchanged (v4). Commit: see the branch.

### What was built

- **The check** (`owned_matches()`, security invoker, plpgsql, stable): up to 5 of my own items that look like a card's
  thing, each once at its strongest match, strongest first: `release` (the same release, or an item whose release has
  the card's barcode), `barcode` (the same barcode on an item saved without a release: `attributes.barcode`, which the
  scan miss, the photo card and add by hand keep, or its intake job's `barcode`), `work` (the same film, show or book in
  another release, through `release_works`: the card's release's works, or the catalog refs the card picked), `name` (a
  close name in the same category, pg_trgm similarity at or above `p_threshold`). RLS and an explicit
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
- **A group grid row offers Leave this one out** (unticks the row) instead of Discard this photo, since discarding the
  photo would throw away every row; the grid's own Discard is still at the bottom.
- **Tapping Save while the question shows saves** (it is the same as Save another copy): the question is advisory.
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

- None in behaviour. The plan's "Discard this photo on an intake card" is on the photo card; the group grid uses Leave
  this one out (Decided here).

### Checks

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
- Paid runs: none ($0).

### Review

(lead adds after review)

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

**Model:** Opus. **Hours:** pending (lead measures). **OpenAI spend:** $0.
