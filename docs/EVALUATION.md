Status: Current.

# Intake evaluation: the app against the feasibility test

S13, Nov 26, 2026. The 26 photos from the [feasibility test](https://github.com/EthanHilton3/CS-452-Database/blob/main/26-11-16%20collection%20intake%20feasibility/README.md), sent through the app's real intake path and graded by the same judge.

## Verdict

**Intake works end to end: 26 of 26 photos became saved items, with no failed or retried job.** Card quality is about the same as the feasibility test on item identity, and possibly a little worse on how many cards need at most one edit. With 26 items and one run each, that gap cannot be told apart from noise. The clearest problems are in what happens after the model answers: free text landing in pick-list fields, and made-up titles entering the shared catalog.

## Setup

- **Path:** HEIC original → `POST /api/photos` → `POST /api/intake/jobs` (single mode) → the real worker calling `gpt-6-luna` at 768 px, low effort → catalog search → shared release with the duplicate check → confirm into an item. Local Supabase, a dedicated test user, no cloud changes.
- **Untouched cards:** the harness saves what the confirmation card would save with nothing edited, using the frontend's own modules. Where the UI would force a choice (a weak catalog match, a duplicate suggestion), the harness was set to pick "None of these" or "No, mine is different". Neither came up.
- **One at a time,** so latency is not queueing behind other photos.
- **Judge:** the feasibility test's `score.py` imported as it is: `gpt-6-sol`, low effort, the same prompt, verdict scale and input shape. The answer key was not changed.
- **Clean start:** leftover shared releases, works and catalog cache from earlier walks were removed from the local database first.
- **Harness:** [scripts/intake_eval/](../scripts/intake_eval/). A wrapper around the worker's model call caches answers, so a re-run does not pay again, and stops at $1.

### Category answers on the new tree

The category tree was redesigned after the test. The answers are read on the new tree through [category_map.json](../scripts/intake_eval/category_map.json), approved before scoring. A listed category also accepts everything under it.

| Answer key | Accepted |
|---|---|
| Video Games | Video Games |
| Movies and TV | Movies & TV › Discs |
| Fall Home Decor; Home Decor > Seasonal | Home Decor › Seasonal |
| Movie or Cinema Memorabilia | Memorabilia & Keepsakes |
| Kitchen > Drinkware & Dishes | Kitchen › Drinkware |
| Music > Instruments | Music › Instruments |
| Home Decor > Wall art & Frames | Home Decor › Wall art & Posters |
| Kitchen > Appliances | Kitchen › Appliances |
| Board Games & Puzzles | Games & Puzzles |
| Toys & Building Sets | Toys |
| Bags & Cases | Bags & Cases |
| Clothing & Textiles | Clothing & Linens |
| Home Decor > Candles & Fragrance | Home Decor › Candles & Fragrance |

The redesign's own rules move four items, so a second line ("redesign rules") also accepts: popcorn tin → Kitchen › Popcorn & snack ware; movie cup → Kitchen › Drinkware; handheld pouch and controller case → Video Games › Accessories.

## Results

`luna_full` (2048 px) is the baseline named in the plan. `luna_small` (768 px) is the like-for-like one, because the app sends 768 px. "Re-judged" is the same old `luna_small` cards graded again today.

| Metric | Test `luna_full` | Test `luna_small` | `luna_small` re-judged | **App** |
|---|---|---|---|---|
| Category right | 92% (24/26) | 96% (25/26) | 96% (25/26) | **88% (23/26)** |
| Category right, redesign rules | | | | **96% (25/26)** |
| Exact item | 46% (12) | 42% (11) | 38% (10) | **42% (11)** |
| Exact or close | 100% (26) | 100% (26) | 100% (26) | **96% (25)** |
| Accept as is | 38% (10) | 38% (10) | 35% (9) | **35% (9)** |
| As is or 1 edit | 73% (19) | 85% (22) | 77% (20) | **69% (18)** |
| Cards with invented details | 7/26 | 5/26 | 6/26 | **8/26** |
| Sealed/opened right | 96% | 96% | 96% | **96% (25/26)** |
| TMDB top match (judge) | 2 of 2 | 2 of 2 | 2 of 2 | **3 of 3** |
| Cost per 1,000 photos | $0.52 | $0.27 | (same calls) | **$0.22** |
| Median model call | 4.4 s | 4.3 s | (same calls) | **2.1 s** |
| Median upload to ready card | not measured | not measured | | **4.7 s** |

Re-judged `luna_full`: exact 42%, exact or close 100%, as is 31%, as is or 1 edit 77%, invented 8/26.

The baseline's category score is against the old tree it was run with.

### Corrected scores

**Not reviewed yet.** The table above is the judge's verdicts and code checks only. Overrides made on the review page are reported separately, never mixed into the judge's numbers.

### How much of this is noise

- With 26 items each percentage is roughly ±15 points, and each card was generated once.
- The judge alone moves: grading identical `luna_small` cards on a second day changed "as is or 1 edit" from 22 to 20 and exact from 11 to 10.
- Against that same-day grading, the app is 2 cards lower on "as is or 1 edit" (18 vs 20), 1 higher on exact, and has 2 more cards with invented details. None of these differences is large enough to trust.

## Better, worse, and why

| | What happened | Likely reason | How sure |
|---|---|---|---|
| Better | Popcorn tin accepted as is, with the film's full title | New categories and prompt, or chance | Low |
| Better | Cost fell from $0.27 to $0.22 per 1,000 | 25 of 26 calls reused the cached prompt. With no caching the same calls cost $0.67 | Sure for this run; sparse real use would cache less |
| Better | Model call 2.1 s against 4.3 s | Unknown: different day, one call at a time instead of six | Low |
| Same | Exact item 11/26; the sealed LEGO set still not seen as sealed | Details a single photo does not show | Fairly sure |
| Same | A Blu-ray box set read as DVD, as at 768 px in the test (`luna_full` got it) | Format logo too small at 768 px | Fairly sure |
| Worse | Movie cup called a popcorn bucket | The new popcorn category may pull toward it; a names-only run called it a tumbler | Low: one sample |
| Worse | Blanket called table linen: the only wrong item | The test's card was vague but not wrong; the app picked a specific wrong type | Low |
| Worse | Ice cream maker lost its product name; candle gained an unsupported collection and scent notes; ocarina gained a pouch; a brand misread by one character | Model variation, as far as one run can tell | Low |

One category point deserves a caveat: the blanket counts as "category right" because Table linens sits under Clothing & Linens, though the better answer is Blankets, throws & quilts.

## Per-item misses

The 17 app cards the judge did not accept as is. "Test" is the re-judged `luna_small` card.

| Photo | Item | App | Test | What the app card got wrong or left out |
|---|---|---|---|---|
| 9260 | Switch 2 console | 2 edits | 2 edits | Complete-in-box missing; colors stated |
| 9265 | Zelda remake, Switch 2 | 3 edits | 3 edits | Remake and foil cover missing; rating added |
| 9266 | Anime box set | 3 edits | 4 edits | DVD instead of Blu-ray |
| 9267 | GameCube racing game | 1 edit | 1 edit | The case not recorded |
| 9268 | Anime complete series | 1 edit | 1 edit | "Complete Series" edition missing |
| 9270 | Film steelbook | 1 edit | 1 edit | Disc format (Blu-ray) missing |
| 9271 | 4-film steelbook set | 1 edit | 1 edit | Steelbook missing |
| 9272 | 4-film DVD set | 1 edit | 1 edit | Film titles missing |
| 9274 | Movie theater cup | 3 edits | 2 edits | Called a popcorn bucket; wrong release |
| 9276 | Ocarina | 1 edit | as is | Pouch not in the answer key |
| 9278 | Air fryer | 1 edit | 2 edits | Capacity missing |
| 9279 | Ice cream maker | 2 edits | 1 edit | Product name and edition missing |
| 9282 | Board game, deluxe | 1 edit | 2 edits | "Deluxe Edition" missing |
| 9285 | Handheld pouch | 1 edit | 1 edit | Which handheld it fits |
| 9286 | Blanket | wrong item | 1 edit | Called table linen |
| 9287 | Controller case | 2 edits | 1 edit | Brand misread; capacity missing |
| 9288 | Candle | 2 edits | 1 edit | Collection and scent notes the judge could not verify |

The judge counts any detail missing from the answer key as invented, including text that may be printed on the item (ratings, scents), so "invented" is an upper bound.

## What the test did not measure

### Jobs and saving

- **Failed or retried jobs:** 0 of 26; every job took one attempt.
- **Confirm:** 26 of 26 saved. For each, the database and storage were read back: one item, owned by the test user, linked to its job, with the card's name and category and the values sent; one photo linked to it, in the user's folder, file present, at most 2048 px, no metadata, date taken kept; and, where shared, the release and work links. All passed.
- **Not exercised:** location stripping, because these originals carry none.

### Follow-up questions

Graded by Claude on a first pass, not by the judge, and not yet reviewed.

| The AI's own question | Cards |
|---|---|
| Asked | 11 of 26 |
| Right (asked for the missing detail) | 5 |
| Partly | 3 |
| Wrong | 1 |
| Not needed | 2 |
| Needed but not asked (among the 17 misses) | 6 |

- On 1-edit cards the app asked on 4 of 9 and the right thing on 3. In the test, `luna_small` asked on 8 of 12.
- The one-tap questions built by the app cover some gaps the AI skipped (steelbook, completeness).
- "Movie or TV?" took a one-tap slot on 5 of the 6 disc cards, although the card already says which catalog kind it is.
- On the film steelbook the AI asked "Blu-ray or 4K?" and no one-tap Format answer was offered, because the field had been filled with free text.

### Catalog matches

| Film and TV photos (6) | Count |
|---|---|
| A match offered | 3 |
| Offered and correct | 3 of 3 |
| Preselected and wrong (the bad case) | **0** |
| Nothing found for a multi-film set | 3 |

Books: none among the 26, so **Open Library was not tested**. Games have no catalog yet.

### Duplicate suggestions

8 shared releases were checked and nothing was suggested, so **0 false suggestions**. The set has no true duplicates. In the browser walk, saving two of the same discs again gave one correct suggestion and **missed one**, because the first release's format held free text and a different format is never suggested.

### Cost and the category descriptions

| Per photo, mean | With descriptions (the app) | Names only (side test) |
|---|---|---|
| Input tokens | 5,735 (4,998 cached) | 2,548 |
| Category right | 23/26 | 24/26 |
| Category right, redesign rules | 25/26 | 26/26 |

- The app paid $0.000219 a photo ($0.22 per 1,000). Duplicate-check embeddings added about $0.000005 in total.
- The descriptions are about **3,190 tokens** of the 5,735: about $0.03 per 1,000 photos when cached and $0.32 when not.
- **Worth it? Not shown.** Names alone did no worse on category here. The one description-driven change, the handheld pouch going to Video Games › Accessories, is what the redesign intends. One run each on 26 items cannot separate the two. Keep them for now, and re-test on items that fall on the lines the descriptions draw before trimming.

### Latency

Upload to ready card: median 4.7 s, range 2.7 to 6.7 s. That includes about 1 s of upload and processing and up to 2 s waiting for the worker's next poll. The browser's own polling can add more before the card shows.

## Browser walk

Three cards were reviewed and saved in the real UI: a film steelbook (AI question and preselected catalog match), a handheld pouch (AI question answered with Platform) and a 4K trilogy (no catalog match, then a correct "use it?" suggestion). No console errors were seen after console tracking began, near the end of the walk. The photos were queued through the API, so **the browser's file picker was not walked**.

## Bugs and fix list, by payoff

No bug blocked the run, so **no app code was changed**. All of these are open.

| # | Problem | Evidence | Fix | Size |
|---|---|---|---|---|
| 1 | The model's free text is saved in pick-list fields, and shared. **Fixed 2026-12-02 (F1)** | 3 of 26 items: a platform with extra words (two games), a format reading "Steelbook; disc format not visible". Seen again later in the real app: a game's platform reading "Nintendo GameCube game disc". Hid a one-tap answer and caused a duplicate release | Map text to an option (reuse the format and platform spellings); otherwise leave the field empty and keep the text as another detail. Give the prompt the options | Small |
| 2 | With no catalog result, the AI's search text becomes a shared work. **Fixed 2026-12-02 (F2)** | 5 of 8 shared works are search strings, such as a game title with the console name on the end. There is no merge tool | Make no work, or use a cleaned title, unless the owner chooses one. Cover games, which are never searched | Small to medium |
| 3 | Multi-film sets find nothing. Set and distributor words stripped 2026-12-02 (F2); the rest is F5 | 0 of 3 | Search TMDB collections; strip set, format and distributor words; later, link several works to one release | Medium |
| 4 | Shelf photos file household appliances under Electronics. **Fixed 2026-12-02 (F1); not measured with the real model** | Found afterwards in the real app, not in the 26-photo run: a shelf photo of two small kitchen appliances came back with both as Electronics, though the category's own description says kitchen appliances go to Kitchen › Appliances. The shelf reader's list of kinds has no home or kitchen kind, so "electronics or accessory" maps to Electronics | Add home and kitchen kinds to the shelf reader (or let it choose from the category list, as single photos do), and re-check the kind-to-category table in `lib/intake.js` | Small |
| 5 | Follow-up questions miss editions | Needed but not asked on 6 cards | Ask for edition and format first; fill "Movie or TV" from the card so it stops taking a one-tap slot | Small |
| 6 | Disc format misread at 768 px | 1 of 6 discs, in both tests | Try 1,024 px on these 26 (about 1 cent) before changing it | Small |
| 7 | A building set's number is saved as its edition. **Fixed 2026-12-02 (F1)** | The set number field is empty | Put a set number in that field for building sets | Small |
| 8 | The design doc says uploads keep a 1,024 px copy and a thumbnail | The app keeps one 2048 px copy | Correct the doc (done 2026-12-02) | Trivial |

## Not tested

Group photos (looked at once in the real app, which found problem 4, but not measured), barcodes, books and Open Library, a real phone, the browser file picker, many photos at once or two workers, location stripping on a photo that has it, run-to-run variation, and the cloud project.

## Cost of this evaluation

$0.21 of OpenAI: 26 intake cards, 26 judgments, the 26-call names-only test and 52 re-judgments.

## Running it again

```
npx supabase start
.venv/Scripts/python scripts/intake_eval/run.py --fake      # dry run, free, removes the items and releases it makes
.venv/Scripts/python scripts/intake_eval/run.py             # real; cached answers are not paid for again
py -3.13 scripts/intake_eval/judge_app.py
py -3.13 scripts/intake_eval/report.py
py -3.13 scripts/intake_eval/review.py                      # http://127.0.0.1:8453
```

The photos and answer key stay in the feasibility test's folder (`--test-dir`). Cards, answers, costs and overrides are written to `exports/s13/`, which Git ignores.
