# S13 fixes: plan

*Written 2026-12-02 (W3) for Ethan. Status: draft, defaults waiting for Ethan. Changes are dated lines here, not
rewrites.*

**Goal:** fix the seven open problems in [EVALUATION.md "Bugs and fix list, by payoff"](EVALUATION.md#bugs-and-fix-list-by-payoff)
(numbers below are EVALUATION's; problem 8 is done). **In one paragraph:** cards stop putting the model's free text in
pick-list fields, a building set's number lands in Set number, shelf photos can file kitchen and home things in the
right place, and the photo card asks for the edition first. In the data: new shared works get a cleaned title instead of
the AI's search text, so the shared catalog stays true before the demo import (D1, D2) writes Ethan's collection into it.
Multi-film sets get a TMDB collection search later.

## 0. What this depends on

| Needs | For which part | State on 2026-12-02 |
|---|---|---|
| Local Supabase and the S13 harness (`scripts/intake_eval/`) | F3 | Working (S13) |
| The feasibility photos and answer key (`--test-dir`) | F3 | On Ethan's machine, outside the repo |
| D1's import goes through `/api/releases` and writes the shared catalog ([02](sister-app/02-demo-account-and-data.md), "Shared catalog through the app's importer") | Order of F1, F2 | Planned for Dec 5 (local) and Dec 8 (cloud, D2) |
| A migration for several works on one release | F5 only | Not written |

## 1. Decisions

- **Made (Ethan, 2026-12-02):** the fix list and its order by payoff (S13). Fix 6 is tried as a cheap eval before any
  change (EVALUATION).
- **Defaults (they stand unless Ethan says otherwise):**

| # | Default | Why | The other way |
|---|---|---|---|
| 1 | **F1 and F2 land before D1's import (Dec 5)** | The import writes Ethan's collection into the shared catalog, and D2 copies it to the cloud, where every user sees it. With F1 and F2 missing, it would share "Nintendo GameCube game disc" as a platform and search strings as titles. D1 also records its cards once (about $0.18); recording them after F1 means the new prompt | Build them after Dec 10, and accept cleaning the cloud's shared rows by hand afterwards (there is no merge tool) |
| 2 | **A value that matches no option stays out of the pick-list field**; it is kept as an "other detail" (`<key>_as_written`), and the field is left empty so a one-tap question can fill it | A pick-list field is shared (format, platform) and drives the duplicate check; free text there makes a second release | Keep the text and only flag it (what happens now, minus the sharing) |
| 3 | **A value that contains exactly one option counts as that option** ("Nintendo GameCube game disc" is GameCube; "Steelbook; disc format not visible" is Steelbook, in Packaging) | Fixes the three S13 cases without asking the owner | Exact matches only, so those three get a question instead |
| 4 | **A new shared work takes a cleaned title** (the search text without platform, format, edition and set words, using the S12 cleaner), cleaned on the server, and the card shows "Shared as a new title: …" before saving | Keeps works for games and "none of these", which S15's "what am I missing?" and "Already own it?" read; cleaning on the server also covers the importer and any other client | **No work** unless the owner picks a catalog entry (simplest and safest, but games never get a work, so those two features see none) |
| 5 | **Shelf photos get new kinds** ("kitchen appliance", "kitchenware", "furniture") mapped in `KIND_CATEGORY`, not the full category list | One short schema change; the full list adds about 4,300 prompt tokens to every Sol call (S9) | Let Sol choose from the category list, as single photos do: better categories, higher cost per shelf photo |
| 6 | **Image size changes only if 1,024 px reads the disc formats right and loses nothing else on the 26** | One wrong card in 26 doesn't justify a cost change on its own | Leave 768 px and rely on F4's format question |
| 7 | **The intake prompt gets a version** (`PROMPT_VERSION` in `backend/app/ai.py`, stored in each job's usage record), starting at 2 with F1 | CLAUDE.md E says to bump it, and there is none yet; S13's cards count as version 1 | Rely on the eval cache key (it hashes the prompt) and keep no version |
| 8 | **Fixes 5 and 3 wait until after Dec 10** (*2026-12-03: Ethan moved F5 up, before D1's import; F4 still waits*) | The schedule has no slack before Dec 10; F4 is polish on a screen U5 redesigns, and F5 needs a migration | Fit F4 in on Dec 10 (S19 buffer) |

- **Still needs Ethan:** defaults 1 and 4 change what the shared catalog holds and when; say if either goes the other way.

## 2. Out of scope

- Cleaning shared rows already made locally: `npx supabase db reset` removes them. The cloud is not checked; D2 should
  run a read-only count of `works` before the import (F2 adds that line to D2's checklist).
- A merge tool for works or releases (DEMO S12 rough edge; later).
- Group photos choosing from the full category list (default 5).
- Redesigning the confirmation card (U5).

## 3. Parts

### F1: pick-list values, set numbers and the shelf kinds (fixes 1, 7, 4), about 1.5 h, Sonnet

Causes found (checked in the code):

- **Fix 1.** `fitValue()` in `frontend/src/lib/intake.js` returns the raw text for a `choice` field when no option
  matches (`?? text`), and `fits()` only guards number fields, so `place()` puts any text in Platform or Format.
  `choiceHolding()` needs an exact option, so "Nintendo GameCube game disc" misses GameCube. `releaseBody()` in
  `frontend/src/lib/catalog.js` then shares `a.format` or `a.platform` as the release format. The prompt
  (`SINGLE_SYSTEM` in `backend/app/ai.py`) never shows the model the option spellings. The backend does not check
  choice values (`backend/app/items.py` has no option check), so nothing stops it later.
- **Fix 7.** `cardToDraft()` places `edition_or_model` with keys `['edition', 'model']`, falling back to `edition`.
  Building sets (`supabase/category_tree.json`, Toys › Building sets) have `set_number` but no edition, so a set number
  the model put in `edition_or_model` becomes an "edition" other detail.
- **Fix 4.** `KINDS` in `backend/app/ai.py` (the Sol schema) has no home or kitchen kind, so Sol answers "electronics or
  accessory", and `KIND_CATEGORY` in `frontend/src/lib/intake.js` maps that to Electronics.

Work:

- Page logic (`lib/intake.js`): a choice value is the option it equals, else the one option it contains as whole words
  (defaults 2 and 3), else it is kept as `<key>_as_written` and the field stays empty. `choiceHolding()` uses the same
  rule, so "Steelbook" goes to Packaging. In `cardToDraft()`, when the category has `set_number` and the edition or an
  attribute is a set number (digits, optionally `-1`), it goes to `set_number`.
- Prompt (`ai.py`): `platform_or_format` asks for one of the listed spellings, and the prompt lists the shared format and
  platform options once (from the field library, not hard-coded); the attribute line names "set number" for building
  sets. Add kinds `kitchen appliance`, `kitchenware` and `furniture` to `KINDS`, mapped in `KIND_CATEGORY` to
  Kitchen › Appliances, Kitchen and Furniture (the owner picks a child for the two top-level ones). Add `PROMPT_VERSION = 2` (default 7).
- Fakes: `fake_ai.py` gets one card with a wordy platform and one shelf item of the new kind, so the walk shows both.
- Database: none. Server: `ai.py` only.
- Done when: the three S13 cases (wordy platform twice, "Steelbook; disc format not visible") give an option or an empty
  field plus an other detail, in unit tests; a building-set card fills Set number; a fake shelf photo with a toaster
  files it under Kitchen › Appliances; the single prompt names the options; backend and frontend suites pass.

*2026-12-02: F1 built ([record](../progress/f1-picklists.md)). Beyond the above: alternate spellings (4K Ultra HD,
PlayStation 2), and joined values ("4K UHD / Blu-ray") choose nothing; "longest wins" applies only to a match inside
another.*

### F2: shared works from cleaned titles (fix 2), about 1 h, Sonnet

Causes found:

- `releaseBody()` in `frontend/src/lib/catalog.js` makes `work: {new: {title: query.title || draft.name}}` whenever no
  catalog entry was picked. `query` comes from `catalogQuery()`, which is the card's `catalog_query` (the AI's search
  text) for any catalog but `none`. Games are never searched (`searchable()` excludes `game`), so every game's work is
  its search text, such as a title with the console on the end.
- `create_release()` in `backend/app/releases.py` passes `body.work.new` to the database as sent. The S12 cleaner
  (`loosen()` in `backend/app/catalog.py`, with `FORMAT_RE`, `PLATFORM_RE`, `EDITION_RE` from `upc.py`) is used only for
  the loose search step.

Work:

- Server: `create_release()` cleans a new work's title with `loosen()` before the database call; an empty result means
  no work. Extend the cleaner with set and distributor words ("collection", "trilogy", "complete series", "N-film",
  "double feature", and distributor names such as GKIDS) and bare platform names it misses (check "GameCube" alone);
  the loose search step gets them too, which is EVALUATION fix 3's "strip set words" half.
- Page: the card's sharing line shows the cleaned title ("Shared as a new title: …") from a small helper that matches
  the server (a shared test case list keeps them in step), or from a dry call; the builder picks the simpler one and
  records it.
- Database: none. Add a line to D2's checklist (in [02](sister-app/02-demo-account-and-data.md) or PROGRESS.md):
  read-only count of cloud `works` before the import.
- Done when: the 5 S13 search strings give clean titles in backend tests (taken from the S13 record, no real data in
  the repo); a fake game card shares a work titled without its console; a catalog pick is unchanged; `/code-review
  high` (shared catalog).

*2026-12-02, Ethan: F2 takes the cleaned title (default 4). F2 also fixes `norm_format()` in
`backend/app/embeddings.py`, which rewrites a shared format by substring: HD DVD is saved as DVD, Game Boy Color as
Game Boy, Sega CD as CD, Mass market as Paperback (older than F1; found 2026-12-02). A listed option must come out
unchanged, with a test over every platform and format option. Protect titles where "Collection" is part of a game's name.*

*2026-12-02: F2 built ([record](../progress/f2-work-titles.md)). The shared title uses its own cleaner (`work_title()`),
which peels words off the end only: `loosen()` removes them anywhere and would have shared "Mario Kart 8" for "Mario Kart
8 Deluxe". The card's line comes from a dry call (`POST /api/releases/work-title`).*

### F6: two formats on one disc, about 2 h, Opus (after F2, before F3 and D1)

*Added 2026-12-02: Ethan wants a disc markable as both 4K UHD and Blu-ray, or Blu-ray and DVD.*

- Add the options "4K UHD + Blu-ray" and "Blu-ray + DVD" to Movies & TV › Discs in `supabase/category_tree.json`.
- Database: a **new** migration. `scripts/build_category_migration.py` writes into `20261125000000_category_redesign.sql`,
  which the cloud has already run, so the script and its DB tests need to change first.
- Server: `norm_format()` keeps a combo (after F2's fix). `upc.py` takes only the first format in a store listing.
- Page: `optionFor()` reads "4K UHD + Blu-ray" as the combo while "or" and "/" still ask; Discs then has 7 formats, past
  `MAX_CHOICES` (6), so keep the one-tap Format question.
- Prompt: the new spellings, `PROMPT_VERSION` 3. F3 runs after this.
- Cloud push: a later Cloud/ops step or D2, after a dry run and Ethan's yes.

*2026-12-03: F6 built ([record](../progress/f6-combo-formats.md)). Migration `20261203081434_category_tree.sql`, local
only. The generator now writes a new migration per tree change (`--new`); the Nov 25 one is history. Prompt v3.*

### F3: eval, the new prompt and 1,024 px (fixes 1 and 7 checked, fix 6 tried), about 0.5 h, Sonnet

*2026-12-03: done on prompt v3 (after F6); both runs cost $0.15 in all. Fixes 1 and 7 confirmed; 1,024 px did not fix the disc misreads, so the edge stays 768. See [EVALUATION.md](EVALUATION.md#re-run-on-prompt-v3-and-1024-px-2026-12-03-f3).*

- Run the S13 harness on the 26 with the F1 prompt (version 2), as CLAUDE.md E requires: about $0.21 uncached.
- Add an `--edge` option to `scripts/intake_eval/run.py` and `worker_cached.py`, and run the 26 at 1,024 px (the
  EVALUATION estimate is about 1 cent for the cards; judging adds a few cents). Stop and ask if the two runs pass $0.40.
- If 1,024 px reads all 6 discs right and the exact-item and one-edit scores don't drop, change `MODES['single'].edge`
  to 1,024 with the cost per 1,000 photos noted next to it; otherwise leave 768.
- Done when: a dated section in EVALUATION.md with both runs (scores, cost, the fixes they confirm), and the edge
  decided.

### F4: the photo card asks for the edition first (fix 5), about 0.75 h, Sonnet (after Dec 10 by default)

Causes found: `followUps()` in `frontend/src/lib/intake.js` asks "Still sealed?" first, then short choice fields;
Edition is a text field, so it is never asked. On Movies & TV, "Movie or TV" (`kind`, 3 options) is a short choice and
takes a slot although the card's `catalog` already says which. The barcode card has `editionQuestion()` in
`frontend/src/lib/barcode.js`; the photo card doesn't use it.

Work: in `cardToDraft()`, fill `kind` from `card.catalog` (`tmdb_movie` and `tmdb_collection` to Movie, `tmdb_tv` to TV),
flagged as a guess. `followUps()` puts the edition first when the category has an empty Edition field (Standard, or
"Something else" which focuses the field), then format or platform, then sealed. Frontend only, no prompt change.

Done when: unit tests for the order and for `kind`; the 6 S13 cards that needed an edition get the edition question
(checked against the recorded cards locally, not committed).

### F5: multi-film sets (fix 3), about 2 h, Opus (moved up: after P1, before D1's import)

*2026-12-03: moved up by Ethan ("very important"). On the real app, a 4K trilogy box set offered its films one at a
time and could link only one; his collection has several sets, and D1's import should link them right the first time.
The card must let him pick the whole set (all its films) as one choice, and never choose it for him. Until F5, save a
set with "None of these" and the shared-catalog box unticked, so no set-word title is shared.*

*2026-12-03: built in batch run B ([record](../progress/f5-film-sets.md)). Migration `20261203220000_release_sets.sql`
(local only); `release_works` was already the join table, so the migration adds the functions around it. The set is one
choice whose films are ticked by default and can be unticked (TMDB has one collection per franchise). Prompt unchanged.
Live TMDB for the 3 S13 sets is Ethan's check; `/code-review high` by the batch's fresh reviewer.*

Causes found: `Tmdb.search()` in `backend/app/catalog.py` searches `/search/movie` and `/search/tv` only; a set's title
matches no single film. `REF_RE` has no `tmdb_collection`, though the card schema lists that catalog. A release has one
`work_id`.

Work: search TMDB's `/search/collection` for sets (title words or `card.catalog == 'tmdb_collection'`), offer the
collection's films; then a migration for several works on one release (a join table, RLS like `works`, DB tests). The
stripping of set words is done in F2.

Done when: the 3 S13 sets find their collection; a set's release links its films; DB tests cover the new table's RLS;
`/code-review high`.

## 4. Tests and checks

- Every part: backend and frontend suites, `npm run build`; DB tests only for F5 (after `npx supabase db reset`).
- Browser walk with the fake worker and fake catalogs (`docs/DEMO.md`): F1 the wordy platform and the toaster shelf;
  F2 a game and "none of these"; F4 a disc card's questions.
- Paid runs: F3 only (about $0.25 in all). F1 and F2 spend nothing.
- `/code-review high` for F1, F2 and F5 (intake and the shared catalog); medium for F4.

## 5. Order, hours and what can wait

| Part | What | Plan h | Model | When |
|---|---|---|---|---|
| F1 | Pick-list values, set numbers, shelf kinds (1, 7, 4) | 1.5 | Sonnet | Dec 4 or 5, before D1's import |
| F2 | Shared works from cleaned titles (2) | 1 | Sonnet | Dec 4 or 5, before D1's import |
| F3 | Eval: new prompt and 1,024 px (6) | 0.5 | Sonnet | Right after F1 and F2, before D1 records cards |
| F4 | Edition question first (5) | 0.75 | Sonnet | After Dec 10 (or the Dec 10 buffer) |
| F5 | Multi-film sets (3) | 2 | Opus | Dec 4–5, after P1, before D1's import (moved up 2026-12-03) |

F1 to F3 are 3 plan hours, about 1.5 real hours at the schedule's 45%. They go in on Dec 4–5; to make room, T3 and T4
polish (already third in the cut order) gives way first. **Cut order within these parts:** F3's 1,024 px run, then F2's
"Shared as" line on the card (keep the server cleaning), then F1's shelf kinds. Never cut F1's pick-list rule or F2's
server cleaning before the import.

## 6. Risks

- The contains-one-option rule could pick wrongly ("Switch 2" text contains "Switch"): the longest matching option wins,
  and a tie means no match. Unit tests cover the platform list's overlaps (Switch / Switch 2, Game Boy / Game Boy Color,
  Xbox / Xbox One).
- A cleaned title can be too short or wrong ("The Collection"). Empty means no work; the card shows the title, so the
  owner sees it before saving.
- The prompt change can move other scores; F3 measures it before D1 records cards.
- The cloud may already hold works from search strings if anything was shared there; not checked (F2 adds the check).

## 7. Docs to update when done

EVALUATION.md (fix list: mark each fixed, F3's section), DESIGN.md build plan ticks, DEMO.md rough edges (S12's
duplicate releases line), PROGRESS.md "Open bugs", PROJECT_LOG.md (actual hours).

## 8. Build prompts

F1:
```
F1: pick-list values, set numbers and shelf kinds (S13 fixes 1, 7, 4)
Build session. Branch f1-picklists from main. Sonnet.
Build docs/S13_FIXES_PLAN.md F1 (read sections 1, 3 "F1" and 4 only), with CLAUDE.md and PROGRESS.md.
Prompt change: bump PROMPT_VERSION; the eval re-run is F3, not this session. No paid runs.
Stop after the Definition of done in CLAUDE.md G (/code-review high); propose the commits and wait.
```

F2:
```
F2: shared works from cleaned titles (S13 fix 2)
Build session. Branch f2-work-titles from main (after F1 merges). Sonnet.
Build docs/S13_FIXES_PLAN.md F2 (read sections 1, 3 "F2" and 4 only), with CLAUDE.md and PROGRESS.md.
Touches the shared catalog: no migration, nothing pushed to the cloud.
Stop after the Definition of done in CLAUDE.md G (/code-review high); propose the commits and wait.
```

F6 (after F2 merges, before F3):
```
F6: two formats on one disc (4K UHD + Blu-ray, Blu-ray + DVD)
Build session. Branch f6-combo-formats from main (after F2 merges). Opus.
Build docs/S13_FIXES_PLAN.md F6 (read sections 1, 3 "F6" and 4 only), with CLAUDE.md, PROGRESS.md and DESIGN.md "Data model (ERD)".
New migration (never edit one); local only, no paid runs, no cloud push.
Stop after the Definition of done in CLAUDE.md G (/code-review high); propose the commits and wait.
```

F3:
```
F3: eval of the new intake prompt and 1,024 px (S13 fix 6)
Eval session. Branch f3-eval from main (after F1 and F2 merge). Sonnet.
Do docs/S13_FIXES_PLAN.md F3 (read sections 3 "F3" and 4), with CLAUDE.md, PROGRESS.md and EVALUATION.md "Running it again".
Paid: about $0.25 of OpenAI; say the cost of each run, stop and ask past $0.40.
Stop with the EVALUATION.md section written and the edge decided; propose the commits and wait.
```

F4:
```
F4: photo card asks for the edition first (S13 fix 5)
Build session. Branch f4-edition-question from main. Sonnet.
Build docs/S13_FIXES_PLAN.md F4 (read sections 1, 3 "F4" and 4 only), with CLAUDE.md and PROGRESS.md. Frontend only.
Stop after the Definition of done in CLAUDE.md G (/code-review medium); propose the commits and wait.
```

F5:
```
F5: multi-film sets on TMDB collections (S13 fix 3)
Build session. Branch f5-film-sets from main (after P1 merges). Opus.
Build docs/S13_FIXES_PLAN.md F5 (read sections 1, 3 "F5" and 4 only), with CLAUDE.md, PROGRESS.md and DESIGN.md "Data model (ERD)".
New migration (never edit one); local only, cloud push is D2's or a Cloud/ops session's, after a dry run and Ethan's yes.
Stop after the Definition of done in CLAUDE.md G (/code-review high); propose the commits and wait.
```
