## P2: barcodes read off photos, and the daily counters (built, waits for Ethan's check)

Branch `p2-barcode-photos`, from `t5-look-picks` at b1e7957 (batch run B2, part 3). Builds
[BATCH_B2_PLAN](../docs/BATCH_B2_PLAN.md) "P2: barcodes read off photos, and the daily counters", to VISUAL_DIRECTION §7
"Items" (the counters, "A barcode is also read off photos when one shows").
Migrations: `20261203230000_barcode_photos.sql` and, from the review, `20261203233000_stack_barcodes_guard.sql` (local only). Intake prompt: unchanged (v4).
Commit: see the branch (one commit). PR: none yet.

### What was built

- **Read on the device, before upload** (`lib/photoCodes.js`, `lib/stacks.js`, `IntakeView.vue`, `IntakeStacks.vue`).
  Every photo picked, taken, or added with "+ Another photo of this item" goes through the scan page's own decoder
  (`decodePhoto()`: the browser's BarcodeDetector or the zxing-cpp ponyfill, then `pickCode()`'s check digit), one photo
  at a time, with no network and no AI. A photo that can't be opened (HEIC outside Safari), a decoder that won't load,
  or one slower than 15 s reads as no code. A stack's code is the first read off its photos, in order (`stackCode()`);
  its tile says **Barcode read** (accent, with the barcode icon). One code per stack, one stack per code
  (`stackCodes()`: a code read off two stacks stays with the first). Nothing in "Many items" mode, and nothing while a
  scan-miss barcode is kept (that one goes with the one item, as before). A tile still being read says "Reading
  barcode…"; a second copy of a code says "Same barcode as another photo; read once". Upload waits for the reading
  (the button says "Reading barcodes…") at most 20 s in all, then sends `stack_barcodes`, one code or null per stack.
- **The job carries it** (migration). `intake_jobs.barcode_source`: `photo` or `scan_miss` (every older barcode was a
  scan miss; a code always has a source). `create_intake_jobs()` takes `p_stack_barcodes` (a list parallel to
  `p_stacks`): single mode only, valid codes in the stored form, no code twice, not with `p_barcode`, stacks only. The
  API checks the same first and sends codes in canonical form (`JobCreate.stack_barcodes`).
- **The worker looks it up first** (`worker.py` `_lookup()`, `barcodes.py` `find()`). The scan page's lookup is now one
  function, `find()`, used by `POST /api/barcodes/lookup` and the worker alike: the shared catalog, then the cache, then
  UPCitemdb inside `begin_catalog_call()`'s app and per-user budgets, a hit cached 30 days and made a shared release.
  The worker calls it as the job's owner (their daily share, `created_by`), after the photos are checked and before the
  model, only for a `photo` code in single mode. `found` and `not_found` are final (a retry never spends a second
  lookup); `unavailable` is not, so the next attempt asks again; refused for the per-minute cap it waits 15 s and asks
  again, up to 75 s, inside the lease. It writes `barcode_lookup` (`found`, `not_found`, `unavailable`) and
  `barcode_release_id` with the job's result. A miss, a spent budget or a lookup that throws changes nothing: the
  model reads the photos and the card is made as before. A `scan_miss` code is never looked up. The fake worker asks
  UPCitemdb only when `UPCITEMDB_URL` is local (the fake one); the shared catalog and cache still answer.
- **A hit is offered on the card** (`intake.py`, `IntakeCard.vue`). The job reply has `barcode_hit` (the release in the
  scan page's shape, with its works, and the listing's hints), embedded through the new foreign key; `created_by` is
  never selected. The card shows "Found by barcode 200000001230, read off the photo", the release's title and
  publisher, and "Saving makes this your copy of it." As on the scan page: saving links the item to the release, the
  edition is a one-tap question (the listing's words, then Standard), and a release with no film or book yet shows
  Catalog match (nothing linked unless picked; no share box, the release exists). The rest of the card is the AI's.
  **Not this one** drops the release and the barcode (the share box comes back); Undo restores them; the choice is kept
  with the card's draft. A failed job with a hit opens the scan page's card (`lookupToDraft()`) instead of a blank one.
  `linkPickedWork()` (`lib/catalog.js`) is the scan page's old `linkWork`, now shared.
- **Daily counters** (`intake_limits_today()`, `GET /api/limits/today`, `lib/limits.js`, `ItemsView.vue`). A security
  definer function with no parameter returns only the caller's photos read in the last day (`intake_photos_today()`,
  limit 200), their UPCitemdb lookups (their `catalog_calls` rows, as the budget counts them: the shared catalog and
  the cache make no row), and when the oldest of each leaves the window. The API adds the per-user lookup limit from
  settings (20). Items shows "Photos read today: 2 of 200" under Add from photos and "Barcode lookups today: 1 of 20"
  under Scan a barcode; at the limit the line turns warn and says "More from 3:15 pm" (or "tomorrow, 9:02 am").
- **Test photos:** `frontend/src/lib/fixtures/barcode-box.jpg` and `plain-box.jpg`, drawn by `make_barcode_photos.py`
  (an EAN-13 of the made-up code 0200000001230, no real product); the fake UPCitemdb knows the code as "Test Pattern
  (Blu-ray)".

### Decided here (tell me if you want it the other way)

- *(Changed 2026-12-04 by Ethan: a hit now waits for **Use it**; [b2-answers](b2-answers.md).)* **A hit is linked unless you say "Not this one",** rather than waiting for a tap to accept it. That is how the scan
  page treats a hit (the code is exact); the edition and the film stay questions. Declining also drops the barcode, on
  the view that it was printed on something else in the photo.
- **The card's other fields stay the AI's,** including the name (the release's listing title shows above it). On the
  scan page the name is the listing's title; here the model has read the box.
- **No Catalog match "share" box on a hit,** and the F7 box-list mode is not passed in: the card behaves as the scan
  page does for a found release. A box set found by barcode links a picked collection's films, all ticked.
- **A found or not-found answer is final; "unavailable" is not** (review finding 1, replacing "one lookup per job,
  whatever the outcome"). The per-minute cap is app-wide, so a batch of barcode photos meets it: the worker waits and
  asks again, 75 s at most. A spent budget (the app's or the owner's), a cool-down or a catalog error is stored as
  `unavailable` (kept so it can be seen, rather than null) and the card is made as today; the next attempt, if there
  is one (a model retry, or Try again on a failed job), asks again. A catalog error can then spend the owner's share
  once per attempt, at most 3 per job plus manual retries.
- **The worker looks up after checking the photos,** before downloading them: a broken job spends no lookup.
- **The fake worker never asks the real UPCitemdb** (only a local `UPCITEMDB_URL`); not in the plan, but `--fake` is the
  no-cost mode.
- **Every photo is decoded,** not only the first of a stack: stacks can change after the photos are added. One at a
  time: a photo slower than 15 s reads as no code, but the next decode waits for it (up to 60 s), and a code it reads
  late is kept. Upload waits 20 s at most in all (review findings 4 and 5).
- **A code read off two items stays with the first;** the second tile says "Same barcode as another photo; read once"
  and sends none (the database would refuse it).
- **The counters are the last 24 hours,** the window both limits use, worded "today" as the spec says. Shown only on
  Items (the spec's place), not on Add from photos or the scan page.
- **The photo limit (200) is repeated in `intake_limits_today()`;** the lookup limit comes from the backend's setting.
- **"Paused for everyone" comes from the backend's service role** reading `catalog_calls` (only a time leaves, nothing
  about who called): no migration for it. It shows for the app's daily budget and a cool-down, not for the per-minute
  cap (a minute is too short to be worth a line).
- **On "Not this one" the release's format and edition stay** in the draft if they were taken (they are editable).

### Where it differs from the plan

- The plan's endpoint name `GET /api/limits/today` is kept; the payload is `{photos, barcode_lookups}`, each `{used,
  limit, next_at}`.
- "Under the two buttons" is today's two Items cards (the + Add items sheet is U-track work), as T5 did with its hints.

### Checks

- After the review fixes: DB 200 passed (3 new), backend 593 passed, 15 skipped (12 new), frontend 252 (8 new, in
  `src/lib/p2Review.test.js`; one wiring test updated); `npm run build` passes. Quick check against local Supabase:
  `/api/limits/today` gave `paused_until` null, then the cool-down's time after a `catalog_calls` row with a future
  `retry_after` (removed after). The UI changes were not walked in a browser again.
- Before the review: DB 197 passed (18 new, `tests/db/test_barcode_photos.py`: a code per stack marked `photo`, a scan miss marked
  `scan_miss`, a code always has a source, one stack per code, none on a Many-items photo, bad check digits and forms,
  codes matching the stacks and not with a scan miss, users unable to write the lookup columns, only a photo code looked
  up and only a hit has a release, the counters at zero, mine only (another user's and another provider's calls left
  out, a stack of 3 counts 3), the 24-hour window and when the oldest frees up, a retry counting again, anon and a
  token with no user refused, `catalog_calls` still unreadable) after `npx supabase db reset`.
- Backend 581 passed, 15 skipped (29 new, `backend/tests/test_barcode_photos.py`: codes sent per stack in canonical
  form, none sent when none read, seven refusals before the database, `barcode_hit` in the scan page's shape and absent
  otherwise, the counters read as the user, the lookup order (shared catalog with no outside call, the cache, then the
  provider charged to the owner), a spent budget, the fake worker never asking the real catalog, a hit written with the
  card while the model still reads, a miss / a spent budget / a failed lookup changing only the outcome, no second
  lookup for a scan miss, none for a group photo, no code, or an earlier attempt's outcome, the outcome kept on a
  retry, no lookup for a broken job, the scan page's lookup unchanged).
- Frontend 244 passed (15 new, `src/lib/barcodePhotos.test.js`: the drawn photo with a barcode decodes to its code with
  zxing-cpp, the ponyfill's engine, and the plain one to none; a bad check digit skipped; one photo at a time, a broken
  or slow photo as no code; a stack's first code; one stack per code; none in Many items or with a scan miss; the API
  body and the counters' GET; the counter lines and "More from"; `linkPickedWork()`; the three screens' wiring);
  `npm run build` passes.
- Browser walk (local Supabase, the fake worker, fake UPCitemdb and catalogs, `EMBEDDINGS_FAKE`, a throwaway local
  user, `OPENAI_API_KEY` blank), laptop width: Items showed 0 of 200 and 0 of 20; Add from photos with both drawn
  photos: "Barcode read" on the barcode one only, gone in Many items; uploaded; the worker logged "barcode found in
  upcitemdb"; the card offered "Test Pattern (Blu-ray)" with the edition question and Catalog match; saved: the item
  links the release, keeps the barcode, and the release got the picked film. The plain photo's card was as before.
  Items then showed 2 of 200 and 1 of 20. The barcode photo again: "found in releases", no new UPCitemdb call. Not this
  one, then Undo, on its card: the barcode field and the share box went and came back. 390 px (same-origin frames):
  the counters wrap cleanly; at 20 of 20 (filler rows in the local database, removed after) the line read "Barcode
  lookups today: 20 of 20. More from tomorrow, 7:17 pm" in warn; three photos with the same code twice: only the first
  tile says "Barcode read". Found and fixed in the walk: the counter took the group-count pill style (`.count` clash),
  and "Barcode read" could overflow a narrow tile (now wraps).
- Paid runs: none. $0.

### Review (/code-review high): 9 findings, 9 fixed

A fresh Opus reviewer: no security or RLS problems. Each fix has a test.

1. **Important. Fixed.** A busy minute, a cool-down or a spent budget was saved as a final `unavailable`, so jobs 6 to 8
   of a batch never got their release. Now only found / not found are final; the per-minute cap waits and asks again.
   Tests: `test_at_the_per_minute_cap_the_worker_waits_and_asks_again`, `test_it_waits_only_so_long_then_makes_the_card_without_it`,
   `test_unavailable_once_then_found_after_a_retry`, `test_a_spent_budget_or_a_busy_catalog_is_asked_again_on_the_next_attempt`.
2. **Important. Fixed.** A pick left over from a Catalog match no longer shown (the category changed) still linked
   the shared release. `hitPick()` passes it only while the matcher shows. Test: `a hit links the Catalog match pick only while that matcher shows`.
3. **Important. Fixed.** The link's note was dropped. It goes with the finished card to the next card or the list
   (`afterSaveQuery()`). Test: `the save's note goes with the finished card to the next card or the list`.
4. **Fixed.** Upload waited for the codes without a word or a limit: "Reading barcode…" on the tiles, "Reading
   barcodes…" on the button, 20 s at most. Tests: `the wait for unread codes is capped; the rest go without a code`,
   `tiles still being read say so, and upload says it is reading barcodes`.
5. **Fixed.** A timed-out decode kept running while the next started. The next now waits for it (60 s at most); a late
   code is kept. Test: `a slow photo reads as no code at its timeout, but the next decode waits for it, and a late code is kept`.
6. **Fixed.** A hit's release format and edition did not reach the AI's draft. `releaseFacts()` (shared with
   `lookupToDraft()`) puts them in. Test: `a hit's release format and edition go into the AI's draft and their check marks go`.
7. **Fixed.** The lookups line could read "3 of 20" while every lookup was refused. `paused_until` from the endpoint;
   "Barcode lookups are paused for everyone until 10:30 am". Tests: `test_lookups_are_paused_for_everyone_once_the_app_budget_is_spent_until_the_oldest_leaves`,
   `test_lookups_are_paused_for_everyone_during_a_cool_down`, `test_lookups_are_not_paused_while_the_app_has_budget`,
   `the lookups line says when lookups are paused for everyone, even with your share free`.
8. **Fixed** in a new migration, `20261203233000_stack_barcodes_guard.sql` (the function replaced, the first migration
   untouched): the array length behind a CASE. Test: `test_codes_that_are_not_a_list_get_the_functions_own_refusal`.
   It passed before the fix too: this Postgres evaluated the OR in order; the guard makes it a promise.
9. **Fixed.** A second copy's tile now says "Same barcode as another photo; read once". Test: `a stack showing a code
   another stack carries is named, and its tile says so`.

### Not checked, and not done

- An iPhone decoding a 12 MP photo with the ponyfill: how long, and whether a phone-camera barcode reads at all.
- Real UPCitemdb, the real model, the cloud. The migration is local only.
- HEIC from the library in Chrome (it reads as no code there; Safari decodes it).
- The scan page's "Pick a photo of the barcode" was not walked again (its code path is unchanged apart from
  `linkPickedWork()`, which has a unit test).

### For Ethan to check

1. On the phone, Add from photos, Take photo of a real disc's back with its barcode: the tile says "Barcode read" in a
   second or two (how long?).
2. Upload it with the real worker (about a tenth of a cent): the card says "Found by barcode ..., read off the photo"
   if UPCitemdb knows it, the edition is a question, and Save makes your copy of that release.
3. Items: the two counters under the buttons, and they move after an upload and a new barcode.
4. On a card with a hit, Not this one: the barcode leaves the card and the share box comes back.

### Questions for Ethan

Answered 2026-12-04 ([b2-answers](b2-answers.md)): **wait for a tap.** A photo's hit is offered with **Use it** and
**Not this one**; nothing is linked, and Save waits, until one is tapped. A scan is deliberate; a barcode in a photo can
be on something else in the picture. A failed job's card is the hit's and still uses it.

### Later

- The counters on the + Add items sheet when U-track builds it.

**Model:** Opus. **Hours:** 1.0 (batch run B2, agent time 18:59 to 19:52 on 2026-12-03). **OpenAI spend:** $0.
