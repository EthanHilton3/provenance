# Release database: the design (RDB3)

Plan session RDB3, 2026-12-04, branch `rdb3-design`. No app code, no migration, $0 spent. It answers
`RELEASE_DB_QUESTIONS.md` A2, A3, B1 to B10, C4 to C7, D5 (the text), D7, E2 and E3, inside Ethan's decisions of
2026-12-04 and RDB1's verdicts (`RELEASE_DB_SOURCES.md`). SQL below is a **sketch** for the build sessions (RDB5, RDB7):
names, types and constraints are meant, but each build writes its own new timestamped migration and tests it
(CLAUDE.md E: never edit an old migration).

## 1. Summary

Every change to the shared catalog becomes a row in one **edit** table, whether it is a user's correction, a card that
made a release, an import run or a reviewer's merge. An edit is either applied at once (low-risk fields, trusted
editors) or waits as a suggestion (risky fields, new editors, AI-sourced facts); a trigger writes the field-level
history for every applied change, so any edit can be undone. Each fact on a work or release names its **source** from a
registry that records the source's licence class, so one script can remove a source's data if its terms change. All
barcodes, ISBNs and other databases' IDs move to one **identifiers** table (several barcodes per release), with
`releases.barcode` kept as the primary barcode. Merges keep the old row as a tombstone that points to the survivor;
splits never move anyone's item but ask its owner. Editors stay private: no signed-in user can read who made an edit
except the reviewer. Users never write shared tables: the backend calls service-role functions, as today. Film and TV
works come from Wikidata (CC0); TMDB keeps only its IDs on shared rows (its facts at most 6 months, question 9). At
1 million releases the catalog is about 4.3 GB (per-row sizes measured by RDB4), which fits Supabase Pro's included
disk; embeddings are kept only where the duplicate check needs them.

### Decided here (tell Ethan if he wants it the other way)

1. **One edit table for every shared table** (B1), not history per table.
2. **A suggestion and an applied edit are the same row** in different states (`pending`, `applied`, ...).
3. **Adding is instant, changing follows the rules.** Creating a release from a confirmed card, or filling an empty
   field from one, applies at once (unverified, as today), for new users too, because the item needs its release now
   (question 1). Changing a value that is already there follows the risk table (section 5).
4. **The first fill of an empty full price stays instant** (R1's behaviour), marked unchecked and shown in the review
   queue after the fact; **changing** a full price waits for the reviewer (question 1).
5. **"A few approved edits" = 5** reviewer-approved edits, with none reverted as spam in the last 30 days.
6. **One barcode, one release.** Packaging that differs under the same barcode (new art, a slipcover, a retailer
   sticker) is a variant noted on the owner's private item, not a second release.
7. **TV: the show is a work, and each season is a child work** (`kind = 'tv_season'`), made when a release needs it.
8. **Games: one work across platforms;** the platform is part of the release's `format`.
9. **Durable goods: the work is the model** (`kind = 'product'`: maker plus model number, such as a stand mixer
   model or a LEGO set number), and it is optional. Colours, bundles and regional barcodes are releases.
10. **Merges move items with a notice to each owner;** splits move no items and ask each owner which one they have.
11. **Embeddings only for releases without a barcode or ISBN** and for user-made ones; imported releases with a strong
    identifier skip the embedding.
12. **AI-sourced suggestions always wait for review,** whatever the field.
13. **Verified** means a reviewer approved it, a public-domain source matches it by barcode or ISBN, or two different
    owners linked it without suggesting a change.
14. **Imports never overwrite a value a person set;** they suggest instead.
15. **Field risk lives in a table** (`catalog_field_rules`), so Ethan can move a field between low and risky without
    a code change (a migration still, as it is shared data).
16. **The contributor terms must be accepted once before a user shares a release from a card or suggests an edit;**
    until then the card offers "Save without sharing" only.

## 2. What a release is, and what a work is

### A2. One release

**The rule:** a release is one product a buyer could pick off a shelf: the same contents, format, edition and region,
sold under the same barcode (or, with no barcode, the same printed identity). A barcode is strong evidence, not the
definition.

| Case | Rule | Why |
|---|---|---|
| Same barcode, reprinted with new art or a slipcover | **One release.** The owner may note the variant on their item (`items.attributes.variant`, private) | The scan must find one row; the contents did not change |
| Two barcodes on one product (an import sticker over the original, UPC and EAN both printed) | **One release, two barcodes** in `catalog_identifiers` | A scan of either code finds it |
| A reprint with a new barcode | **Its own release** | A new code is a new product to retailers and to scanners |
| Regional variants with different barcodes (US and UK Blu-ray) | **Separate releases**, same works; `region` differs | Different discs, codes, often contents |
| Retailer exclusive with its own barcode (most US exclusives) | **Its own release**, `edition` names it ("Target exclusive") | Its own code |
| Retailer exclusive, same disc, same barcode, different sleeve | **One release**; the sleeve is a variant on the item | As the first row |
| No barcode (older books, imports, hand-made boxes) | **A release without a barcode**, identified by title, edition, format, publisher and year, plus any ISBN-10 or catalog number; the S12 duplicate check (embedding) guards it | As today (`create_user_release()` without `p_barcode`) |
| A barcode shared by two different products (a maker reused it) | **Two releases**, created by a reviewed split; the barcode stays on the first and the second gets a `shared_gtin` note, and the scan asks "which one?" | Rare; never chosen for the user |

### A3. One work, per kind

| Kind | Work | Release | Notes |
|---|---|---|---|
| Film (`movie`) | The film, as Wikidata's film item (one TMDB movie ID). Cuts (Extended, Director's) are the same work | One disc, box or digital-code product | The cut goes in `edition` |
| TV (`tv`, `tv_season`) | The show is a work; each season is a child work (`parent_work_id`, `part_number`) | A season box links the season work; "seasons 1 to 3" links three season works in order; a complete series links the show | Matches F7 (a complete series makes the show's work). Season works are made when a release needs one, from Wikidata or a TMDB look-up (ID only) |
| Book (`book`) | Open Library's work | Open Library's edition: one ISBN, one release | We already follow this split; an edition with no ISBN is a release without a barcode |
| Game (`game`) | The game across platforms (Wikidata's game item, IGDB game ID). A remaster or remake is its own work, as Wikidata has it | One per platform, region and edition; platform in `format` ("Switch cartridge") | Platform stays a category field on items too |
| Album (`album`) | Discogs's master, MusicBrainz's release group | Discogs or MusicBrainz release | Out of scope for now; the model holds it |
| Board game (`board_game`) | The game | An edition or printing with its barcode | As games |
| Durable goods (`product`) | **The model** (maker plus model number: a mixer model, LEGO set 75192, a drill model). Optional | Each colour, bundle or regional barcode | No source gives a work level (RDB1 A3); a model lets "do I already own it" and sets work for toys and tools. A barcode-only product may have no work, as today |

Schema change for A3: `works.kind` gains `tv_season` and `product`; `works` gains `parent_work_id` and `part_number`
(section 3.7).

## 3. The data model

New tables and columns, as SQL sketches. "Hidden" means no grant to `authenticated` and RLS on with no policy, as
`catalog_cache` and `catalog_calls` today; only the service role (the backend) reads it.

### 3.1 Sources registry and per-fact provenance (B3)

```sql
create table public.catalog_sources (
  id              text primary key check (id ~ '^[a-z0-9_]{2,40}$'),   -- 'wikidata', 'tmdb', 'user_card'
  name            text not null,
  licence_class   text not null check (licence_class in (
                    'public_domain',        -- Wikidata, Open Library, BookBrainz core, MusicBrainz core, Discogs dumps
                    'contribution',         -- users' cards and edits, under the contributor terms
                    'lookup_time_limited',  -- TMDB: facts kept at most keep_for, IDs kept
                    'lookup_unclear',       -- UPCitemdb, EAN-Search, Go-UPC, IGDB, TheTVDB: ask before keeping
                    'lookup_not_kept',      -- Barcode Lookup: nothing kept but the ID
                    'ruled_out')),          -- IMDb datasets, TVmaze, Open Products Facts, Amazon, Best Buy
  may_import      boolean not null default false,
  may_keep_facts  boolean not null default false,
  may_keep_ids    boolean not null default true,
  keep_for        interval,                 -- TMDB '6 months'; null = no limit
  credit          text,                     -- required credit wording (RDB1 F3)
  terms_url       text,
  terms_read_on   date,
  notes           text
);

-- One import run: a script over one dump or query, local first, then cloud on Ethan's yes.
create table public.catalog_import_runs (
  id           bigint generated always as identity primary key,
  source_id    text not null references public.catalog_sources (id),
  dump_date    date,                        -- the source's own dump or query date
  started_at   timestamptz not null default now(),
  finished_at  timestamptz,
  counts       jsonb not null default '{}'  -- {"created": n, "updated": n, "suggested": n, "skipped": n}
);

-- Where each fact came from. field '*' is the default for every field of the row that has no row of its own,
-- so an imported work costs one row, and a user's correction of its title adds one more.
create table public.catalog_fact_sources (
  entity_type       text not null check (entity_type in ('work', 'release', 'company')),
  entity_id         uuid not null,
  field             text not null,          -- a column name, '*', or 'works' (the release's work list)
  source_id         text not null references public.catalog_sources (id),
  source_ref        text,                   -- the source's own record: 'Q17738', 'tmdb_movie:11', a cited URL
  lookup_source_id  text references public.catalog_sources (id),  -- a user_card fact a look-up first proposed
  confirmed         boolean not null default false,  -- a person checked it against the thing in hand
  edit_id           bigint,                 -- references catalog_edits (3.2)
  retrieved_at      timestamptz not null default now(),
  keep_until        timestamptz,            -- retrieved_at + keep_for, for unconfirmed look-up facts
  primary key (entity_type, entity_id, field)
);
create index catalog_fact_sources_source_idx on public.catalog_fact_sources (source_id);
create index catalog_fact_sources_lookup_idx on public.catalog_fact_sources (lookup_source_id) where lookup_source_id is not null;
create index catalog_fact_sources_keep_idx   on public.catalog_fact_sources (keep_until) where keep_until is not null;
```

`entity_id` has no foreign key (it points at three tables). Works and releases are never deleted (tombstones, 3.5),
so rows do not dangle; a companies delete trigger cleans its own. One row per entity, not per field, keeps the table
small (section 4).

Seed rows, from RDB1:

| id | licence_class | may_import | may_keep_facts | keep_for | credit |
|---|---|---|---|---|---|
| `wikidata` | public_domain | yes | yes | | courtesy |
| `open_library` | public_domain | yes | yes | | courtesy (covers: link) |
| `user_card`, `user_edit` | contribution | | yes | | none (editors private) |
| `reviewer` | contribution | | yes | | none |
| `tmdb` | lookup_time_limited | no | yes, until `keep_until` | 6 months | TMDB notice (U6) |
| `upcitemdb` | lookup_unclear | no | no, until confirmed by a user or answered in writing | | none |
| `ai_search` | contribution | no | only facts a person confirmed, with the citation | | citation link |
| `system` | contribution | | yes | | (legacy rows and repairs) |
| `imdb`, `tvmaze`, `open_products_facts`, `amazon`, `best_buy` | ruled_out | no | no | | |

**Purging a source** (a script, `scripts/purge_catalog_source.py <id> --dry-run`, then for real on Ethan's yes): for
each `catalog_fact_sources` row of that source that is not `confirmed`, open one edit (kind `purge`) that sets the field
back to the newest older value from another source in the history, or to null (a `title` left empty becomes
"Untitled release" and the release is flagged for review); a `*` row does this for every field of the row **that has
no fact-source row of its own** (a field a person corrected has its own row and is left alone). The older value is
found by joining `catalog_edit_changes` to its edit's `source_id`. Identifiers and images of that source are deleted,
except identifiers of a source with `may_keep_ids` (TMDB's IDs stay). The dry run prints counts per table, never
values. A `keep_until` sweep (daily, the same function) handles TMDB's 6 months, on facts only.

### 3.2 Edits, suggestions and history (B1, B2)

**One table for all shared tables, not history per table.** Why: one history view and one undo function for works,
releases, identifiers and companies alike; one place for the RLS that hides authors; one row can group a change that
touches several tables (a merge); per-table shadow tables would double every future column change. The cost is a
polymorphic `entity_id` with no foreign key, which is fine because shared rows are never deleted.

```sql
create table public.catalog_edits (
  id               bigint generated always as identity primary key,
  author_id        uuid references auth.users (id) on delete set null,   -- hidden; null for imports and system
  kind             text not null check (kind in ('create', 'fill', 'change', 'merge', 'split', 'hide', 'revert',
                                                 'import', 'purge')),
  status           text not null check (status in ('pending', 'applied', 'rejected', 'withdrawn', 'reverted',
                                                   'conflict', 'expired')),
  risk             text not null check (risk in ('low', 'risky')),
  source_id        text not null references public.catalog_sources (id),
  import_run_id    bigint references public.catalog_import_runs (id),
  entity_type      text check (entity_type in ('work', 'release', 'company')),
  entity_id        uuid,                    -- the row it is about (a merge: the survivor)
  proposal         jsonb,                   -- pending: {"set": {field: value}, "base": {field: value seen}}
  citations        jsonb,                   -- AI or user: [{"field", "url", "title"}], links shown on the card
  note             text check (length(note) <= 500),
  reviewed_by      uuid references auth.users (id) on delete set null,   -- hidden
  reviewed_at      timestamptz,
  review_note      text check (length(review_note) <= 500),
  reverts_edit_id  bigint references public.catalog_edits (id),
  needs_check      boolean not null default false,   -- applied but shown in the queue (a new user's card, a first price)
  created_at       timestamptz not null default now(),
  applied_at       timestamptz
);
create index catalog_edits_queue_idx  on public.catalog_edits (created_at) where status = 'pending' or needs_check;
create index catalog_edits_author_idx on public.catalog_edits (author_id, created_at desc);
create index catalog_edits_entity_idx on public.catalog_edits (entity_type, entity_id, created_at desc);

-- What an applied edit changed, one row per field. Written only by the trigger below.
create table public.catalog_edit_changes (
  id           bigint generated always as identity primary key,
  edit_id      bigint not null references public.catalog_edits (id),
  entity_type  text not null,               -- 'work', 'release', 'release_works', 'identifier', 'company'
  entity_id    uuid not null,
  field        text not null,               -- column name; '*' for a row created or deleted
  old_value    jsonb,
  new_value    jsonb
);
create index catalog_edit_changes_entity_idx on public.catalog_edit_changes (entity_type, entity_id, field, id desc);
create index catalog_edit_changes_edit_idx   on public.catalog_edit_changes (edit_id);
```

**The history trigger.** `catalog_log_change()` runs `after insert or update or delete` on `works`, `releases`,
`release_works` and `catalog_identifiers` (and `companies`, `release_companies` when they come). It compares `to_jsonb(old)` with
`to_jsonb(new)`, leaves out `updated_at`, `embedding` and `created_by`, and writes one change row per changed field,
under the edit named by the transaction setting `provenance.catalog_edit`
(`set_config('provenance.catalog_edit', id::text, true)`). With no setting (today's functions, before they are
upgraded) `current_catalog_edit()` makes one `system` edit for the transaction and stores its id in the setting, so
nothing goes unlogged and nothing breaks. Inserts under an `import` edit write no change rows (the run and the
`*` fact source are the record); every other insert writes one `*` row. Undo needs only these rows. A `release_works`
row is logged under its release (`entity_id` = `release_id`, `field` = the work id), as it has no id of its own.

How the setting must be used, because the backend reaches the database through PostgREST (`svc.rpc(...)`), which runs
each RPC as one transaction on a pooled connection:

- **Always transaction-local** (`set_config(..., true)`), never session-wide: a session setting would outlive the
  call on that pooled connection and file the next caller's changes under someone else's edit.
- **Set inside the SQL function that writes**, never by a separate RPC first: a setting made by one RPC never reaches
  the next. Nested calls (`create_user_release()` calling `set_release_msrp()`) share the caller's edit.
- **Read with `nullif(current_setting('provenance.catalog_edit', true), '')`:** once a connection has used the
  setting, a later transaction on it reads `''`, not null.
- **Import scripts write through an RPC that takes the run id** (or a direct database connection that sets it), never
  by plain table inserts over PostgREST, or every batch becomes a `system` edit with change rows.
- The trigger function is `security definer` with `set search_path = ''`, so it can write the hidden tables whichever
  role made the change (the service role, or the owner of a security-definer function).

**States.** `pending` waits for a reviewer; `applied` is live; `rejected` and `withdrawn` (by its author) never
applied; `reverted` was applied then undone by a later `revert` edit; `conflict` means the field changed after the
suggestion was made (the reviewer sees both); `expired` means it waited 180 days (section 5).

**Field rules** (data, not code):

```sql
create table public.catalog_field_rules (
  entity_type  text not null,
  field        text not null,
  risk         text not null check (risk in ('low', 'risky', 'reviewer_only')),
  primary key (entity_type, field)
);
```

### 3.3 Identifiers (B4)

```sql
create table public.catalog_identifiers (
  id          uuid primary key default gen_random_uuid(),
  work_id     uuid references public.works (id),
  release_id  uuid references public.releases (id),
  company_id  uuid,                                -- references companies (3.7); the FK comes with that migration
  scheme      text not null check (scheme in (
                'gtin',            -- every barcode, EAN-13/EAN-8/GTIN-14, normalized as today; a book's ISBN-13 is its gtin
                'isbn10',          -- printed on older books without a barcode
                'catalog_number',  -- a studio's or label's number, a spine number
                'platform_code',   -- a console maker's product code
                'model_number',    -- durable goods
                'wikidata', 'tmdb_movie', 'tmdb_tv', 'tmdb_collection', 'ol_work', 'ol_edition',
                'igdb_game', 'discogs_release', 'discogs_master', 'musicbrainz_release')),
  value       text not null check (length(value) between 1 and 60),
  is_primary  boolean not null default false,   -- the gtin mirrored in releases.barcode
  source_id   text not null references public.catalog_sources (id),
  edit_id     bigint references public.catalog_edits (id),
  created_at  timestamptz not null default now(),
  check (num_nonnulls(work_id, release_id, company_id) = 1),
  check (scheme <> 'gtin' or (release_id is not null and public.gtin_valid(value))),
  check (not is_primary or scheme = 'gtin')
);
-- One barcode, one release; one Wikidata item, one row. Catalog, platform and model numbers repeat across makers.
create unique index catalog_identifiers_unique_idx on public.catalog_identifiers (scheme, value)
  where scheme not in ('catalog_number', 'platform_code', 'model_number');
create index catalog_identifiers_value_idx   on public.catalog_identifiers (scheme, value)    -- the rest use the unique one
  where scheme in ('catalog_number', 'platform_code', 'model_number');
create unique index catalog_identifiers_primary_idx on public.catalog_identifiers (release_id) where is_primary;
create index catalog_identifiers_release_idx on public.catalog_identifiers (release_id) where release_id is not null;
create index catalog_identifiers_work_idx    on public.catalog_identifiers (work_id) where work_id is not null;
```

`gtin` values are normalized by a trigger with the same rule as `normalize_barcode()` (a new function: that one reads
`new.barcode`). The mirror runs one way: `releases.barcode` is what functions write, and a trigger keeps its
`is_primary` identifier in step; a second barcode is written to `catalog_identifiers` only. Adding, changing or
removing a `gtin`, `wikidata` or `tmdb_*` identifier is risky; adding a catalog number is low-risk.

**The scan and create paths must change with this migration.** `release_from_catalog()` and `create_user_release()`
find an existing release today by `on conflict (barcode)` on `releases.barcode`, which does not see a second barcode.
Unchanged, a scan of a release's second barcode would insert a new release and then fail on the identifiers' unique
index (or, if the mirror skipped the conflict, make a duplicate). So both look up `catalog_identifiers (gtin, value)`
first, and treat a unique violation from the mirror (a second barcode added at the same moment) as "existing": catch
it, re-read by identifier, and return that release, as they do for the barcode today.

### 3.4 Changes to works and releases

```sql
alter table public.works
  drop constraint works_kind_check,         -- the initial schema's inline check
  add constraint works_kind_check check (kind in ('movie', 'tv', 'tv_season', 'book', 'game', 'album',
                                                  'board_game', 'product', 'other')),
  add column parent_work_id uuid references public.works (id),
  add column part_number    integer check (part_number >= 1),
  add constraint works_season_parent check ((kind = 'tv_season') = (parent_work_id is not null)),
  add constraint works_part_unique unique (parent_work_id, part_number),
  add column status      text not null default 'active' check (status in ('active', 'merged', 'hidden')),
  add column merged_into uuid references public.works (id),
  add constraint works_merged check ((status = 'merged') = (merged_into is not null));

alter table public.releases
  add column status       text not null default 'active' check (status in ('active', 'merged', 'hidden')),
  add column merged_into  uuid references public.releases (id),
  add constraint releases_merged check ((status = 'merged') = (merged_into is not null)),
  add column verified_by  text check (verified_by in ('reviewer', 'open_source', 'owners')),
  add column verified_at  timestamptz,
  add constraint releases_verified_why check (verified = (verified_by is not null));
-- B9's msrp_as_of date comes with the full price migration (section 10, step 6), granted like msrp.

alter table public.release_works
  add column role text not null default 'main' check (role in ('main', 'bonus')),
  add column part text check (length(part) <= 60);   -- "Disc 2", "Season 1"; a label, not a key

-- Not verified_by or verified_at: 'owners' and its date would tell users that two people own it, and when (section 6).
grant select (status, merged_into) on public.releases to authenticated;
grant select (parent_work_id, part_number, status, merged_into) on public.works to authenticated;
```

Search and the duplicate check (`similar_releases()`) skip rows whose status is not `active`; `resolve_release(id)`
and `resolve_work(id)` follow `merged_into`. A `hide` edit sets the release's barcode to null in the same edit, or the
unique barcode would block that product for good; spam on a real product is reverted, not hidden.

### 3.5 Merges and splits (B5)

**Merge** (risky; a suggestion that the reviewer approves, or the reviewer's own edit). `merge_releases(p_edit, p_from,
p_into, p_choices)` in one transaction, locking both release rows **in id order** (two merges of the same pair cannot
deadlock) and then refusing unless both are still `active` (no merging into a tombstone, no chains):

1. For each field where the two differ and both are filled, the value comes from `p_choices` (the reviewer chose
   each one on the review screen; no default).
2. `p_from`'s identifiers, work links (appended after `p_into`'s, skipping works `p_into` already has, positions
   renumbered) and fact sources move to `p_into`. Two different full prices are a choice in step 1. **The barcode
   leaves the tombstone:** `p_from.barcode` is set to null and its gtin becomes `p_into`'s primary if `p_into` has
   none, else a second barcode, so the unique barcode never sits on a merged row.
3. Private rows that point at `p_from` move to `p_into`: `items.release_id`, `wishlist.release_id` and
   `intake_jobs.barcode_release_id`. This is the one place a catalog function writes owners' rows; it runs as the
   service role, changes only that link column, and records each row in a hidden
   `catalog_merge_moves (edit_id, table_name, row_id, owner_id)` table so the merge can be undone exactly. (The
   item's `version` goes up, so an owner editing it at that moment gets the usual stale-version 409.) Each
   item owner gets a `catalog_notices` row: "Two catalog entries for the same product were joined; your item now shows
   X. Not the same as yours? Tell us." The answer opens a split suggestion.
4. `p_from` becomes `status = 'merged'`, `merged_into = p_into`, its facts frozen. It is never deleted, so old links,
   history and redirects keep working (`items.release_id` is `on delete restrict` anyway). A card opened before the
   merge and saved after it carries the old id: `confirm_intake_job()` and the card's release pick pass every
   release id through `resolve_release()`.

Works merge the same way (`merge_works`), moving `release_works` and `set_members` (skipping rows the survivor already
has: both tables key on the work), `wishlist.work_id` and identifiers. A merged work keeps its `catalog_ref` (unique),
so `work_from_catalog()` still finds it and must return `resolve_work()` of it, not the tombstone.

**Split** (risky): `split_release(p_edit, p_release, p_new_facts, p_move_identifiers)` creates the second release
with the given facts and moves the chosen identifiers to it (moving the primary barcode moves `releases.barcode`
too). **No item moves:** each owner of an item on the old
release gets a notice, "This entry turned out to be two products. Which is yours?", and their answer re-links their
own item. Nothing is chosen for them.

```sql
create table public.catalog_notices (            -- owner-only, like items
  id          bigint generated always as identity primary key,
  owner_id    uuid not null references auth.users (id) on delete cascade,
  kind        text not null check (kind in ('merged', 'split', 'hidden', 'edit_decided')),
  item_id     uuid,
  release_id  uuid references public.releases (id),
  other_id    uuid references public.releases (id),
  edit_id     bigint references public.catalog_edits (id),
  answered_at timestamptz,
  created_at  timestamptz not null default now()
);
-- RLS: owner_id = auth.uid() for select and update of answered_at; inserts by the service role only.
```

### 3.6 Release contents (B6)

`release_works` with `position`, `role` (main or bonus) and `part` (3.4) is enough for what-am-I-missing and box sets.
A physical contents list (discs, books in a box, a game's DLC code, inserts) is **later**, when a screen needs it:

```sql
create table public.release_parts (
  release_id  uuid not null references public.releases (id),
  position    integer not null check (position >= 1),
  kind        text not null check (kind in ('disc', 'cartridge', 'book', 'code', 'insert', 'figure', 'other')),
  format      text,                          -- '4K UHD', 'Blu-ray', 'DVD' inside a combo pack
  label       text check (length(label) <= 100),
  work_id     uuid references public.works (id),
  primary key (release_id, position)
);
```

### 3.7 Companies and people (B7)

Companies become rows so "every Criterion release" is a query; `releases.publisher` stays as the text printed on the
box. People (authors, directors) wait until books or credits need them, and then come from Wikidata.

```sql
create table public.companies (
  id           uuid primary key default gen_random_uuid(),
  name         text not null check (length(btrim(name)) between 1 and 200),
  status       text not null default 'active' check (status in ('active', 'merged', 'hidden')),
  merged_into  uuid references public.companies (id),
  created_at   timestamptz not null default now()
);
create index companies_name_trgm_idx on public.companies using gin (name extensions.gin_trgm_ops);

create table public.release_companies (
  release_id  uuid not null references public.releases (id),
  company_id  uuid not null references public.companies (id),
  role        text not null check (role in ('publisher', 'studio', 'distributor', 'label', 'developer', 'manufacturer')),
  position    integer not null default 1,
  primary key (release_id, company_id, role)
);
create index release_companies_company_idx on public.release_companies (company_id, role);
```

Backfill: one company per distinct trimmed, case-folded `publisher`; spellings of one company are **not** merged by
script (that would be choosing); they become merge suggestions for the reviewer.

### 3.8 Pictures (B8)

No source gives cover art we may keep (RDB1 B8). So, in order:

1. **Now:** show the work's TMDB poster or the edition's Open Library cover **by the source's URL**, credited, never
   copied into our storage. The URL is built from the identifier at display time, not stored.
2. **Later, after the lawyer answers question 4:** a user may choose to share a cover photo. It is a new, cropped,
   re-encoded copy (EXIF gone) in a separate bucket that signed-in users read; the owner's own photo stays private and
   untouched, and the owner's photo always shows first on their item.

```sql
create table public.release_images (            -- step 2 only
  id              uuid primary key default gen_random_uuid(),
  release_id      uuid not null references public.releases (id),
  kind            text not null check (kind in ('front', 'back', 'spine', 'disc')),
  storage_path    text not null,
  contributed_by  uuid references auth.users (id) on delete set null,   -- hidden
  status          text not null default 'pending' check (status in ('pending', 'approved', 'removed')),
  edit_id         bigint references public.catalog_edits (id),
  created_at      timestamptz not null default now()
);
```

Every contributed image waits for review (risky). Step 2 also needs Ethan's yes and a new version of the contributor
terms: his decision of 2026-12-04 keeps them to catalog facts, never photos, and the draft in section 8 follows it.

### 3.9 Full price (B9)

The full price stays one value on the release (`msrp`, `msrp_currency`), plus `msrp_as_of`: the date it was the list
price (the launch date, or the date on a price sticker). A budget re-release almost always has a new barcode, so it is
a new release with its own price; there is no price history table. Retailers' prices are never stored (RDB1 D6). Its
source is a `catalog_fact_sources` row for field `msrp` (a user's card, a cited page via AI). Rules: filling an empty
price is instant and marked `needs_check`; changing a filled price is a risky suggestion. `set_release_msrp()` stays
fill-once (same signature and `set` answer, so R1's card path is unchanged) and only gains its edit and fact source; a
different price on a card for a release that has one files a suggestion only through `submit_catalog_edit()`, after
the owner says yes (E3), never silently from `create_user_release()`.

### 3.10 Editors, reports and takedowns (C4, D7)

```sql
create table public.catalog_editors (            -- hidden
  user_id            uuid primary key references auth.users (id) on delete cascade,
  role               text not null default 'new' check (role in ('new', 'trusted', 'reviewer', 'admin')),
  approved_count     integer not null default 0,
  rejected_count     integer not null default 0,
  spam_reverts_30d   integer not null default 0,
  blocked_until      timestamptz,                -- 'infinity' for good
  blocked_reason     text,
  terms_version      text,                       -- the contributor terms accepted
  terms_accepted_at  timestamptz,
  updated_at         timestamptz not null default now()
);

create table public.catalog_reports (            -- hidden; the reporter reads their own through a function
  id           bigint generated always as identity primary key,
  reporter_id  uuid references auth.users (id) on delete set null,
  entity_type  text not null check (entity_type in ('work', 'release', 'company', 'image')),
  entity_id    uuid not null,
  edit_id      bigint references public.catalog_edits (id),
  reason       text not null check (reason in ('wrong', 'duplicate', 'spam', 'offensive', 'rights', 'other')),
  note         text check (length(note) <= 1000),
  status       text not null default 'open' check (status in ('open', 'resolved', 'dismissed')),
  resolved_by  uuid references auth.users (id) on delete set null,
  resolved_at  timestamptz,
  created_at   timestamptz not null default now()
);
create index catalog_reports_open_idx on public.catalog_reports (created_at) where status = 'open';

create table public.catalog_takedowns (          -- hidden; Ethan only
  id            bigint generated always as identity primary key,
  received_at   timestamptz not null default now(),
  channel       text not null check (channel in ('email', 'report')),
  requester     text not null,                 -- name and contact as given; never shown in the app
  claim         text not null,
  entities      jsonb not null default '[]',
  decision      text check (decision in ('removed', 'kept', 'partly_removed')),
  decided_at    timestamptz,
  answer_sent   timestamptz
);
```

### 3.11 How today's columns map, in order

| Today | After | Migration step |
|---|---|---|
| `releases.barcode` (unique, normalized, check digit) | Stays as the **primary barcode**; mirrored to `catalog_identifiers (gtin, is_primary)` by a trigger; the unique index on identifiers makes a barcode belong to one release | Identifiers migration: backfill, then the mirror trigger |
| `works.catalog_ref` (unique; `tmdb_movie:`, `tmdb_tv:`, `ol_work:`) | Stays as `work_from_catalog()`'s conflict key; mirrored to identifiers | Same migration |
| `works.external_ids` (jsonb) | Backfilled into identifiers; no longer written; dropped in a later migration once no code reads it | Same migration; the drop comes after RDB7 |
| `releases.attributes.source` (`user`), `attributes.catalog.source` (`upcitemdb`) | A `*` row in `catalog_fact_sources` (`user_card` or `upcitemdb`); the keys stay in `attributes`, unread | History migration (backfill) |
| `releases.attributes.catalog.model` | A `model_number` identifier, source `upcitemdb` | Identifiers migration |
| `releases.verified` | Kept; gains `verified_by`, `verified_at`. Existing rows are all false | Works and releases migration |
| `releases.created_by`, `works.created_by`, `sets.created_by` | Kept, hidden, still written; each existing row gets one backfilled `create` edit (author = `created_by`, time = `created_at`) | History migration |
| `releases.msrp`, `msrp_currency` | Kept; gain `msrp_as_of`; a fact source row `msrp` for each filled price | Full price migration |
| `releases.embedding` | Kept; written only for releases without a gtin or ISBN, and for user-made ones; the HNSW index skips nulls | No schema change; RDB5's import does not embed |
| `releases.publisher` (text) | Kept as printed; companies backfilled beside it | Companies migration (after RDB7) |
| TMDB titles and years on works (`work_from_catalog()`) | Re-sourced to Wikidata where the TMDB ID matches (RDB5); the rest keep `tmdb` with `keep_until` and are flagged | RDB5 script, not a migration |

## 4. Size (B10)

**Per-row sizes** (heap plus indexes). RDB4 measured the first five lines on the local database on 2026-12-04
(section "Numbers from RDB4"); the last three are still assumed. The first draft's figures were 0.6, +4.4, 0.5, 0.18
and 0.15 KB; `works` was off by more than half, so the table and the totals below were revised:

| Table | Per row | Rows per release (or per work) |
|---|---|---|
| `releases` without an embedding | 0.89 KB | 1 |
| `releases` embedding (vector 2.8 KB in TOAST, three to a page, plus HNSW 2.7 KB) | +5.5 KB | only embedded releases |
| `works` | 0.76 KB | per work |
| `release_works` | 0.2 KB | about 1 per release |
| `catalog_identifiers` | 0.25 KB | 2 per release, 3 per work |
| `catalog_fact_sources` | 0.17 KB | 2 per release, 1 per work |
| `catalog_edits` | 0.25 KB | 1 per user-made release, 0.2 corrections per release |
| `catalog_edit_changes` | 0.2 KB | 1 per user-made release, 0.4 per release for corrections |

**Scenarios.** Works: 0.36 million film and TV works from Wikidata (RDB1: 292,790 TMDB movie IDs plus 68,791 TMDB TV
IDs), growing to 1 million and 4 million as books and games arrive. User-made share: all at 10k, 10% at 1M, 5% at 10M
(the rest imported with a gtin or ISBN, so not embedded).

| Table | 10k releases | 1M releases | 10M releases |
|---|---|---|---|
| releases (with embeddings where kept) | 64 MB | 1.4 GB | 11.7 GB |
| works | 0.27 GB | 0.76 GB | 3.0 GB |
| release_works | 2 MB | 0.2 GB | 2.0 GB |
| catalog_identifiers | 0.28 GB | 1.25 GB | 8.0 GB |
| catalog_fact_sources | 0.07 GB | 0.51 GB | 4.1 GB |
| catalog_edits and changes | 6 MB | 0.18 GB | 1.5 GB |
| **Total** | **about 0.7 GB** | **about 4.3 GB** | **about 30 GB** |
| If every release were embedded | 0.7 GB | 9.3 GB | 83 GB |

**Embedding money.** S12 measured 1,484 tokens for 62 texts, about 24 tokens a release. At text-embedding-3-small's
list price of **$0.02 per million tokens (assumed; to be confirmed on OpenAI's pricing page)**: 10k releases $0.005,
100k (the 1M scenario's user-made share) $0.05, all of 10 million $4.80. Money is not the limit; disk and memory are.

**What fits** (assumed limits, **to be confirmed** on Supabase's pricing page and against the cloud project's plan,
which the repo does not record): Free plan, 500 MB database; Pro, $25 a month with 8 GB of disk included and about
$0.125 per GB a month beyond, on the smallest compute (about 1 GB of memory).

- **10k releases:** about 0.7 GB, almost all of it the Wikidata works and their identifiers. It **does not fit the
  Free plan** beside today's data. Either Pro before RDB5's import, or import works lazily (only those someone links).
- **1M releases:** 4.3 GB fits Pro's included disk. The HNSW index over 100k embedded releases is about 0.27 GB and
  stays in memory.
- **10M releases:** about 30 GB, about $3 a month of extra disk. The HNSW index over 500k embedded releases (about
  1.4 GB) no longer fits the smallest compute's memory, so the duplicate check needs a bigger compute or a partial
  index per format. Embedding every release would make it 27 GB of index (and 5.5 KB a row for every release against
  0.9 KB without): hence decision 11.

### Numbers from RDB4

Measured 2026-12-04 by RDB4 ([`RELEASE_DB_COVERAGE.md`](RELEASE_DB_COVERAGE.md), scripts in `scripts/rdb4_coverage/`), $0
spent. Bytes are from `pg_total_relation_size` (heap, TOAST and indexes) in a throwaway schema of the local database
(Postgres 17.12, pgvector 0.8.2, 512-number vectors), with tables shaped like today's `releases` and `works` and like
the sketches in 3.1 and 3.3. The titles are 998 real Wikidata film titles; the vectors are random (only their size
matters), so the trigram index sizes are right for titles of about 35 characters and will move with real ones.

| What | Assumed | Measured | Note |
|---|---|---|---|
| `releases` row without an embedding | 0.6 KB | **0.89 KB** (heap 0.28, indexes 0.60) | The title trigram index is 0.52 KB of it; the barcode index 34 B, the key 44 B |
| `releases` embedding | +4.4 KB | **+5.5 KB** | The 512-number vector is 2,056 bytes, just over Postgres's inline limit, so it goes to TOAST, three to an 8 KB page: 2.8 KB a row. The HNSW index adds 2.7 KB a row (5.5 MB for 2,000 vectors) |
| `works` row | 0.5 KB | **0.76 KB** at 10,000 rows (0.94 KB at 1,000) | Heap 0.14 KB; indexes 0.61 KB (title trigram, key, `catalog_ref`). **Off by 52%: revised** |
| `catalog_identifiers` row | 0.18 KB | **0.25 KB** (0.24 per work-side row, 0.25 per release-side row) | Five indexes, three partial; the doc guessed 0.2 to 0.25 |
| `catalog_fact_sources` row | 0.15 KB | **0.17 KB** | Four indexes |
| `release_works`, `catalog_edits`, `catalog_edit_changes` | 0.2, 0.25, 0.2 KB | not measured | Small tables; the assumptions stand |
| Tokens in one canonical text | 24 | 24 (S12's 1,484 tokens over 62 real texts); `tiktoken` is not installed, and characters over 4 gives 18 on 998 film-title texts (mean 72 characters), about a quarter below S12's 24 (different texts, so a rough comparison only) | The embedding money in this section stands |
| TMDB IDs that Wikidata also holds | not known | **20 of 27 (74%)**: 16 of 22 movies, 4 of 5 TV shows | The 27 are the TMDB matches the S13 intake run found for the labelled set; the local database holds no works yet. A small sample of well-known titles |
| Barcode share (A5) | 80% target | **86%** of 28 items with a barcode (95% interval 69 to 94%), found only through UPCitemdb; **14%** from sources the catalog may keep | See the coverage doc. 35 of 64 items carry no barcode in their photos |
| Duplicate threshold on imported rows (E4) | to measure | **not measured**: needs paid embeddings | Expected cost about $0.0005 for 1,000 rows (24 tokens each at $0.02 per million) |
| One AI web-search look-up (C5) | $0.01 to $0.03 | **$0.011 (cheap model) to $0.032 (strong model)** | $0.01 for the search call plus an assumed 8,000 content tokens and 600 output tokens at the app's own model rates; the token counts are an assumption, not a measurement |

Three consequences for this design:

- **Disk.** The totals above are revised (0.7, 4.3 and 30 GB). The 1M scenario still fits Pro's included 8 GB; the 10k
  scenario still does not fit Free. Vectors cost more than assumed (5.5 KB against 0.9 KB for a row without one), which
  supports decision 11 (embed only user-made releases and those with no barcode). A half-precision column (`halfvec`,
  1,032 bytes, inline) would cut the TOAST part; not measured.
- **Question 10 (UPCitemdb titles).** UPCitemdb alone found the right release for 86% of the barcodes; every source the
  catalog may keep found 14%. Blanking UPCitemdb's unconfirmed titles (option B) would leave about 6 in 7 scanned
  barcodes with no title until a card names them, so the proposal (option A, keep, marked, purge-ready) stands, with the
  written question to UPCitemdb as the next step.
- **Question 9 (TMDB facts with no Wikidata match).** About a quarter of TMDB IDs (7 of 27 here) had no Wikidata item;
  those works keep their TMDB facts, flagged, until TMDB answers.

## 5. Editing and moderation

### Who can do what

Users never write shared tables. The browser calls the API; the API checks the user's token and calls a service-role
function with `p_user`. Each function checks the user's role and block in `catalog_editors` itself, so a bug in the
API cannot widen anyone's rights. Reads for signed-in users are column grants (as today) or `security definer`
functions with `set search_path = ''` that hide authors.

| Function (service role unless marked) | Who | Does |
|---|---|---|
| `accept_contributor_terms(p_user, p_version)` | any signed-in user | Records the terms; needed before any of the below |
| `submit_catalog_edit(p_user, p_entity_type, p_entity_id, p_set jsonb, p_base jsonb, p_source, p_note, p_citations)` | not blocked, terms accepted | Applies at once (locking the row and checking `p_base`, as an approval does) or files a suggestion (rules below); returns `{edit_id, status, why}` |
| `withdraw_catalog_edit(p_user, p_edit)` | the author | A pending edit becomes `withdrawn` |
| `review_catalog_edit(p_reviewer, p_edit, p_decision, p_note, p_choices)` | reviewer, admin | Locks the edit row (`for update`) and acts only if it is still `pending`, so an approve racing a withdraw or a second approve does nothing twice; then approve (locks the target row, applies if `base` still matches, else `conflict`) or reject; counts toward the author's 5 |
| `revert_catalog_edit(p_user, p_edit, p_note)` | reviewer; trusted users for low-risk edits | Writes an inverse edit; refuses if a later edit changed the same field (the reviewer resolves it) |
| `merge_releases`, `merge_works`, `split_release` | reviewer, admin (through review of a suggestion) | Section 3.5 |
| `report_catalog(p_user, p_entity, p_reason, p_note)` | any signed-in user | Files a report |
| `block_editor(p_reviewer, p_user, p_until, p_reason, p_revert_since)` | admin | Blocks; rejects their pending edits; optionally reverts their applied ones since a date |
| `release_history(p_release)` *security definer, to authenticated* | any signed-in user | Applied changes with author shown as "you", "a member", "a reviewer" or the import's source; dates to the day |
| `my_catalog_edits()` *security definer, to authenticated* | the author | Their own edits and states |
| `review_queue(p_reviewer, p_filter)` | reviewer, admin | Pending and `needs_check` edits, with author id, diff, sources, citations, how many items link the row (a count only) |

### Which fields are low-risk and which are risky

| Entity | Low-risk (applies at once for trusted editors) | Risky (always waits) | Reviewer only |
|---|---|---|---|
| Release | `title`, `edition`, `region`, `release_year`, `publisher` text, `msrp_as_of`, a `catalog_number` identifier, `release_works.part` | `format`, `msrp` and currency once filled, any `gtin`, `isbn10` or external-ID identifier, the work list, contributed images | merge, split, hide, `verified` |
| Work | `title`, `year` | `kind`, `parent_work_id`, external-ID identifiers | merge, hide |
| Company | `name` | identifiers | merge |

**The size rule:** a low-risk text change whose trigram similarity to the old value is under 0.5 (`pg_trgm`
`similarity()`) is treated as risky, so a vandal cannot replace a whole title as a "typo fix".

### The new-user rule and roles

| Role | How you get it | Your edits |
|---|---|---|
| `new` | Default | Every change waits. Cards still create releases and fill empty fields at once, marked `needs_check` |
| `trusted` | Automatic at **5 reviewer-approved edits** with no spam revert in 30 days | Low-risk apply at once; risky wait |
| `reviewer` | Ethan makes you one | Reviews the queue; reverts anything |
| `admin` | Ethan | Also blocks editors and decides takedowns |

A reviewer's own risky edits apply at once but are logged like any other. An edit rejected as spam demotes a trusted
user back to `new`.

### The review queue, and when nobody reviews

Oldest first, risky before low, with filters by kind and field. Each row shows the diff, each fact's source and
citation links, the author's id and their approved and rejected counts (reviewer only), and how many items link the
row. Approve, reject (with a reason picked from a short list), or approve with a change.

Nobody reviewing for weeks: **nothing ever applies by waiting.** The author sees "waiting for review" on
`my_catalog_edits()` and their own release view. After 30 days the author is told it is still waiting; after 180 days
it becomes `expired`, the author is told, and they may send it again. The reviewer screen shows the count and the
oldest age; when the oldest passes 14 days or the count passes 100, that is Ethan's signal to make a trusted user a
reviewer.

### Rate limits (in `submit_catalog_edit()` and `report_catalog()`, each counted on its own table by author and time)

The count and the insert are one step under a per-user advisory lock, as `begin_catalog_call()` does today.
**Edits a card makes** (`create`, `fill`) do not count toward these: intake's own limits (200 photos a day) bound
them, and a new user adding a shelf in an evening must not be stopped from saving.

| Who | Edits a day | Pending at once | Reports a day | AI look-ups a day |
|---|---|---|---|---|
| new | 20 | 10 | 10 | 3 |
| trusted | 200 | 100 | 20 | 10 |
| app-wide | | | | 100 (the `catalog_calls` budget, provider `openai_search`) |

Refusals use the existing errcodes (`PT429` with detail `daily`, `pending`), with plain messages.

### Undo, report, block (C4)

- **Undo** is `revert_catalog_edit()`: a new edit with the old values, so the undo has its own history. A merge undo
  uses `catalog_merge_moves` to put each row back, except one whose owner has re-linked it since. A mass revert
  (block) reverts what it can and lists the fields a later edit touched for the reviewer, rather than failing whole.
- **Report** ("Report a problem" on a release): wrong, duplicate, spam, offensive, rights, other. Reports go to the
  queue; a rights report also starts a takedown (section 7).
- **Block:** `blocked_until` set by an admin with a reason. A blocked user's submissions are refused; their pending
  edits are rejected; their card saves offer "Save without sharing" only. Their private items are untouched. A mass
  revert of their applied edits since a date is one call.

### AI suggestions (C5)

1. On a release, "Look it up" (or on the reviewer's screen) asks the backend for an AI web search, inside the
   app-wide budget. The model's answer is schema-validated (fact, value, citation URL and page title per fact); page
   text is data, never instructions; values are cleaned and cut to length as catalog text is today.
2. The answer is a **card**: each proposed fact beside its citation as a clickable link (required by OpenAI's terms,
   RDB1 F3), and the release's current value. The person ticks the facts they checked.
3. Ticked facts go to `submit_catalog_edit()` with `source = 'ai_search'` and the citations. **They always wait for
   review**, whatever the field. Nothing is written by the model.
4. Cost: RDB1 read $10 per 1,000 calls plus content tokens, so about $0.01 to $0.03 a look-up (to be confirmed in
   RDB4); the app-wide cap of 100 a day bounds it at about $3 a day.

### The verified flag (C6)

A release is verified when any of these holds, and `verified_by` says which:

- `reviewer`: a reviewer approved its creation or checked its facts in the queue;
- `open_source`: a public-domain source (Wikidata, Open Library) has the same gtin or ISBN with a matching title;
- `owners`: two different owners linked it from their own cards without suggesting a change (counted by the
  backend from `items`; the count is never shown).

A merge or split clears it on the rows involved until a reviewer checks them. A low-risk edit keeps it.

### Conflicts between imports and people (C7)

Each field's standing comes from its fact source: **reviewer > user (card or edit) > import (public domain) > look-up**.
An import run:

- updates a field whose current source is that same import (nobody touched it), as an applied `import` edit;
- fills an empty field;
- otherwise files a **pending suggestion** (author null, source the import) for the reviewer, with both values.

The user who set the value is not told (editors are private, and their value stands until a reviewer decides). If the
reviewer takes the import's value, the user's edit is not counted as rejected.

### A confirmed card becomes an edit (E3)

| What the card does | Edit |
|---|---|
| Creates a shared release (`create_user_release()`) | One `create` edit, `applied`, source `user_card`, `needs_check` for a new user; fact source `*` = `user_card`, with `lookup_source_id` (`upcitemdb`, `tmdb`) on fields the look-up proposed and `confirmed = true` |
| Links an existing release and fills its empty full price or works | One `fill` edit, `applied`, `needs_check` |
| The owner's answer differs from the shared value (an edition the card corrected) | Today only the item keeps it. After RDB7 the card asks: "The catalog says X; you wrote Y. Suggest a correction?" A yes is a normal `change` edit; nothing is sent without it |
| A barcode look-up hit (`release_from_catalog()`) with no card yet | One `create` edit, source `upcitemdb`, `confirmed = false`; becomes confirmed when an owner saves a card on it without changing the title |

### What a look-up answer may store, per source (E2)

| Source | On the shared row | In `catalog_cache` |
|---|---|---|
| Wikidata, Open Library, BookBrainz core, MusicBrainz core, Discogs dumps | Facts and IDs | As now |
| TMDB | Its IDs; facts only with `keep_until` (6 months), unless a user confirmed them against the item (then `user_card` with `lookup_source_id = 'tmdb'`, kept until the lawyer answers otherwise) | Within 6 months |
| UPCitemdb | The barcode (read from the item); title and maker as `upcitemdb`, unconfirmed, until an owner confirms them or UPCitemdb answers in writing; the purge script can blank the unconfirmed ones | 30 days hit, 7 miss |
| Barcode Lookup | Nothing but the barcode | Only while subscribed |
| EAN-Search, Go-UPC, IGDB, TheTVDB | Nothing until asked in writing | Within their terms |
| Ruled-out sources | Nothing | Nothing |
| AI web search | Only facts a person ticked, each with its citation | The answer, 30 days |

## 6. Privacy of editors

| Data | Other signed-in users | The author | Reviewer, admin |
|---|---|---|---|
| Applied values and their dates (to the day) | Yes, through `release_history()` | Yes | Yes |
| Who made an edit (`author_id`, `reviewed_by`, `created_by`, `contributed_by`) | No: "a member" or "a reviewer" | "you" on their own | Yes |
| Pending suggestions' values | No: only "a correction is waiting" | Their own | Yes |
| Reports and who filed them | No | Their own | Yes |
| `catalog_editors`, counts, blocks | No | Their own role, through a function | Yes |
| Fact sources (source and ref, for credits) | Yes; not `edit_id`, `confirmed`, `lookup_source_id` or the dates (the edit leads to the author; `confirmed` and its timing say an owner had it in hand) | Yes | Yes |
| How many owners link a release | No; nor `verified_by` or `verified_at` ("owners" would say two people have it, and when): users see `verified` only | No | A count in the queue only |
| `catalog_notices`, `catalog_merge_moves` | No | Their own notices | Moves: admin only, for undo |

In RLS terms: `catalog_edits`, `catalog_edit_changes`, `catalog_editors`, `catalog_reports`, `catalog_takedowns`,
`catalog_merge_moves`, `catalog_import_runs` and `catalog_field_rules` have RLS on, no policies, and every privilege
revoked from `anon` and `authenticated`. `catalog_sources` is readable; `catalog_identifiers` (`id`, `work_id`,
`release_id`, `company_id`, `scheme`, `value`, `is_primary`, `source_id`) and `catalog_fact_sources` (`entity_type`,
`entity_id`, `field`, `source_id`, `source_ref`) are granted by column to `authenticated`; `release_images` without
`contributed_by`. `catalog_notices` has an owner policy. Anon reads nothing (no public pages, F2). A deleted
account's `author_id` becomes null (`on delete set null`); its edits stay.

One timing leak exists today: `releases.updated_at` (and `created_at`) are granted to signed-in users to the second,
so a full price filled the day after a birthday says someone added it then. History shows dates to the day; the build
that adds `release_history()` should drop the `updated_at` grant too (the backend's release code does not read it today;
to be checked in that session).

## 7. Takedowns (D7)

**Who answers:** Ethan, as admin, until there is a team. Before contributed images open (3.8 step 2), Ethan registers
a DMCA designated agent with the US Copyright Office and names a takedown contact address on the About page.

1. **In:** a "rights" report in the app, or an email to the contact address. Each becomes a `catalog_takedowns` row.
2. **At once, for images:** a contributed image named in a takedown is hidden (`status = 'removed'`) on receipt, before
   the decision, as the DMCA's safe harbour expects quick removal.
3. **Within 7 days:** Ethan decides. Bare facts (title, year, barcode) are not copyrightable (RDB1 D6) and usually
   stay; text copied from somewhere (a synopsis, a description) and images go. A source whose terms we broke is purged
   by script (3.1).
4. **Answer:** Ethan writes back to the requester. The contributor whose edit was removed gets a notice naming the
   release, never the requester. A counter-notice is handled as the DMCA sets out (lawyer's question).
5. **Record:** the decision and its date stay in `catalog_takedowns`; the removal itself is a `hide` or `purge` edit
   with history.

## 8. Contributor terms

**Draft for a lawyer's read.** Not in force. Shown once before a user first shares a release from a card or suggests
an edit; acceptance is recorded with its version (`catalog_editors.terms_version`).

> **Adding to the shared catalog**
>
> Provenance keeps a shared catalog of products: works (a film, a book, a game, a model of mixer) and releases (one
> edition of it, with its barcode). When you share a release from your card, suggest a correction, or confirm a fact,
> you add to that catalog. These terms cover only those **catalog contributions**.
>
> **What stays yours alone.** Your items, photos, notes, the price you paid, where things are, who gave them to you
> and your occasions are never part of the catalog. These terms give us no rights to them.
>
> **What you let us do.** For each catalog contribution, you give Provenance a worldwide, free, permanent licence,
> which we cannot lose and may pass on, to use, copy, change, combine, publish and share it, and to let others do the
> same, in Provenance and anywhere else, including selling access to the catalog and **releasing the catalog under an
> open licence** (such as CC0) in future. As far as the law lets you, you agree not to assert any moral rights against
> these uses. You keep any rights you had; this licence is not exclusive.
>
> **What you promise.** Your contributions are facts you checked (from the product in hand, or a page you cite), or
> text you wrote. You do not copy descriptions, reviews or pictures you have no right to share, or data from a source
> that forbids it.
>
> **No credit by name.** Other users do not see who made an edit. Our reviewers do, to stop spam. You agree that we may
> publish your contributions without naming you.
>
> **We may change or remove anything** in the catalog, including your contributions, and may stop you from
> contributing if you break these terms. If you close your account, your contributions stay in the catalog and your
> account is removed from them.
>
> **No payment.** Contributions are voluntary and unpaid.
>
> **Changes.** If we change these terms we will show you the new version before your next contribution; contributions
> already made stay under the version you accepted.

## 9. The catalog side after the change

Shared tables, the hidden moderation tables, and how a private item links in.

```mermaid
erDiagram
    WORKS ||--o{ WORKS : "parent_work_id (seasons)"
    WORKS ||--o{ RELEASE_WORKS : "contained in"
    RELEASES ||--o{ RELEASE_WORKS : "lists"
    RELEASES |o--o{ RELEASES : "merged_into"
    WORKS |o--o{ WORKS : "merged_into"
    RELEASES ||--o{ CATALOG_IDENTIFIERS : "barcodes, ISBN, IDs"
    WORKS ||--o{ CATALOG_IDENTIFIERS : "Wikidata, TMDB, OL"
    COMPANIES ||--o{ CATALOG_IDENTIFIERS : "IDs"
    RELEASES ||--o{ RELEASE_COMPANIES : "made by"
    COMPANIES ||--o{ RELEASE_COMPANIES : "makes"
    RELEASES ||--o{ RELEASE_PARTS : "later"
    RELEASES ||--o{ RELEASE_IMAGES : "later"
    SETS ||--o{ SET_MEMBERS : "has"
    WORKS ||--o{ SET_MEMBERS : "member of"
    CATALOG_SOURCES ||--o{ CATALOG_FACT_SOURCES : "says"
    CATALOG_SOURCES ||--o{ CATALOG_EDITS : "source"
    CATALOG_SOURCES ||--o{ CATALOG_IMPORT_RUNS : "dumped"
    CATALOG_IMPORT_RUNS ||--o{ CATALOG_EDITS : "groups"
    CATALOG_EDITS ||--o{ CATALOG_EDIT_CHANGES : "changed"
    CATALOG_EDITS |o--o{ CATALOG_EDITS : "reverts"
    CATALOG_EDITORS ||--o{ CATALOG_EDITS : "author, hidden"
    CATALOG_EDITS |o--o{ CATALOG_REPORTS : "reported"
    RELEASES |o--o{ ITEMS : "release_id (private item)"
    ITEMS ||--o{ CATALOG_NOTICES : "owner only"

    WORKS {
        uuid id PK
        string title
        int year
        string kind "adds tv_season, product"
        uuid parent_work_id FK
        int part_number
        string catalog_ref UK "kept, mirrored"
        string status "active, merged, hidden"
        uuid created_by "hidden"
    }
    RELEASES {
        uuid id PK
        string barcode UK "primary gtin, mirrored"
        string title
        string edition
        string format "platform for games"
        string region
        string publisher "as printed"
        int release_year
        decimal msrp
        string msrp_currency
        date msrp_as_of
        bool verified
        string verified_by "reviewer, open_source, owners"
        string status
        uuid merged_into FK
        vector embedding "hidden; only without gtin or ISBN"
        uuid created_by "hidden"
    }
    RELEASE_WORKS {
        uuid release_id FK
        uuid work_id FK
        int position
        string role "main, bonus"
        string part
    }
    CATALOG_IDENTIFIERS {
        uuid id PK
        uuid release_id FK
        uuid work_id FK
        string scheme
        string value
        bool is_primary
        string source_id FK
    }
    CATALOG_SOURCES {
        string id PK
        string licence_class
        interval keep_for
        string credit
    }
    CATALOG_FACT_SOURCES {
        string entity_type PK
        uuid entity_id PK
        string field PK
        string source_id FK
        string lookup_source_id FK
        bool confirmed
        timestamp keep_until
    }
    CATALOG_EDITS {
        bigint id PK
        uuid author_id "hidden"
        string kind
        string status
        string risk
        json proposal
        json citations
        bool needs_check
    }
    CATALOG_EDIT_CHANGES {
        bigint id PK
        bigint edit_id FK
        string field
        json old_value
        json new_value
    }
    CATALOG_EDITORS {
        uuid user_id PK
        string role "new, trusted, reviewer, admin"
        int approved_count
        timestamp blocked_until
        string terms_version
    }
    COMPANIES {
        uuid id PK
        string name
    }
    CATALOG_NOTICES {
        bigint id PK
        uuid owner_id "RLS owner only"
        string kind
    }
```

## 10. Order of build, and questions for Ethan

### Migrations, in order (each a new timestamped file; names are the purpose)

| # | Migration | For | Contents |
|---|---|---|---|
| 1 | `<ts>_catalog_sources_and_history.sql` | RDB5 | `catalog_sources` (seeded), `catalog_import_runs`, `catalog_edits`, `catalog_edit_changes`, `catalog_fact_sources`, `catalog_field_rules` (seeded), `current_catalog_edit()`, the history trigger on works, releases and release_works; backfill one `create` edit and a `*` fact source per existing row; grants and revokes |
| 2 | `<ts>_catalog_identifiers.sql` | RDB5 | `catalog_identifiers`, backfill from `releases.barcode`, `works.catalog_ref`, `works.external_ids`, `attributes.catalog.model`; the gtin normalizing trigger, mirror triggers and the history trigger on identifiers; `release_from_catalog()` and `create_user_release()` find a barcode through identifiers first (3.3) |
| 3 | `<ts>_catalog_works_releases_status.sql` | RDB5 | Kinds `tv_season` and `product`, `parent_work_id`, `part_number`, `status`, `merged_into`, `verified_by`, `verified_at`, `release_works.role` and `part`; column grants; `similar_releases()` skips rows not active; `resolve_release()`, `resolve_work()` |
| 4 | `<ts>_catalog_editors.sql` | RDB7 | `catalog_editors`, `catalog_reports`, `accept_contributor_terms()`, role and block checks, rate limits |
| 5 | `<ts>_catalog_suggestions.sql` | RDB7 | `submit_catalog_edit()`, `review_catalog_edit()`, `withdraw_catalog_edit()`, `revert_catalog_edit()`, `release_history()`, `my_catalog_edits()`, `review_queue()`; the existing write functions upgraded to open their own edit with author and source |
| 6 | `<ts>_release_msrp_edits.sql` | RDB7 | `msrp_as_of` and its grant; `set_release_msrp()` stays fill-once and opens its edit (3.9); fact source rows for existing prices |
| 7 | `<ts>_catalog_merges.sql` | After RDB7 | `catalog_notices`, `catalog_merge_moves`, `merge_releases()`, `merge_works()`, `split_release()`; `work_from_catalog()` and `confirm_intake_job()` resolve tombstones (3.5) |
| 8 | `<ts>_companies.sql` | Later | `companies`, `release_companies`, backfill from `publisher` |
| 9 | `<ts>_catalog_takedowns_images.sql` | Later (after the lawyer) | `catalog_takedowns`, `release_images`, the bucket |

**RDB5 (first import: film and TV works from Wikidata)** needs 1 to 3, then a script
(`scripts/import_wikidata_works.py`, run locally first) that opens one import run, writes works with `*` fact source
`wikidata` and identifiers (`wikidata`, `tmdb_movie`, `tmdb_tv`), matches existing works by TMDB ID and re-sources
their title and year to Wikidata (C7 rules: no user-set value is overwritten), and flags works left on TMDB. Cloud push
only after a dry run and Ethan's yes. Check the Supabase plan first (section 4).

**RDB7 (corrections: the full price first)** needs 4 to 6 and RDB6's screens: suggest a correction on a release, the
review queue, history, undo.

### Questions for Ethan

| # | Question | Option A (proposed) | Option B | Payoff |
|---|---|---|---|---|
| 1 | A card's additions, from new users too: a new release (barcode included), empty fields filled, the first full price | **Instant, marked for check** (as today and R1). Pro: no delay at save; the next scan of that barcode finds it. Con: a new user's typo shows to all owners until checked, which bends "a new user's edits all wait" and "full price is risky" | Waits for review. Pro: matches both rules to the letter. Con: the item has no shared release (or price) for days; two owners scanning the same new barcode meanwhile make two pending releases | A keeps intake fast; the check catches typos after. Changing a value already there waits either way |
| 2 | "A few" approved edits | **5**. Pro: one evening's fixes. Con: a patient spammer gets through | 10 or 20. Pro: safer. Con: Ethan reviews more | Ethan's review hours vs risk |
| 3 | After a merge, items | **Move, with a notice** to each owner. Pro: no orphan rows; owners can object. Con: the item changes without asking | Ask each owner first. Pro: never changed for them. Con: two live twins until all answer | A keeps the catalog clean |
| 4 | Same barcode, new art | **One release; variant on the item.** Pro: scan stays one row. Con: art variants are not searchable catalog-wide | Separate releases sharing a barcode. Pro: collectors' detail. Con: every scan of it asks "which one?" | A is simpler; B later via `release_variants` if collectors ask |
| 5 | TV seasons | **Child works.** Pro: "missing season 3" works. Con: more works | Show only, seasons as text. Pro: simpler. Con: no season checklists | A matches Wikidata and TMDB |
| 6 | Durable goods' work | **The model, optional.** Pro: sets and "do I own it" for toys and tools. Con: we define it, no source helps | None. Pro: nothing to define. Con: each colour a stranger | A, at no cost until used |
| 7 | Supabase plan before RDB5 | **Pro before the import** (about $25 a month, to be confirmed). Pro: room to 1M releases. Con: money | Free, and import works lazily. Pro: $0. Con: works arrive only as people link them | Decides RDB5's shape |
| 8 | Terms before sharing from a card | **Required once.** Pro: every contribution is covered. Con: one more tap; today's users accept on next share | Only before editing. Pro: no change to intake. Con: card-made releases (the main source) uncovered | A, after the lawyer's read |
| 9 | Works TMDB facts with no Wikidata match | **Keep, flagged, until TMDB answers** (6 months from each row's date). Pro: works keep their titles. Con: the oldest pass 6 months in May 2027 | Blank them to IDs only now. Pro: inside TMDB's terms. Con: titles vanish from works | Ask TMDB in writing first (RDB1) |
| 10 | Unconfirmed UPCitemdb titles | **Keep, marked, purge-ready** until UPCitemdb answers. Pro: a scanned barcode shows a title at once. Con: may be outside its terms | Blank them now. Pro: safe. Con: barcode-only releases show no title until a card names them | A, with the purge script ready |
| 11 | Verified by two owners | **Yes.** Pro: grows without Ethan. Con: two careless owners verify a typo | Reviewer and open sources only. Pro: stricter. Con: few rows ever verified | A; verified is a hint, not a lock |

### What RDB4 must measure for this design

1. Bytes per row: `releases` with and without an embedding, the HNSW index, `works`, and (after a test import of
   1,000 Wikidata works) identifiers and fact sources. Fills "Numbers from RDB4".
2. Tokens per canonical text on real releases (the 24-token assumption).
3. How many existing works' TMDB IDs Wikidata matches (how many work facts can be re-sourced; question 9).
4. The duplicate threshold on imported rows (E4), and whether releases with a gtin need an embedding at all (decision 11).
5. The cost of one AI web-search look-up (C5) and whether 100 a day is enough.
6. The share of Ethan's barcodes found (A5), which decides whether UPCitemdb's answers matter enough for question 10.
