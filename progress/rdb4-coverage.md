## RDB4: release database coverage eval (done, waits for Ethan's read)

Branch `rdb4-coverage`, from `rdb3-design`. Part 3 of RDB batch 1 (batch run, CLAUDE.md K). Eval session: no app code,
no migration. Intake prompt: unchanged. $0 cap, $0 spent.

### What was done

- **The labelled set:** Ethan's 64 D1 item folders. Barcodes were read off the photos with the app's own decoder
  (zxing-wasm); 28 items show a retail barcode (27 decoded, 1 read by eye with a passing check digit), 1 textbook
  shows only a printed ISBN, 35 show none. Per-item labels and answers stay private in `exports/rdb4/` (gitignored).
- **Coverage, right release, of the 28** ([RELEASE_DB_COVERAGE.md](../docs/RELEASE_DB_COVERAGE.md)): UPCitemdb's free
  trial 24 (86%, 95% interval 69 to 94%); the sources the catalog may keep (Open Library, Wikidata) 4 (14%), all
  books; Open Products Facts (measured only, ruled out for import) 0. **The 80% target is met on this set, by
  UPCitemdb alone, and 28 items cannot prove it.** For the whole collection the barcode path reaches 24 of 64.
- **Numbers for RDB3** (local database, a scratch schema dropped afterwards): bytes per row for releases (0.89 KB,
  plus 5.5 KB with an embedding), works (0.76), identifiers (0.25) and fact sources (0.17); the design's totals
  revised to 0.7, 4.3 and 30 GB at 10k, 1M and 10M releases. Wikidata holds 20 of 27 sampled TMDB IDs. One AI
  web-search look-up is about $0.011 to $0.032 (computed, not called).
- **[scripts/rdb4_coverage/](../scripts/rdb4_coverage/README.md):** the decoder, the look-ups (cached, paced, generic
  User-Agent, no database writes), the size measure (local database only) and an offline test.
- **RELEASE_DB_DESIGN.md** "Numbers from RDB4" filled; **RELEASE_DB_QUESTIONS.md** "Answers" has the RDB4 verdict.

### Decided here (tell me if you want it the other way)

- **The denominator is items showing a retail barcode** (A5's wording); the textbook with only a printed ISBN is
  reported beside it, not in it.
- **A borderline Open Library answer (a 3-in-1 volume) counts as "right work", not "right release".** Counting it
  would make the keepable sources 5 of 28.
- **Wikidata's query service was swapped for its search API** after a 1,000-second throttle; the same facts.

### Checks

- Offline test of the size script's local-only rule: 9 passed (new). No app code changed, so the app's suites were
  not run.
- Requests: UPCitemdb 38, Open Library 6, Open Products Facts 36, Wikidata about 100; MusicBrainz, TMDB and OpenAI 0.
- Ethan's local database: the database container stopped and started cleanly at 12:44 during the run (not a reset;
  his 2 users and 7 items are still there). Cause not found. A wait loop the eval left running was stopped.

### Review (a fresh reviewing agent): 2 important, 7 nits; all fixed but 3 nits

1. **Important:** `sizes.py`'s local-only check was a substring match, so a cloud URL holding "127.0.0.1" passed.
   Now it parses the connection string and requires every host to be this machine; an unparseable one is refused.
   Tested (`scripts/rdb4_coverage/test_sizes.py`).
2. **Important:** three overclaims in the coverage doc (Open Products Facts listed as keepable; Open Library "the only
   open source" that found anything; books "roughly 4 in 5" from Open Library alone). Reworded.
- Nits fixed: the photo count (302), the README's pacing and 429 rule, the missing `coverage` step, the token
  comparison wording, long lines.
- Not changed: "6 in 7 untitled" counts right editions only (4 in 5 with right works); a Wikidata count differs by a
  few from RDB1's (another day); wording on one game's maker.

### Not checked, and not done

- Paid barcode sources (Barcode Lookup, EAN-Search, Go-UPC, UPCitemdb's paid plans), IGDB and TheTVDB: no free tier.
- The duplicate threshold on imported rows (E4): needs paid embeddings (about $0.0005 per 1,000 rows); deferred.
- No music item has a barcode, so MusicBrainz and Discogs were not measured.
- Hand judgments of right / right work / wrong are the eval agent's, spot-checked (13 items) by the reviewer.

### For Ethan to check

1. Skim `exports\rdb4\results.json` for any verdict you disagree with (the 4 UPCitemdb misses especially).
2. Decide whether 28 items is enough or whether RDB5 should re-measure on a bigger set once more items are scanned.

**Model:** Sonnet (eval agent), Opus (review), Opus orchestrator. **Hours:** 0.75 (12:39 to 13:22). **OpenAI spend:** $0.

**Hours, adjusted 2026-12-09:** 0.5 in the log (was 0.75). From 12:39 to 13:22 the batch ran beside batch C's
sessions, which are logged on their own rows, so the shared time is split between the rows. See
[the overlap audit](log-overlap-audit.md).
