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
  (new EVALUATION fix 9; S13 had 0 such cases).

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

### Review: none run (an eval and a comment; no migration, locks or intake code changed)

### Not checked, and not done

- Group photos (fix 4, the shelf kinds), F6's combos on a real case with two formats, run-to-run variation on one card
  (each card was generated once at each size), the real phone, the cloud project.
- Why the trilogy match is strong (the match strength for a set's search text): left for F5.
- The Blu-ray box set read as DVD: nothing asks, since the format is filled in. A question for F4.

### For Ethan to check

1. `py -3.13 scripts/intake_eval/review.py` (needs the run folder selected: it reads S13's `real/` today, so it does not
   show the F3 runs yet): override any grade you disagree with if you want corrected scores for F3.
2. Look at the Lord of the Rings card in the browser with the real model (or the fake): is the 1978 film preselected?

### Later

- Fix 9 with F5 (multi-film sets). F4's question for a format the model reads wrongly with confidence.
- Make `review.py` take `--tag` if corrected F3 scores are wanted.

**Model:** Sonnet 5.5. **Hours:** pending (the batch run's orchestrator measures them). **OpenAI spend:** $0.15.
