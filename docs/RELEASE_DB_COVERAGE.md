# Release database: coverage eval (RDB4)

Status: Reference. Eval session RDB4, 2026-12-04, branch `rdb4-coverage`. **$0 spent**: no paid API, no model, no
embedding, no new key. It answers `RELEASE_DB_QUESTIONS.md` A5 (do 80% of Ethan's own items' barcodes find their
release?), B10 (sizes), C5 (the cost of an AI look-up) and E4 (the duplicate threshold on imported rows), and fills
"Numbers from RDB4" in `RELEASE_DB_DESIGN.md`. The scripts are in `scripts/rdb4_coverage/` (README there).

This page holds counts by kind only. The per-item tables (which item, which barcode, which source said what) are in the
gitignored `exports/rdb4/`, because the repo is public and the items are real.

## Summary

- **The 80% target is met, by one source.** Of the 28 items whose photos show a retail barcode, UPCitemdb's free trial
  returned the right release for **24 (86%)**, the right work in a different or unstated edition for 1, a wrong product
  for 1, and nothing for 2. The 95% interval is 69 to 94%, so 28 items cannot prove 80% is cleared; they say it is
  likely.
- **The sources the catalog may keep find almost nothing.** Open Library and Wikidata together found the right
  release for **4 of 28 (14%)**: all books, 4 of the 5 books with a barcode (Open Products Facts, measured only, found
  none). For film and
  TV discs, games, toys and figures and durable goods the free open sources found none.
- **Most items have no barcode to scan.** 35 of 64 items (55%) show none in their photos (one more shows only a
  printed ISBN). The target's denominator is items with a barcode; for the whole collection the barcode path reaches 24
  of 64 (38%), and the rest rely on the photo and the catalog search.
- **Size and cost.** Rows are bigger than assumed (works 0.76 KB, not 0.5; embedded releases +5.5 KB), so the 1M
  scenario is about 4.3 GB, not 3.3. One AI web-search look-up costs about $0.011 to $0.032.

## Method

**The labelled set.** Ethan's `demo-photos/`: 64 item folders of real photos (302 photos), each folder named for what
the item is, with his notes. Kinds, by what the item is: film and TV discs (3), books (10, counting a songbook and a
textbook), video games (7), toys, figures and collectibles (20: figures, a building set, cards, cushions, replicas, a
pin set, yard and other toys), durable goods (14: electronics, cookware, kitchenware, sports and clothing) and other
(10: art, coins and notes, a certificate, a ticket, a record, a ring and the like). No music item carries a barcode, so
MusicBrainz was not asked.

**Reading barcodes.** Every photo was decoded with `zxing-wasm` 3.1.6 (the decoder the app's scanner uses), at full
size, 1,600 and 1,000 pixels as `scanner.js` does, with rotation and inversion on. Only retail codes (EAN-13, UPC-A,
EAN-8, UPC-E, ISBN) with a passing check digit were kept, normalised as `backend/app/gtin.py` does. Where I could see a
barcode that did not decode I read the photo at full size: one box (the code is on a slanted label) was read by hand
and its check digit passes. Labels with a seller's code (a marketplace sticker) or a ticket's own barcode were not
counted. One textbook shows no barcode, only its ISBN printed on the copyright page, which is counted separately.

**Looking up.** Each distinct barcode (36) was asked once of each source, cached privately, with a generic
User-Agent and pacing. **Judging was by hand**, against the folder's name, the notes and the photos: *right* (the same
product, edition included where the item has one), *work* (the right work but another edition or no edition stated),
*wrong*, or *miss* (no answer). When a folder showed more than one barcode (the game boxes), the item's own code (the
box) was scored and the others ignored.

| Source | How it was asked | Rule kept |
|---|---|---|
| UPCitemdb free trial | `api.upcitemdb.com/prod/trial/lookup`, directly over HTTP | Nothing written to any database. 12 s apart, a minute's wait after a 429 |
| Open Library | `openlibrary.org/isbn/<isbn>.json`, ISBNs only | One a second |
| Wikidata | The search API (`haswbstatement:` on P3962 GTIN, P212 ISBN-13, P957 ISBN-10), every spelling of the code at once, including hyphenations | 1.2 s apart; honours Retry-After |
| Open Products Facts | `world.openproductsfacts.org/api/v2/product/<code>.json` | **Measured only**: ruled out for import (ODbL); nothing beyond the private cache |
| MusicBrainz | not asked | no music item has a barcode |

## Barcodes in the set, by kind

| Kind | Items | With a retail barcode | No barcode in the photos |
|---|---|---|---|
| Film and TV discs | 3 | 3 | 0 |
| Books | 10 | 5 (+1 printed ISBN only) | 4 |
| Video games | 7 | 6 | 1 (a cartridge with no label barcode) |
| Toys, figures, collectibles | 20 | 13 | 7 |
| Durable goods | 14 | 1 | 13 |
| Other | 10 | 0 | 10 |
| **All** | **64** | **28** | **36** (35 + the ISBN-only book) |

The decoder read 27 of the 28 (the other by hand) with no false codes; it also returned 7 extra codes from other products
in four game folders, which were ignored. Durable goods and "other" rarely show a barcode
because the photos are of the thing, not its packaging.

## Coverage, by kind

"Right" counts items whose own barcode returned the right release. Denominator: items with a retail barcode (28).

| Kind | Items with a barcode | UPCitemdb | Open Library (ISBN only) | Wikidata | Union, sources we may keep (OL + Wikidata) | Open Products Facts (measured only) | Union incl. UPCitemdb |
|---|---|---|---|---|---|---|---|
| Film and TV discs | 3 | 2 (+1 work) | n/a | 0 | 0 | 0 (+1 work) | 2 (67%) |
| Books | 5 | 5 | 3 (+2 work) | 1 | 4 (80%) | 0 | 5 (100%) |
| Video games | 6 | 6 | n/a | 0 | 0 | 0 | 6 (100%) |
| Toys, figures, collectibles | 13 | 10 (1 wrong, 2 none) | n/a | 0 | 0 | 0 | 10 (77%) |
| Durable goods | 1 | 1 | n/a | 0 | 0 | 0 | 1 (100%) |
| Other | 0 | - | - | - | - | - | - |
| **All** | **28** | **24 (86%)** | 3 | 1 | **4 (14%)** | **0** | **24 (86%)** |

With the textbook's printed ISBN as a 29th item: UPCitemdb 25 of 29 (86%), Open Library 4 (it found the textbook).
Wilson 95% intervals for the 28: UPCitemdb 69 to 94%; the keepable sources 6 to 31%.

What the numbers hide:

- **One wrong answer.** A figure's barcode returned a garbled generic title. A wrong hit is worse than a miss: the card
  asks the owner, but it shows the wrong thing. The confirm step is what protects against it.
- **UPCitemdb rarely names the edition.** The one film box set came back as the right work, with no edition in the
  title. The same was true of Open Library's answers for two books: one named a different publisher and year (a bad
  record for that ISBN, where Wikidata held the right edition), one gave the first volume of a three-in-one. These
  are "right work, edition to ask", as the design already assumes.
- **Open Products Facts held one record**: a film (right work, no edition). It holds almost no barcodes of this kind of
  thing, as RDB1 expected.
- **Wikidata held one barcode**: a book edition, matched by its ISBN. 2,859 of its items carry a GTIN in all.
- **The set is narrow.** Seven of the 13 toys and figures are one console maker's products and all 6 games are for its console, and the set
  is one household's, mostly bought online in the last few years. A different collection (older, more films, more
  imports) could differ. Film and TV discs (2 of 3 right) are the smallest and weakest group, too few to say more.

## The verdict on the 80% target

**Met on this set, through UPCitemdb alone; not met by any source the catalog may keep.**

- With UPCitemdb: 24 of 28 (86%). A 28-item sample has a wide interval, so treat "at least 80%" as probable, not shown.
- Without it, 4 of 28 (14%), all books, and only because Open Library and Wikidata are strong on books. Open Library
  is already ruled in for import (RDB1); importing it would give the right edition for 3 of the 5 books here and the
  right work for the other 2 (4 of 5 right with Wikidata's one), and films, games, toys and goods stay at 0.
- UPCitemdb's trial allows about 100 look-ups a day for the whole app, and its terms are silent on keeping answers
  (RDB1). The catalog's answer to the cap is the shared release itself: each barcode is asked once, then lives in the
  catalog. The 86% therefore depends on the catalog staying allowed to keep what UPCitemdb said (question 10).

## What was not measured, and why

- **Paid look-ups** (Barcode Lookup, EAN-Search, Go-UPC, UPCitemdb's paid plans, IGDB, TheTVDB): no free tier or key,
  and the spend cap was $0. The film and games share of the labelled set is small (10 items), so a paid source would
  change little here; for a larger film collection it would matter most.
- **TMDB as a barcode source:** it has none; it only matters after a barcode step (see "RDB3 numbers").
- **MusicBrainz and Discogs:** no music item with a barcode.
- **Whether the free trial's 100 a day is enough at scale:** this set (36 codes) took 38 requests, inside one day's quota.
- **The duplicate threshold on imported rows (E4):** it needs embeddings, which cost money, and the repo holds no cached
  ones (the S12 script calls the API each time). Deferred: needs paid embeddings. Expected cost is tiny: 24 tokens a
  row at $0.02 per million is about $0.0005 for 1,000 imported rows.
- **Items without a barcode in their photos (35 of 64):** these are not a coverage question for a barcode source. For
  the 13 durable goods whose box is gone, no barcode source can help; the model plus an AI look-up (below) is the path.
- **Release-side tables not built in the scratch schema:** `release_works`, `catalog_edits`, `catalog_edit_changes`
  (the design's assumed sizes for these stand).

## RDB3 numbers

All from the local database only (no cloud URL was used), in a throwaway schema that was dropped after.

| Measure | Result |
|---|---|
| `releases` row without an embedding | 0.89 KB: 0.28 KB heap, 0.60 KB indexes (the title trigram index is 0.52 KB) |
| Embedding on a release | +5.5 KB: the 512-number vector is 2,056 bytes, goes to TOAST and fills a third of an 8 KB page (2.8 KB), and the HNSW index adds 2.7 KB |
| `works` row | 0.76 KB at 10,000 rows, 0.94 KB at 1,000 (a small table wastes more) |
| `catalog_identifiers` row (design 3.3, five indexes) | 0.25 KB; the 1,000-work test import gave 0.28 KB at 3 rows per work |
| `catalog_fact_sources` row (design 3.1, four indexes) | 0.17 KB |
| Test import | 998 Wikidata film works (TMDB ID, title, year, QID; two of the first 1,000 shared a TMDB ID) with 3 identifier rows and 1 fact-source row each |
| Tokens per canonical text | 24 per release, measured by the API in S12 (1,484 tokens, 62 texts). `tiktoken` is not installed here, so no new exact count; characters over 4 gives 18 on 998 film-title texts of 72 characters, so that rule of thumb runs about a quarter below S12's measured 24 (different texts, so a rough comparison only) |
| TMDB IDs Wikidata holds | 20 of 27 (74%): movies 16 of 22, TV 4 of 5. The local database has no works and the cloud export has no catalog references, so the 27 are the TMDB matches the S13 intake run made for this set (famous titles; a small, easy sample) |
| AI web-search look-up | $10 per 1,000 calls (RDB1) is $0.01, plus content tokens at the app's model rates (`ai.py`): with an assumed 8,000 content and 600 output tokens, $0.0011 on the cheap model, $0.022 on the strong one, so **$0.011 to $0.032 a look-up**. The token counts are an assumption: it was not called |

**Is 100 a day enough?** For one person, yes: the 35 items here with no barcode would use 35 look-ups, about $0.40 to
$1.10 once. At the cap the daily cost is $1.10 to $3.20. It is not enough for many users importing collections on one
day, but the shared catalog means each look-up is paid once.

## What this means

**RDB5 (the first import) and question 10 of RDB3.**

1. **Import Wikidata's film and TV works first, as planned.** They give titles and years for works, and 74% of the TMDB
   IDs sampled have a Wikidata item, so about three in four works can be sourced from CC0 data; the rest keep TMDB facts,
   flagged (question 9). Wikidata gives almost no barcodes, so this import does not raise the barcode share.
2. **Import Open Library second.** It found every book here by barcode (the right edition for 3 of 5, the right work
   for 2), more than any other open source (Wikidata found 1), and it is ruled in. Expect bad records now and then (one book carried another publisher), so imports must suggest, never
   overwrite, as decision 14 says.
3. **For films, games, toys and goods the barcode path is UPCitemdb plus users' cards.** No free source replaces it.
   Question 10 stays as proposed: keep its titles marked and purge-ready (option A), because blanking them would leave
   about 6 in 7 scanned barcodes with no title. The written question to UPCitemdb, and the lawyer, are the next step.
4. **Do not spend on a film and TV barcode source yet.** The set holds 3 such items; the question can be asked again
   once a larger set exists.

## Requests made

| Source | Requests | Answers |
|---|---|---|
| UPCitemdb | 38 sent (37 counted against the day's 100) | 36 barcodes; one burst 429 early on (the limit is about 6 a minute, apart from the 100 a day) |
| Open Library | 6 | the 6 ISBNs |
| Wikidata search API | about 70 answered, 19 throttled and retried | 36 barcode checks, 27 TMDB-ID checks, a few probes |
| Wikidata query service | about 30 | 2 answered (a 1,000-film sample, one probe); the rest were 429 with a Retry-After of 1,000 s, so the service was dropped for the search API |
| Open Products Facts | 36 | 36 |
| MusicBrainz, TMDB, OpenAI | 0 | none |

## Reproduce

See `scripts/rdb4_coverage/README.md`. The photos, the labels and the answers stay under `exports/rdb4/`.
