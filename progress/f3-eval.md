## F3: eval of intake prompt v3 and 1,024 px (done; the judge's grades wait for Ethan's review)

Branch `f3-eval`, stacked on `f6-combo-formats` (batch run, part 3). Builds [S13_FIXES_PLAN](../docs/S13_FIXES_PLAN.md) F3. Eval session, 2026-12-03.
Migration: none. Intake prompt: unchanged (v3, measured). Commit: see the branch (one commit). PR: none yet.

### What was built

- **Two runs of the 26 photos** through the S13 harness on prompt v3: at the app's 768 px, and at 1,024 px. Full tables
  and reading: [EVALUATION.md "Re-run on prompt v3 and 1,024 px"](../docs/EVALUATION.md#re-run-on-prompt-v3-and-1024-px-2026-12-03-f3).
  Both: 26 of 26 saved, every database and storage check passed, no failed or retried job.
- **Harness options** (`scripts/intake_eval/`): `run.py --edge N` (long edge sent to the model) and `--tag` (results folder
  under `exports/s13/`; `--edge N` alone uses `edge<N>`, and `--fake` with it uses `dry-edge<N>`), passed to
  `worker_cached.py --edge N`, which replaces `MODES['single']` in its own process only. The cache key now has the edge in
  it (the resized image was already in the key, so 768 and 1,024 px cards could not have mixed anyway). `judge_app.py
  --tag` and `report.py --tags ... --out` take the run folders and print one column per run; S13's `real/` results and
  judgments are untouched. No test file in the harness: checked with a `--fake --edge 1024` run and a small offline check
  (the edge reaches `propose`'s resize: a 2000 x 1500 test image came out 1024 x 768; the keys at 768 and 1,024 differ).
- **A comment beside `MODES` in `backend/app/ai.py`** with the 1,024 px cost and the result; the value is unchanged.
- **Results** (judge's numbers; S13 / 768 px v3 / 1,024 px v3): exact item 11 / 9 / 9 of 26; as is or 1 edit 18 / 18 / 18;
  as is 9 / 8 / 7; category right with redesign rules 25 / 26 / 25; cost per 1,000 photos $0.22 / $0.23 / $0.26. All inside
  the noise S13 measured (about +/-15 points; the judge alone moves 1 to 2 cards).
- **Fixes confirmed with the real model:** fix 1 (every Platform and Format value is an option; the steelbook's format is
  empty and asks) and fix 7 (the LEGO number is in Set number). Fix 4 and F6's combos are not exercised by these photos.
- **Found:** the Lord of the Rings trilogy photo gets the 1978 animated film as a preselected "strong" catalog match
  (new EVALUATION fix 9; S13 had 0 such cases). Fixed in the review below.

### Decided here (tell me if you want it the other way)

- **The edge stays 768 px.** The plan's test was that 1,024 px reads all 6 discs right and the scores do not drop. It reads
  the same 4 right, 1 wrong (a Blu-ray box set read as DVD) and 1 not read (a steelbook) at both sizes, and costs 13% more
  per 1,000 photos with a slower call. The cost and result are in a comment beside `MODES['single']`.
- **Results go to their own folders** (`v3-768`, `edge1024`), not over S13's `real/`, so the S13 comparison stays whole.
- **`db reset` first:** the local database was reset (wiping local data) for a clean shared catalog. The second run used
  `--allow-dirty` because the first left cached catalog answers (free TMDB and Open Library lookups).
- **The follow-up question and catalog grades were not redone** for these runs (S13's first pass is still in
  `grades.json`; `report.py` prints it under every column, so ignore it for F3).
- **No overrides, no corrected scores:** the judge's grades are model grades (`gpt-6-sol`) and are not reviewed.

### Where it differs from the plan

- The plan said "version 2" and about $0.25 for the paid part; the prompt is now v3 (F6) and the two runs with their judging
  cost $0.15 (cards are about 1.3 cents a run; the judge is most of it).

### Checks

- Backend 381 passed, 14 skipped; frontend `npm test` 102 passed, 0 failed; `npm run build` passes. DB tests not run
  (no migration, not in F3's scope).
- Fake runs (free): `--fake --edge 1024` on 3 photos and `--fake` on all 26, every check passing.
- Paid runs, all `gpt-6-luna` cards and `gpt-6-sol` judging, ledger `exports/s13/ledger.jsonl` ($0.2133 before, $0.3631
  after): 768 px run $0.0736 (cards $0.0060, judging $0.0676); 1,024 px run $0.0762 (cards $0.0068, judging $0.0694);
  F3 total **$0.1498**, under the $0.40 cap. Outputs: `exports/s13/v3-768/`, `exports/s13/edge1024/`, `summary_f3.json`
  (gitignored: real photos).
- Python: harness under `.venv\Scripts\python`; `judge_app.py` and `report.py` under `py -3.13` (3.13.7), as EVALUATION says.

### Review

A fresh reviewer (Opus) read the commit, re-checked every score and cost against `exports/s13/`, traced `--edge` to the
resize (a 2000 x 1500 test image went out at 768 x 576, then 1024 x 768 after `set_edge(1024)`; `MODES['group']`
untouched) and found the harness's default behaviour unchanged. Findings and fixes:

1. **Fix 9's cause was wrong in the write-up, and it should not wait for F5 (important).** Confirmed offline: F2's
   `SET_TAIL` stripping turns both search texts into "The Lord of the Rings", exactly the 1978 film's title, and the
   only exact title with no year is strong. The prompt is not needed for it: the 1,024 px card's search text is word for
   word S13's ("The Lord of the Rings film trilogy"), which the S12 code left whole (no loose step, nothing found). Both
   eval runs saved a shared release linked to the 1978 film (local only; gone with the next `db reset`). F5 is after
   Dec 10, after D1 and D2. **Fixed:** `catalog.names_a_set()`, and `Catalog.search()` returns 'weak' for a loose-step
   match when the title ended in set words; packaging words alone ("Princess Mononoke Steelbook") can still be strong.
   Tests: the trilogy with both search texts against a stub TMDB answering the 1978 film and the three 2000s films
   (weak; both fail without the fix), the steelbook (strong), and `names_a_set` on 8 titles. The frontend preselects
   only on `strength === 'strong'` (`CatalogMatch.vue`), and so does the harness, so a weak match stays a question.
2. **`run.py` did not record a new run folder's embedding cost (nit).** It compared the folder's `api.log` total with
   the ledger's embedding total over every run, so the `v3-768` ($0.0000045) and `edge1024` ($0.00000336) costs were
   never recorded. **Fixed:** it reads only the `api.log` lines this run wrote (the file's size at the start) and
   records them with the run's folder name. The two missed amounts were added to the ledger as rows marked `backfill`;
   the ledger total still rounds to $0.3631 and F3's to $0.1498.
3. **Wrong sentence in EVALUATION (nit):** the trilogy's edition was "Theatrical and Extended Editions" in S13, empty
   at 768 px and "Theatrical and Extended Movies" at 1,024 px, not "at 1,024 px only". Corrected.

Not changed: `run.py --tag real --edge N` would write into S13's `real/` (an explicit choice), and `--edge 0` is
ignored.

After the fixes: backend 392 passed, 14 skipped (11 new); frontend `npm test` 102 passed; `npm run build` passes.
No paid call and no network in the review.

### Not checked, and not done

- Group photos (fix 4, the shelf kinds), F6's combos on a real case with two formats, run-to-run variation on one card
  (each card was generated once at each size), the real phone, the cloud project.
- The Blu-ray box set read as DVD: nothing asks, since the format is filled in. A question for F4.

### For Ethan to check

1. `py -3.13 scripts/intake_eval/review.py` (needs the run folder selected: it reads S13's `real/` today, so it does not
   show the F3 runs yet): override any grade you disagree with if you want corrected scores for F3.
2. Look at a film set's card in the browser (the fake catalog is fine): a match on the franchise name alone should show
   without "Best match" and with nothing chosen.

### Later

- Finding every film of a set with F5 (fix 3). F4's question for a format the model reads wrongly with confidence.
- Make `review.py` take `--tag` if corrected F3 scores are wanted.

**Model:** Sonnet 5.5. **Hours:** 0.75 (agent time, 01:35 to 02:10 on 2026-12-03, rounded up). **OpenAI spend:** $0.15.
