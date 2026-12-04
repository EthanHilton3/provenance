## P2: barcodes read off photos, and the daily counters (built, waits for Ethan's check)

Branch `p2-barcode-photos`, from `t5-look-picks` at b1e7957 (batch run B2, part 3). Builds
[BATCH_B2_PLAN](../docs/BATCH_B2_PLAN.md) "P2: barcodes read off photos, and the daily counters", to VISUAL_DIRECTION §7
"Items" (the counters, "A barcode is also read off photos when one shows").
Migration: `20261203230000_barcode_photos.sql` (local only). Intake prompt: unchanged (v4).
Commit: see the branch (one commit). PR: none yet.

### What was built

- **Read on the device, before upload** (`lib/photoCodes.js`, `lib/stacks.js`, `IntakeView.vue`, `IntakeStacks.vue`).
  Every photo picked, taken, or added with "+ Another photo of this item" goes through the scan page's own decoder
  (`decodePhoto()`: the browser's BarcodeDetector or the zxing-cpp ponyfill, then `pickCode()`'s check digit), one photo
  at a time, with no network and no AI. A photo that can't be opened (HEIC outside Safari), a decoder that won't load,
  or one slower than 15 s reads as no code. A stack's code is the first read off its photos, in order (`stackCode()`);
  its tile says **Barcode read** (accent, with the barcode icon). One code per stack, one stack per code
  (`stackCodes()`: a code read off two stacks stays with the first). Nothing in "Many items" mode, and nothing while a
  scan-miss barcode is kept (that one goes with the one item, as before). Upload waits for the reading to finish, then
  sends `stack_barcodes`, one code or null per stack.
- **The job carries it** (migration). `intake_jobs.barcode_source`: `photo` or `scan_miss` (every older barcode was a
  scan miss; a code always has a source). `create_intake_jobs()` takes `p_stack_barcodes` (a list parallel to
  `p_stacks`): single mode only, valid codes in the stored form, no code twice, not with `p_barcode`, stacks only. The
  API checks the same first and sends codes in canonical form (`JobCreate.stack_barcodes`).
- **The worker looks it up first** (`worker.py` `_lookup()`, `barcodes.py` `find()`). The scan page's lookup is now one
  function, `find()`, used by `POST /api/barcodes/lookup` and the worker alike: the shared catalog, then the cache, then
  UPCitemdb inside `begin_catalog_call()`'s app and per-user budgets, a hit cached 30 days and made a shared release.
  The worker calls it as the job's owner (their daily share, `created_by`), after the photos are checked and before the
  model, only for a `photo` code in single mode, once per job (an outcome from an earlier attempt stands, so a retry
  after a model error never spends a second lookup). It writes `barcode_lookup` (`found`, `not_found`, `unavailable`)
  and `barcode_release_id` with the job's result. A miss, a spent budget or a lookup that throws changes nothing: the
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

- **A hit is linked unless you say "Not this one",** rather than waiting for a tap to accept it. That is how the scan
  page treats a hit (the code is exact); the edition and the film stay questions. Declining also drops the barcode, on
  the view that it was printed on something else in the photo.
- **The card's other fields stay the AI's,** including the name (the release's listing title shows above it). On the
  scan page the name is the listing's title; here the model has read the box.
- **No Catalog match "share" box on a hit,** and the F7 box-list mode is not passed in: the card behaves as the scan
  page does for a found release. A box set found by barcode links a picked collection's films, all ticked.
- **One lookup per job, whatever the outcome.** A catalog error spends the owner's share once; a retry does not ask
  again, even if the catalog would answer later. Bounds the spend.
- **The worker looks up after checking the photos,** before downloading them: a broken job spends no lookup.
- **The fake worker never asks the real UPCitemdb** (only a local `UPCITEMDB_URL`); not in the plan, but `--fake` is the
  no-cost mode.
- **Every photo is decoded,** not only the first of a stack: stacks can change after the photos are added. One at a
  time, 15 s at most each; upload waits for them.
- **A code read off two items stays with the first;** the second tile shows no label and sends none (the database would
  refuse it). No "same as another item" hint.
- **The counters are the last 24 hours,** the window both limits use, worded "today" as the spec says. Shown only on
  Items (the spec's place), not on Add from photos or the scan page.
- **The photo limit (200) is repeated in `intake_limits_today()`;** the lookup limit comes from the backend's setting.

### Where it differs from the plan

- The plan's endpoint name `GET /api/limits/today` is kept; the payload is `{photos, barcode_lookups}`, each `{used,
  limit, next_at}`.
- "Under the two buttons" is today's two Items cards (the + Add items sheet is U-track work), as T5 did with its hints.

### Checks

- DB 197 passed (18 new, `tests/db/test_barcode_photos.py`: a code per stack marked `photo`, a scan miss marked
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

### Review (/code-review high): pending (reviewer)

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

1. **Should a photo's barcode hit be linked unless declined (built), or wait for a tap ("Use it")?** Built like the
   scan page, with "Not this one". Waiting for a tap is safer if a stray barcode in a photo (a receipt, a sticker) turns
   out common; it costs every real hit a tap.

### Later

- A hint when two items show the same barcode ("Same barcode as another photo; stack them?").
- The counters on the + Add items sheet when U-track builds it.

**Model:** Opus. **Hours:** measured by the batch lead. **OpenAI spend:** $0.
