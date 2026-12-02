## S13: intake end to end on the 26 feasibility photos (done; the judge's grades wait for Ethan's review)

Branch `s13-intake-evaluation`, from main at 987cfd4. Builds DESIGN.md "Build plan" S13. Eval session, 2026-11-26.
Migration: none. Intake prompt: unchanged. Commits dd41cc4 (harness and write-up), c749195 (the "Already own it?" plan
item), 79cc425 (log and tick); PR #7, merged as 9848f22.

Full results: [docs/EVALUATION.md](../docs/EVALUATION.md). Written up here on 2026-12-02, from that file, PR #7 and the
PROJECT_LOG row.

### What was built

- **Harness:** [scripts/intake_eval/](../scripts/intake_eval/) sends each photo through the app's real path (upload,
  queue, the Luna worker, catalog search, duplicate check, confirm) on local Supabase and saves the untouched card.
  `run.py` runs it (`--fake` for a free dry run), `worker_cached.py` caches model answers and stops at $1,
  `judge_app.py` grades with the feasibility test's judge, `report.py` builds the numbers, `review.py` is a local page
  for overriding grades, `ablate_categories.py` is the names-only side test.
- **Write-up:** 26 of 26 photos became saved items, every database and storage check passed, no failed or retried job.
  Against the test's 768 px run: exact item 42% (same), as is or 1 edit 69% (test 85%; the same old cards score 77%
  judged again, so most of the gap is noise at 26 items). $0.22 per 1,000 photos; 4.7 s from upload to ready card.
- **No app code changed.**

### Decided here (tell me if you want it the other way)

- **The harness saves the card untouched.** Where the UI forces a choice it picks "None of these" or "No, mine is
  different" (neither came up).
- **One photo at a time**, so latency is not queueing behind other photos.
- **Answer key unchanged**, read on the redesigned tree through `category_map.json` (approved before scoring).
- **Category descriptions kept** in the prompt: names only did no worse, but one run on 26 items can't separate them.

### Where it differs from the plan

- Added the "Already own it?" plan item to DESIGN.md (commit c749195).
- A later look at the real app added a problem the 26-photo run did not show (shelf photos file kitchen appliances
  under Electronics).

### Checks

- Test suites: no counts recorded for this session (no app code changed).
- Browser walk: three cards reviewed and saved in the real UI (a film steelbook, a handheld pouch, a 4K trilogy);
  no console errors seen after console tracking began, near the end.
- Paid runs: $0.21 of OpenAI in all (26 intake cards, 26 judgments, the 26-call names-only test, 52 re-judgments).
  Outputs under `exports/s13/` (gitignored: real photos).

### Review: none run (no app code changed)

### Not checked, and not done

- Group photos (looked at once in the real app, not measured), barcodes, books and Open Library.
- A real phone, the browser file picker, many photos at once or two workers.
- Location stripping on a photo that has location data, run-to-run variation, the cloud project.
- The judge's verdicts and the follow-up question grades (Claude's first pass) are not reviewed, so there are no
  corrected scores.
- The fix list is all open as S13 left it: see "Bugs and fix list, by payoff". (Its fix 8, the design doc's photo
  sizes, was corrected on 2026-12-02.)

### For Ethan to check

1. `py -3.13 scripts/intake_eval/review.py`, open http://127.0.0.1:8453: override any grade you disagree with.
2. Pick photos with the browser's file picker on "Add from photos": each becomes a waiting job.

### Later

- Fix list into plan parts (W3 in the [sister-app plan](../docs/sister-app/00-SYNTHESIS.md)).
- Try 1,024 px model input on these 26 (about 1 cent) before changing the 768 px size (fix 6).

**Model:** not recorded (the app under test used `gpt-6-luna`; the judge `gpt-6-sol`). **Hours:** 1.5. **OpenAI spend:**
$0.21.
