# Sister-app study 02: the demo account and its pre-loaded data

Dec 2, 2026. Compares Continuity's demo account (its most mature copy, `continuity-redesign`) with Provenance as of S12,
and proposes a Provenance demo account. Nothing was run: no seed script, no database, no `.env`.

## Summary

- **Continuity's demo account is three small scripts plus a story, not a SQL seed.** `scripts/create_demo_user.py` makes
  `continuity.demo@example.com` through the Auth admin API with a random password saved only to the gitignored
  `.demo-user.json`. `scripts/seed_demo.py` signs in **as that user**, wipes only that user's rows, and refills them
  through the app's own write paths (`save_experiences`, `save_group`, goal expansion) with the user's token, so RLS and
  validation apply. `scripts/demo_smoke.py` replays the demo prompts live and discards the cards it made.
- **It is idempotent and safe by design:** it refuses any account whose email isn't the demo address (checked before and
  after sign-in), never prints passwords, has `--wipe` and `--dry-run`, and every date is relative to the day it runs
  ("11 weeks ending yesterday", America/Denver). It verifies every catalog id against the title and year the source
  returns and stops on a mismatch.
- **The data tells a story** (Tuesday Avatar nights with Maya, Saturday movies, Ghibli Fridays with four friends, five
  goals in five different states), about 70 to 76 entries. Each later feature step extended the story so the demo
  showed it (groups in 0h, reading time in 0j, times of day in 0k).
- **It is used for everything manual:** laptop and iPhone checklists, browser checks, latency and cost measurements,
  the MCP server, and the class demo. The rule in every checklist: reseed before and after. There is no "try the demo"
  button and no read-only mode; the safeguards are in the scripts.
- **Provenance has no demo account or seed data.** `docs/DEMO.md` tells you to "use a fresh email so the list starts
  empty", and every walk uses coloured JPEGs with the fake model. `supabase/config.toml` points `[db.seed]` at a
  `seed.sql` that doesn't exist. The S13 harness has its own throwaway users.
- **Provenance already has the raw material for a very good demo:** 56 real photos of real things from the three
  feasibility tests (26 single items with Ethan's answer key, 15 shelves that Sol listed as 167 items, 15 barcode
  backs), plus fake model, UPC, catalog and embeddings services for a free local run.
- **Recommendation:** a fictional collector ("Avery Lane") holding about 150 items in about 25 categories, built from
  those photos with every real person's name replaced, seeded by a Python script through the **real API as the demo
  user**, with the AI step **replayed from recorded cards** (about $0.20 once, $0 per reseed) and service-role writes
  only where no user path exists (intake jobs, the wipe). Four sessions, about 4 hours in all, starting right after S13.

## How Continuity's demo account works

### 1. Creating the demo user

| What | Where | How |
|---|---|---|
| Create, reset, delete | `continuity-redesign/scripts/create_demo_user.py` | Auth admin API with the service-role key from `.env`. Finds the user by email (paged `GET /admin/users`); if it exists, `PUT` a new password (re-running **rotates** it), else `POST` with `email_confirm: true`. `--delete` removes the user, and the rows go with it by cascade. |
| Credentials | `.demo-user.json` (gitignored, `.gitignore` "Test users ... and the demo user") | `{email, password, id}`; the password is `secrets.token_urlsafe(24)`, never printed. Only the demo email and this file are touched; it never reads `.test-users.json` (test users A and B). |
| Local vs cloud | `DEMO_USER_FILE` env var; `dev/supabase-local/env.ps1` | Dot-sourcing `env.ps1` points the backend and scripts at a local Supabase stack on 553xx ports and sets `DEMO_USER_FILE` to `dev/supabase-local/users/demo-user.json` (gitignored), so the local stack never overwrites the real file. |
| Which environment holds it | `HOSTING_PLAN.md` line 90; `progress/archive/names-going-live.md` | The live Supabase project held only the demo account and test users A and B before launch. The hosting plan keeps test and demo users to the laptop and staging, not the public live site. |

Pattern copied from `scripts/create_test_users.py`, which does the same for the two RLS test users.

### 2. How the data gets in

`continuity-redesign/scripts/seed_demo.py` (385 lines):

- **Signs in as the demo user** with the password from the creds file, then reads `/auth/v1/user` and refuses to write
  anything unless the email is `continuity.demo@example.com` (`sign_in()`).
- **Wipe** (`wipe()`): deletes only that user's `goals` (items cascade), `experiences`, `user_books`, `people_groups`,
  `people`, `places` and their own non-shared `services`, **through the user's own token**. Two tables a user can't
  delete (`runs`, `proposals`: no delete grant) are handled differently: pending cards are marked `discarded`, and the
  chat feed is hidden by setting `user_settings.feed_cleared_at`, the same thing the Clear history button does.
- **Refill through the app's own write paths:** each entry goes through the `save_experiences` RPC with
  `names_for(...)` (the same call the confirm card makes), the group through `save_group`, goals through
  `expand_targets` (the confirm endpoint's own expansion). User rows use the user's token (`user_db`), so RLS applies
  exactly as in the app.
- **Shared catalog:** movies, shows, episodes and the book are imported with the backend's own importer
  (`ensure_item`, `ensure_season`) and the service key. Each id is checked against an expected title and year
  (`MOVIES`, `SHOWS`, `BOOK` tables at the top of the file); a mismatch stops the run ("Fix the id in seed_demo.py").
  Catalog rows are never deleted; the importer is idempotent.
- **No AI.** The seed writes the history a confirmed card would have written; it never calls the extractor or agent.
  ("No Haiku. The seed list was small enough that I wrote it myself", `progress/archive/session-07.md`.)
- **Relative dates:** `local_today(now, 'America/Denver')`, then `week_day(today, weekday, weeks_back)` places every
  night in the last 11 weeks, with `assert day < today`. It refuses to place a film before its release date, and uses
  TMDB's real air dates so a still-airing show has unaired episodes.
- **Flags:** `--wipe` (only wipe), `--dry-run` (resolve every title and print the plan; writes no user rows, but **can**
  import catalog titles). Without flags: wipe, then seed.
- **Report** (`report()`): reads the account back with **the app's own code** (`GoalStore.all_progress`,
  `viewing_patterns`) and prints each goal's numbers, the patterns, and the four demo prompts with today's dates filled
  in ("What would I have to do to finish Avatar by <deadline>?").
- **Idempotent:** wipe-then-fill, so running it twice gives the same account. Reseed "right before the demo so 'last
  night' is really last night".
- **Convenience:** `scripts/dev_up.ps1` and `dev_down.ps1` start and stop backend, frontend and tunnel and **reseed the
  demo account each time**; `RUN_COMMANDS.md` ("One command for everything (resets the demo account)") warns about it.

### 3. What the data covers

The story is in the docstring of `seed_demo.py` and in `progress/archive/session-07.md`:

- **Volume:** 69 entries at first (Session 7), 76 by Names phase 2; 18 films, 4 shows, 1 book; 5 goals; 1 group;
  people, places and services as rows.
- **A week with a rhythm:** Tuesdays Avatar with Maya, Thursdays Arcane for three weeks then Severance, Saturdays a film
  after the weekly Tulsa King episode, Sunday mornings Project Hail Mary by chapters, the last four Fridays Ghibli
  nights at Jake's with four friends (Quinn missed one).
- **Every state a goal can be in:** close to done (Severance 15/19), stalled (Arcane), at risk with a deadline 40 days
  out (Avatar), still airing with unaired episodes (Tulsa King S4), and a set with two never-logged films (Ghibli 4/6).
- **Edge cases on purpose:** partial viewings ("fell asleep"), rewatches, theater vs home, a borrowed 4K disc, a digital
  purchase, ratings with notes, chapter ranges with and without minutes, a night that runs past midnight, entries with
  and without a time, a misheard-name scenario ("the local demo user, who has Jeannette").
- **Set up for the demo script:** the last Severance episode is S2 E6 so "two more episodes" means E7 and E8; Totoro and
  Ponyo are never logged so logging one asks "with Jake, Jeannette, Hannah and Quinn?".
- **Realism:** real titles, real release and air dates, real streaming services; fictional friends.

### 4. How it is used

- **The class demo** (`SPEC.md` "Evaluation suite and demo data"; `BUILD_PLAN.md` lines 318 to 320: "Create a demo
  account with realistic history and a few goals... Done when the demo account tells a believable story").
- **Manual testing:** every session's laptop and iPhone checklist starts "run `python scripts/seed_demo.py`, sign in as
  the demo user" and ends "run it again to reset" (`session-07b.md`, `07c`, `07d`, `07e`, `08-part-a`).
- **Browser checks** by Claude (Playwright, Claude in Chrome) on a local copy, as the demo user, reseeded before and
  after (`session-08-step-0d.md` to `0h`, `redesign-phase-3c.md`).
- **Live smoke test:** `scripts/demo_smoke.py` sends the four demo prompts through the real backend (a few tenths of a
  cent), checks the answers (Severance continues at S2 E7 to E8, the plan comes from `build_schedule`, the report guard
  flags nothing), discards every card it made, exits 1 on failure.
- **Measurement:** `eval/cost_scenarios.py` and `eval/replay_conversation.py` run as the demo user; latency was timed on
  it (`session-07d.md`); `eval/browser_transcripts.json` was read from its run log.
- **The MCP server** (`mcp/continuity_mcp.py`) signs in as the demo user and exposes read-only tools on localhost. The
  hosting checklist forbids deploying it (`HOSTING_PLAN.md` line 372; `progress/archive/later-oauth-mcp.md`).
- **No "try the demo" button, no read-only mode.** The account is mutated freely during checks and reset by the seed.

### 5. Gotchas in the progress logs

| Gotcha | Where | What it means for Provenance |
|---|---|---|
| The seed didn't clear the chat feed, so the demo showed a week of test runs | `session-07e.md` line 146; fixed in `session-08-part-a.md` lines 27 and 39 | Provenance's intake list will fill the same way, and users can't delete `intake_jobs`. The wipe must clear them. |
| Rows a user can't delete (`runs`, `proposals`) stay as history | `seed_demo.py` docstring | Same for `intake_jobs` (`revoke ... delete` in `20261117000000_initial_schema.sql` line 428). |
| Browser tests leave state behind (a saved plan; a Hunger Games conversation that changed the usual group) | `session-07d.md` line 103; `session-08-step-0f.md` line 31 | Reseed before and after every walk; say so in each checklist. |
| Each schema step needs the migration before reseeding | `session-08-step-0j.md` lines 42 to 43 | The seed follows the schema; run it in the DB test path so a drift fails loudly. |
| Real-world data expires (Tulsa King stops having unaired episodes after the finale) | `session-07.md` "Seed details" | Catalog ids and barcode answers can change; check each against expected facts. |
| The creds file lives in one checkout; running from another worktree needed `DEMO_USER_FILE` | `names-going-live.md` lines 8 to 9 | Pick the creds file automatically by target. |
| Too few choices to turn on some filters | `session-08-step-0g.md` line 94 | Volume matters: Provenance needs enough items per category, occasion and person for the views to look real. |
| `--dry-run` still writes catalog titles | `session-07.md` "Seed details" | Make Provenance's dry run write nothing at all. |
| Ad-hoc rows added for one test and removed after | `redesign-phase-3c.md` line 80 | Fine, but the seed should be the only long-lived source. |
| A planned final reseed "with real-life data once the schema is final" | `PROGRESS.md` line 114; `BUILD_PLAN.md` line 82 | Plan a final reseed before the demo video (S18). |
| `dev_up` / `dev_down` reset the demo silently | `RUN_COMMANDS.md` lines 59 to 61 | If Provenance gets a one-command start, say so in bold. |

## Provenance today

- **No demo account, no seed data, no fixtures for a populated account.** `docs/DEMO.md` (S8, S10, S11, S12 sections)
  starts every walk from an empty account: "Use a fresh email so the list starts empty", "Have three photos ready".
  Intake is walked with plain coloured photos and the fake model (`backend/app/fake_ai.py`: red = game, green = film,
  blue = mug, black = failure).
- **`supabase/config.toml` lines 71 to 76** enable `[db.seed]` with `sql_paths = ["./seed.sql"]`, but there is no
  `supabase/seed.sql`. The category tree is seeded by migrations (`20261117000100_seed_categories.sql`, then the
  generated redesign migration from `supabase/category_tree.json`).
- **Users today:** the S13 harness creates `s13-...@example.com` users on the local stack with passwords in
  `exports/s13/test_users.json` (`scripts/intake_eval/run.py` lines 76 to 93, same admin-API pattern as Continuity);
  `backend/tests/test_live_cloud.py` makes throwaway `live-...@example.com` users and deletes them.
- **Fakes for a free local run already exist:** `app/fake_ai.py` (worker `--fake`, local only), `app/fake_upc.py`
  (the barcode test's products), `app/fake_catalog.py` (7 films, 4 shows, 3 books), `EMBEDDINGS_FAKE`.
- **Recorded model answers exist:** `scripts/intake_eval/worker_cached.py` caches every Luna card for the 26 photos in
  `exports/s13/cache/intake/` (gitignored), keyed on the model, prompt, image and schema.
- **Real photo sets (outside the repo, gitignored there on purpose: `photos/` in each test folder's `.gitignore`):**
  - `CS-452 Database/26-11-16 collection intake feasibility/photos/` (26 HEIC + JPG, one item each) with
    `answers.csv`: name, category, must-have details, condition and a provenance note per item (wedding registry gifts,
    eBay 2022, Right Stuf Anime, Cinemark, Prime Day). **The notes name real family members, friends and a
    workplace.**
  - `CS-452 Database/26-11-23 group photo feasibility/photos/` (15 shelves). Sol's lists in
    `results/items_sol_2048.jsonl` hold 167 items: Ghibli steelbooks, Wii and GameCube games, Catan and expansions,
    Tolkien and Sanderson shelves, Trigun and manga, Metroid Dread collector's edition, amiibo, LEGO.
  - `CS-452 Database/26-11-24 barcode test/photos/` (15 backs of boxes; some are the same items as the single set,
    e.g. IMG_9428 is the Ocarina of Time foil cover of IMG_9265, IMG_9433 the ocarina of IMG_9276) with `answers.json`.
  - The S13 harness already reads them by path (`DEFAULT_TEST_DIR` in `scripts/intake_eval/common.py`).
- **Photo handling is already safe for a seed:** `backend/app/images.py` rebuilds every upload from pixels (no EXIF,
  GPS, XMP), at most 2048 px, keeping only the date taken. S13 notes location stripping was not exercised because the
  26 originals carry none; the group and barcode originals are unchecked.
- **What exists to seed (S12):** items with category fields, franchise, brand, signed by, condition, sealed, intent,
  price, location, acquired date; photos; occasions (`/api/occasions`); intake jobs and confirm; barcode releases
  (`/api/barcodes/lookup`); catalog works and user-created releases with the duplicate check (`/api/releases`). Tables
  with **no API yet:** `people` (givers), `collections` and share links (S14), `sets` (S15), `wishlist`.
- **`exports/`** holds small cloud exports (`cloud-items.json` is 712 bytes: the cloud project is nearly empty) and S13
  output. None of it is demo data.

## Gap table

| Practice | Continuity | Provenance | Adopt / adapt / skip | Why |
|---|---|---|---|---|
| A dedicated demo user made by a script | `scripts/create_demo_user.py` | None; fresh email per walk | **Adopt** | Every walk, screenshot and the video start from a full, known account. |
| Random password, gitignored creds file, never printed, re-run rotates | `.demo-user.json` | S13 harness does this for its own users | **Adopt** | Same pattern already proven twice. |
| Separate creds per stack | `DEMO_USER_FILE`, `dev/supabase-local/users/` | `supabase_is_local` in `config.py` | **Adapt** | Pick the file from the Supabase host automatically (`.demo-user.local.json` / `.demo-user.cloud.json`), so no env var to forget. |
| Re-runnable wipe-then-fill of only the demo's rows | `seed_demo.py` `wipe()` | None | **Adopt** | Idempotent and resettable after a walk that deletes or edits things. |
| Refuse any account but the demo, before and after sign-in | `sign_in()` | None | **Adopt** | The seed deletes rows; it must not be pointable at a real user. |
| User rows through the user's token and the app's own write paths | RPCs with `user_db` | API exists | **Adopt** (through the HTTP API) | RLS, validation, photo processing and the duplicate check all run as in the app. |
| Shared catalog through the app's importer, every id checked against expected facts | `resolve()`, `check()` | Catalog service, barcode lookup | **Adopt** | Demo rows in the shared catalog are seen by every user; they must be true. |
| Relative dates, everything before today in one time zone | `week_day()`, `local_today()` | Dates are mostly historical | **Adapt** | Fixed dates for past occasions; relative only for "recent" things (last Black Friday, photos uploaded two days ago). |
| A story, extended by each feature session | Session 7, then 0d, 0h, 0j, 0k | None | **Adopt** | Each of S14, S15 and "Already own it?" gets its moment in the demo. |
| Report from the app's own code, with the demo steps filled in | `report()` | None | **Adopt** | The numbers the presenter quotes are the numbers the app shows. |
| `--wipe` and `--dry-run` | Yes (dry run writes catalog titles) | None | **Adopt**, stricter | Dry run writes nothing anywhere. |
| No AI in seeding | Writes the confirmed result directly | Cards are the product | **Adapt** | Replay recorded real-model cards: real AI output on screen, $0 per reseed. |
| Live smoke test of the demo flows | `scripts/demo_smoke.py` | Live tests per feature, not per demo | **Adapt** | Free against the local fakes; checks the seeded account and discards what it makes. |
| Reseed before and after every check | Every checklist | None | **Adopt** | Walks change the account. |
| Clearing leftovers a user can't delete | `feed_cleared_at`, discard pending | `intake_jobs` not deletable by users | **Adapt** | Service-role delete scoped to the demo's `owner_id` (also resets the 200-photo daily cap). |
| One-command start that reseeds | `dev_up.ps1`, `dev_down.ps1` | `RUNNING.md`, four terminals | **Skip for now** | Add one line to `RUNNING.md` instead; revisit after S16. |
| Demo user for cost and latency evals | `eval/cost_scenarios.py` | S13 uses its own users | **Skip** | Evals need a clean, known start and fill the job list; keep them on separate users. |
| MCP server as the demo user | `mcp/continuity_mcp.py` | Not in scope | **Skip** | No MCP in Provenance's plan. |
| "Try the demo" button / public demo | None | None | **Skip**, adapt later | A shared password lets anyone delete the demo. Use S14's read-only share link of a demo collection for the class channel post instead. |
| Final reseed once the schema is final | `PROGRESS.md` line 114 | None | **Adopt** | Reseed after S15 and before S18's video. |
| Photos | N/A (TMDB posters only) | Real photo sets exist | **New** | See "Photos" below. |
| Offline test of the seed data | Asserts inside the seed | DB and backend test suites | **Add** | A pytest that validates the manifest (categories, fields, card schema, photo hashes) with no network. |

## Design: a Provenance demo account

### The collector

**Avery Lane** (they/them), `provenance.demo@example.com`, a recently married collector who catalogs games, anime and
film discs, books and board games, and also keeps a home inventory of wedding gifts and kitchen appliances. Their partner
is **Sam**. Every person in the account is fictional: the real names in `answers.csv` are replaced (for example
a real "aunts and uncles" giver becomes "Aunt Marisol and Uncle Dev", and a real parent becomes "Grandma Jo"). The items, the
photos and their real-world facts (titles, editions, barcodes, retailers) are real, because they are Ethan's own things.

### What the collection holds (about 150 items, about 25 categories)

| Arc | Photos (feasibility sets) | Items | Categories | What it shows |
|---|---|---|---|---|
| **Our wedding** (fixed date, June 2025) | singles 9277, 9278, 9279, 9280, 9282, 9286, plus hand-made | 14 | Kitchen › Appliances, Games & Puzzles › Board games, Home Decor › Wall art, Seasonal, Clothing & Linens › Blankets | Occasion kind `wedding`, 8 givers, thank-you sent on 10 of 14 (S15's tracker has 4 left) |
| **Christmas 2025** (batch intake) | singles 9260, 9265, 9287; barcode 9429 | 6 | Video Games › Consoles, Games, Controllers; Bags & Cases | Batch intake with one occasion; CIB; a barcode the catalog doesn't know, kept on the item (S11) |
| **Zelda 40th** (one franchise across categories) | group 9165, 9188; singles 9263, 9276, 9285 | 15 | Video Games (all 4 leaves), Music › Instruments, Bags & Cases, Toys › Figures | `franchise` search across categories; containment (the 3DS XL contains its pouch) |
| **Ghibli and anime shelf** | group 6607; singles 9266, 9268, 9269, 9270, 9271, 9272; barcodes 9420 to 9425, 9431 | 25 | Movies & TV › Discs | Barcode releases (LOTR 4K `883929704736`, Nausicaä steelbook `826663208511`), TMDB works, steelbook vs Blu-ray as separate releases of one work, a multi-film set, S15's "what am I missing?" (a Ghibli set, a few films not owned) |
| **Retro games from eBay, 2022** | group 6608; single 9267; barcodes 9426, 9427 | 20 | Video Games › Games, Controllers | Every condition grade from like new to poor; approximate dates; a second Mario Kart Wii marked `sell` |
| **The bookshelf** | groups 9410, 9411, 9412, 1978 | 30 | Books, Books › Manga, Comics & graphic novels | Open Library works; two copies of The Hobbit on one shared release (duplicate check "use it?"); Trigun volumes with a gap; a signed book (see open questions) |
| **Game night closet** | groups 8635, 6907; singles 9283, 9284 | 15 | Games & Puzzles › Board games, Puzzles; Toys › Building sets | Catan expansions as child items of the base game; a **sealed** LEGO set (the one every model missed) |
| **Movie nights** | singles 9273, 9274 | 3 | Kitchen › Popcorn & snack ware, Drinkware; Memorabilia & Keepsakes | Source "Cinemark"; the redesign's category rules |
| **Around the house** | singles 9264, 9275, 9288; group 9001; barcodes 9432, 9435 | 8 | Home Decor, Kitchen, Electronics › Computers, Other | Price paid and location (both hidden by the share link); a console marked `maybe_sell` |
| **Inherited from Grandpa Walt** (occasion kind `inherited`) | new photos or public-domain images | 8 | Coins & Currency, Family photos & documents, Furniture, Tools | Unique items with no release; a 1920s date; items with no photo |
| **Fill-ins** | new photos | 8 | Music › Albums (a vinyl, so Record size, Speed, Pressing appear), Sports & outdoors, Craft & hobby, Electronics › Audio | Conditional fields; the long tail of categories |

Spread on purpose: conditions across all six grades plus some not recorded; `sealed` true, false and null; intents
`keep`, `maybe_sell`, `sell`; 70% with an acquired date (some approximate), 30% without; prices on about half; a few
items with 2 or 3 photos (front, back with barcode); a few with none; long names, Japanese original titles and
diacritics; a value under "Other details" from an old category.

**Intake jobs in every state** (a "Photos" list that looks lived in): about 40 `done` (the items above that came from
photos, linked by `intake_job_id`), 3 `needs_review` (a sure single card, an unsure card with its question "DVD or
Blu-ray?", and one shelf grid with the Trigun volumes misread, the way Sol really misread them), 1 `failed` ("Gave up
after 3 tries", with Try again and Add by hand), 1 `discarded` (hidden).

**Later sessions add:** people with relationships and their gift history (S14's people view), occasions as views,
collections ("Ghibli shelf", "Zelda 40th") with one read-only share link (S14), a shared set for "what am I missing?"
(S15), and items that trigger "Already own it?" when the demo script adds them again.

### Photos: sources, copyright, metadata

1. **Ethan's own photos first.** All 56 are photos Ethan took of things they own, so there is no third-party photo
   copyright; the packaging art in them is incidental to cataloguing the product, which is the app's purpose.
2. **The photos stay out of Git.** The feasibility repo already ignores them (`photos/` in each folder's
   `.gitignore`). The seed reads them by path (`--photos-dir`, defaulting to `../CS-452 Database`, as the S13 harness
   does), and the committed manifest lists each file with its **SHA-256**, so a missing or changed photo stops the run.
3. **New photos for the empty categories** (about 12: a vinyl, a coin, a tool, a chair, a camping item): Ethan takes
   them, about 20 minutes, into a gitignored `demo-photos/` folder. If not, use **public-domain or CC0** images only
   (Wikimedia Commons, Library of Congress "no known restrictions", Openverse CC0), with the source URL and licence in
   the manifest. Never retailer images, TMDB posters (TMDB's terms, and a poster isn't the thing you own) or
   AI-generated pictures of branded products.
4. **Metadata:** every photo goes through `POST /api/items/{id}/photos` or `POST /api/photos`, so `images.py` strips it
   exactly as for a user. The smoke test then downloads a few stored files and checks they carry no EXIF (S6's live
   test pattern), because the group and barcode originals were never checked for GPS. Backgrounds show the inside of a
   home; see the open questions.
5. **Storage size:** each item from a shelf photo gets its own copy (S10's design). Using about 6 shelves, not all 15,
   keeps the account to roughly 60 to 80 files, about 40 MB, well inside the free tier. The wipe deletes the old files
   before the refill.

### How it is seeded: the real API, not SQL

**Choice: a Python script, `scripts/demo/seed_demo.py`, that signs in as the demo user and calls the backend's HTTP API
in-process** (FastAPI's test client against the real app, the way Continuity's eval scripts run the real route), plus
service-role writes in three places only. Not `supabase/seed.sql`.

Why not SQL:

- A SQL seed can't upload photos to Storage, and would skip the pixel rebuild that strips metadata.
- It would skip every rule the API enforces: plain-value attributes, GTIN check digits, catalog facts only on shared
  rows, embeddings for the duplicate check, the same-owner links.
- Creating an Auth user in SQL works locally but not on the cloud project, and `seed.sql` runs only on `db reset`;
  `db push --include-seed` on the cloud would be dangerous.
- Continuity's lesson: seeding through the app's own write paths meant the demo kept working through two renames of
  the schema (Names phases 1 and 2), with small edits.

Why not run the real worker on every reseed:

- It costs money each time (Sol is about $0.03 a shelf) and gives different cards each run.
- On the cloud, `claim_intake_job()` claims anyone's job; a demo worker could pick up a real user's photo, and the
  deployed worker (after S16) would pick up the demo's queued jobs and pay OpenAI for them.

So the seed **replays recorded cards**:

1. **Once (in the first session):** run the app's real worker on the chosen photos (S13's `worker_cached.py` already
   holds the 26 single cards; the shelves need about 6 Sol calls). Save each card as it came back into the committed
   manifest `scripts/demo/collection.json`, keyed by the photo's SHA-256, with the names in it made fictional.
2. **Every reseed:** for a photo that should look AI-made, upload it through the API, **insert the `intake_jobs` row
   with the service key straight in its final state** (`needs_review` with the recorded card, or `failed` with
   `attempts = 3` and an error), never `queued`, so no worker ever sees it. The card is validated with the app's own
   Pydantic schema first, so a stale card fails the run. Then, for the `done` ones, call the real
   `POST /api/intake/jobs/{id}/confirm` as the user, with the manifest's edits applied, so the item, its photo copy and
   its `intake_job_id` are made by the real confirm transaction.
3. **Everything else** goes through the user-facing API as the demo user: `POST /api/occasions`, `POST /api/items`,
   `POST /api/items/{id}/photos`, `POST /api/barcodes/lookup`, `POST /api/catalog/search`, `POST /api/releases`. People
   (no API yet) are inserted through PostgREST with the **user's** token, so RLS still applies; S14 switches that to its
   API.

Service-role writes, and only these, all filtered by `owner_id = <demo uid>`: inserting intake jobs in their final
state, deleting the demo's intake jobs in the wipe, and the storage sweep of the demo's folder.

### Idempotent and resettable

- **`scripts/demo/create_demo_user.py`:** Continuity's script almost as is. Find by email, rotate the password if it
  exists, write the creds file (`.demo-user.local.json` or `.demo-user.cloud.json`, chosen from the Supabase host; add
  `.demo-user*.json` to `.gitignore`), never print it. `--delete` first empties the user's Storage folder (deleting an
  Auth user cascades the rows but **not** the files), then deletes the user.
- **Wipe** (`--wipe`, and the first step of every seed): sign in, check the email before and after; delete each item
  through `DELETE /api/items/{id}` (which removes its files); delete occasions and people through the user's token;
  delete the demo's `intake_jobs` with the service key; list and remove anything left under `<uid>/` in the photos
  bucket. Nothing outside the demo's `owner_id` is touched.
- **Shared rows are never deleted.** Releases, works and `catalog_cache` are found again on reseed: barcodes are
  answered from `releases` (no outside call), works by `catalog_ref` (unique, `ON CONFLICT`), and the seed looks up an
  existing release by work, format and edition before calling `/api/releases`, so a reseed makes no embedding call and
  no twin. Only catalog-backed facts are shared (a barcode or a TMDB or Open Library work); hand-made and inherited
  items keep `release_id` null. This avoids S13's bug 2 (search strings becoming shared works).
- **Every external id is checked:** each barcode, TMDB id and Open Library work in the manifest carries the expected
  title and year; a mismatch stops the run, as in Continuity.
- **Dates:** past occasions keep real dates (wedding June 2025, Christmas 2025). "Recent" things are relative to today
  in America/Denver: last Black Friday's purchase, a yard sale "two Saturdays ago", intake photos "uploaded yesterday".
  The seed asserts every date is on or before today, and inserts items oldest first so "recently added" reads right.
- **`--dry-run`:** validates the manifest, hashes the photos, resolves ids from cache where possible, prints the plan,
  and writes nothing (no user rows, no catalog rows, no Storage).
- **Report:** after seeding, read the account back through the API and print counts per category, per occasion and per
  job state, thank-yous left, and the demo steps with live values ("type `0883929704736`: it is answered from the
  shared catalog"; "upload `demo-photos/hobbit-2.jpg`: you'll be asked 'Use it?'").
- **Limits to respect:** UPCitemdb is 5 lookups a minute and 20 a user a day (`backend/app/config.py` lines 27 to 29),
  so the first seed throttles about 12 barcode lookups to one every 13 s; later seeds need none. Embeddings are 60 a
  minute. The intake cap is 200 photos a day per user; deleting the demo's jobs in the wipe keeps reseeds under it.
- **Known code gap:** the DB allows occasion kind `inherited` (`20261125000000_category_redesign.sql` line 19) but the
  API's `Kind` in `backend/app/occasions.py` doesn't. Fix it in the first session rather than writing around it.

### Local and cloud

- **Local first.** `npx supabase start`, environment from `npx supabase status -o env` as in `docs/DEMO.md`, real TMDB
  and Open Library (free), the **fake UPC** service for the barcodes it knows, and `EMBEDDINGS_FAKE=true`. This costs
  nothing and is what the S14 and S15 walks use.
- **Cloud at deploy (S16).** The cloud project is behind (S12's migration is local only), so the cloud seed waits until
  the migrations are pushed, which needs Ethan's explicit yes, `--remote`, and a dry run first. Then `--dry-run` against
  the cloud, the seed with the real UPCitemdb (about 12 of the day's 90 lookups, once) and real embeddings, and the
  smoke test. Confirm before any cloud write; the script prints the target host and asks.
- **Before the cloud import (D2, added with F2):** count the cloud's shared works, read-only
  (`select count(*) from public.works;` in the SQL editor). Anything there was shared before F1 and F2: look at it
  before importing, since there is no merge tool.

### Cost

| What | When | Cost |
|---|---|---|
| Recording cards: 26 single photos (Luna) | Once | $0 from S13's cache, or about $0.006 |
| Recording cards: about 6 shelves (Sol) | Once | about $0.18 |
| Embeddings for about 100 releases | First seed per stack (cloud only; local is fake) | under $0.001 |
| UPCitemdb, TMDB, Open Library | First seed | free, inside the budgets |
| Every reseed after that | | $0 (no model calls) |

## Proposed implementation sessions

Lettered like Continuity's 7b to 7e: each slots in right after the numbered session. Renumber when merging with the
other sister-app reports.

### S13a: Demo account and core seed (about 2 h, plus about 0.5 h of Ethan's time)

*2026-12-02: now D1. Its coverage list can start any time, but recording cards and importing wait for F1 to F3
([S13_FIXES_PLAN](../S13_FIXES_PLAN.md)): the import writes the shared catalog, and those fixes stop wrong platforms
and search-text titles getting into it.*

**When:** right after S13, before S14, so S14's and S15's walks start from a full account.

**Scope:** create, wipe and seed the demo account on the **local** stack with everything that exists at S12.

**Steps:**

1. Ethan picks the photos (the table above is a starting point), gives the fictional names, and says which items are
   really signed or sealed; optionally takes the 12 fill-in photos.
2. `scripts/demo/create_demo_user.py` (from Continuity's, with the Storage sweep on `--delete` and the creds file chosen
   by host). `.gitignore`: `.demo-user*.json`, `demo-photos/`.
3. `scripts/demo/collection.json`: occasions, people, items (category by path, fields, conditions, dates, photo files
   with SHA-256, catalog refs with expected title and year), intake jobs and their recorded cards.
4. Record the cards: reuse `exports/s13/cache/intake/` for the singles; run the real worker once on the chosen shelves
   (about $0.18, stop at $0.50); rename people in the cards.
5. `scripts/demo/seed_demo.py`: sign in and check the email; `--wipe`, `--dry-run`; occasions, people, releases and
   works, items and photos through the API; intake jobs inserted final and confirmed through the API; the report.
6. Fix the `inherited` occasion kind in `backend/app/occasions.py`.
7. `backend/tests/test_demo_manifest.py` (offline): every category path exists in `category_tree.json`, attribute keys
   belong to the category's fields, every card validates against the worker's schema, no real names from
   `answers.csv` appear, every date is in the past.
8. `docs/DEMO.md`: a "Demo account" section (create, seed, reseed before and after every walk); `RUNNING.md` one line.

**Acceptance:**

- Seeding twice in a row gives identical counts (items per category, photos, occasions, jobs per state) and no new
  shared releases or works on the second run.
- Rows and Storage objects of every other user are unchanged (counted before and after); shared rows are only added.
- It refuses to run with a creds file for any other email, and `--dry-run` changes no row anywhere.
- The app shows about 150 items in at least 20 categories, a Photos list with 3 cards to review, 1 failed and the rest
  done, and every stored photo has no EXIF.
- The manifest test passes with no network; 0 dollars spent on a reseed (checked in the worker's usage log: no calls).

### S14a: Occasions, people and collections in the demo (about 0.5 h)

**When:** at the end of S14.

**Scope:** people through S14's API, gift history per person, collections "Ghibli shelf" and "Zelda 40th", one share
link printed by the report.

**Acceptance:** the people view shows "everything Grandma Jo has given us" with at least 3 items; the share link opens
signed out, read-only, and shows no price or location; a reseed makes a new link and the old one stops working (or
keeps the same token; decide in S14).

### S15a: Sets, thank-yous, "Already own it?" and the smoke test (about 1 h)

**When:** at the end of S15 (after "Already own it?").

**Scope:** a shared "Studio Ghibli feature films" set (from TMDB facts) with a few films not owned; thank-you states
(4 of 14 wedding gifts left); demo photos that trigger "Already own it?" and "Use it?";
`scripts/demo/demo_smoke.py`.

**Steps:** extend the manifest and seed; write `demo_smoke.py`: as the demo user against a running local backend, check
counts, a barcode answered from `releases` with no new `catalog_calls` row, the duplicate check offering the existing
Hobbit release, the "Already own it?" match, the set's missing films, the share link hiding price, a stored photo with
no EXIF; discard anything it made; exit 1 on any failure.

**Acceptance:** `demo_smoke.py` passes twice in a row with a reseed between, free against the local fakes.

### S16a: The demo on the cloud project (about 0.5 h)

**When:** in S16, after the migrations are pushed with Ethan's yes.

**Scope:** create the cloud demo user, `--dry-run` against the cloud, seed with the real UPCitemdb and embeddings,
run the smoke test against the deployed backend, record the spend.

**Acceptance:** the deployed app shows the same counts as local; no demo job is ever `queued` (so the deployed worker
spends nothing on it); `PROJECT_LOG.md` records the session's actual hours and the spend.

**After that:** reseed right before S17's screenshots and S18's video, and after every walk.

## Open questions for Ethan

1. **Fictional persona or you?** The plan uses "Avery Lane" with every real name replaced. Would you rather present
   it as your own collection under your name?
2. **Your photos in a shared account.** They show the inside of your home. Fine on the local stack and on a cloud
   account only you sign into? Anyone with the demo password could see them.
3. **Real or invented details.** Which items are really signed, sealed, or bought where? May the demo invent a few
   (a signed book, a price) to show the fields?
4. **Empty categories.** Photograph about 12 more of your things (about 20 minutes), use public-domain images, or
   leave those categories empty?
5. **Recording real cards for the shelves:** OK to spend about $0.18 once (stop at $0.50)?
6. **Public demo.** Is S14's read-only share link enough for the class channel post, or do you want a shared demo
   login (which anyone could edit or delete)?
7. **Cloud at all?** Is the demo needed on the cloud project, or only local for the presentation?
8. **Shared catalog.** The demo's releases (real barcodes and TMDB or Open Library works) stay in the shared catalog
   for every user. OK?
9. **Timing.** S13a before S14 (about 2 h on Dec 3 or 4), or fold it into S15 or S16 if the schedule is tight?

---

## Decisions from Ethan (2026-12-02)

- **Not a fictional persona.** The account is Ethan's own collection, and they will keep using it as a real account. Replace "Avery Lane" with Ethan's own account throughout.
- **Personal photos are fine in this account.** Ethan is its only user.
- **Inventing a few details is fine** (a signed book, a price and so on) so that every field and feature has data.
- **It lives on the cloud project as a real user**, not only on local Supabase.

What follows from these (for the synthesis):
- Because this becomes a real account Ethan will add to, the seed must be an **add-only, idempotent import**: it skips what already exists and never wipes. The wipe-and-reseed flow moves to a separate throwaway test account, if one is still wanted.
- Invented details need a marker (for example a note or tag) so Ethan can find and remove them later.
- The repo is public, so the seed's input (photos, answer key with real names, recorded model cards) stays outside git or gitignored. Only the script is committed.
- The cloud is behind on migrations (S12 is local only), so pushing them comes first, with a dry run and Ethan's yes.
