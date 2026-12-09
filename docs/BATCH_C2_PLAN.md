# Batch run C2: the changes from Ethan's check of batch C

Written 2026-12-04 after Ethan tested batch C locally and approved the mockups (the "batch C check" design canvas,
boards 1 to 5b). The look is now in [VISUAL_DIRECTION.md](VISUAL_DIRECTION.md), each change marked "changed
2026-12-04". This plan says what to build; the spec says how it looks. [Record](../progress/plan-c-check.md).

Four parts, stacked in this order from `main` once batch C's five PRs and this plan are merged:

| Part | Branch | What | Builder, reviewer | Agent h |
|---|---|---|---|---|
| CK1 | `c-check-fixes` | The set bug, merge, Sets default, Done ticks, fold buttons, the Items link, covers from below and up to 4, only my tab's sets counted, Remove from this collection | Opus high, Opus `/code-review high` | ~1.5 |
| CK2 | `c-check-thanks` | Thank-yous opt-in, dated, confirmed, several at once; occasion pages show every thing; two new occasion kinds | Opus high, Opus `/code-review high` | ~1.5 |
| CK3 | `c-check-views` | An uploaded cover photo; a collection's Everything inside with Arrange by and Order; the shared link laid out like a collection | Opus high, Opus `/code-review high` | ~1.75 |
| G1 | `g1-givers` | Several givers on one thing and groups that give, each person with their own thank-you; the From picker ([G1 plan](G1_PLAN.md), added 2026-12-04) | Opus high, Opus `/code-review high` | ~4.5 |

**Cap: $0.** Fakes only, no live tests, no cloud push; every migration stays local and waits for a dry run and Ethan's
yes. Rules as batch C ([BATCH_C_PLAN.md](BATCH_C_PLAN.md) intro: before U1, the components, 390 and 1280 px in light
and dark, spec differences are real findings) and CLAUDE.md K.

## CK1: fixes and small changes

Spec: §6.2 (the collection tile, changed), §6.3 (fold buttons), §7 Sets (default, ticks), §7 A collection (the cover
sheet's Choose things), §7 Items (Merge into…).

1. **A TMDB collection's set counts the films I own (bug).** Adding "The Lord of the Rings Collection" made new shared
   works with no TMDB ids and shortened titles, so the set never matched the three films a 4K box already linked and
   the shared catalog got duplicate films. Find the cause in the path from the collection's parts to
   `catalog_set_from_collection()` (`sets.py` `add`, `work_of_fact`, the cached collection fact), make each part found
   or made by its `tmdb_movie` id exactly as F5 does, and repair catalog sets already made that way (a migration that
   relinks their pieces to the works with those ids where they exist; local only today, nothing in the cloud). Tests:
   own a box set linked to the three films, add the collection, progress is 3 of N; adding it makes no new work for a
   film that exists.
2. **Merge into… starts with nothing chosen** (occasions and people); Merge stays disabled until one is picked.
3. **Sets opens on All**, closest to done; Reset goes back to that.
4. **The Done range gets ticks** at 0, 25, 50, 75 and 100% with labels; the handles still move anywhere.
5. **Fold all and Open all** are two buttons in the quiet line on every Items grouping.
6. **An Items link in today's top bar** until U1 (Items stays at `/`). Check it still fits at 390 px.
7. **Cover things from anywhere inside, up to 4, as a 2 × 2 grid.** Today a cover is `collection_items.cover_rank`
   (1 to 3, things directly in the collection). Move covers to their own table (collection, item, rank 1 to 4), an item
   allowed only if it is in the collection or any collection below it (checked in the function that sets them, under
   the per-owner lock, as S14a's); with none chosen, the four newest from it and below. The cover sheet's tick list
   covers everything inside, each row saying where the thing is. The tile's mosaic becomes 2 × 2 for collections (sets
   keep three). New migration.
8. **Only sets on my Sets tab count, everywhere** (Ethan, 2026-12-04): `collection_summaries` counts a set only when it
   is on the owner's tab (`user_sets`), as the item page's In sets and the set page do. Tests: a thing in a catalog
   set that isn't on my tab adds nothing to its collection's Sets count; adding the set to my tab does.
9. **"Remove from this collection"** (Ethan, 2026-12-04): a quiet action on each chip of the item page's In
   collections, as S15b's "Take it out of this set", asking first, through `remove_collection_items()`. Tests: the
   thing leaves that collection only; the chip goes; another owner's collection is refused.

## CK2: thank-yous

Spec: §7 Items (the occasion's and person's page, changed), §7 "The item page" part 6.

1. **Migration:** `occasions.thank_yous` (boolean; on for kinds wedding, shower, graduation when made, off otherwise;
   existing rows set by kind), the kinds `graduation` and `shower` added, `items.thank_you_needed` (null = follow the
   occasion, true or false = this item's own choice), `items.thank_you_sent_on` (date; set with `thank_you_sent`,
   cleared when undone). A thing needs a thank-you when it has a giver and (its own choice, else its occasion's switch)
   is on. `people_summaries()`, the page functions and the counts use that one rule (one SQL function, reused).
2. **The occasion's and the person's page:** every thing as tiles (the main part), and above it the thank-yous section
   when any thing needs one: **Thank-yous to send · N** and **Sent · N** as foldable groups (§6.3; Sent folded by
   default, each row with its date), the occasion's switch, and **Select** to tick several. Marking sent, one or
   several, opens a sheet that starts on Cancel with **Sent on** (today unless changed); undoing asks the same way and
   clears the date. Several at once is one call (ids in the body), each item's version checked; a conflict on any says
   which and saves none.
3. **The item page:** "Needs a thank-you" (follows the occasion unless set) beside the gift row, and the date sent.
   **No "From" picker in CK2** (Ethan, 2026-12-04): G1 builds it for several givers and groups, and moves the
   thank-you state from the item to each giver. Keep the needs-a-thank-you rule in one SQL function so G1 changes it once.
4. **Tests:** DB (the rule across occasion switch and item choice; kinds; the date set and cleared; several at once
   under RLS, another owner's items refused), backend (the routes, the conflict on one of several), frontend (the
   confirm starting on Cancel, select several, folds, the switch).

## CK3: collection views and the shared link

Spec: §6.2 (an uploaded cover), §7 A collection (the Show switch, Filter and sort, the cover sheet's Upload), the
shared page (changed).

1. **An uploaded cover photo:** Upload a photo in the cover sheet; stored privately like item photos (owner's folder,
   the same size and EXIF rules as `images.py`), one per collection, replacing the chosen things while it is set;
   removing it brings them back. Migration for the column and storage policy.
2. **Everything inside:** the Show switch (By collection · Everything inside) on a collection's page. Everything
   inside lists every thing at every level once, each tile tagged with its collection's path. **Filter and sort** (the
   shared sheet): Arrange by Collection, Category or Item; Order A to Z, Z to A, Newest, Oldest. Kept per collection
   on the device. U4's filters join this sheet later (Ethan, 2026-12-04: sort only for now).
3. **The shared link like a collection's page:** a new share function (create or replace, new migration) returning
   the collection's tree, catalog-safe fields only, each collection's own things; the page shows the stat row, the
   Show switch with its sort, "Collections inside" as tiles that open inside the link (`/s/<token>/<collection id>`,
   back row to the parent), then its things. The backend signs only the photos of things the function returned, and
   an uploaded cover. A collection id outside the token's tree is "This link doesn't work any more", as a wrong token.
4. **Tests:** DB (the tree function's fields and nothing else; an id outside the tree; anon only with the token),
   backend (upload, signing only what was returned, the cover), frontend (the switch, arrange and order, the shared
   page's navigation).

## Ethan's answers (asked and answered 2026-12-04)

1. **Which sets count, everywhere: only sets on my Sets tab** (Ethan). The item page and the set page already do;
   CK1 changes `collection_summaries` so a collection's Sets count does too (item 8 of CK1).
2. **"Remove from this collection": yes, in CK1** (Ethan): a quiet action on the item page's In collections, as
   S15b's "Take it out of this set" (item 9 of CK1).
3. **A "From" picker: built in G1** (Ethan), for several givers and groups, not in CK2.

## Done, for each part

As batch C: CLAUDE.md G 1 to 4 and K per part, a walk with fakes at 390 and 1280 px in light and dark (seed the test
account with the right names: Trigun Deluxe 1 and Trigun Maximum Deluxe 1 to 5 as one set; The Hobbit is not a
children's book), the review with real findings fixed each with a test, a record, PROGRESS.md, DEMO.md, timestamps.
