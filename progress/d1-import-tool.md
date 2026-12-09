## D1: demo import tooling and its offline test (built; the import itself waits for Ethan's photos and manifest)

Branch `d1-import-tool`, stacked on `f3-eval` (batch run, part 4: tooling only). Builds the tooling half of
[00-SYNTHESIS](../docs/sister-app/00-SYNTHESIS.md#sessions-by-track) D1, with the changes in "Already decided by Ethan".
Migration: none. Intake prompt: unchanged (v3). Commit: see the branch (one commit). PR: none yet.

### What was built

- **`scripts/demo/import_demo.py`, the importer.** Runs the real FastAPI app in this process (no server, no port),
  signed in as the account's user, so row security, plain-value fields, barcode check digits and the duplicate-release
  check all apply. Adds only; never wipes; never touches a password (typed at run time with `getpass`, stored nowhere).
  Flags: `--dry-run` (offline: validates, hashes the photos, prints the plan as for an empty account; no network, no
  password), `--dry-run --read-account` (signs in and reads, writes nothing), `--allow-remote`, `--fake-catalogs` and
  `--fake-embeddings` (local only: the fake TMDB, Open Library and UPCitemdb of `app/fake_*.py` run inside the process),
  `--upc-gap` (seconds between UPCitemdb lookups, 13).
- **Safety checks.** Prints the target host and refuses a non-local Supabase unless `--allow-remote` is given and the host
  is typed back; the fakes refuse any non-local target. The signed-in email must equal the manifest's `expected_email`,
  checked before the first write and after the last. Every catalog work (TMDB or Open Library) is checked against its
  title and year before anything is written; a barcode's title must be inside the catalog's title; a mismatch stops the
  run. A "similar" shared release stops the run (a question), unless the manifest declines it in advance. UPCitemdb
  lookups are paced and counted against the per-user daily limit; the intake cap (200 a day) is checked against the
  account's last day. Dates must be on or before today (Denver).
- **Intake jobs** are inserted with the service key straight in `needs_review` or `failed` (never `queued`), after the
  recorded card passes the worker's own schema (`card_model`, `Scene`), with the card's category id taken from the target
  database. `done` jobs are then confirmed through the real `/confirm` route. Nothing else is written with the service
  key. The photo is uploaded as the user, then linked to its job with the user's token.
- **`scripts/demo/manifest.py`, the format and every check;** `planner.py`, the pure add/skip decisions;
  `sample_collection.json` with seven tiny photos in `sample/images/` (made-up generic items: 5 hand-made, 4 jobs in
  every final state, a barcode release, two catalog works); `README.md` with the format.
- **`inherited` occasion kind** added to `backend/app/occasions.py` (the database allowed it since the category redesign),
  with a test that reads the migration's check list and compares it with the API's.
- **`.gitignore`:** `scripts/demo/collection.json`, `demo-photos/`, `demo-data/`, `.demo-user*.json`.
- **Docs:** DEMO.md "Demo account (D1)" (steps, what it never does, rough edges); RUNNING.md one line.

### Decided here (tell me if you want it the other way)

- **Skipping goes by name and category for items, by name for people and occasions, and by a key for jobs.** There is no
  column to mark an imported item, and adding one means a migration. A job carries its manifest key and the photo's hash in
  its `usage` JSON (`usage.import`). So an item Ethan renames in the app would be added again by a later run; the plan
  lists every line before anything is written.
- **A job left `needs_review` by a stopped run, where the manifest says `done`, is confirmed on the next run.** A discarded
  or already confirmed job is left alone.
- **A done job with only some of its items already present is a problem, and the run does not start.** No guess.
- **In-process through `httpx.ASGITransport`, not Starlette's `TestClient`.** Same real app and same routes; the importer
  also calls the app's `Catalog` class and service-role helpers, which are async.
- **Catalog works and barcodes are verified in a preflight, before the first private row (review fix 6).** The API cannot
  read a barcode without creating the release for it, so a wrong barcode can still leave one shared release of that real
  code (a catalog fact), but nothing of the account's.
- **A barcode the catalog does not know, or cannot be asked, stops the run** instead of saving the item with no release.
  Running again later continues. (Edit the barcode out of the manifest to skip it.)
- **Release for a work without a barcode is reused only if it is one this import would have made** (review fix 1): no
  barcode, exactly one linked work, the same title, format and edition. Anything else goes to `POST /api/releases`.
- **People are inserted through the database with the user's token** (no API yet), as 02 planned; S14 replaces it.
- **Items go in oldest first, undated ones first,** an occasion's date counting for its items.
- **The sample's photos are in `sample/images/`,** not `photos/`: `.gitignore` already ignores any folder named `photos/`.
  They are 96 x 72 px solid colours with a word on them, 1.3 kB each.
- **No wipe, not even for a throwaway account.** Optional in the plan, and the test user is deleted by hand.
- **No tool to draft the manifest from recorded cards.** That is for the recording step, when the photos exist.

### Where it differs from the plan

- 02's `--wipe`, `create_demo_user.py` and "demo detail" tags are dropped, as decided on 2026-12-02.
- 02 recorded cards in `collection.json` keyed by photo hash. Here the manifest holds each job's card inline with its
  photo's hash, and the importer's job key is what makes a rerun a no-op.

### Checks

- DB tests: not run (no SQL changed). Backend 430 passed, 15 skipped (live tests, and the real-manifest test while that
  file does not exist); 38 new: `test_demo_manifest.py` 37 (manifest rules, planner, catalog and barcode checks with stubs,
  safety, offline dry run with the network blocked) and 1 for `inherited`. Frontend 102 passed; `npm run build` passes.
- By hand, local Supabase, fakes, a throwaway user (`sample-importer@example.invalid`, deleted with its storage afterwards):
  - Offline `--dry-run`: plan printed, exit 0, no network.
  - `--dry-run --read-account`: signed in, plan printed, "nothing was written".
  - First import: 1 person, 3 occasions, 5 hand-made items, 4 photo jobs (2 done and confirmed through the app, 1 failed,
    1 needs_review): 8 items in 7 categories, 8 photos (a group photo copied to its two items), 3 shared releases and 2
    works added.
  - Second run: every line SKIP, 0 added, shared rows unchanged (releases 11 to 11, works 10 to 10).
  - A second throwaway user with the same manifest: all 8 items added, shared rows unchanged (the barcode release and the
    two work releases were found, not made again).
  - A year changed in the manifest (2002 for 1937): stopped before any write ("expects ... (2002)").
  - A non-local URL without the flag, with the flag and a wrong typed host, and with `--fake-catalogs`: all refused.
  - The jobs' stored form was read back: `usage.import` key and hash, cards with the target's category id, `sealed` null
    where the manifest says nothing.
- Paid runs: none ($0). No OpenAI call, no real UPCitemdb, no worker.
- Local database not reset: other sessions share it. The sample added 3 releases and 2 works to the local shared catalog
  (they are never deleted); `npx supabase db reset` before the real local import, as already noted in PROGRESS.

### Review (a reviewer's pass after the build): 7 findings, all fixed, each with a test

1. **Important:** `_work_release` reused the first release of the work with the same format and edition, ignoring its
   title, barcode and number of works: a barcode product, a box set or a release Ethan declined could be attached, and the
   "similar" question skipped. Fixed: reuse only a release with no barcode, exactly one linked work and the same
   normalised title (plus format and edition); everything else goes to `POST /api/releases` and its "similar" answer is
   the question. A rerun still finds its own release. Tests: the rerun case, six cases that must not be reused, and a near
   release that becomes the question.
2. **Important:** a job skipped as already `done` did not use up its items, so after a partial run a later hand-made item
   of the same name and category matched the job's item and was skipped for good. Fixed: items of existing done jobs are
   taken first, before any hand-made one, in either order. Test, both orders, and with both present.
3. **Important:** a category path missing from the target database (an item's, or a single card's) raised a bare
   `KeyError` after writes began. Fixed: the preflight checks every category of what will be written and stops with a
   message before any write; `add_job` also looks the card's category up before uploading. Tests for an item, a card and a
   done job's item, and that no request is made.
4. **Important:** cleanup caught `Exception`, so Ctrl+C during a photo upload left an item without its photos (which every
   later run skipped), and likewise between the job insert and the photo link. Fixed: cleanup catches `BaseException`,
   runs shielded, and the original error or cancel goes on; `main` prints a clean "Interrupted". **Chosen: the planner
   stops (a problem, not a warning)** when an existing matching item has fewer photos than the manifest lists, or an
   imported job waiting for review has no photo, because a warning is easy to miss and skipping leaves it that way for
   good. The cost is that an item Ethan made by hand with the same name and no photos stops the run until he adds the
   photos or removes the item from the manifest. The planner reads photo counts now (`items` and `intake_jobs` with
   `photos(id)`). Tests with stubs: an interrupted upload, a failed job insert and a failed link, and the planner rules.
5. **Important:** `.gitignore` listed exact names only. Replaced by an allowlist in `scripts/demo` (`*`, then the scripts,
   README, sample manifest and `sample/`), with `demo-photos/`, `demo-data/` and `.demo-user*.json` kept. Checked with
   `git check-ignore` and `git status`: every tracked file in the folder is still tracked, and
   `collection.local.json`, `collection-cloud.json`, `cards.json`, `images/` and the like are ignored. The gitignore test
   now covers these and every tracked file.
6. **Important:** a wrong barcode stopped the run only after earlier private rows were written. Fixed: the preflight looks
   up every barcode (once; cached for the run) and verifies every work before the first private row. Tests: a wrong
   barcode stops with nothing but the lookup sent; a good one is looked up once; a wrong work year stops with no request.
7. **Safety nits, fixed:** the importer's local check is now the host exactly `localhost`, `127.0.0.1` or `::1`
   (`http://localhost.example.com` is refused; `config.py` is unchanged, and its prefix test is a pre-existing rough edge,
   noted in DEMO.md); `--fake-catalogs` turns on the fake embeddings; `run()` catches database and network errors and prints
   STOPPED (and the report is inside that guard); people, intake jobs, items and the counts are read in pages past
   PostgREST's 1,000-row cap; the module docstring now says what the script itself writes with the service role; a barcode
   title that is empty or under four characters once normalised is refused by the manifest check and by the lookup.

Checks after the fixes: backend 447 passed, 15 skipped (54 in `test_demo_manifest.py`, 1 skipped); frontend 102 passed, `npm run build` passes. Local end to end again
with a throwaway user, `--fake-catalogs`: first run added 5 items and 4 jobs (2 confirmed), second run skipped all 9, shared
rows unchanged (11 and 10); the user and its 8 storage objects were deleted afterwards. $0.

The reviewer's re-check confirmed all seven fixed (each test fails with its fix reverted) and found two small things:

- The closing "Shared rows" line counted from after preflight, so it missed releases the barcode lookups made. Fixed by
  the orchestrator: the count is taken before preflight. No test (one line of order in the closing print).
- Left as is: after a hard kill (not Ctrl+C, which the shielded cleanup covers), a hand-made twin with 0 photos can be
  matched to a done job's item and go unnoticed. Narrow, and the fix would trade it for false stops.

### Not checked, and not done

- Recorded cards, Ethan's photos and manifest (none exist), the real local import, the cloud, real UPCitemdb (the pacing
  waits were never exercised: the fake runs with no gap), real embeddings, real TMDB and Open Library, the browser (the
  app's screens were not opened on the imported data).
- A token refresh during a long run (the code is there; a run under an hour never reaches it).
- DESIGN.md's build plan has no D1 line to tick.

### For Ethan to check

1. `Set-Location backend; ..\.venv\Scripts\python ..\scripts\demo\import_demo.py ..\scripts\demo\sample_collection.json --dry-run`:
   prints "valid" and a plan of 13 lines, nothing else.
2. Read `scripts/demo/README.md` once: is the manifest format what you will want to write (or have a draft made from the
   recorded cards)? Every field is optional except an item's key, name and category.
3. Decide the skip rule above (name and category) is acceptable, or ask for a marker column (a migration).

### Later

- A draft-manifest helper from the recorded cards, once the photos exist. A `--wipe` for a throwaway account only if one
  is wanted. People through S14's API.

**Model:** Sonnet (unattended batch run). **Hours:** 1.0: 0.75 of agent time (02:10 to 02:45 on 2026-12-03, rounded up) and 0.25 of Ethan's review and browser checks of the batch run (Ethan: the whole batch session, plan included, took 2.5 h). **OpenAI spend:** $0.

**Hours, adjusted 2026-12-09:** 0.75 in the log (was 1.0). The review part (about 15 minutes on the morning of Dec 3) ran inside V2/V3's time, so it is split with that row. See [the overlap audit](log-overlap-audit.md).
