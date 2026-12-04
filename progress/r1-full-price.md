## R1: full price on the shared release, and the tag and gift icons (built, waits for Ethan's check)

Branch `r1-full-price`, stacked on `p2-barcode-photos` at bbfb560 (batch run B2, part 4; P2 not merged yet). Builds
[BATCH_B2_PLAN](../docs/BATCH_B2_PLAN.md) R1.
Migrations: `20261204000000_release_msrp.sql` and, from the review, `20261204001000_release_msrp_positive.sql` (local
only; both wait for a dry run and Ethan's yes). Intake prompt: unchanged (v4).
Commit: see the branch (one commit). PR: none yet.

### What was built

- **The database** (`20261204000000_release_msrp.sql`). `releases.msrp numeric(10,2)` (not negative) and
  `releases.msrp_currency char(3)` (three capital letters, ISO 4217), both null or both set. Signed-in users read them
  through the same column grants as the other release facts (S12: `created_by` and the embedding stay hidden); anon
  reads nothing of releases, as before; users still cannot write releases. `set_release_msrp(release, amount,
  currency default 'USD')`, service role only, fills the price only when the release has none: one `UPDATE ... where
  msrp is null` under the row lock, so two people at once give it one price (the second re-reads the row and finds it
  filled), and the answer says `set` true or false. `create_user_release(..., p_msrp, p_msrp_currency)` starts a new
  release with it; an existing barcode release gets it only if it has none; "similar" makes nothing.
- **API.** Release replies carry `msrp` and `msrp_currency` (`POST /api/releases`, `GET /api/releases/{id}`, the barcode
  lookup, a job's `barcode_hit`). `POST /api/items`, `PATCH /api/items/{id}` and confirm's items take an optional
  `full_price: {amount, currency}` (`FullPrice` in `app/items.py`): never stored on the item; after the item is saved
  (as the user, through RLS) and only if it has a release, `fill_full_price()` calls `set_release_msrp()` with the
  service key, and the item in the reply has `full_price: {status: set | kept | failed, msrp, msrp_currency}`. An edit
  that sends only a full price changes nothing on the item (read through RLS, no version check). `POST /api/releases`
  takes `full_price` too. `GET /api/items/{id}` embeds the owner's `occasion` and `giver` names for "From".
- **The card, the scan page and Edit** (`ItemForm.vue`, `lib/money.js`, `lib/item.js`). "Price paid" (with "Only you see
  this.") on every form; "Full price" beside it with a currency (USD, CAD, EUR, GBP, AUD) when the item will have a
  release: on a card, a barcode hit's release or a card that shares its release; on the scan page, the found release;
  on Edit, the item's release. Once the release has a price it is read-only: "Full price" and "$59.99, from the shared
  catalog". With no release it is hidden. A save that finds a price already there says "The shared catalog already had
  a full price for this ($59.99), so it was kept." (the card's saved note, the scan page's Saved line, the item's
  notice).
- **The item page** (`ItemDetailView.vue`, `detailRows()` in `lib/item.js`). With the tag icon: "Price paid", "Full
  price" (from the shared release), and under them "You paid $39.99 · $20.00 off (33%)" in `good`. With the gift
  icon: "From" (giver · occasion) and "Thank-you" ("Sent" / "Not sent yet", when it has a giver). Amounts use the
  reader's own format (`Intl.NumberFormat`). The `tag` and `gift` icons were already in `icons.js`.

### Decided here (tell me if you want it the other way)

- **Price paid has no currency of its own; it is taken as USD.** So the saving line shows only when the full price is
  in USD too. The other way: a currency column on items (a migration).
- **The form offers USD, CAD, EUR, GBP and AUD,** USD first and the default. Any ISO code is accepted by the API and
  the database.
- **The percent is rounded to the nearest whole number;** a saving under 1% reads "under 1%", and anything short of free
  reads at most 99% (review finding 6).
- **A full price is more than 0 and at most 1,000,000** (review finding 2, the batch lead's call for now; reversible):
  in the table, both functions, the API model (`gt=0, le=1000000`) and the form. 0 is refused because it can't be
  corrected; the upper bound is a typo guard well above any collectible's list price (the column itself holds up to
  99,999,999.99). A price paid may still be 0 (a gift).
- **No saving line when you paid the full price or more.** Both price rows still show.
- **`'USD'` is the functions' default, not the column's:** a default on the pair would have given every existing release
  a currency with no price and broken the both-or-neither check.
- **The full price is filled after the item is saved,** not in the same transaction (the item is the user's, the
  release the service role's). If that step fails, the item is saved and the reply says `failed` ("Try again from
  Edit.").
- **A full price sent with an item that has no release is ignored** (the card can drop its release with "Save without
  sharing"), not refused; the card says so under "Save without sharing" (review finding 4).
- **A price that can't be saved holds the save** (the field says why) instead of being dropped (review finding 1). A
  hidden or read-only Full price never holds it.
- **Anyone who links an item to a release may fill its empty price,** as anyone may give a release its films (F5). A
  filled price is never changed from the app.
- **The read-only line is the label "Full price" and "$59.99, from the shared catalog",** not the label twice.
- **"Thank-you" shows only for an item with a giver;** "From" for a giver, an occasion or both ("Aunt · Birthday 2026").
- **The scan page got the Full price field too** (it shares ItemForm and always has a release); the group grid has none
  (its rows have no release).

### Where it differs from the plan

- The plan's tests said "anon and other users can read but not write": anon reads nothing of releases (unchanged since
  the initial schema), so the tests check that anon can neither read nor write. The plan text is fixed to say so.
- The plan's "`msrp_currency` default 'USD'" is the functions' default (above); the plan text is fixed.
- `/code-review high` is the batch's fresh reviewer, after this record.

### Checks

- After the review: DB 242 passed (42 new in all), backend 621 passed, 15 skipped (28 new), frontend 270 passed (18
  new); `npm run build` passes. After the fixes, a quick browser check (local, a throwaway user): Edit on an item whose
  release has no price, Full price "39.999" shows "Use an amount like 39.99." and Save is disabled; "0" shows "A full
  price is more than 0."; "19.99" enables Save. The API answers 422 to a full price of 0.
- Before the review: DB 236 passed (36 new, `tests/db/test_release_msrp.py`: filled once then kept, the answer says which; USD default and
  capitals; 0 counts as filled; bad amounts and currencies refused and nothing set; unknown release 404; the table's
  both-or-neither, non-negative and ISO checks; a new release with its price; an existing barcode release keeps its
  price or gets one; "similar" sets none; two people filling at once give it one; other users read it, anon cannot;
  users and anon cannot call either function or update the columns; `created_by` still hidden; price paid, the giver
  and the occasion stay the owner's and the release has no column for them), after `npx supabase db reset`.
- Backend 616 passed, 15 skipped (23 new in `tests/test_full_price.py`: create, edit and confirm send the price to the
  service-role function only after the item, never on the item, with only release, amount and currency; ignored
  without a release; 8 bad prices refused before any call; an edit with only a price; 404; a stale edit fills nothing;
  a failed fill still saves the item; a refused confirm fills nothing; the release replies; `GET /api/items/{id}`'s
  names. 1 existing test updated for the two new `create_user_release` arguments).
- Frontend 265 passed (13 new in `src/lib/fullPrice.test.js`: formatting, the saving line and its edge cases, typed
  amounts, the kept note, what create and edit send, the item page's rows and icons, names kept after a save, the
  forms; 2 existing tests updated: P2's saved-note check and `createBody`'s new `price_paid`); `npm run build` passes
  (the colour check includes `good` on `field`).
- Browser walk (local Supabase, fake worker, fake catalogs, `EMBEDDINGS_FAKE`, a throwaway local user; the two green
  photos were uploaded and queued through the API, the rest in Chrome): card 1, Blu-ray, Price paid 39.99, Full price
  59.99, Save: the release has 59.99 USD. Card 2, Price paid 30, Full price 49.99, Save, Use this one: "The shared
  catalog already had a full price for this ($59.99), so it was kept." Item 1 (giver and occasion set through the API,
  no screen sets a giver yet) at laptop width and in a 390 px same-origin frame: From "Aunt Example · Birthday 2026"
  and Thank-you "Not sent yet" with the gift icon, Price paid $39.99, Full price $59.99, "You paid $39.99 · $20.00 off
  (33%)" in good, no sideways scroll. Item 2's Edit: "$59.99, from the shared catalog", read-only; Price paid 25 saved:
  "$34.99 off (58%)". A third item on a release with no price, at 390 px: Full price typed, USD, saved, and the saving
  line appeared. No server errors.
- Paid runs: none. $0 of OpenAI.

### Review (`/code-review high`): 8 findings, 8 fixed

1. **Important:** a full price like "39.999" or "59,99" showed its error but Save still went, without it, and said
   "Saved.". Save now waits while either price can't be saved (`priceProblem()` in `lib/money.js`, on the card, the scan
   page and Edit). Tested: "1: a full price that cannot be saved holds the save" (and in the browser: Save disabled).
2. **Important:** a full price can't be corrected, and 0 was allowed. New migration
   `20261204001000_release_msrp_positive.sql` (more than 0, at most 1,000,000, in the table and both functions, 22023),
   `FullPrice` `gt=0, le=1000000`, and the form says why. Tested: `test_a_full_price_of_zero_is_refused`, the new rows in
   `test_bad_full_prices_are_refused_and_nothing_is_set`, `test_the_table_holds_both_or_neither_and_never_negative`,
   `test_create_user_release_refuses_a_bad_full_price`; backend `test_bad_full_prices_are_refused_before_anything_is_saved`
   (0, 0.00, 1000000.01 give 422); frontend "2: a full price is more than 0 and at most 1,000,000". Question below.
3. (Nit) `fill_full_price()` caught only DbError: no service key (RuntimeError) or a bad reply (KeyError) became a 500
   after the item was saved. It catches any error, logs it and answers `failed`. Tested:
   `test_any_failure_filling_the_price_still_answers_201`.
4. (Nit) "Save without sharing" dropped a typed full price silently, and the field stayed editable for a release that
   turned out to have a price. The card now says "The full price you typed isn't saved without a shared release."; a
   release the save resolves to (made, existing, or chosen under "use it?", read with `GET /api/releases/{id}`) shows
   its own price read-only, is sent none, and the saved note says it was kept. Tested: "4: saving without sharing says
   ..." (and `resolveRelease` now returns the release, `catalog.test.js`).
5. (Nit) a price paid typed "$40" over a stored 40 counted as a change; and the new numeric compare made "03" equal 3
   for every field. The PATCH compares the value as it would be saved, and only `price_paid` compares as a number.
   Tested: "5: a price typed "$40" is the 40 that was loaded".
6. (Nit) paying 0.01 of 59.99 read "100%" off. Capped at 99% unless it was free. Tested: "6: a near-free price is 99%
   off".
7. (Nit) BATCH_B2_PLAN.md's R1 Tests line contradicted itself about anon; reworded ("other signed-in users read but
   don't write, anon reads nothing").
8. (Pre-existing) DESIGN.md's ERD named the items column `given_by`; it is `giver_id`. Fixed.

### Not checked, and not done

- A real phone, the real model and catalogs, the cloud (the migration is local only).
- No screen sets a giver or the thank-you yet (S14); the gift rows were walked with a giver set through the API.
- Fixing a wrong full price: there is no way from the app (the database only); question 2 below.
- A group photo's rows have no Full price (no release).

### For Ethan to check

1. DEMO "Full price and the item page's icons" steps 1 to 4 at phone width: both prices on a card, the kept note, the
   item page's tag and gift rows and the saving line in good, the read-only line on another copy.
2. Answer the currency question below.

### Questions for Ethan

1. **Should price paid get its own currency** (a column on items), or is "price paid is USD" right for now? Until
   then, a full price in another currency shows no saving line.
2. **A full price, once set, can't be corrected by anyone.** Want a correction path (e.g. owner of the first item, or a
   report), or is fill-once fine for now? (For now a full price must be more than 0 and at most 1,000,000.)

### Later

- A way to correct a shared full price (a report, or a moderator edit).

**Model:** Opus. **Hours:** 0.75 (batch run B2, agent time 19:52 to 20:36 on 2026-12-03). **OpenAI spend:** $0.
