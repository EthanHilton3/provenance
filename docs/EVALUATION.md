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
| 1 | The model's free text is saved in pick-list fields, and shared. **Fixed 2026-12-02 (F1); checked with the real model 2026-12-03 (F3)** | 3 of 26 items: a platform with extra words (two games), a format reading "Steelbook; disc format not visible". Seen again later in the real app: a game's platform reading "Nintendo GameCube game disc". Hid a one-tap answer and caused a duplicate release | Map text to an option (reuse the format and platform spellings); otherwise leave the field empty and keep the text as another detail. Give the prompt the options | Small |
| 2 | With no catalog result, the AI's search text becomes a shared work. **Fixed 2026-12-02 (F2)** | 5 of 8 shared works are search strings, such as a game title with the console name on the end. There is no merge tool | Make no work, or use a cleaned title, unless the owner chooses one. Cover games, which are never searched | Small to medium |
| 3 | Multi-film sets find nothing. Set and distributor words stripped 2026-12-02 (F2). **Fixed 2026-12-03 (F5): TMDB collections searched, the whole set offered as one choice (never preselected), one release links all its films; checked with TMDB-shaped fixtures, not live TMDB ([record](../progress/f5-film-sets.md))** | 0 of 3 | Search TMDB collections; strip set, format and distributor words; later, link several works to one release | Medium |
| 4 | Shelf photos file household appliances under Electronics. **Fixed 2026-12-02 (F1); not measured with the real model** | Found afterwards in the real app, not in the 26-photo run: a shelf photo of two small kitchen appliances came back with both as Electronics, though the category's own description says kitchen appliances go to Kitchen › Appliances. The shelf reader's list of kinds has no home or kitchen kind, so "electronics or accessory" maps to Electronics | Add home and kitchen kinds to the shelf reader (or let it choose from the category list, as single photos do), and re-check the kind-to-category table in `lib/intake.js` | Small |
| 5 | Follow-up questions miss editions | Needed but not asked on 6 cards | Ask for edition and format first; fill "Movie or TV" from the card so it stops taking a one-tap slot | Small |
| 6 | Disc format misread at 768 px. **Tried 2026-12-03 (F3): 1,024 px does not fix it; stays 768 px** | 1 of 6 discs, in both tests; the same disc is still read as DVD at 1,024 px, and a steelbook's format is still not read | Try 1,024 px on these 26 (about 1 cent) before changing it. Done: no change. What would help is a question, not more pixels (F4) | Small |
| 7 | A building set's number is saved as its edition. **Fixed 2026-12-02 (F1); checked with the real model 2026-12-03 (F3)** | The set number field is empty | Put a set number in that field for building sets | Small |
| 8 | The design doc says uploads keep a 1,024 px copy and a thumbnail | The app keeps one 2048 px copy | Correct the doc (done 2026-12-02) | Trivial |
| 9 | A strong catalog match that is wrong. **New, 2026-12-03 (F3); fixed in F3's review** | The Lord of the Rings trilogy photo gets the 1978 animated film as a preselected "strong" match, in both F3 runs (S13: no match). Cause, confirmed offline: F2's set-word stripping turns the search text into "The Lord of the Rings", exactly the 1978 film's title, and the only exact title with no year is strong. The prompt is not needed for it: the 1,024 px card's search text is word for word S13's | A match found only after set words were taken off is always weak (shown, never preselected); packaging words alone ("Steelbook") can still give a strong match. Finding every film of a set stays F5 | Small |

## Re-run on prompt v3 and 1,024 px, 2026-12-03 (F3)

An eval session on branch `f3-eval`. The same 26 photos, the same harness, judge and answer key, with the intake prompt
at **version 3** (F1's pick-list, set-number and kind rules, F2's search-text cleaning, F6's disc combos), twice: at the
app's 768 px, and at 1,024 px (`--edge 1024`, a harness option; the app's own setting is untouched). Local Supabase
after a `db reset`, one photo at a time, `gpt-6-luna` low effort. The judge's grades are **model grades (`gpt-6-sol`),
not reviewed by Ethan**; no overrides were made, so the table is the judge's numbers only. Run with `.venv` Python for
the harness and `py -3.13` (3.13.7) for `judge_app.py` and `report.py`, as S13 did.

| Metric | S13 app (768 px, prompt v1) | **F3 768 px, prompt v3** | **F3 1,024 px, prompt v3** |
|---|---|---|---|
| Saved with every check passing | 26/26 | 26/26 | 26/26 |
| Category right | 88% (23/26) | 88% (23/26) | 85% (22/26) |
| Category right, redesign rules | 96% (25/26) | 100% (26/26) | 96% (25/26) |
| Exact item | 42% (11) | 35% (9) | 35% (9) |
| Exact or close | 96% (25) | 100% (26) | 100% (26) |
| Accept as is | 35% (9) | 31% (8) | 27% (7) |
| As is or 1 edit | 69% (18) | 69% (18) | 69% (18) |
| Cards with invented details | 8/26 | 11/26 | 8/26 |
| Sealed/opened right | 96% (25/26) | 96% (25/26) | 96% (25/26) |
| TMDB top match (judge) | 3 of 3 | 3 of 6 | 3 of 6 |
| Mean input tokens per photo | 5,735 | 6,024 | 6,427 |
| Cost per 1,000 photos (cached prompt) | $0.22 | $0.23 | $0.26 |
| Cost per 1,000 photos (no caching) | $0.67 | $0.71 | $0.76 |
| Median model call | 2.1 s | 6.5 s | 11.7 s |
| Median upload to ready card | 4.7 s | 8.5 s | 14.0 s |

Cost of the F3 runs: **768 px run $0.0736** (26 cards $0.0060, 26 judgments $0.0676); **1,024 px run $0.0762** (cards
$0.0068, judgments $0.0694). **F3 total $0.1498**; the ledger went from $0.2133 to $0.3631 (cap $0.40 for the part).
The plan's $0.21 was the whole S13 evaluation; the cards themselves are about 2 cents uncached.

**Reading the scores.**

- **Nothing moved beyond noise.** At 26 items each percentage is about +/-15 points, and S13 showed the judge alone
  moving 1 to 2 cards on identical cards. Exact item is 2 cards lower than S13 on both F3 runs (9 against 11), "as is or
  1 edit" is the same 18 in all three, "exact or close" went up by one. The 768 px v3 run has the most invented
  details (11), 1,024 px has 8 like S13; neither is a trend.
- **Latency is not comparable.** The API was slower on the day (the 768 px v3 run took 6.5 s a call, against 2.1 s in
  S13 for nearly the same request). 1,024 px was slower again, and the extra size does cost some: 400 more input tokens a
  photo and 13% more per 1,000 photos.
- Per-card changes between runs are mostly the model rewording a name or dropping an edition on one card while keeping
  it on another (the trilogy's edition is "Theatrical and Extended Editions" in S13, empty at 768 px and "Theatrical and Extended
  Movies" at 1,024 px; the 4-movie collection's edition is there at S13 and 1,024 px only). The popcorn tin read as a bucket in both F3 runs (S13 had it right), and the movie cup came
  back as a "Collector Cup" at 768 px and a "Tumbler" at 1,024 px.
- The blanket moved from Table linens (the one wrong item in S13) to Blankets, throws & quilts at 1,024 px; at 768 px it
  is "cloth" under Table linens, judged close.

**Fixes this run confirms**

- **Fix 1, pick-list values: confirmed.** In both F3 runs every value saved in a Platform or Format field is one of the
  field's options (9 of 9 and 9 of 9: Switch 2, Nintendo 3DS, GameCube, Blu-ray, 4K UHD, DVD). S13 saved "handheld
  console", "Nintendo Switch 2 game", "Steelbook; disc format not visible", "Framed print" and "Board game" among its
  13. The steelbook, whose format is not visible, now comes with an empty Format and the one-tap Format question (all
  7 options, the two combos included) in place of free text.
- **Fix 7, set number: confirmed.** The LEGO set's 10369 is in Set number and the edition is empty, at both sizes (S13: in
  the edition field).
- **Fix 4, shelf kinds: not measured**, because none of the 26 is a group photo.
- **F6, combos: not exercised.** No photo holds a case with discs of two formats and no card named a combo. The
  4K UHD trilogy with a digital code is read as plain "4K UHD", which is right. The Format question did build with the
  7 options. F6's prompt line is only shown not to harm these 26 cards.
- **F2, search text: partly confirmed and one new problem (fix 9).** The three film sets now find catalog candidates.
  For the Pokemon sets they are weak (a question, not preselected) and the top one is a single film of the set; but for
  the Lord of the Rings trilogy the 1978 animated film comes back as a strong match and is preselected: the "preselected
  and wrong" case, which was 0 in S13. The judge's "3 of 6" is that: three correct, three sets matched to one film.
  The cause is F2's set-word stripping alone (checked offline in F3's review: the 1,024 px card's search text is the
  same as S13's, and the S12 code left it whole). Fixed in F3's review: such a match is now always weak. The eval runs
  saved that wrong link in the local shared catalog only; the next `npx supabase db reset` removes it.

**Fix 6 and the edge decision: stays at 768 px.** The plan's test was that 1,024 px reads all 6 discs right and the
exact-item and one-edit scores do not drop. The disc formats are the same at both sizes: 4 right (a 4K UHD trilogy, a
Blu-ray anime set, a Blu-ray 4-film set, a DVD 4-film set), **1 read wrong** (the Dragon Ball Z Blu-ray box set, read as
DVD at 768 px and at 1,024 px, and nothing asks about it, since the format is filled in) and 1 not read (the Blu-ray
steelbook, left empty, so the question is asked). Exact item and "as is or 1 edit" did not drop, but "as is" fell by
one and the disc misreads did not change, at 13% more cost and a slower call. `MODES['single'].edge` stays 768; a
comment beside it in `backend/app/ai.py` records the cost and the result. Reading the format right on that box set is a
different fix (a question that always asks when the card's format could be wrong, F4's edition-first idea) rather than
a bigger image.

**Not checked in F3:** the follow-up question grades (still S13's first pass; `report.py` prints those for every
column, so ignore them for the F3 runs), group photos, run-to-run variation on one card (each card was generated once at
each size), the real phone, and anything in the cloud.

## Re-run on prompt v4, 2026-12-03 (P1)

P1 (several photos of one item) changed the single-item system prompt: it now says the owner may send 2 to 4 photos,
numbered in order, all of the same one thing, and that the same thing seen in several photos counts once. That is
prompt **version 4**, so the S13 26 were run again to check nothing got worse for single photos. Same harness, judge
and answer key as F3, local Supabase after a `db reset`, 768 px, `run.py --tag v4-768`, then `judge_app.py --tag
v4-768` and `report.py --tags v3-768 v4-768 --out summary_p1.json`. The judge's grades are model grades, not reviewed.

| Metric | F3 768 px, prompt v3 | **P1 768 px, prompt v4** |
|---|---|---|
| Saved with every check passing | 26/26 | 26/26 |
| Category right | 88% (23/26) | 85% (22/26) |
| Category right, redesign rules | 100% (26/26) | 100% (26/26) |
| Exact item | 35% (9) | 31% (8) |
| Exact or close | 100% (26) | 92% (24) |
| Accept as is | 31% (8) | 27% (7) |
| As is or 1 edit | 69% (18) | 65% (17) |
| Cards with invented details | 11/26 | 10/26 |
| Sealed/opened right | 96% (25/26) | 96% (25/26) |
| Mean input tokens per photo | 6,024 | 6,104 |
| Cost per 1,000 photos (cached prompt) | $0.23 | $0.21 |
| Median model call | 6.5 s | 1.8 s |

Cost of the run: **$0.0725** (26 cards $0.0056, 26 judgments $0.0669); the ledger went from $0.3631 to $0.4356 (P1's cap
was $0.30).

**Reading it: within noise, and mixed.** Nine cards changed grade. Two got better (the Lord of the Rings 4K trilogy and the
Pokemon 4-movie set lost an invented detail and need one edit instead of several). Three got worse: Mario Kart is "close"
instead of "exact" (one edit), the Code Geass set came back as "Lelouch of the Rebellion I & II" and the judge calls that
the wrong item (it also cost its TMDB match), and the blanket, which has moved between categories on every run, was read
as a damask pillowcase (wrong item). A carrying case moved out of its strict category. Each metric moves by one or two
cards, the size S13 measured for the judge alone (about +/-15 points at 26 items). The prompt grew by 80 tokens a photo.
The model call was much faster on the day (1.8 s against F3's 6.5 s), so latency is not comparable.

**Not measured: stacks.** There is no answer key for front-and-back pairs yet, so whether the back photo helps (barcode,
ISBN, format logo, edition) and what a stack costs per item are not measured. The plan's 6 to 10 pairs with an answer key
(about $0.02 more) are for Ethan's D1 photo shoot. The fake model answers a stack by its first photo, so the browser walk
shows the flow, not the reading.

## Not tested

Group photos (looked at once in the real app, which found problem 4, but not measured), barcodes, books and Open Library, a real phone, the browser file picker, many photos at once or two workers, location stripping on a photo that has it, run-to-run variation, and the cloud project.

## Cost of this evaluation

$0.21 of OpenAI: 26 intake cards, 26 judgments, the 26-call names-only test and 52 re-judgments.
F3 (2026-12-03) added $0.15: two runs of 26 cards ($0.013) and their 52 judgments ($0.137), plus under $0.00001 of
embeddings that `run.py` failed to record for a new run folder (fixed in F3's review; added to the ledger as marked
backfill rows). P1 (2026-12-03) added $0.07: one run of 26 cards at prompt v4 ($0.006) and its 26
judgments ($0.067). Total $0.44.

## Running it again

```
npx supabase start
.venv/Scripts/python scripts/intake_eval/run.py --fake      # dry run, free, removes the items and releases it makes
.venv/Scripts/python scripts/intake_eval/run.py             # real; cached answers are not paid for again
py -3.13 scripts/intake_eval/judge_app.py
py -3.13 scripts/intake_eval/report.py
py -3.13 scripts/intake_eval/review.py                      # http://127.0.0.1:8453
```

Another run (F3): `run.py --tag v3-768` or `run.py --edge 1024` write to their own folder under `exports/s13/` (`edge1024`
by default with `--edge`), so the S13 results in `real/` are kept; the cache key includes the edge. Then
`py -3.13 scripts/intake_eval/judge_app.py --tag edge1024` and
`py -3.13 scripts/intake_eval/report.py --tags v3-768 edge1024 --out summary_f3.json` (one column per run). After a
`npx supabase db reset` the shared catalog is clean; a second run needs `--allow-dirty` because the first one leaves
cached catalog answers.

The photos and answer key stay in the feasibility test's folder (`--test-dir`). Cards, answers, costs and overrides are written to `exports/s13/`, which Git ignores.
