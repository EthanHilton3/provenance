## F5: a box set links all its films (built, waits for Ethan's check)

Branch `f5-film-sets`, stacked on `p1-multi-photo` at a1e37c9 (batch run B, part 2; P1 not merged yet). Builds
[S13_FIXES_PLAN](../docs/S13_FIXES_PLAN.md) F5 (EVALUATION fix 3).
Migration: `20261203220000_release_sets.sql` (local only). Intake prompt: unchanged (v4).
Commit: see the branch (one commit). PR: none yet.

### What was built

- **Sets find their TMDB collection** (`backend/app/catalog.py`). When a film title names a set (`names_a_set()`: "The
  Lord of the Rings film trilogy", "... 4-Movie Collection") or the AI's card says `catalog: tmdb_collection` (new
  `collection` flag on `POST /api/catalog/search`, sent by `catalogQuery()`), the search also asks TMDB's
  `/search/collection` with the title cleaned of set words, then once with its franchise (the part before a colon, or
  its first word: "Pokémon Diamond and Pearl" -> "Pokémon") if that finds nothing. The best two collections are read
  with `/collection/{id}` for their films. A collection is a candidate of kind `collection` with `parts` (its films,
  oldest first, only films already out: TMDB lists announced ones) and a detail like "3 films, 2001 to 2003". It is
  listed first, next to the single films and "None of these". `tmdb_collection` is in `REF_RE`; `Catalog.work()` reads a
  collection; the cache keeps each collection with its films and each film by its own ref. Films and shows only, never
  a TV search or a book.
- **Never chosen for him:** a search that looked for sets is always `weak` (nothing preselected), and F3's fix 9 stays
  (a match found after set words were stripped is weak).
- **One choice on the card** (`CatalogMatch.vue`, `lib/catalog.js`). "The Lord of the Rings Collection · Whole set · 3
  films, 2001 to 2003 · TMDB". Picking it lists its films, all ticked, with Tick all / Untick all; untick any film not in
  the box. Saving sends `work: {refs: [...]}` (one ticked film is sent as that film). With every film unticked the card
  says "Tick the films in your box, or pick another choice." and does not save.
- **The database** (`20261203220000_release_sets.sql`). `release_works` already was the join table (initial schema:
  `release_id`, `work_id`, `position`; read-only to signed-in users, nothing for anon); there is no `releases.work_id`.
  The migration adds: positions 1, 2, 3... unique per release; `link_release_works(release, work ids[])` (locks the
  release row; a release that has works keeps them); `create_user_release(..., p_work_ids)` links a set's films in the
  same transaction as the release, under the same S12 advisory lock and similarity re-check; `similar_releases()` also
  returns every work title (`work_titles`). All service-role only, like the S12 functions.
- **API** (`backend/app/releases.py`). `WorkPick` and `WorkLink` take `ref` (a collection's ref means all its films),
  `refs` (2 to 50 films, each a film, show or book ref, each once) or `new`. Every film's facts come from the catalog
  (the cache the search filled, else TMDB), never from the client. Replies carry `work` (the first, as before) and
  `works` (all, in order). New `GET /api/releases/{id}`: a release and its works in order, read as the user.
- **Every read of a release's work** shows all its films: the item page lists "In this box · 3 films" (or "Film"
  and its title for one), as VISUAL_DIRECTION §7.4 asks; the barcode lookup returns `works` and the scan page shows a
  linked set's films and can link a set's films to a barcode release; "This looks like a release that's already in the
  shared catalog" shows "3 films: ..." under a set and no single year.
- **D1 importer** (`scripts/demo/`). A release takes `works: [{ref, title, year}, ...]` (2 to 50, the box's order, each
  checked against the catalog like `work`; never a collection's ref). A barcode release with no works gets the set; one
  with other works stops the run; without a barcode, only a release with exactly these works in this order (and its
  title, format, edition, no barcode) is reused, so a rerun makes nothing twice.
- **Fakes for local walks:** the fake TMDB has `/search/collection` and `/collection/{id}` (the Lord of the Rings
  collection with an announced 2027 film, and a four-film Pokémon collection); the fake model answers a **yellow** photo
  with a 4K trilogy box set (`catalog: tmdb_collection`).

### Decided here (tell me if you want it the other way)

- **No new join table.** `release_works` (with `position`) has been in the schema since S1 and already has the RLS and
  grants F5 needs; the migration adds the functions, unique positions and a positive-position check. There was never a
  `releases.work_id`, so nothing to migrate.
- **The set is one choice, with its films ticked and untickable.** TMDB has one collection for a whole franchise
  (every Pokémon film, every Star Wars film), so a 4-film box would otherwise link 20 films. All ticked by default keeps
  it one tap for a trilogy.
- **A search that looked for sets is always weak**, even for an exact collection name. Nothing in a set search is
  preselected, film or collection.
- **Only films already out** (a release date on or before today) are a collection's films: TMDB lists announced films
  (the fake's 2027 film), which no box holds yet. Films with no date are left out too.
- **At most two collections**, each read once (cached 30 days like other answers): about 2 to 4 more TMDB calls the first
  time a set is searched.
- **The franchise fallback** (the part before a colon, or the first word of a name of three words or more) runs only
  when the cleaned title finds no collection, and keeps only collections whose name (without "Collection") is inside
  the title. Collections must share a content word with the query ("the", "of" and "Collection" don't count). (Review
  findings 2 and 5.)
- **A film-or-show title searches collections only when its set words are about films** ("trilogy", "4 Films",
  "film collection") and it has no series or season words; a film title (kind movie) does whenever it names a set or
  the card says `tmdb_collection`. (Review finding 3.)
- **A set's release has no year** in the duplicate check's text ("year: unknown"): its films have several.
- **`refs` lists films, not collections;** a collection's `ref` alone means all its films (the importer and scan could
  use it; the card always sends the ticked films).
- **The fake model's box set is yellow;** red, green, blue and black are unchanged.
- **The intake prompt is unchanged** (v4): the card schema already had `tmdb_collection`, and the set words in the
  search text are enough. No eval run, no spend.

Two for Ethan to answer:

1. **Is "all the set's films ticked, untick the ones not in your box" the right default** when TMDB's collection is a
   whole franchise (a 4-film Pokémon box out of about 20 films)? The other way: nothing ticked, tick the films in the box.
2. **Should "None of these" on a set still share the cleaned franchise name** ("The Lord of the Rings") as a new
   work, as F2 does? The other way: "None of these" on a title that names a set shares no work.

### Where it differs from the plan

- The plan's "a migration for several works on one release (a join table)": the join table existed; the migration is
  the functions around it (above).
- The plan's "the 3 S13 sets find their collection" is checked against hand-made replies in TMDB's shape
  (`backend/tests/fixtures/tmdb_collections.json`), not live TMDB (no live calls in this batch). The Lord of the Rings
  ids are TMDB's; the Pokémon collection and film ids are made up. The live check is Ethan's (below).
- `/code-review high` is the batch's fresh reviewer, after this record.

### Checks

- DB 175 passed (26 new, `tests/db/test_release_sets.py`: a set's films linked in order; a similar set makes nothing
  and shows every film title; a barcode set keeps its first list; bad sets refused (empty, a film twice, with one work,
  with "none of these"); unique and positive positions; `link_release_works()` once, then kept, and 404; two people
  sharing the same set at once without a barcode (the second is offered the first) and with one (one release, one
  list); two people linking a set to one release at once; confirm with a set release and the owner reading every film;
  signed-in users read a set's links, anon nothing; neither can insert, update or delete links or call the functions;
  `created_by` still hidden), after `npx supabase db reset`.
- Backend 522 passed, 15 skipped (38 new; 34 in `tests/test_release_sets.py`: the 3 S13 sets with 5 search texts find their
  collection and are weak; the announced film left out; collections first, beside the films; the card's hint; no
  collection search for a single film, a show or a book; caching; TMDB down; the release made from the cache's facts
  with `p_work_ids`; a collection's ref; one film still one work; bad `refs` refused before anything is asked; linking a
  set to a barcode release, and a release keeping its works; `GET /api/releases/{id}`; the barcode lookup's `works`; the
  fake catalog's collections. Plus 3 in `test_demo_manifest.py` for the importer's `works` and 1 fake-model colour;
  4 existing tests updated for the new reply shapes and the collection calls).
- Frontend 119 passed (5 new: the set hint, `workPick`, a set with nothing ticked, the films line, the API client);
  `npm run build` passes.
- Browser walk (local Supabase, fake worker, fake TMDB, `EMBEDDINGS_FAKE`, a throwaway local user): two yellow photos
  and a green one. The trilogy card listed "The Lord of the Rings Collection · Whole set · 3 films, 2001 to 2003" first,
  then the four single films (the 2027 one only as a single film), with nothing chosen. Picked the set: three films,
  all ticked; saved. The second trilogy card, set picked, Save: "This looks like a release that's already in the shared
  catalog" with "3 films: ..." under it; Use this one. The green card: Spirited Away preselected as Best match, saved
  as one work. Database: both trilogy items on one release with the three films at positions 1 to 3. Item page (laptop
  and a 390 px same-origin frame): "In this box · 3 films" and the three titles; Spirited Away shows "Film". At 390 px a
  third trilogy card: the set's checklist fits with no sideways scroll; Untick all then Save gave "Tick the films in your
  box, or pick another choice."; None of these showed "Shared as a new title: The Lord of the Rings", Save asked "use
  it?", No, mine is different saved it with one user work. No server errors.
- Paid runs: none. $0 of OpenAI.

### Review (`/code-review high`, a fresh Opus reviewer): 8 findings, 8 fixed

CLAUDE.md's rules all held. Each fix has a test; after them DB 175 passed, backend 529 passed and 15 skipped (7 new),
frontend 121 (2 new), `npm run build` passes. No migration change.

1. **Important. Fixed.** The set's films were sent in click order (untick a film, tick it again, and it went last),
   so `release_works.position` was wrong for everyone. The card now sends the ticked films in the collection's order
   (`setFilms()` in `lib/catalog.js`). Test: `untick a film and tick it again: the set keeps its own film order`.
2. **Important. Fixed.** The first-word fallback went wide ("Princess Mononoke" -> "Princess" -> The Princess Diaries
   Collection first) and spent TMDB calls. The first-word fallback now needs a name of three words or more, and its
   answers count only if the collection's name is inside the title (`keep_fallback()`), scored against the whole
   title; the Pokémon sets still find the Pokémon collection. Tests:
   `test_a_fallback_finds_only_collections_named_inside_the_title`, `test_set_queries` (Toy Story, Princess Mononoke,
   Harry Potter cases).
3. **Important. Fixed.** A film-or-show title with show set words ("Avatar: The Last Airbender The Complete Series")
   was offered a film collection. `wants_sets()`: film titles as before; film-or-show only with film set words and no
   series or season words. Test: `test_a_complete_series_is_not_offered_a_film_collection`.
4. **Fixed.** A typed search kept the AI's set hint; it now sends `collection: false` (`typedQuery()`). Test: `a typed
   search drops the AI's year, ISBN and set hint`.
5. **Fixed.** Collection ranking counted filler words ("of", "the"); it now needs a shared content word. Test:
   `test_filler_words_do_not_make_a_collection_match`.
6. **Fixed.** Linking one film to a release that already holds a set answered with only its first film; it now reads
   every linked work in order. Test: `test_linking_one_film_to_a_release_that_holds_a_set_returns_the_whole_set`.
7. **Fixed.** `catalog_work()` was dead code after `catalog_works()`: removed. Test:
   `test_the_unused_single_work_helper_is_gone`.
8. **Fixed (no test).** The item page's release (and item) answer could land on the next item after a fast switch; a
   late answer for an item no longer open is now dropped. No component test harness: checked by the build only.

### Not checked, and not done

- Real TMDB: whether `/search/collection` finds the three S13 sets with these queries, and the real collections' films
  (no live calls in this batch).
- The scan page's set linking was not walked in the browser (unit tests only). A real phone, the cloud (the migration is
  local only), the real model.
- "None of these" on a set still shares the cleaned franchise title ("The Lord of the Rings") as a new work, as F2 does;
  with the set choice there, that should be rare.
- The item page's films line is plain (U3 restyles it).

### For Ethan to check

1. Live TMDB, about 6 calls on the TMDB key (free): on the local app with real catalogs (`TMDB_URL` unset), a photo of
   the Lord of the Rings 4K trilogy: the first choice should be "The Lord of the Rings Collection · Whole set · 3 films,
   2001 to 2003", nothing chosen. Then the Pokémon Diamond and Pearl 4-movie set and the 4-film Miramax set: they should
   offer TMDB's Pokémon collection (or a closer one), with the right four films among its films to keep ticked.
2. Pick a set, untick a film, save; the item page lists the films you kept, in order.
3. Before the cloud: `npx supabase db push --remote --dry-run` shows P1's and F5's migrations; push only on your yes.

### Later

- If TMDB names some sets in ways the franchise fallback misses, a "Search for" box for sets (today a typed search
  goes through the same set rule when its words name a set).

**Model:** Opus. **Hours:** 0.75: agent time 13:24 to 14:05 on 2026-12-03, batch run B part 2, rounded up. **OpenAI spend:** $0.
