# Batch run B2: Ethan's picks after batch B (F7, T5, P2, R1, U6)

Written 2026-12-03 from Ethan's answers to batch B's twelve questions (mockups on the private canvas "Provenance: batch B
look questions"). The look decisions are in [VISUAL_DIRECTION.md](VISUAL_DIRECTION.md) §1, "Changed 2026-12-03, after
batch B". Five parts, stacked in this order on `plan-batch-b2` (itself on `t4-sheets`, PR #30):

| Part | Branch | What | Builder, reviewer | Agent h |
|---|---|---|---|---|
| F7 | `f7-set-films` | A box set's films from what is printed on the box; "None of these" on a set shares no work | Opus high, Opus `/code-review high` | ~1.5 |
| T5 | `t5-look-picks` | Sheet header, faint text, the photo hints, the "most exact" label | Sonnet high, Opus medium | ~1 |
| P2 | `p2-barcode-photos` | Barcodes read off photos, and the two daily counters | Opus high, Opus `/code-review high` | ~2 |
| R1 | `r1-full-price` | Full price (MSRP) on the shared release; the tag and gift icons on the item page | Opus high, Opus `/code-review high` | ~1.25 |
| U6 | `u6-front-door` | The front page and the log-in page | Sonnet high, Opus medium | ~1.5 |

No OpenAI spend: fakes only (fake worker, fake catalogs, `EMBEDDINGS_FAKE`). No cloud push (R1's migration and any F7
migration wait for a dry run and Ethan's yes).

## F7: a box set's films, right at intake

**Why.** F5 ticks every film of a TMDB collection, so a 4-film Pokémon box means unticking 19 others. And when TMDB
has no collection for the box, "None of these" makes F2's cleaned title ("The Lord of the Rings") a shared *work*, a
fake film anyone could link to. Ethan (2026-12-03): the films should be right on ingestion, the release stays shared,
and no fake work (option B).

**The data is already there.** The card schema has `bundle_contents` (`backend/app/ai.py`: "if it is a bundle, box set
or kit, what it includes; else empty"), read off the box by the model. No prompt change and no eval.

1. **A set is a card** whose search looked for sets (F5's `names_a_set()` or `catalog: tmdb_collection`) or whose
   `bundle_contents` lists two or more titles, in a film or TV category.
2. **Picking a TMDB collection ticks only the films the box lists:** each collection part whose title matches a
   `bundle_contents` entry (normalised: case, punctuation, "the", "Pokémon: " prefixes, years and set words dropped;
   then a close-enough match). No match at all: nothing is ticked, and the line says "Tick the films in your box".
   Tick all and Untick all stay.
3. **No collection, or "None of these":** the card shows **Films in this box**, built from `bundle_contents`. Each
   title is looked up as a single film with the existing catalog search (cached, TMDB's own budget; no new provider). A
   strong match is listed ticked; a weak one is a question (its top two or three candidates and "Skip"), never chosen
   for the user. **Add a film** searches for one the box listed but the model missed. Order is the box's order.
4. **Saving** sends the ticked films as F5's `work: {refs: [...]}` (two to 50; one ticked film is sent as that film),
   so they are linked, in order, to the shared release (F5's `link_release_works` rules: a release that has films keeps
   them).
5. **"None of these" on a set never creates a work** (no F2 cleaned title). The release is still created and shared
   (title, format, edition, barcode) with the ticked films, or with none. A release with no films is allowed and can
   be given them later (`link_release_works`). If the database refuses a user release with no work, add a **new**
   migration that allows it (never edit an existing one) with DB tests; single films keep F2's behaviour.
6. **Fakes:** the fake model's yellow photo (F5's trilogy box) gets `bundle_contents` with the three titles; add a fake
   answer for a box TMDB has no collection for (four films, one with a typo), so the walk covers both paths.

**Tests:** matching (exact, punctuation, the prefix, a typo, nothing), the card's pre-ticks, the films-in-box list
(strong ticked, weak as a question, Skip, Add a film), save with refs, "None of these" on a set making no work (DB and
API), a single film unchanged. **Walk:** the yellow photo (collection, three ticked); the new fake (no collection:
films in this box, the typo as a question); save both and open the item page ("In this box · N films").

## T5: the look picks

1. **Sheet header (Continuity's):** title left (Fraunces, `font-display text-xl font-semibold`, wraps, never cut),
   a round close button at the right: 44 px, `rounded-full bg-chip text-text hover:bg-raised`, the `close` icon at 18 px
   stroke 2.2, `aria-label="Close"`, as `../continuity/frontend/src/components/ui/Sheet.vue`. No "Cancel" text in the
   header. The action stays at the bottom. Hidden when `dismissible` is off and when `closeWith="escape"`. Same on the
   laptop dialog and the Edit panel. `ConfirmSheet` keeps its two bottom buttons (Cancel and the action). Update
   `lib/sheets.test.js` and `/kit`.
2. **Edit panel:** keeps the blur and dim behind it (as built). No code change; the spec's words are fixed.
3. **Faint, a touch darker:** `faint` light `#5E645C` (was `#61675F`), dark `#9795A1` (was `#8E8C98`), in
   `frontend/src/theme/schemes.css` (as `R G B`). Every faint pair then passes 4.5 : 1, including on `raised` (4.57 and
   4.60), so **remove `check_colors.mjs`'s faint-on-raised exemption**. Update 03 §5.3's two values to match, marked
   "changed 2026-12-03".
4. **The photo hints** (today's screens; the spec's Add items sheet gets the same words in U2):
   - Add from photos, the explainer: "Front and back is enough to identify it. Add detail photos later, on the card."
     (keep the stacking sentence).
   - The camera after a shot, beside "+ Another photo of this item": "2 of 4 · front and back is enough" (the count
     and the cap of 4).
   - The review card's Add photo slot: "Add as many as you like. These are for you; they aren't sent to the AI."
     (Changed 2026-12-04: a card holds 15, so "Add up to 15. …")
   - Wherever "Scan a barcode" is offered: a second line "Most exact, if it has one."
5. **Thumbnails stay 58 px** (T4 already made Items' rows 58 px, matching the skeleton). No change.

**Tests:** the header's parts (no Cancel text, the close button and its label, hidden when not dismissible), the new
faint values and no exemption, the hint strings present. **Walk:** `/kit` sheets at 390 and 1280, light and dark; an
item's Delete confirm; Add from photos.

## P2: barcodes read off photos, and the daily counters

**Why.** A barcode is the most exact route when one exists (every hit in the barcode test was right; a photo gets the
exact item about 4 times in 10), but people photograph. Ethan (2026-12-03): keep **Take a photo** and **Scan a
barcode** as separate buttons, read a barcode off photos automatically, and show each daily limit.

1. **Read on the device, before upload.** For each photo picked or taken in Add from photos, run the existing decoder
   (`frontend/src/lib/scanner.js` `getDetector()`, the photo fallback's path, and `pickCode()` from `lib/barcode.js`)
   on the original file. In a stack, try each photo; the first valid retail code wins. No OpenAI and no network to
   read it. Show it on the tile ("Barcode read") so the person sees it. A stack in "Many items" mode never takes one.
2. **The job carries it:** `intake_jobs.barcode` already exists (today only for a scan miss). Record where it came from
   (`photo` or `scan_miss`) so a scan miss is not looked up a second time; add a column with a **new** migration if
   needed. P1's rule stays: one code per stack, one stack per code.
3. **The worker looks it up first**, through the same lookup and budget as the scan page (`backend/app/barcodes.py`:
   the shared catalog first, then UPCitemdb within `begin_catalog_call()`'s app and per-user budgets, the 30-day cache),
   as the job's owner. A hit is offered on the card the way the scan page treats a hit (read that code first; never
   chosen for the user where the scan page asks). A miss, or a spent budget, changes nothing: the photo card is made as
   today. The model still reads the photos (the card's other fields come from it), so the photo counts toward the 200.
4. **Daily counters.** A small read-only endpoint (e.g. `GET /api/limits/today`) returns photos read today and the
   limit (`intake_photos_today()`, 200) and barcode lookups today and the limit (`upc_per_user_daily`, 20), counted the
   way the budget counts (a code the shared catalog or the cache answers does not count). Show them under the two
   buttons: "Photos read today: 150 of 200" and "Barcode lookups today: 10 of 20"; at the limit, say when it resets.
   Owner-only, like every intake read.

**Tests:** decoding a fixture photo with a barcode and one without; a stack's first code; a code on a Many-items stack
refused; the job's barcode source; the worker's lookup order (shared, cache, provider), a miss and a spent budget
falling back; no second lookup for a scan miss; the counters' numbers and RLS. **Walk:** a photo of a printed barcode
(fake catalogs) gives a card with the barcode's release offered; one without a code is unchanged; the counters move.
**Not covered:** iPhone's ponyfill decoding speed on a 12 MP photo (Ethan's phone check).

## R1: full price on the shared release, and the tag and gift icons

**Why.** Ethan (2026-12-03): keep what you paid and the full price, to see how much you saved; full price is a fact
about the product, so it lives on the **shared release** (filled once, everyone gets it). Price paid stays private on
the item (it already exists: `items.price_paid`).

1. **Migration (new file):** `releases.msrp numeric(10,2) check (msrp >= 0)` and `releases.msrp_currency char(3)` (ISO
   4217, both null or both set; `'USD'` is the functions' default, not the column's, as built). Readable as other release facts. Written only through a
   service-role function, **`set_release_msrp(release, amount, currency)`, which fills it only when empty** (as
   `link_release_works` keeps existing films); `create_user_release` takes it too. Update DESIGN.md "Data model (ERD)".
2. **API:** release replies carry `msrp` and `msrp_currency`; confirm and the item edit accept an optional full price
   for the item's release, applied only when the release has none (the reply says when it was kept).
3. **The card and the edit form:** "Full price" beside "Price paid". When the release already has one, it shows read-only
   ("Full price · 59.99, from the shared catalog"). Hidden when the item has no release.
4. **The item page:** a **tag** icon (`icons.js` `tag`) on the price rows: "Price paid", "Full price", and when both,
   "You paid 39.99 · 20.00 off (33%)" in `good`. A **gift** icon on "From" (the giver and occasion) and on the
   thank-you row. Use the user's own currency formatting (`Intl.NumberFormat`).
5. **Never shared:** price paid, giver and occasion stay owner-only (RLS unchanged); only `msrp` is a catalog fact.
   Test fixtures use made-up prices.

**Tests:** DB (fill once, kept after, both-or-neither currency, non-negative, service-role only, other signed-in users
read but don't write, anon reads nothing), API (confirm with and without, kept), the item page's rows and the saving line. **Walk:** save
a card with both prices; open the item; edit another item of the same release (full price read-only).

## U6: the front page and the log-in page (moved before Dec 10)

Build to the canvas board "Q6, take 3" and VISUAL_DIRECTION §7 "The front door". The plan's U6 also had "polish,
deleting the legacy CSS": only the front door moves up; the legacy CSS waits.

1. **`/welcome`** for a signed-out visitor (the router sends signed-out visitors there, not to sign-in; a signed-in
   visitor going to `/welcome` goes to the app). Continuity's `WelcomeView.vue` structure, in plain JS, fixed sample
   data, no server calls.
2. **One Log in button look everywhere:** the green primary button, in the top bar and in the page. The **top bar stays
   at the top** while scrolling, so Log in is always there.
3. **Same content on phone and laptop;** only the layout widens. The big bell jar is above the headline on a phone and
   **to the right of the words** on a laptop (about 300 px), over a soft accent glow.
4. **Log in page:** the wordmark top left (back to `/welcome`), the jar (80 px) over "Welcome back", the form; Create
   account stays here as today's Segmented tab. On a laptop, a panel with the big jar and the headline beside the form.
5. **Credits:** TMDB's attribution as its terms require, Open Library and IGDB, in the footer. (Changed 2026-12-04:
   no IGDB until video games have a catalog.)

**Tests:** the redirect rules, the page's sections, one Log in style, no network calls from `/welcome`. **Walk:** 390
and 1280 px, light and dark, scroll (the bar stays), Log in from the top and the bottom, sign in, sign out lands on
`/welcome`.

## Done, for each part

CLAUDE.md G 1 to 4 and K: tests, a walk with fakes, the review, a record in `progress/`, PROGRESS.md in a few lines.
A difference from VISUAL_DIRECTION is a real finding. Timestamps per part for PROJECT_LOG.
