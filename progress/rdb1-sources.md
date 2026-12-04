## RDB1: release database sources and licences (done, waits for Ethan's read)

Branch `rdb1-sources`, from `plan-release-db` at 7174fe6 with main (9053323) merged in first. Part 1 of RDB batch 1
(batch run, CLAUDE.md K). Plan session: no app code, no migration. Intake prompt: unchanged.

### What was done

- **[RELEASE_DB_SOURCES.md](../docs/RELEASE_DB_SOURCES.md):** every source in the plan's table plus durable-goods
  barcode sources, each with its terms quoted briefly, linked and dated 2026-12-04, and a verdict against Ethan's
  answers (no share-alike imports, commercial app): a ranked short list per kind (films and TV first), the full table,
  then A3, B8, D1 to D3, D6, E2, F3, what RDB3 and RDB4 need, "Ask a lawyer" and what could not be read.
- **Main finding:** no open source has film and TV *releases* with barcodes. Wikidata (CC0) has the works (about
  293,000 TMDB movie IDs) but only 3,157 barcodes in all. Releases keep coming from users' cards and barcode look-ups.
- **[RELEASE_DB_QUESTIONS.md](../docs/RELEASE_DB_QUESTIONS.md) "Answers":** an RDB1 subsection with the verdicts that
  change the plan.

### Decided here (tell me if you want it the other way)

- **Wikidata is proposed as the source of record for film and TV works,** with TMDB IDs kept as pointers and TMDB
  used as a look-up, because TMDB's terms forbid caching over 6 months and commercial use without an agreement.
- **Library of Congress records are "ask a lawyer", not ruled in:** the page gives no licence and says the records
  are mainly for research.
- **Open Products Facts may be queried in RDB4 to measure coverage only;** nothing it returns is kept.
- **Until a lawyer answers, keep only** the barcode, facts the user confirms from the item in hand (source noted per
  fact) and source IDs; never synopses, images or retailer prices. Cover art is shown by the source's URL, credited,
  never stored.

### Two things about today's app (for Ethan, not fixed here)

- `work_from_catalog()` keeps TMDB titles and years on shared works for good; TMDB allows 6 months. The oldest pass 6
  months in May 2027. A TMDB commercial agreement is needed before any user pays.
- `release_from_catalog()` turns a UPCitemdb hit into a shared release; UPCitemdb's terms are silent on storing.
  Ask UPCitemdb in writing.

### Checks

- No code, so no test runs. Web pages read by the building agent; 14 of the deciding rows re-read on the live pages
  by the reviewer.
- Unverified (refused or did not load): dvdcompare, ISBNdb, MobyGames, GameTDB, Redump, Discogs API terms, Verified
  by GS1 terms, Go-UPC terms, Open Icecat, the Twitch developer agreement's text (so IGDB's storage rule).

### Review (a fresh reviewing agent): 5 findings, all fixed

1. **Important:** the RDB1 subsection said TMDB facts on shared works "already exceed" 6 months; the function only
   arrived on 2026-11-26. Now says the oldest pass 6 months in May 2027.
2. (Nit) Wikidata counts were values, not items; now "3,157 GTINs on 2,853 items".
3. (Nit) UPCitemdb's termination clause added to its row.
4. (Nit) Google Books' exception (fees under a separate agreement) added; still ruled out.
5. (Nit) RDB4's UPCitemdb row says local database only, since a hit makes a shared release.

### Not checked, and not done

- Not legal advice; the lawyer list and the letters to TMDB, UPCitemdb, IGDB, EAN-Search and TheTVDB are Ethan's.
- The first agent run stopped on a network outage (DNS) and was resumed; the gap is not counted in the hours.

### For Ethan to check

1. Read the summary and ranked list of `docs/RELEASE_DB_SOURCES.md`: do the verdicts match what you want?
2. Decide whether to write to TMDB (commercial agreement) and UPCitemdb (may answers stay on shared releases) now.

**Model:** Opus (building and review agents), Opus orchestrator. **Hours:** 0.25 (01:32 to 01:34, then 12:11 to
12:24 after the outage). **OpenAI spend:** $0.
