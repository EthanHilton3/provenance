## R1: full price on the shared release, and the tag and gift icons (built, waits for Ethan's check)

Branch `r1-full-price`, stacked on `p2-barcode-photos` at bbfb560 (batch run B2, part 4; P2 not merged yet). Builds
[BATCH_B2_PLAN](../docs/BATCH_B2_PLAN.md) R1.
Migration: `20261204000000_release_msrp.sql` (local only; waits for a dry run and Ethan's yes). Intake prompt: unchanged (v4).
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
- **The percent is rounded to the nearest whole number;** a saving under 1% reads "under 1%".
- **No saving line when you paid the full price or more,** or when the full price is 0. Both price rows still show.
- **`'USD'` is the functions' default, not the column's:** a default on the pair would have given every existing release
  a currency with no price and broken the both-or-neither check.
- **The full price is filled after the item is saved,** not in the same transaction (the item is the user's, the
  release the service role's). If that step fails, the item is saved and the reply says `failed` ("Try again from
  Edit.").
- **A full price sent with an item that has no release is ignored** (the card can drop its release with "Save without
  sharing"), not refused.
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

- DB 236 passed (36 new, `tests/db/test_release_msrp.py`: filled once then kept, the answer says which; USD default and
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

### Review (`/code-review high`): pending (reviewer)

### Not checked, and not done

- A real phone, the real model and catalogs, the cloud (the migration is local only).
- No screen sets a giver or the thank-you yet (S14); the gift rows were walked with a giver set through the API.
- Fixing a wrong full price: there is no way from the app (the database only).
- A group photo's rows have no Full price (no release).

### For Ethan to check

1. DEMO "Full price and the item page's icons" steps 1 to 4 at phone width: both prices on a card, the kept note, the
   item page's tag and gift rows and the saving line in good, the read-only line on another copy.
2. Answer the currency question below.

### Questions for Ethan

1. **Should price paid get its own currency** (a column on items), or is "price paid is USD" right for now? Until
   then, a full price in another currency shows no saving line.

### Later

- A way to correct a shared full price (a report, or a moderator edit).

**Model:** Opus. **Hours:** measured by the batch lead. **OpenAI spend:** $0.
