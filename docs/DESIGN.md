Status: Current.

# Provenance — Initial Design & Build Plan

Nov 16, 2026

## Summary

Provenance is a web app for cataloging the specific things you own, down to the exact edition and release, with AI photo intake doing most of the typing. You photograph an item, and the app proposes a card (what it is, which edition, format, condition, details worth keeping) for you to confirm or fix.

- **The problem:** I can't remember which books of a series, which games or which physical movies I already own, and "I own A New Hope" isn't enough. I want to know it's the 4K steelbook, opened and like new, bought on Prime Day 2021.
- **What makes it different:** it tracks **releases, not titles**, and works for anything: a GameCube controller, a LEGO set, a framed print, a wedding-gift air fryer. Unique items (a painting, a family photo) are first-class.
- **Who it's for:** collectors ("what am I missing from this series?") and anyone who wants a home inventory with photos and receipts for insurance.
- **Business angle:** users build a shared database of releases the way Discogs did for music. The first person to scan a barcode creates the release; everyone after gets it instantly. Later revenue: affiliate links on the wishlist, and a premium insurance-inventory export.

## Requirements check

The project meets all three core requirements: it reads and writes data (Postgres, photo storage, catalog APIs), uses AI in the product and to build it, and is scoped for 30 to 40 hours. Canvas deadlines are 06:59 UTC, which is 11:59 pm Mountain the night before.

| Deliverable | Due (11:59 pm MT) | What it needs | Where it comes from |
| --- | --- | --- | --- |
| Final Project Log | Nov 17, 2026 | Markdown log in GitHub (date, what, hours), pushed every session | Starts with the two feasibility tests |
| Presentation signup | Nov 17, 2026 | Pick a slot |  |
| Project Initial Design | Nov 19, 2026 | Markdown in a public GitHub repo: summary (words and pictures), initial ERD, rough system diagram, daily goals to end of class, optional UX sketches | This doc, exported to Markdown |
| Final Project Pitch | Nov 19, 2026 | In class and in the class channel | Summary + feasibility numbers |
| System Design Interview | Nov 19, 2026 | Technology choices, security boundaries, scaling, costs; self-rating 1 to 3 after | System design + Security, scaling and costs sections |
| Collaboration and Reviews | Dec 10, 2026 | 3 hours of collaboration with classmates | Build plan, week 3 |
| Final report | Week of Dec 7 (confirm on Canvas) | Summary, diagrams, demo, 3+ learnings, AI integration, failover, scaling, performance, auth, concurrency, class channel post, share yes or no | Build plan, final days |

## Feasibility evidence

AI photo intake works: on 26 photos of things I own, GPT-6 Luna named the right item every time, and 85% of its cards needed at most one edit, at $0.27 per 1,000 photos. I wrote the answer key; a Sol model judged each card against it.

| Setup | Right item (exact or close) | Exact edition | As is or 1 edit | Cost per 1,000 photos | Median time |
| --- | --- | --- | --- | --- | --- |
| **Luna, 768 px** | **100%** | 42% | **85%** | **$0.27** | 4.3 s |
| Luna, 2048 px | 100% | 46% | 73% | $0.52 | 4.4 s |
| Sol, 768 px | 96% | 38% | 81% | $4.89 | 3.2 s |
| Sol, 2048 px | 92% | 42% | 73% | $9.53 | 3.0 s |

With 26 photos, each percentage is roughly plus or minus 15 points; the differences between setups are within that. What the test changed in the design:

- **Model:** Luna, not Sol. Sol was 18 times the cost and twice confidently wrong (a popcorn tin as a "wastebasket").
- **Releases, not titles:** recognizing the item is solved; the exact edition (steelbook, Deluxe XL, 4K) was right only 42 to 46% of the time. That gap is why the data model separates works from releases, and why intake reads barcodes.
- **The follow-up question is a feature:** for about 8 of the 12 one-edit cards, the model's single question asked for exactly the missing detail ("Blu-ray or DVD?"). The confirmation card shows it as a one-tap question.
- **New releases need catalogs:** items newer than the model's training (the Ocarina of Time Switch 2 remake) are found by barcode or catalog lookup, not by a bigger model.
- **The model proposes, code decides:** catalog searches failed when the model wrote the search text ("Princess Mononoke (1997)"). The model returns a clean title, year and kind; code searches with fallbacks.
- **My answers became columns:** nearly every item had a condition grade, a source (eBay, a wedding gift from a named person) and an approximate date, so those are real fields, not notes.

### Group photos: one photo of many items (Nov 23 to 24)

I also tested photos that show many items at once: 15 shelves and displays (books, manga, Blu-rays, games, amiibo, cards). The model lists every distinct item it can identify, and I judged each listed item by hand (right, close, wrong or duplicate) and counted how many entries a perfect list would have. Setups were labelled A to E while I judged, so I didn't pick by model name. I finished 4 photos, all movie, game and mixed shelves, about 60 listed items per setup.

| Setup | Right or close | Strictly right | Found of what's there | Made-up items | Cost per photo |
| --- | --- | --- | --- | --- | --- |
| Luna, whole photo, 1024 px | 87% | 50% | 66% | 13% | $0.001 |
| Luna, whole photo, 2048 px | 88% | 55% | 84% | 12% | $0.001 |
| Luna, 4 overlapping tiles | 86% | 49% | 89% | 14% | $0.005 |
| **Sol, whole photo, 2048 px** | **100%** | 79% | **92%** | **0%** | $0.027 |
| Sol, 4 overlapping tiles | 98% | **81%** | 92% | 2% | $0.092 |

With 4 photos, differences of a few points are noise; the gap between Sol (0 to 2% made-up) and Luna (12 to 14%) is large enough to trust. What it changed in the design:

- **Group photos use Sol, whole photo, about 2048 px, one call.** Sol invented nothing on movies, games and mixed shelves, where Luna invented about one item in eight. At about 3 cents a photo that is affordable, because one photo yields 15 to 20 items. Single-item intake stays on Luna.
- **No tiling.** Cutting each photo into 4 overlapping, higher-resolution tiles and merging the lists cost 3 to 4 times more and took about 2.5 minutes a photo, and it didn't help: Sol found the same 92%, and Luna found more (84% to 89%) but was no more accurate. The limit is what a photo can show, not pixels, so there is no tile fan-out job to build.
- **What the models miss is the same as for single items:** sealed vs opened (all of them struggled), the exact edition or product (the Final Fantasy Pixel Remaster set, a Star Fox game), the volume numbers in a run (Trigun vols 1 and 3 read as 1 and 2), and small or odd things (a cologne bottle, popcorn tins read as paper cups). Group results go on a confirmation grid with the one-tap follow-up question for those details; they are not saved automatically.
- **Not yet tested:** plain book shelves, where a quick check of two shelves looked good. The other 11 photos are not judged.

An earlier test of a different idea (Spoiler Shield) is in the same repo; it is not part of this project.

## Data model (ERD)

The model separates three levels: a **work** (A New Hope), a **release** of it (the 4K steelbook with barcode 0786936…) and my **item** (my copy, opened, bought in 2021). Items are private; works and releases are shared by everyone.

![ERD: shared catalog (sets, works, releases, categories, catalog_cache) and private RLS tables (items, photos, intake_jobs, occasions, people, collections, wishlist)](images/erd.png)

<details>
<summary>Full ERD as text (Mermaid, includes every column)</summary>

```mermaid
erDiagram
    CATEGORIES ||--o{ CATEGORIES : "parent_id"
    CATEGORIES ||--o{ ITEMS : "category_id"
    WORKS ||--o{ RELEASE_WORKS : "contains"
    RELEASES ||--o{ RELEASE_WORKS : "lists"
    RELEASES |o--o{ ITEMS : "release_id"
    ITEMS |o--o{ ITEMS : "parent_item_id"
    ITEMS ||--o{ PHOTOS : "has"
    ITEMS }o--o{ COLLECTIONS : "collection_items"
    COLLECTIONS |o--o{ COLLECTIONS : "parent_id (S14a)"
    OCCASIONS |o--o{ ITEMS : "occasion_id"
    PEOPLE ||--o{ ITEM_GIVERS : "gave, one row each (G1)"
    ITEMS ||--o{ ITEM_GIVERS : "given by"
    PEOPLE_GROUPS ||--o{ PEOPLE_GROUP_MEMBERS : "who is in it now (G1)"
    PEOPLE ||--o{ PEOPLE_GROUP_MEMBERS : "in"
    PEOPLE_GROUPS |o--o{ ITEM_GIVERS : "via, kept when it changes"
    SETS ||--o{ SET_MEMBERS : "has"
    WORKS |o--o{ SET_MEMBERS : "member of (none: a named piece)"
    SETS ||--o{ USER_SETS : "on my Sets tab (S15a)"
    USER_SETS ||--o{ SET_PIECE_ITEMS : "pieces I filled by hand"
    ITEMS ||--o{ SET_PIECE_ITEMS : "fills"
    ITEMS ||--o{ INTAKE_JOBS : "created from"
    RELEASES |o--o{ INTAKE_JOBS : "found by barcode (P2)"

    CATEGORIES {
        uuid id PK
        uuid parent_id FK
        string name
        string description "what belongs here; searched by the picker"
        json field_template
    }
    WORKS {
        uuid id PK
        string title
        int year
        string kind
    }
    RELEASES {
        uuid id PK
        string barcode UK
        string edition
        string format
        bool verified
        uuid created_by
        decimal msrp "full price, a catalog fact; filled once (R1)"
        string msrp_currency "ISO 4217, with msrp or neither (R1)"
    }
    RELEASE_WORKS {
        uuid release_id FK
        uuid work_id FK
        int position "1, 2, 3... unique per release (F5)"
    }
    ITEMS {
        uuid id PK
        uuid owner_id "RLS: owner only"
        uuid category_id FK
        uuid release_id FK "null for unique things"
        uuid parent_item_id FK "containment"
        uuid occasion_id FK
        decimal price_paid "private: what I paid"
        bool thank_you_needed "null follows the occasion (CK2)"
        string franchise "every item; indexed"
        string brand "every item; indexed"
        string signed_by
        json attributes
        date acquired_on
        int version "optimistic locking"
    }
    PHOTOS {
        uuid id PK
        uuid item_id FK
        string storage_path
    }
    COLLECTIONS {
        uuid id PK
        uuid owner_id "RLS: owner only"
        uuid parent_id FK "same owner; at most two deep (S14a)"
        string name
        string share_token "null = not shared"
        string cover_path "an uploaded cover in the owner's covers folder, null = none (CK3)"
        timestamp updated_at "recently changed, touched up the tree (S14a)"
    }
    OCCASIONS {
        uuid id PK
        string name
        string kind "graduation and shower added (CK2)"
        date occasion_date
        bool thank_yous "on when made for weddings, showers, graduations (CK2)"
    }
    PEOPLE {
        uuid id PK
        string name
    }
    PEOPLE_GROUPS {
        uuid id PK
        uuid owner_id "RLS: owner only (G1)"
        string name "1 to 60, unique per owner, any case"
    }
    PEOPLE_GROUP_MEMBERS {
        uuid group_id FK
        uuid person_id FK "same owner"
        int position "0 to 29: up to 30 people"
    }
    ITEM_GIVERS {
        uuid item_id FK
        uuid person_id FK "same owner; one row per person per item"
        uuid via_group_id FK "the group it came with; null on its own or after the group is deleted"
        int position
        bool thank_you_sent "per person (G1; was on items)"
        date thank_you_sent_on "set and cleared with thank_you_sent"
    }
    SETS {
        uuid id PK
        uuid owner_id "null: a catalog set (everyone reads, server writes); set: private, owner-only (S15a)"
        string name
        string source "tmdb_collection, with external_id; unique together (S15a)"
        string external_id
        uuid created_by "backend only"
    }
    SET_MEMBERS {
        uuid id PK "S15a"
        uuid set_id FK
        uuid work_id FK "null for a named piece; a catalog set's pieces need one"
        string name "a piece's own name (a made set's pieces)"
        int position "1, 2, 3... unique per set"
    }
    USER_SETS {
        uuid owner_id "RLS: owner only"
        uuid set_id FK
        timestamp added_at
    }
    SET_PIECE_ITEMS {
        uuid owner_id "RLS: owner only"
        uuid set_id FK "with owner_id: on my tab"
        int position FK "with set_id: the piece"
        uuid item_id FK "with owner_id: my own item"
    }
    INTAKE_JOBS {
        uuid id PK
        uuid owner_id
        string status
        string barcode "a scan miss, or read off the photos (P2)"
        string barcode_source "photo or scan_miss (P2)"
        string barcode_lookup "found, not_found, unavailable: the worker's lookup (P2)"
        uuid barcode_release_id FK "the release a photo's barcode found (P2)"
        int photo_count "photos sent to the AI (P1)"
    }
    CATALOG_CACHE {
        string key PK
        json response
        timestamp expires_at
    }
```

</details>

ERD note: the picture above predates the category redesign (Nov 25); the text version is current. It adds `categories.description` and the `items` columns `franchise`, `brand` and `signed_by`. S10 (Nov 26) adds `items.intake_job_id` (a group photo yields many items, so the link is on the item), lets `items.sealed` be null ("not recorded", because the models often can't tell), and adds a `discarded` job status; each item from a group photo gets its own copy of the photo file.

P2 (Dec 3) adds `intake_jobs.barcode_source` (`photo`: read off the job's photos on the device; `scan_miss`: the scan page found nothing, so it is never looked up again) and what the worker's lookup of a photo's code found (`barcode_lookup`, `barcode_release_id`). The hit is only offered on the card; the item links the release when the owner saves. `intake_limits_today()` gives the owner their own photo and barcode-lookup counts for the day.

R1 (Dec 3) puts the full price (MSRP) on the shared release: `releases.msrp` (more than 0, at most 1,000,000; R1 review) and
`msrp_currency` (ISO 4217, both or neither). It is a fact about the product, so every signed-in user reads it like the
other release facts, and only the service-role `set_release_msrp(release, amount, currency)` writes it, filling it only
when it is empty (as `link_release_works()` keeps a release's films); `create_user_release(..., p_msrp,
p_msrp_currency)` takes it for a new release. What I paid (`items.price_paid`), who gave it and the occasion stay on
my private item.

S14a (Dec 4) nests collections: `collections.parent_id` (a same-owner key; deleting a collection deletes the ones
inside it, never the things) and a trigger that refuses a third level (Anime and manga › Manga › Trigun is the deepest)
and a loop, on insert and on a move that carries a subtree, under a per-owner advisory lock. `collection_items.cover_rank`
(1 to 3, unique per collection) held the chosen cover photos (moved to `collection_covers` in CK1, below). `collection_summaries()` (security invoker) gives every
collection's Collections inside, Things and Sets counted over every level below, and its three mosaic photos.
`get_shared_collection(token)` now returns the shared collection and the ones inside it, catalog-safe fields only, for
anon; `shared_collection_photos(token)` gives the main photos' paths of exactly those things to the service role, which
signs them for ten minutes. After the review (`20261204130000_collections_review_fixes.sql`), every change to a
collection's place or contents takes the owner's lock before any row: moves go through `move_collection()` (the column
privilege to update `parent_id` directly is gone), deletes through `delete_collection()`, and things in and out through
`add_collection_items()` and `remove_collection_items()`; deleting one inside another touches the ones above it; and
`collection_things(id)` gives a collection's own things with their main photo paths in one call.

S14b (Dec 4) adds no columns. `people_summaries()` gives each person how many things they gave and how many still want a
thank-you; `occasion_things(id)` and `person_things(id)` give an occasion's or a person's things with their main photo
path, version, giver and occasion names, and `needs_thanks` (a giver, no thank-you, and not an inheritance), all security
invoker. `merge_occasions(keep, merged)` and `merge_people(keep, merged)` move every item of the merged row to the kept one
and delete the merged row in one transaction (the owner's advisory lock, then both rows `for no key update` in id order,
so an item save's foreign key check never deadlocks with it (S14b review); another owner's row is "not there", a
self-merge is refused); merging occasions also re-points the owner's intake jobs through `move_intake_occasion()`
(security definer, owner checked, and only inside a merge, since only the server writes jobs). Deleting an occasion or a
person keeps the things (the same-owner keys set the link to null).

CK2 (Dec 4) makes thank-yous opt-in. `occasions.thank_yous` ("Thank-yous for this occasion": a trigger turns it on
when made for the kinds wedding, shower and graduation, the last two new, and off for every other kind; existing rows
were set by kind); `items.thank_you_needed` (null follows the occasion, true or false is the item's own choice);
`items.thank_you_sent_on` (a trigger sets it to today when `thank_you_sent` becomes true without one and clears it when
false; a check keeps it only with the tick). The rule is one function, `needs_thank_you(giver, needed, occasion's
switch)`: a giver, and the item's choice, else the occasion's switch. `people_summaries()` and the page rows
(`grouping_things()`, `occasion_things()`, `person_things()`, now with `needs_thank_you`, `thank_you_needed` and
`thank_you_sent_on` in place of `needs_thanks`) use it. `mark_thank_yous(items, sent, on)` marks several sent or not in
one transaction: the owner's occasion and people advisory locks (the merges'), the items `for no key update` in id
order, each version checked; a stale one saves none and names them (PT409), another owner's is "not there" (PT404).
G1 moves the giver and the sent state to one row per giver and replaces the rule.

G1 (Dec 4) gives a thing several givers and adds groups that give. `item_givers` is one row per (item, person), with
`via_group_id` (the group it came with), `position` and that person's own `thank_you_sent` and `thank_you_sent_on`
(the date trigger moved with them); `people_groups` and `people_group_members` (up to 30 people) are who is in a group
now. A group gift is a row for each person in it at the time, so changing a group never changes past gifts, and
deleting it keeps them, as gifts from each person (`via_group_id` goes null). All three are owner-only by RLS with
same-owner composite keys. `items.giver_id`, `items.thank_you_sent` and `thank_you_sent_on` moved there (the data went
with them) and are gone. The rule is `needs_thank_you(needed, occasion's switch, sent)`, per (item, person). Writes are
`save_group(id, name, members)`, `delete_group(id)` and `delete_person(id)` (each bumping the versions of the things whose
givers change), `set_item_givers(item, version, givers)` (replaces them all, checked against the item's version and
bumping it, keeping each kept person's thank-you; a group pick's people are its members or who this gift had with it; an
empty group is refused), `save_item(item, version, values, givers)` (an item's own columns and its givers in one
transaction, for Add and Edit), `mark_thank_yous(rows, sent, on)` on [{item, person, version}] (one already sent keeps its
date), `merge_people` (moves the merged person's rows and places in groups, never dating a thank-you), and
`confirm_intake_job` (a card's `givers`), each under the owner's people lock first, then rows in id order. Reads:
`givers_of(item)`, `people_summaries()` (with `from_them` and `with_group`), `group_summaries()`, and the page rows
`grouping_things(occasion, person, group)` behind `occasion_things`, `person_things` and `group_things`, each thing with
its `givers`. No shared function reads the three tables.

AO (Dec 4) adds no columns: an `items (owner_id, release_id)` index; `owned_matches(release, barcode, work refs, name,
category, threshold, limit)` (security invoker, reads only) gives up to five of my items like a card's thing, each once at
its strongest match (the same release, the same barcode on an item without one through `attributes.barcode` or its
intake job, the same work in another release through `release_works`, a close name in the same category by pg_trgm),
never another user's; `works_i_own(work_ids)` gives the works any release of my items holds, for S15. The close-name
threshold is the caller's (`OWNED_NAME_THRESHOLD`, a placeholder until an Eval). After the review
(`20261204170000_already_own_it_review_fixes.sql`) a close name counts only for a card with no release and no film,
and `p_exclude_job` leaves out what the card's own intake job already saved.

S15a (Dec 4) makes sets private or catalog (Ethan, 2026-12-04): `sets.owner_id` null is a catalog set, read by every
signed-in user and written only by the service role; set, a private set only its owner reads or writes (RLS), and
`created_by` is hidden by column grants. `sets.source` and `external_id` (unique together) key a catalog set made from
a TMDB collection, so the same collection is one set however many people add it, even at once
(`catalog_set_from_collection()`, ON CONFLICT). `set_members` has its own key now, so a piece can be a `name` with no
work (a made set's pieces never become shared works); `position` is not null and unique per set; a catalog set's pieces
need a work; its RLS follows its set. `user_sets` is my Sets tab (a made set is on it from the start;
only a catalog set comes off it). `set_piece_items` fills a piece with one of my things by hand, with same-owner keys so
another user's items can never fill my pieces and the set must be on my tab. `set_progress()` (security invoker) gives
each set on my tab its total, have (a piece whose work `works_i_own()` finds, or a piece filled by hand, each once),
still need, done % (100 only when every piece is there) and three mosaic photos, in one query.
`find_catalog_sets()`, `create_private_set()` and `add_to_my_sets()` run as the user; `collection_summaries()` also
counts the sets a thing fills a piece of by hand.

CK1 (Dec 4, after Ethan's check of batch C; `20261204190000_check_fixes.sql`): a `tmdb_collection` catalog set's
pieces must be TMDB films (a work whose `catalog_ref` is `tmdb_movie:<id>`; `set_members_check()`), and
`repair_tmdb_collection_sets()` (service role) relinks the pieces of one made otherwise to the works with those films'
ids, read from the collection's cached facts, and drops the duplicates it unlinked. Covers move to
`collection_covers (owner_id, collection_id, item_id, rank 1 to 4)`, an item from the collection or any collection below
it, written only through `set_collection_covers()` (security definer, owner checked, under the per-owner lock);
`collection_items.cover_rank` is gone. `collection_inside(id)` lists every thing in a collection and below with the
collection it is in (the cover sheet). `collection_summaries()` gives four mosaic photos (the covers still inside first,
then the newest) and counts a set only when it is on the owner's Sets tab (`user_sets`; Ethan, 2026-12-04). Its review
(`20261204193000_check_fixes_review.sql`): a cover whose thing leaves the collection's subtree (taken out, moved, a
collection deleted) is deleted by statement triggers through `prune_collection_covers()`, and the TMDB-film rule is
checked only when a piece is made or its work changes.

CK3 (Dec 4; `20261204210000_collection_views.sql`, review `20261204213000_collection_views_review.sql`): `collections.cover_path` is one uploaded cover per collection,
cleaned like an item photo and kept at `<owner>/covers/<uuid>.jpg` in the private bucket (the bucket's own-folder
policies already cover it; a check ties the column to that folder and `unique` keeps a file to one collection). It is
set or cleared only through `set_collection_cover_photo()` (security definer, owner checked, under the per-owner
lock), which returns the old path for the backend to delete; while set it replaces the chosen things on the tile.
"Recently changed" ignores it (the touch trigger now fires only for name, description, share_token and parent_id).
`collection_summaries()` also returns `cover_path`. The shared link is laid out like a collection's page:
`shared_collection_tree(token, collection id)` replaces `get_shared_collection()` and returns, for anon, the tree under
the shared collection, each collection with its own things (name, category, release title, edition, format,
condition, sealed, and a rank for Newest and Oldest, never a date), and per collection whether it has a cover, its Sets count and its mosaic's four
things; an id outside the tree gives nothing, as a wrong token does. `shared_collection_photos(token)` and
`shared_collection_covers(token)` give the service role the paths of exactly those things and covers.
`delete_collection()` returns the cover paths of every collection it deletes, read under the lock, for the backend to
delete.

An item points to at most one release, and a release lists the works it contains, so a box set like the Lord of the Rings trilogy is one release with three works. F5 (Dec 3) makes that real: a TMDB collection on the card is one choice that links each film it keeps ticked, in order (`release_works.position`, unique per release, written by `link_release_works()` and `create_user_release(..., p_work_ids)` under the S12 lock). Unique things (the scarecrow, a family photo) have no release and live on their category's fields alone.

- **Categories** are a tree (`parent_id`) sorted by one axis, what the thing physically is: 19 built-in top-level categories and 79 children ([CATEGORY_REDESIGN.md](CATEGORY_REDESIGN.md)). Each has a `description` written like a docstring (what it holds, examples, and "not for" pointers to the right category), which the picker searches and the intake prompt will read. A `field_template` lists the fields for that kind of thing and children inherit them; a field may be tagged `"scope": "product"` (a fact about the release, not my copy) or carry `"show_if": {"key", "equals"}` (Albums: record size only when the format is Vinyl). The tree is defined once in `supabase/category_tree.json`, with shared fields such as `completeness` defined once and included by key, and `scripts/build_category_migration.py` generates the migration from it.
- **Franchise, brand and signed-by** are columns on `items`, not category fields: every item can have them and they are searched across categories, with indexes on `(owner_id, franchise)` and `(owner_id, brand)`. Platform stays a category field (Video Games). So "all my controllers" and "all my Nintendo things" are each still one query.
- **Containment** (`parent_item_id`), **category** and **collections** are three different relationships: what it's physically with, what it is, and how I group it. Collections are many-to-many, like playlists.
- **Sets** are checklists (every mainline Zelda game, every piece of a 230-piece tool kit); they power "what am I missing?". Ready-made ones are shared catalog sets; a set someone makes is private, its pieces names (S15a).
- Two ways to browse the same items: *what it is* (the category tree) and *how I got it* (**occasions**: Christmas 2025, Birthday 2022, Yard sale 11/13/24, Black Friday '23, our wedding). An occasion holds its date once and every item from it inherits it; items with no occasion keep their own `acquired_on`. The two combine: "kitchen things from the wedding".
- **People** record who gave what across every occasion ("everything Aunt Sue has given us"), and an occasion's thank-you switch (on from the start for weddings, showers and graduations) turns it into a
thank-you tracker, each thank-you dated (CK2).

Key queries:

- **Barcode scan:** `select * from releases where barcode = $1` on a unique index, so a known release costs no AI call.
- **What am I missing:** set members whose work has no item of mine (through `release_works`), one anti-join.
- **Do I already own it:** my items with the same release or barcode, or the same work through `release_works`, or a close name in the same category (`pg_trgm`), before a new item is saved.
- **Everything under Video Games:** a recursive CTE over `categories`, then items in those categories.
- **Thank-yous left:** `item_givers` rows not sent whose item's own choice, else its occasion's switch, says they need
  one (`needs_thank_you()`, CK2; one per person since G1).

## System design

A phone-first Vue app talks to one FastAPI backend, which owns every API key, the AI intake workers and the catalog lookups; Supabase provides Postgres, photo storage and sign-in. It is the same stack as my Continuity project, so setup is days, not weeks.

![Tech stack: phone browser (Vue 3) to FastAPI backend to Supabase; the backend alone calls OpenAI, UPC lookup, TMDB, Open Library and IGDB](images/tech-stack.png)

<details>
<summary>System diagram as text (Mermaid)</summary>

```mermaid
flowchart LR
    subgraph Browser["Browser (phone-first Vue 3 + Vite app)"]
        UI[Photo capture, confirmation cards, collection views]
        BC[Barcode reader]
    end

    subgraph Backend["FastAPI backend (owns all API keys)"]
        API[REST API: checks token on every request]
        W[Intake workers]
        CAT[Catalog service with fallbacks]
    end

    subgraph Supa["Supabase"]
        AUTH[Auth]
        PG[(Postgres: RLS, pgvector, pg_trgm, intake_jobs, catalog_cache)]
        STO[(Storage: private photo bucket)]
    end

    subgraph Ext["External APIs"]
        LUNA[OpenAI GPT-6 Luna]
        UPC[UPC lookup]
        TMDB[TMDB]
        OL[Open Library]
        IGDB[IGDB]
    end

    UI -->|sign in| AUTH
    UI -->|token + requests| API
    BC --> UI
    API --> PG
    API -->|resize, strip metadata, save| STO
    API -->|insert intake_jobs row| PG
    W -->|claim job: SKIP LOCKED| PG
    W -->|photos| LUNA
    LUNA -->|schema-checked card| W
    W --> CAT
    CAT --> UPC
    CAT --> TMDB
    CAT --> OL
    CAT --> IGDB
    CAT -->|cache responses| PG
    W -->|card for confirmation| PG
```

</details>

The browser signs in with Supabase Auth and sends its token to the API, which checks it on every request; the browser never calls OpenAI or a catalog directly.

| Layer | Choice | Why |
| --- | --- | --- |
| Frontend | Vue 3 + Vite, installable web app | Same as Continuity; the phone camera works through a file input, no app store needed |
| Backend | FastAPI (Python) | Reuses Continuity's patterns; Python has the image tools (Pillow, HEIC support) |
| Database | Supabase Postgres | RLS for the private/shared line, pgvector for duplicate releases, pg_trgm for search, a SKIP LOCKED job queue |
| Files and sign-in | Supabase Storage + Auth | Private bucket with signed URLs; one provider for both |
| AI | OpenAI GPT-6 Luna, low effort, for single items; GPT-6 Sol for group photos | Best accuracy per dollar for one item; for many items in one photo Sol invented nothing where Luna did (feasibility tests) |
| Catalogs | UPC lookup (releases), TMDB (films and shows), Open Library (books by ISBN), IGDB (games) | The barcode or ISBN identifies the release; the others name the work |

**Intake, step by step**

1. I photograph the item (front, and the barcode or back if it has one). The browser tries to read the barcode on the spot.
2. The API keeps the photo's date taken (to suggest an occasion), strips GPS and other metadata, saves one JPEG copy of at most 2048 px, and records an `intake_jobs` row.
3. **Known barcode:** the release is found by index and the card appears instantly, with no AI call.
4. **Otherwise:** a worker claims the job, sends the photos to Luna, and gets back a schema-checked card: category, name, edition, format, attributes, a clean title, year and kind, and one follow-up question.
5. The catalog service searches with that clean title (with fallbacks), links the work, and checks pgvector for a near-identical existing release.
6. I answer the follow-up question, fix anything, and confirm. That saves my item and, if no release existed, a new unverified shared release.

**Already own it? (before saving):** the card checks my own items before it saves, so I don't catalog the same thing twice by mistake. It is a question, never a block: a second copy or an upgrade is a real item.

- **What counts as a match, strongest first:** the same release (`release_id`), the same barcode on an item saved without a release, the same work in another release ("you have Spirited Away on DVD; this is the Blu-ray"), and for things with no release, a close name in the same category (`pg_trgm` on `items.name`, threshold picked from my own items the way S12 picked the release threshold).
- **Where:** the photo card and the barcode card (right after the scan, so it helps in a store too), each row of the group grid (a "You have this" mark; the row stays selected), and add by hand.
- **The choice:** "Save another copy" or "Open the one I have"; on an intake card, "Discard this photo" too. Nothing is merged or skipped for me.
- **Privacy:** only my own items, through RLS; other people's items are never compared or shown.
- **Two tabs at once:** the check is advisory, so two saves of the same thing in two tabs still make two items (each tab warns if the other saved first).

**Group photo (a shelf or display):** the same pipeline with one change at step 4. One job holds the whole photo at about 2048 px, and a single Sol call returns a list of every distinct item, each with a name, what the model read on it, its position in the photo and a confidence. The photo is not tiled or cropped. Each listed item becomes a card on one confirmation grid, so I confirm a shelf in one pass; steps 5 and 6 then run per card, with the follow-up question for sealed vs opened and the exact edition. Items the model says it can see but cannot identify show as "unidentified" so I can add them by hand.

## Security, scaling and costs

The main security boundary is between **private data** (my items, photos, prices, where things are) and **shared data** (works and releases everyone can read). Postgres row-level security enforces it, not the app code.

| Data | Who can read | Who can write | How it's enforced |
| --- | --- | --- | --- |
| Items, photos, collections, occasions, people, notes, price paid, location | Owner only | Owner only | RLS `owner_id = auth.uid()`; private storage bucket, signed URLs, paths prefixed by user id |
| Shared collection link | Anyone with the link | Owner | Random share token; shows only chosen fields, never price or location. A collection inside it opens by id only if it is in the token's tree (CK3); photos and uploaded covers are signed for ten minutes, only for what the share function returned |
| Works, releases, release_works | All signed-in users | API only; new releases start unverified | Service role on the backend; `created_by` kept for moderation |
| API keys (OpenAI, TMDB, UPC lookup) | Backend only |  | Server environment; the browser never sees them |

- **Photos are scrubbed on upload:** GPS and other metadata are stripped server-side before storage, as in the feasibility test; only the date taken is kept, to suggest an occasion.
- **AI output is a proposal:** the model never writes to the database. Its card is schema-validated, shown to me, and saved only when I confirm. Text printed on a photographed box is treated as data, not instructions.
- **Abuse and cost limits:** AI intake is rate-limited per user (for example 200 photos a day).

**Scaling and concurrency**

- **Bulk intake runs as a job queue in Postgres.** Uploading 50 photos creates 50 `intake_jobs` rows; workers claim them with `SELECT … FOR UPDATE SKIP LOCKED`, so two workers never process the same photo and no extra queue service is needed.
- **Duplicate releases:** two people scanning the same new barcode at once is resolved by a unique index on `barcode` plus `INSERT … ON CONFLICT`. Releases without a barcode get a pgvector similarity check ("this looks like an existing release; merge?").
- **Edits from two devices:** items carry a `version` column; an update with a stale version is rejected instead of silently overwriting (optimistic locking).
- **Fast lists at 1,000+ items:** indexes on `(owner_id, category_id)`, a GIN index on `attributes`, `pg_trgm` for name search, keyset pagination.
- **Catalog limits:** API responses are cached in a `catalog_cache` table with a TTL, so free tiers (UPC lookups are about 100 a day) last.
- **Failover:** if OpenAI or a catalog is down, manual entry still works and the job retries later. Managed Postgres backups, plus a CSV/JSON export so users own their data.

**Costs** (approximate, at 1,000 active users adding 50 items a month = 50,000 photos)

| Item | Monthly cost |
| --- | --- |
| AI intake (Luna, about $0.30 to $0.50 per 1,000 photos; barcode hits skip the AI) | about $15 to $25 |
| Photo storage (one 2048 px JPEG, about 500 KB per photo, about 25 GB a month) | included in Supabase Pro at first |
| Supabase Pro (database, auth, storage) | about $25 |
| Backend hosting (one small container) | about $5 to $10 |
| **For the class demo** | **free tiers + under $1 of AI** |

## Build plan and daily goals

The plan is 37.5 hours over 19 working days, plus about 3 hours already spent on the feasibility tests and this design, for roughly 40 in total. The core engine lands before Thanksgiving, and AI intake works end to end by Dec 3.

**Order from here (2026-12-02)** ([sister-app plan](sister-app/00-SYNTHESIS.md#schedule-to-dec-10-visual-first); the S-dates below are the original ones): **Dec 2–3** W1 + W2 (workflow docs), W3 (S13 fix list into parts), D1 coverage list; **Dec 3** V1 (concept mockups), V2 and V3 (the look locked: [VISUAL_DIRECTION](VISUAL_DIRECTION.md)); **Dec 4** T1, T2 (Tailwind and components); **Dec 4–5** F1 to F3 (S13 fixes, [plan](S13_FIXES_PLAN.md)), before D1's import; **Dec 4–5** P1 (several photos of one item, [plan](MULTI_PHOTO_PLAN.md); added 2026-12-03), then F5 (multi-film sets, moved up), both before D1's import; **Dec 5** T3, T4, D1 local import; **Dec 6** S14, built in the new design (D3 if time); **Dec 7** U1 (app frame), U3 (item page); **Dec 8** Already own it?, S15, S16 with D2 (cloud import); **Dec 9** S17, S18; **Dec 10** S19. **If a day slips, cut in this order:** U1, then U3, then T3 and T4 polish; never cut S14, S15, S16 or S17 to S19. **After Dec 10:** F4, U2, U4, U5, U6, D3 and D4 if not done, W4 (review catch-up).

*(The original doc has a phase timeline graphic here: 5 phases, Nov 16 to Dec 10. It doesn't export; the daily goals below carry the same plan.)*

**MVP:** items with photos, the category tree with inherited fields, AI photo intake with confirmation cards, barcode lookup, shared releases, collections, occasions with gift and thank-you tracking, and "what am I missing?" for sets. **Stretch, after class:** smart collections, the wishlist with retailer links, insurance export, IGDB if the Twitch account isn't set up, a native app.

**Week 1: design and core engine**

- [x] **S1: Tue Nov 17** (1.5 h): Project Log in the repo; presentation signup; photograph barcodes and backs of 8 items; create the repo and Supabase project
- [x] **S2: Wed Nov 18** (1.5 h): barcode test (UPC lookup on the 8 items); export this design to Markdown in the repo; book the system design interview
- [x] **S3: Thu Nov 19** (1.5 h): pitch in class and in the channel; system design interview; submit Initial Design
- [x] **S4: Fri Nov 20** (2 h): schema migration (all 14 tables), RLS policies, seed the category tree
- [x] **S5: Sat Nov 21** (2.5 h): FastAPI skeleton with Supabase auth (from Continuity); items API

**Week 2: core engine, then Thanksgiving**

- [x] **S6: Mon Nov 23** (2 h): photo upload: keep the date taken, strip GPS and other metadata, resize, private bucket, signed URLs
- [x] **S7: Tue Nov 24** (2.5 h): Vue screens: items grouped by category, item detail, add an item by hand
- [x] **Category review, before S8:** go through the category tree and each category's fields (add, rename, merge, move; fields to add or drop), now that they show in the app; apply the changes as a new migration, not an edit to the seed
- [x] **S8: Wed Nov 25** (1.5 h): category fields form; **milestone: core demo** (add, browse, edit, photos)
- [x] **S9: Sat Nov 28** (2.5 h): `intake_jobs` queue and worker (SKIP LOCKED); Luna prompt and schema from the feasibility test

**Week 3: AI intake and releases**

- [x] **S10: Mon Nov 30** (2.5 h): confirmation card UI with the one-tap follow-up question and an occasion picker; batch intake ("these are all from Christmas 2025"); group-photo mode: one whole photo to Sol, a list of items back, one confirmation grid, no tiling (see Group photos in the feasibility evidence)
- [x] **S11: Tue Dec 1** (2.5 h): barcode scan in the browser; release lookup by barcode; UPC API with `catalog_cache`
- [x] **S12: Wed Dec 2** (2.5 h): catalog service (TMDB, Open Library) with fallbacks; user-created releases; pgvector duplicate check
- [x] **S13: Thu Dec 3** (1.5 h): **milestone: intake end to end** on my 26 items; log accuracy against the feasibility test
- [x] **S13 fixes F1 to F3, before D1's import** (3 h, [plan](S13_FIXES_PLAN.md)): F1 pick-list values, set numbers and shelf kinds (fixes 1, 7, 4; built 2026-12-02); F2 shared works from cleaned titles (fix 2; built 2026-12-02); F6 two formats on one disc (built 2026-12-03, its migration not yet on the cloud); F3 eval of the new prompt and 1,024 px (fix 6; done 2026-12-03, 1,024 px did not help, edge stays 768; found a wrong strong match on a film set, EVALUATION fix 9, fixed in its review)
- [x] **P1: several photos of one item, before D1's import (then F5)** (3 h, [plan](MULTI_PHOTO_PLAN.md)): stack 2 to 4 photos of one thing for one AI call, and "Add photo" on the review card; plain controls now, restyled in U2 and U5 (added 2026-12-03); built 2026-12-03 in batch run B, migration `20261203193000_multi_photo_stacks.sql` (local only), intake prompt v4 ([record](../progress/p1-multi-photo.md))
- [x] **S14: Fri Dec 4** (4 h, re-estimated by V3 from 2.5): built to [VISUAL_DIRECTION](VISUAL_DIRECTION.md) §6 and §7. Built 2026-12-04 in batch run C as S14a (nested collections, the list top and tile, sharing by link; [record](../progress/s14a-collections.md)) and S14b (occasions and people on Items, their pages, merge, thank-yous; [record](../progress/s14b-occasions-people.md)); migrations `20261204120000`, `20261204130000` and `20261204140000` (local only)
  - **The Collections tab** (home once U1 lands): collections nested **at most two deep** (a new migration: `parent_id`
    on `collections`, a trigger that refuses a third level and a loop, DB tests); a collection's counts
    (Collections inside · Things · Sets, every level below) from one query; its things shown loose; its + menu (add things,
    new collection inside, only the first at depth two); New collection (name, Inside, a tick list); Add things (a
    searchable tick list). The shared **list top** (search, filter button, quiet line) and the **tile** are built here
    as components, for Items and Sets to reuse.
  - **Occasions and people as Items groupings** (Category · Occasion · Person, groups that fold), and an occasion's or
    person's page ("everything from our wedding"): items, rename, merge, delete.
  - **Sharing by link** (`share_token`, already in the schema): a read-only collection page for anyone with the link.
- [x] **Already own it?, before S15** (1.5 h; built in batch run C part AO, [record](../progress/already-own-it.md)): before saving, check my own items for the same release, barcode or work, or a close name in the same category, and ask "another copy, or the one you have?" on the photo card, the barcode card (on scan), the group grid and add by hand; never block or merge. DB function under RLS plus an `(owner_id, release_id)` index; name threshold from a labelled set of my own items (a placeholder, 0.45, in batch C; the real one from an Eval after D1's import, Ethan 2026-12-04); DB tests (never sees another user's items), backend and frontend tests, browser walk. S15's "what am I missing?" reuses its "works I own" query (see "Already own it?" under Intake)
- [x] **S15: Sat Dec 5** (4.5 h, re-estimated by V3 from 2.5): built to [VISUAL_DIRECTION](VISUAL_DIRECTION.md) §7.
  - **The Sets tab:** set tiles with progress; Filter and sort (Show, a Done range, Have at least, Still need at most,
    Sort by). **New set:** find a checklist in the shared catalog, or make your own (a name, pieces in order).
    **Decided (Ethan, 2026-12-04): a set someone makes is private** (owner-only); catalog sets are read by all and
    written by the server; a made set's pieces may be names with no work, never new shared works
    ([batch C plan](BATCH_C_PLAN.md)).
  - **A set's page and "what am I missing?":** Have · Still need · Done, tiles in number order with the missing pieces
    in their place (reusing Already own it?'s "works I own" query).
  - **The item page's In sets and In collections** sections (U3 builds the page; whichever lands second fills them).
  - Load test the job queue with 2 workers and 100 photos (the thank-you tracker moved to S14, on the occasion's and
    person's pages, in the batch C plan).
  - **Built 2026-12-04 in batch run C** as S15a (private sets, the Sets tab, New set; [record](../progress/s15a-sets.md); 
    migration `20261204180000_private_sets.sql`, local only) and S15b (a set's page with rename, delete, Remove from my sets 
    and Fill this piece; the item page's In sets and In collections; the queue load test, [LOAD_TEST](LOAD_TEST.md); no 
    migration; [record](../progress/s15b-set-page.md)).
- [x] **G1: several givers and groups, after C2 and before D1's import** (4.5 h agent, [plan](G1_PLAN.md)): an item's
  givers are people, each with their own thank-you; a group ("Aunts and Uncles") gives as its members at the time and
  shows by its name; a person's page has "With ‹group›"; changing a group never changes past gifts (a migration:
  `people_groups`, `people_group_members`, `item_givers`; `items.giver_id` moves there).
  - **Built 2026-12-04 in batch run C2** as its fourth part (branch `g1-givers`; [record](../progress/g1-givers.md);
    migration `20261204220000_givers_and_groups.sql`, local only). Its review's fixes: `20261204223000_givers_review.sql`.
- [x] **V4a: cutouts, after batch U** ([spec §6.4](VISUAL_DIRECTION.md#64-cutouts-and-framing-added-2026-12-09-v4)):
  a Cut out switch per photo (the main photo's starts on) on the add form, the review card and Edit; a local worker
  takes the background off with BiRefNet (no OpenAI, no per-photo cost), main photos first; the item page shows the
  progress and cross-fades to the cutout; tiles and collection covers show it on the tint with a drop shadow (a
  migration: the cutout and framing columns on `photos`, `claim_cutout()`).
  - **Built 2026-12-09 in a batch run, unattended** (branch `v4a-cutouts`; [record](../progress/v4a-cutouts.md); migration
    `20261209120000_photo_cutouts.sql`, in the cloud since 2026-12-09).
- [x] **V4b: the look, after V4a** ([spec §6.4](VISUAL_DIRECTION.md#64-cutouts-and-framing-added-2026-12-09-v4)):
  tiles that grow into the item page's photo frame and a collection's cover band (and back), photos as slides on the
  item page (swipe, arrows, dots, a thumbnail row), the Cut out · As taken switch there, the colour wash, Just added on
  Items, the collection cover band, "15 things" and "Collections inside", and Adjust in Edit (per-photo framing). No migration.
  - **Built 2026-12-09 in a batch run, unattended** (branch `v4b-look`; [record](../progress/v4b-look.md); no migration).
- [ ] **V5a: Edit's photos, after V4** ([spec §6.5](VISUAL_DIRECTION.md#65-edits-photos-and-the-photo-viewer-added-2026-12-09-v5)):
  a grid you drag to reorder (the first is the main photo, with a star), and a full-screen viewer per photo with Turn,
  Cut out, Adjust, Make main and Delete; the item page's Make main goes (a migration: an owner-checked function that
  saves an item's photo order in one go).
- [ ] **V5b: press and hold on a collection's page, after V5a** ([spec §6.6](VISUAL_DIRECTION.md#66-press-and-hold-on-a-collections-page-added-2026-12-09-v5)):
  hold and let go for a quick menu, hold and slide to select several, then Move to… or Remove from the collection for
  all of them; no deleting there (moving several at once may need one new endpoint; no migration expected).

**Week 4: ship and report**

- [ ] **Backlog, before S16:** whole-number category fields (Pieces, Year, Edition number) accept decimals; add an `integer` flag to the field library, the migration and the DB tests. Date, unit and required field types are deferred (nothing in S9 to S15 needs them)
- [x] **S13 fix F5, before D1's import** (2 h, [plan](S13_FIXES_PLAN.md)): multi-film sets on TMDB collections, so a box set links all its films (fix 3, a migration; moved up 2026-12-03); built 2026-12-03 in batch run B, migration `20261203220000_release_sets.sql` (local only), prompt unchanged ([record](../progress/f5-film-sets.md))
- [ ] **S13 fix F4, after Dec 10** (0.75 h, [plan](S13_FIXES_PLAN.md)): the edition question first (fix 5)
- [ ] **S16: Mon Dec 7** (1.5 h): deploy (static frontend, one backend container); collaboration reviews
- [ ] **S17: Tue Dec 8** (2 h): final report: diagrams, learnings, AI integration, scaling, concurrency, failover
- [ ] **S18: Wed Dec 9** (1.5 h): demo video, class channel post, presentation prep
- [ ] **S19: Thu Dec 10** (1 h): buffer; submit the final report and the collaboration report

## Business model and competition

The plan is a freemium subscription first, with the shared release database as the long-term asset that makes resale and insurance deals possible. Researched Nov 16, 2026; competitor details come from their own listings and are approximate.

**Positioning:** Curio tells you what your stuff is worth; Provenance tells you exactly what you have and where it came from. AI photo intake is no longer unique (Curio, iCollect Everything, collecto.rs and Sparrow Collect all offer it), so the edge is edition-level precision for anything, item history (occasions, who gave what, thank-you tracking), and a user-built release database.

| Competitor | Focus | Where Provenance differs |
| --- | --- | --- |
| [Curio: Collection Tracker](https://curio-collections.com/) | Collectibles as a portfolio: eBay pricing, price alerts, trade board; Plus $24.99/yr | Any item, not just collectibles; release-level model; gift and acquisition history; containment; private by default |
| [CLZ](https://collectorz.com/movie/clz-movies) | Media catalogs with strong edition data; about $20/yr per category app | One app for everything, AI intake, non-media items |
| [iCollect Everything](https://www.icollecteverything.com/?p=1447) | Many categories; per-category unlocks plus Pro about $70 to $79/yr | One fair subscription, no ads, full export (its reviews complain about all three) |
| [Discogs](https://en.wikipedia.org/wiki/Discogs) | Music only; user-built release database; marketplace fees | The same model for every other category |
| Sortly, Encircle, Itemtopia, HomeZada | Business stock or insurance-claim inventories | Built for collectors and owners, not claims adjusters |

| Income stream | How it works | When |
| --- | --- | --- |
| Pro subscription | Free up to about 150 items and a few AI scans a month; Pro about $3/mo or $30/yr for unlimited items, AI intake, sharing, export | Launch |
| Wishlist affiliate links | "What am I missing?" and the wishlist link to retailers for a commission | Launch |
| Resale | "Maybe sell" items become pre-filled eBay listings; later an own marketplace (Discogs-style fees are reportedly about 8 to 9% a sale, [third-party figure](https://vizologi.com/business-strategy-canvas/discogs-business-model-canvas/)) | Year 2 |
| Insurance | Insurers pay to give it to policyholders ([Nationwide piloted HomeZada](https://news.nationwide.com/homezada-private-client-partnership/)), referral commissions, a paid insurance report | After traction |
| Data licensing | License the shared release database, never private items | Much later |

- **Unit economics:** AI intake costs about $0.0003 to $0.0005 a photo, so a 500-item user costs about 25 cents; a $30/yr subscriber is nearly all margin after the app store's 15 to 30%.
- **Scale, honestly:** 10,000 users with 5% paying $30/yr is about $15,000 a year. A real company needs resale or insurance, and both depend on the release database being good.
- **The moat:** every barcode scanned makes the next person's intake faster and more exact, and years of item history make switching costly.
- **No ads:** they are the top complaint about competitors.

- [ ] Before the pitch, run 10 to 15 of the feasibility photos through Curio and iCollect to confirm the edition-level gap

## Risks and open questions

The biggest risk is release data for movies and TV, which no open API covers; the fallback is barcode lookup plus releases that users create.

| Risk | Fallback |
| --- | --- |
| No open API for physical movie editions (Blu-ray.com has no API, and scraping breaks its terms) | Barcode lookup first, then the AI reads the box and drafts a user-created release |
| UPC lookup coverage and free-tier limits (about 100 a day) | Tested on 15 items: UPCitemdb found 8 of 10 valid codes (all movies and games, no accessories) and every hit was right or close. Only 8 of 15 (53%) ended in a right release, so barcode lookup first, then the AI reads the box. Check-digit gate on every code; cache every response |
| "Track anything" grows without end | MVP = the general engine + releases for movies, books and games; everything else is manual or AI-only |
| Browser barcode scanning: the built-in BarcodeDetector API is not on iPhone Safari | zxing-js in the browser, or the AI reads the barcode digits from the photo |
| Thanksgiving week (Nov 23 to 29) loses build days | Light days that week; core features land before it |

- [ ] Name: Provenance for the class. A live US mark (Reg. 5617123, software about consumer goods, [Justia](https://trademark.justia.com/878/80/provenance-87880883.html)) and an antique-identifier app share it, so pick a distinct name and do a real trademark search before any public launch
- [ ] Create a Twitch developer account for IGDB (games and consoles), or launch games with AI and barcode only
- [ ] Reuse Continuity's stack and auth code, or start clean
- [ ] Solo or with a partner (the 3 collaboration hours can be reviews either way)
