# Provenance's own release database: the questions first

Plan session, 2026-12-04. This plans the planning. It lists the questions to answer, the sources to check, what to
read, and the order of the sessions after it. It decides nothing about the build. Answers go into this file, dated,
as each later session settles them.

**The idea** (PROGRESS.md "Later", Ethan, 2026-12-04): Provenance keeps its own catalog of every release in the world
(films, TV, books and video games), built by its users, as Discogs and MusicBrainz are for music. Anyone can suggest
an edit or a correction to a shared release, including the full price, which today is filled once. The data comes
from users' confirmed cards (already happening), open data that may be imported in bulk (licence permitting), APIs for
look-ups only and only within their terms (TMDB, IGDB, UPCitemdb), and an AI web search that only suggests, for a
person to confirm. Never scrape a site that forbids it.

**When:** after the Dec 10 deadline. Nothing here goes into the Dec 10 schedule.

## Where we start from

What exists today (DESIGN.md "Data model (ERD)", the catalog migrations, `backend/app/catalog.py`, `upc.py`,
`releases.py`):

- **Three levels.** A *work* (A New Hope), a *release* of it (the 4K steelbook with its barcode) and my *item*. Works
  and releases are shared; items, photos, prices paid and places stay owner-only under RLS.
- **Releases** have barcode (unique, normalized to EAN-13), title, edition, format, region, publisher, release year,
  `attributes`, an embedding for duplicate checks, `verified` (user-made ones start false), `created_by` (kept for
  moderation, hidden from users) and, since R1 (on the B2 stack), a full price (`msrp`, `msrp_currency`), filled once.
- **Works** have title, year, kind (`movie`, `tv`, `book`, `game`, `album`, `board_game`, `other`), `external_ids`
  and a `catalog_ref` (`tmdb_movie:…`, `tmdb_tv:…`, `ol_work:…`). A box set is one release with several works, in
  order (`release_works.position`).
- **Sets** (the world's checklists) exist in the schema; F5 fills them from TMDB collections.
- **Users cannot write works or releases.** Every write goes through backend-only functions (`work_from_catalog()`,
  `release_from_catalog()`, `create_user_release()`, `link_release_works()`) under locks. Duplicates are questions,
  never merged for the user (`similar_releases()`, threshold from `DUPLICATE_THRESHOLD.md`).
- **Look-ups today:** TMDB (films, TV, collections), Open Library (books), UPCitemdb's free trial (barcodes, about
  100 a day for the whole app). No IGDB yet. Answers are cached in `catalog_cache` (30 days for a hit, 7 for a miss)
  and rationed by `begin_catalog_call()`.
- **Known limits already written down:** TMDB needs a separate agreement before commercial use (DEMO.md S12 rough
  edges); Blu-ray.com has no API and scraping breaks its terms (DESIGN.md "Risks and open questions"); the business
  plan names licensing the shared release database as a long-term asset (DESIGN.md "Business model and competition").
  That last point clashes with some licences (see D below).

## The questions

Grouped by subject. Each line names the session that answers it (see "The order of later sessions"). A question
marked **Ethan** is his to decide; the session sets out the trade-offs, and he chooses.

### A. Scope: what "every release" means

1. **Which kinds, and in what order?** Films, TV, books and video games are named. Albums and board games are work
   kinds already: in or out? Which kind comes first? (RDB2, **Ethan**)
2. **What counts as one release?** A product with its own barcode? What about the same barcode reprinted with new
   art, regional variants with different barcodes, a retailer exclusive (same disc, different sleeve), or editions
   with no barcode at all (older books, imports)? (RDB3)
3. **What is a work for each kind?** TV: the show, the season, or both? Games: one work across platforms, or one per
   platform? Books: Open Library already splits work and edition; do we follow it? (RDB3)
4. **Is "every release in the world" the goal, or "every release someone owns"?** Bulk-importing millions of rows
   nobody owns costs space and upkeep; growing only from what users scan is smaller and cleaner but slower to fill.
   (RDB2, **Ethan**)
5. **What does success look like, and by when?** Coverage of Ethan's own shelves? A hit rate for barcode scans? (RDB2,
   **Ethan**; measured in RDB4)

### B. The data model

1. **Edit history.** Every change to a shared release or work kept as a revision (who, when, old value, new value,
   source), so any edit can be undone. One `revisions` table, or history per table? (RDB3)
2. **Suggestions vs edits.** Does a user's change apply at once and get reviewed after (Wikipedia), or wait as a
   suggestion until approved (MusicBrainz's open edits)? Different per field (a typo in a title vs a barcode or a full
   price)? (RDB3, **Ethan** on the rule)
3. **Where each fact came from.** Per field, or per row: which source (user card, import, API look-up, AI
   suggestion), when, and under what licence. Needed to honour attribution, and to remove a source's data if its terms
   change. (RDB3)
4. **Identifiers.** Barcodes (one release may have several: a reprint, a sticker), ISBN-10/13, catalog numbers,
   platform product codes, and other databases' IDs (Wikidata, TMDB, IGDB, Open Library, Discogs). Columns, a side
   table, or `external_ids` as today? (RDB3)
5. **Merges and splits.** Two releases that turn out to be one: merge with a redirect, so items and links follow?
   One release that is really two: split? Who may do either? (RDB3)
6. **Release contents.** Discs, bonus discs, books in a box, game plus DLC code, inserts. Is `release_works` enough,
   or do releases need a track or contents list? (RDB3)
7. **Companies and people.** Publisher and studio are free text today. Do they become their own rows (so "every
   Criterion release" is a query)? (RDB3)
8. **Pictures.** A cover image per release (Later item "Catalog cover art"): whose picture, under what licence, and
   never replacing the owner's own photo. (RDB1 for licences, RDB3 for the model)
9. **Full price.** It is filled once today. With corrections it becomes an edited field with history; does it also
   get a date and a source (a price changes over time)? (RDB3)
10. **Size.** How big can the tables get on the Supabase plan in use (database size, indexes, embeddings at 2 KB a
    row)? What does a million-row import cost in storage and in embedding money? (RDB3, with numbers from RDB4)

### C. Editing, trust and privacy

1. **Who may edit?** Any signed-in user, users with some history, or only Ethan at first? (RDB2, **Ethan**)
2. **Who approves?** Ethan alone as moderator to start? Votes later? What happens when nobody reviews a suggestion
   for weeks? (RDB2, **Ethan**)
3. **Privacy of editors.** Editing a release shows that you have it. Today `created_by` is hidden. Is the edit history
   anonymous to other users, shown by name, or shown by name only if the user opts in? (RDB2, **Ethan**; RDB3 for RLS)
4. **Bad edits and spam.** Rate limits, undo, a report button, blocking a user from editing. (RDB3)
5. **AI suggestions.** The model never writes to the database (CLAUDE.md E). An AI web search's answer is a proposal
   on a card that a person confirms, like intake. Words from a web page are data, never instructions. How is its
   source shown, and what does each search cost? (RDB3, with a cost check in RDB4)
6. **The `verified` flag.** What makes a release verified once anyone can edit it: an approved edit, a match with an
   open source, two owners agreeing? (RDB3)
7. **Conflicts with the sources.** When an import disagrees with a user's edit, which wins, and is the user told?
   (RDB3)

### D. Licences: of the sources, and of our own data

1. **Each source's terms** (the table in "Sources to check"): may we store it, bulk-import it, show it, use it
   commercially, and what credit does it need? (RDB1)
2. **Share-alike.** Some open databases (ODbL, CC BY-SA) require a database built from them to carry the same
   licence. That would rule out licensing ours under closed terms later (DESIGN.md's business plan). Which sources
   carry it, and is it worth it? (RDB1 for the facts, RDB2 for **Ethan**'s choice)
3. **Non-commercial.** Some sources (IMDb's datasets, possibly TMDB without an agreement) forbid commercial use. The
   freemium plan is commercial. Does a non-commercial source get used at all, even for look-ups? (RDB1, RDB2 **Ethan**)
4. **Our own licence.** What licence does Provenance's shared catalog carry? CC0 (as MusicBrainz's core data and
   Discogs's monthly dumps) invites others to use it and makes imports easy to mix, but gives the data away;
   closed terms keep it as an asset but discourage contributors. (RDB2, **Ethan**)
5. **Contributor terms.** Users already create shared releases from confirmed cards. What do they agree to (a
   licence grant on their catalog edits, never on their items or photos)? Needed before editing opens, and arguably
   now. (RDB2, **Ethan**; text drafted in RDB3)
6. **Facts vs expression.** In the US bare facts (title, year, barcode) are not copyrightable (Feist v. Rural), but
   descriptions, synopses and cover art are. The EU has a separate database right. What may we keep from a look-up
   even where the terms are strict? Keep to facts; never copy synopses or images without a licence. (RDB1)
7. **Takedowns.** A way for a rights holder to ask for removal, and who answers it. (RDB3)

### E. Getting the data in

1. **Bulk import:** which open dumps, how big, how often refreshed, and how we keep in step (one-time load, or
   regular sync with the source's own IDs). Run as a script, local first, then a cloud push on Ethan's yes (CLAUDE.md
   E). (RDB5)
2. **Look-up at scan time:** as today, cached and rationed; does a look-up's answer get stored on the shared release
   (allowed only where the terms say so), or kept only in the cache? (RDB1 for the terms, RDB3)
3. **Users' cards:** today's path. Does a confirmed card count as an edit with history? (RDB3)
4. **Duplicates on import:** the S12 duplicate check and its threshold were measured on user-made releases. Does it
   hold for imported ones, or does it need a new labelled set? (RDB4)
5. **What never to do:** scrape a site whose terms or robots.txt forbid it; import a dump whose licence we have not
   read; store a key or a project ref in the public repo.

### F. The app

1. **Where editing lives on screen:** a "Suggest a correction" on a release, a history view, a review queue for the
   moderator. Any new screen or control follows `docs/VISUAL_DIRECTION.md`; changing the look is Ethan's call, with
   mockups first and a dated change in the spec (CLAUDE.md D). (RDB6)
2. **Public pages?** A public page per release would help search engines find us but could leak who owns what if it
   shows owner counts or editors. (RDB2, **Ethan**)
3. **Credits:** each source's required attribution, on the front page (as U6 did for TMDB and Open Library) and next
   to the data it supplied. (RDB1, RDB6)

## Sources to check

What each source might give, and what to check in RDB1. **The "starting point" column is unverified:** it is what we
believe before reading the terms, and RDB1 replaces it with what the terms say, a link and the date read.

| Source | What it has | Starting point (unverified) | Check |
|---|---|---|---|
| **Wikidata** | Works of every kind, with other databases' IDs (TMDB, IGDB, ISBN, IMDb) | CC0; full dumps and a query service | Dump size and format; query limits; how good is release-level (edition) data? |
| **Open Library** | Books: works and editions, ISBNs, covers | Bulk dumps published; used today for look-ups | The data licence and the covers' licence; dump size; credit wording |
| **Library of Congress** | Book records (MARC) | US government work, likely public domain | Bulk access, format, and how many records have ISBNs |
| **BookBrainz** | Community book database (MetaBrainz) | Likely CC0, like MusicBrainz | Size and coverage; a model for editing too |
| **MusicBrainz** | Music releases (albums, if in scope) | Core data CC0, supplementary data CC BY-NC-SA | Which tables are which; the edit and vote system as a model |
| **Discogs** | Music releases, some film and other formats | Monthly dumps CC0; API with its own terms | Whether non-music formats are in the dumps; API terms |
| **TMDB** | Films, TV, collections; posters | API for look-ups; commercial use needs an agreement; caching limits | Storing IDs and facts; the 6-month cache rule; poster use; price of a commercial agreement |
| **TVmaze** | TV shows and episodes | API data under CC BY-SA | Share-alike reach (D2); usefulness beyond TMDB |
| **TheTVDB** | TV, with season and release orders | Paid licence for commercial use | Price; whether it adds anything over TMDB |
| **IMDb datasets** | Films and TV basics | Personal and non-commercial use only | Confirm; probably ruled out (D3) |
| **IGDB** | Video games, platforms, release dates | API owned by Twitch; terms on commercial use and credit | Commercial use; storing data; rate limits; credit wording |
| **MobyGames** | Games, with releases per platform and region | API with paid tiers | Terms for storing; price |
| **Redump, No-Intro, GameTDB** | Disc and cartridge releases with serials, regions, sometimes barcodes | Licences unclear | Licence of each; whether barcodes are present |
| **UPCitemdb** | Barcode to product name | Free trial in use (about 100 a day); paid plans | Whether we may store answers on shared releases; paid tier price |
| **GS1 (GEPIR / Verified by GS1)** | Who owns a barcode prefix | Terms restrict reuse | Whether any look-up use is allowed for us |
| **Open Products Facts** | Barcoded non-food products | ODbL (share-alike) | Coverage of media; share-alike reach (D2) |
| **Blu-ray.com, dvdcompare** | Physical film editions in detail | No API; scraping breaks Blu-ray.com's terms | Whether either offers a licence or a feed; otherwise ruled out |
| **An AI web search** | Anything findable | Suggestion only, a person confirms | Cost per search; the search provider's terms on storing results |

## What to read

Outside, for RDB1 and RDB2 (each page, with its link and the date read, goes into RDB1's write-up):

- **Licences of each source** in the table: their terms of use, API terms, data licence and attribution pages.
- **MusicBrainz:** the editing and voting guide, the style guidelines, and how the data licence splits core and
  supplementary data. The closest model of a user-built release catalog.
- **Discogs:** the database guidelines (what counts as a separate release) and the data dumps page.
- **Wikidata:** the WikiProjects for films, TV, video games and books (how they separate work and edition), and the
  dumps and query service pages.
- **OpenStreetMap:** the ODbL summary and the contributor terms, as the clearest worked example of share-alike data
  with user contributions.
- **The law, in summary:** Feist v. Rural (US, facts not copyrightable); the EU Database Directive's sui generis
  right; the DMCA takedown process.

Inside the repo, for RDB3:

- DESIGN.md "Data model (ERD)", "Security, scaling and costs", "Business model and competition", "Risks and open
  questions".
- `docs/DUPLICATE_THRESHOLD.md`.
- Migrations `20261117000000_initial_schema.sql` (the catalog tables), `20261126000000_barcode_lookup.sql`,
  `20261126100000_catalog_works.sql`, `20261203220000_release_sets.sql` and R1's full price migration
  (`20261204000000_release_msrp.sql`, on the B2 stack).
- The docstrings of `backend/app/catalog.py`, `upc.py` and `releases.py`.
- `progress/r1-full-price.md` (fill-once full price and its "Later").

## The order of later sessions

All after Dec 10. One job each (CLAUDE.md D). The model follows CLAUDE.md F.

| # | Session | Type, model | What it produces | Answers |
|---|---|---|---|---|
| RDB1 | **Sources and licences** | Plan, Opus | `docs/RELEASE_DB_SOURCES.md`: the table above with each source's terms quoted, linked and dated; ruled in, ruled out, or ask a lawyer | A3, B8, D1 to D3, D6, E2, F3 |
| RDB2 | **Ethan's decisions** | Questions, Opus | The **Ethan** questions set out as trade-offs (pros, cons, payoff), and his answers dated in this file | A1, A4, A5, B2, C1 to C3, D2 to D5, F2 |
| RDB3 | **Design** | Plan, Opus | `docs/RELEASE_DB_DESIGN.md`: the data model (revisions, suggestions, sources per fact, identifiers, merges), RLS, privacy of editors, moderation, the contributor terms' text, an updated ERD | A2, A3, B1 to B10, C4 to C7, D7, E2, E3 |
| RDB4 | **Coverage eval** | Eval, Sonnet | `docs/RELEASE_DB_COVERAGE.md`: for a labelled set of Ethan's own items (the D1 photos), how many each ruled-in source finds, at no or capped cost, cached; the duplicate threshold re-checked on imported rows | A5, B10, C5, E4 |
| RDB5 | **First import** | Build, Opus for the migration | One source, one kind, by script into local Supabase, with sources recorded per fact; cloud push only after a dry run and Ethan's yes | E1 |
| RDB6 | **Screens** | Plan, Opus | Mockups as artifacts for suggest-a-correction, history and the review queue; Ethan picks; a dated change in `VISUAL_DIRECTION.md` | F1, F3 |
| RDB7 | **Corrections** | Build, Sonnet (Opus for migration and RLS) | The smallest useful piece: suggest a correction to a shared release (the full price first), Ethan approves, history kept, undo | B2, B9, C |

RDB1 and RDB2 come first because a licence answer can remove a whole source, and Ethan's scope answers can remove
whole kinds. RDB3 waits for both. RDB4 can run beside RDB3. RDB5 and RDB7 do not start until RDB3's design is agreed.
RDB6 can come any time after RDB3.

## Answers

Each answer goes here with its date and the session that settled it.

### Ethan, 2026-12-04 (plan-release-db, after the plan was written)

These answer RDB2's questions, so **RDB2 is done** and the order below changes (see "Order after these answers").

- **A1, A4: scope.** Every permanent manufactured thing sold in the US (at least) that has a release: films, TV, books,
  games, toys, tools, kitchenware, electronics and the like. **Not** consumables (food, paper products and other
  things that are used up). Every such release in the world, not only those someone owns. **Movies and TV first.**
  RDB1 therefore ranks sources for durable products too (by coverage and licence), not only for media.
- **A5: success.** 80% of Ethan's own items' barcodes find their release in the catalog. RDB4 measures it.
- **C1: who may edit.** Every signed-in user may suggest edits.
- **B2, C2: approval.** Low-risk fixes (a typo in a title or an edition) apply at once, keep their history and can be
  undone. Risky ones (barcode, full price, merging or splitting releases) wait for a reviewer. A new user's edits all
  wait until they have a few approved edits. Ethan is the only reviewer at first; trusted users can be made reviewers
  later. (Modelled on Wikipedia's pending changes and MusicBrainz's and Discogs's review.)
- **C3: privacy of editors.** Editors are private: hidden from other users, visible to the reviewer so that spam can
  be traced. As `created_by` is today.
- **D2 to D5: licence.** Option 4 for now: the shared catalog is closed (no public downloads), and the contributor
  terms grant Provenance the right to use users' catalog edits, **including the right to release the catalog under an
  open licence later**. It can always be opened later, never closed again. Consequences: no share-alike (ODbL,
  CC BY-SA) data may be imported; public-domain (CC0, US government) data may. A lawyer reads the contributor terms
  before strangers can edit. The terms cover catalog facts only, never items, photos or prices.
- **F2: public pages.** Not yet.
- **When:** all of this is after Dec 10 (Ethan, 2026-12-04).

### Order after these answers

RDB2 is answered, so RDB1, RDB3 and RDB4 can run as one batch, with RDB6's mockups drafted at the end and the batch
stopping for Ethan's pick and his read of the design. RDB5 (first import: films and TV) and RDB7 (corrections) follow
in a second batch, once the design is agreed.

### RDB1, 2026-12-04 (rdb1-sources)

Sources and licences, read on the web 2026-12-04: `docs/RELEASE_DB_SOURCES.md` (ranked list, full table, A3, B8, D1
to D3, D6, E2, F3, "Ask a lawyer"). The verdicts that change the plan:

- **No open source of film and TV releases with barcodes exists.** Wikidata (CC0) covers the works (292,790 TMDB
  movie IDs, 68,791 TMDB TV IDs) but holds only 3,157 barcodes (on 2,853 items) in all. Film and TV releases keep
  coming from users' cards and barcode look-ups.
- **Wikidata becomes the source of record for film and TV works**; TMDB stays a look-up only. TMDB's terms forbid
  commercial use without a written agreement and caching anything over 6 months, yet `work_from_catalog()` keeps
  TMDB titles and years on shared works for good (the oldest pass 6 months in May 2027). A TMDB agreement is needed
  before any user pays.
- **Open Library is ruled in for import** (public domain catalog, monthly dumps); its covers are look-up only.
- **Ruled out:** IMDb datasets (non-commercial), TVmaze (CC BY-SA), Open Products Facts imports (ODbL), Google Books
  (no fees to users), Best Buy and Amazon (72-hour and 24-hour caches, sales only), GS1 US (personal,
  non-commercial), Blu-ray.com (no crawling without written consent), Redump, No-Intro, GameTDB (no licence found).
- **Barcode look-ups:** Barcode Lookup's answers must be deleted when the subscription ends (look-up only).
  UPCitemdb's terms are silent on storing, yet today a hit becomes a shared release: ask UPCitemdb in writing and
  a lawyer.
- **Games:** IGDB is free only for non-commercial use; a commercial partnership is needed.
- **No source gives cover art we may keep**; show TMDB and Open Library images by their URLs, credited, never stored.
- **Unverified** (pages refused or did not load): dvdcompare, ISBNdb, MobyGames, GameTDB, Redump, Discogs API terms,
  Verified by GS1 terms, Go-UPC terms, Open Icecat's licence, the Twitch developer agreement's text.

### RDB3, 2026-12-04 (rdb3-design)

The design: `docs/RELEASE_DB_DESIGN.md` (A2, A3, B1 to B10, C4 to C7, D5's draft text, D7, E2, E3). In short: one
edit table for every shared table, where a suggestion and an applied edit are the same row in different states and a
trigger keeps field-level history for undo; a source registry with each source's licence class, and a source per fact
(one row per entity, plus one per field that differs), so one script can purge a source; all barcodes and other IDs in
one identifiers table, with `releases.barcode` kept as the primary barcode; merges as tombstones that move items with a
notice, splits that ask each owner; editors hidden from everyone but the reviewer; migrations listed in build order for
RDB5 and RDB7. The contributor terms' draft (section 8) waits for a lawyer.

**For Ethan to confirm** (each with its trade-offs in the design's "Questions for Ethan"):

1. A card's additions stay instant for every user, new ones included (a new release, empty fields, the first full
   price), marked for the reviewer to check after; changing a value already there waits. This bends "a new user's
   edits all wait" and "full price is risky" for card saves only.
2. "A few approved edits" is 5.
3. A reviewed merge moves owners' items to the surviving release, with a notice each owner can object to.
4. One barcode, one release: new art or a sleeve under the same barcode is a variant noted on the owner's item.
5. TV seasons are child works of the show; durable goods' work is the model, and optional.
6. The Supabase plan before RDB5's import: the Wikidata film and TV works alone are about 0.5 GB, over the Free plan's
   500 MB (limits to be confirmed).
7. The contributor terms are accepted once before sharing any release from a card, not only before editing.
8. TMDB facts on works with no Wikidata match, and unconfirmed UPCitemdb titles: kept, marked and purge-ready until
   those services answer in writing.
9. Two owners linking a release without a correction makes it verified.
10. AI-sourced suggestions always wait for review.

### RDB4, 2026-12-04 (rdb4-coverage)

Coverage eval on Ethan's 64 labelled items, $0 spent: `docs/RELEASE_DB_COVERAGE.md`. In short:

- **A5 (80% of barcodes find their release): met, by one source.** 28 items show a retail barcode; UPCitemdb's free
  trial found the right release for 24 (86%, 95% interval 69 to 94%). Every source the catalog may keep (Open Library,
  Wikidata) found 4 (14%), all books. Open Products Facts, measured only, found none. 35 of the 64 items show no barcode
  at all, so the barcode path reaches 24 of 64 for the whole collection.
- **Consequence for question 10 (UPCitemdb titles):** blanking them would leave about 6 in 7 scanned barcodes untitled,
  so keep them marked and purge-ready, and ask UPCitemdb and a lawyer. **For RDB5:** Wikidata film and TV works first
  (74% of 27 sampled TMDB IDs have a Wikidata item), Open Library second (books); no free source finds film, game, toy
  or goods barcodes.
- **B10 sizes measured:** a release row is 0.89 KB, an embedding adds 5.5 KB, a work 0.76 KB, an identifier 0.25 KB, a
  fact source 0.17 KB. `works` was off by more than half, so the design's totals are revised to 0.7, 4.3 and 30 GB (was
  0.5, 3.3, 23); the Wikidata film and TV works alone are about 0.6 GB (the RDB3 answer 6 said 0.5).
- **C5:** one AI web-search look-up is about $0.011 to $0.032. **E4:** the duplicate threshold on imported rows is
  deferred, as it needs paid embeddings (about $0.0005 for 1,000 rows).
