# Provenance: Progress

Current state only. Session records are in [progress/](progress/), linked from [PROJECT_LOG.md](PROJECT_LOG.md).

## Where things are (2026-12-04)

- **S17 final report is merged and submitted** (2026-12-10, PR #77, [report](FINAL_REPORT.md),
  [record](progress/s17-final-report.md)): demo GIFs, diagrams, the class post and the collaboration report. Three bugs
  found while recording are under "Open bugs" (10 to 12).
- **main:** everything through batch run B merged (PRs #25 to #30: P1, F5, T1 to T4), then the B2 plan (#32) and the
  U3 photo-view plan (#31), on 2026-12-03 and 12-04; before them batch run A (F6, F3, D1's tooling, the P1 plan), V2 and
  V3, S13, the sister-app plan and the workflow docs.
- **Cloud database:** 33 migrations applied, through U-check's `20261209100000_reread_intake_job.sql`, pushed on
  2026-12-09 after its merge, a dry run and Ethan's yes (`npx supabase migration list --remote`). U3's
  `20261207100000_photo_turn.sql` was pushed on 2026-12-08 on Ethan's yes. Before U3, the last 20 (batch B2's, C's, C2's and G1's) were pushed on 2026-12-07 after
  a dry run and Ethan's yes ([record](progress/cloud-push-c-g1.md)); until then the local app, whose backend points at
  the cloud, showed only errors. A worker on prompt v4 can run against the cloud. D2 still looks for releases shared
  before F6 from combo text, which a combo save now twins. The app is not deployed (S16). **A migration merged to main
  breaks the local app against the cloud until it is pushed:** push soon after each merge.
- **Batch run B2 is in five stacked PRs** (`f7-set-films`, `t5-look-picks`, `p2-barcode-photos`, `r1-full-price`,
  `u6-front-door`, with Ethan's answers to its questions on the last; [plan](docs/BATCH_B2_PLAN.md),
  [answers](progress/b2-answers.md)): merge in order. Batch run B's twelve questions are
  [decided](docs/sister-app/00-SYNTHESIS.md#decided-2026-12-03-after-batch-b).
- **Batch run C is merged** (2026-12-04, [plan](docs/BATCH_C_PLAN.md)): five stacked PRs, `s14-collections`,
  `s14-occasions-people`, `already-own-it`, `s15-sets`, `s15-set-page` (each part below), merged after main's D5 logs. $0, fakes only. Its seven
  migrations (`20261204120000` to `20261204180000`) were pushed to the cloud on 2026-12-07.
- **Ethan checked batch C** on his laptop (2026-12-04, [record](progress/plan-c-check.md)) and approved mockups of
  his changes, now in VISUAL_DIRECTION (marked "changed 2026-12-04"). **Batch run C2 is planned**
  ([plan](docs/BATCH_C2_PLAN.md)), from main: CK1 (a TMDB collection's set not counting the films I
  own, Merge into… with nothing chosen, Sets opening on All, Done ticks, fold buttons, an Items link, covers from
  anywhere inside, up to 4), CK2 (thank-yous opt-in, dated, confirmed, several at once) and CK3 (an uploaded cover,
  Everything inside with Arrange by and Order, the shared link laid out like a collection). Its three questions are
  answered (below). C2 with G1 as its fourth part is merged and its migrations pushed (2026-12-07). Next: the close-name
  threshold Eval after D1's import.
- **Batch run U** ([plan](docs/BATCH_U_PLAN.md), 2026-12-07, $0, fakes only): three stacked branches, `u1-frame`,
  `u2-add-review`, `u3-item-page`, merged in that order.
  - **U1 built** ([record](progress/u1-frame.md)): the frame. Collections is home at `/`, Items at `/items`; the phone
    has the top bar (the page name fades in, Account), the Collections · Items · Sets tab bar and a floating + that
    hides on scroll; the laptop has the rail with its review notice. Pages opened from a list have a history-aware back
    row; About, the credits and Sign out are in the Account sheet (`/about` opens it). Its review (medium) found 5,
    all fixed with tests. No migration.
  - **U2 built** ([record](progress/u2-add-review.md)): Items' + opens the add-items sheet (Take a photo, Choose photos,
    Scan a barcode, Type it in, with today's counts); picked photos move to its Photos to read step, with P1's stacks
    and P2's barcodes. A Review line at the top of Items (waiting, or being read) opens Review (`/intake`); Items'
    intake cards are gone. Its review (high) found 11, 10 fixed with tests, the last DEMO's wording. No migration.
  - **U3 built** ([record](progress/u3-item-page.md)): the one item page in the spec's order (frame 3b with Turn for this
    view and Full screen, thumbnails and Make main, details, From chips, thank-yous, In sets, In collections; two
    columns on a laptop); full screen with zoom, swipe and keys; Edit as a pull-up sheet (a right panel on a laptop)
    with each photo's Main and Turn, the 409 panel inside; Delete in More. A photo's turn is stored and drawn in every
    tile, thumbnail and the shared link; the worker turns it before the AI reads it. Its review (high) found 8, 7 fixed
    with tests, one not real. Migration `20261207100000_photo_turn.sql` (in the cloud since 2026-12-08, on Ethan's
    yes).
  - **U-check, a fourth stacked branch** (`u-check-fixes`, from `u3-item-page`; [record](progress/u-check-fixes.md)):
    the fixes from Ethan's check of batch U. Upload and read opens Review; a review card's Add photos takes several (up
    to 15) and its added photos come back after a reload (signed again); "Add a photo and read again" under the AI's
    question (the AI reads the card again from up to 4 photos; each extra read, and each Try again, now counts toward
    the daily limit); Edit first in the item page's More. The iPhone picking one photo at a time didn't happen again (a
    test page and the app both pick several on Ethan's phone); no change. A paid check of read again passed (about $0.002).
    Migration `20261209100000_reread_intake_job.sql` (in the cloud since 2026-12-09, on Ethan's yes).
- **G1 built** (batch run C2 part 4, branch `g1-givers`; [record](progress/g1-givers.md), [plan](docs/G1_PLAN.md)): a
  thing has as many givers as gave it, each with their own thank-you, and groups ("Aunts and Uncles") give as the people
  in them at the time and show by the group's name. The From picker is on the add form, Edit (with "Who was in it for
  this gift") and the review card; the item page's From is chips and its thank-yous a card with a row per person, a
  group's people folded ("1 of 3 sent"); a group has its page (`/groups/<id>`, Change who's in it, Rename, Delete that
  keeps its gifts); a person's page has "In ‹group›", "From ‹name›" and a foldable "With ‹group› · N"; Items by Person
  gives a group its own heading and shows a thing under every heading it belongs to. `items.giver_id` and the sent
  state moved, with their data, to `item_givers` (one row per person); the rule is still one function. Migration
  `20261204220000_givers_and_groups.sql` (in the cloud since 2026-12-07). $0. Its review
  (high) found 11, all fixed with tests: an item's columns and its givers save in one transaction (`save_item()`), a
  merge never dates a thank-you, "Show N things" counts each thing once, an empty group can't be picked, deleting a
  group or person gives their things a new version, and a 409 carries the givers. Migration
  `20261204223000_givers_review.sql` (in the cloud since 2026-12-07).
- **Deleting a user works again** (a bug from S14a, fixed in G1's branch; [record](progress/g1-givers.md#also-fixed-a-bug-from-s14a)):
  the auth service's delete failed on the collections triggers, which ran as the auth role. They run as definer now.
  Migration `20261204224000_auth_delete_triggers.sql` (in the cloud since 2026-12-07).
- **S14a built** (batch run C part 1, branch `s14-collections`; [record](progress/s14a-collections.md)). Collections nest
  two deep (a trigger refuses a third level and a loop, under a per-owner lock), their counts (Collections inside · Things ·
  Sets, every level below) and mosaic come from one query, and Collections (a top-bar link until U1), a collection's
  page (Add menu, More: Rename, cover photos, Move, Share by link, Delete) and the public `/s/<link>` page are built with
  the shared `ListTop`, `Tile`, `TileGrid` and `TickList`. Its review (high) found 10, all fixed with tests: one lock
  order for moves (through `move_collection()`), a collection of hundreds of things opens, the shared page refreshes
  expired photo links. Migrations `20261204120000_nested_collections.sql` and
  `20261204130000_collections_review_fixes.sql` (in the cloud). $0.
- **S14b built** (batch run C part 2, branch `s14-occasions-people`; [record](progress/s14b-occasions-people.md)); with it
  **S14 is done**. Items groups by Category · Occasion · Person (the shared list top, groups that fold, kept per grouping
  on the device; "No occasion" and "Not a gift" last); an occasion's and a person's page (`/occasions/<id>`,
  `/people/<id>`, from each group's Open link) with its things as tiles, Rename, Merge into… and Delete (the things are
  kept); "Thank-yous to send · N" ticks save through the item's version check. People have an API now. Merging runs in
  one database function per kind (both rows locked, another owner's refused, never into itself). Its review (high) found 6, all fixed with tests: a merge no longer stalls against a save or a card confirm in another
  tab. Migrations `20261204140000_occasions_people.sql` and `20261204150000_occasions_people_review_fixes.sql` (local
  only). $0. No screen sets a giver yet (D1's import and the API do).
- **Already own it? built** (batch run C part 3, branch `already-own-it`; [record](progress/already-own-it.md)). Before
  saving, the photo card, the barcode card (right after the scan), each group grid row ("You have this", the row stays
  ticked) and add by hand ask "You have this already: ‹name›, ‹how›" (the same release or barcode, the same film in
  another release, a close name in the category) with Save another copy, Open the one I have (a new tab) and, on a photo
  card, Discard this photo; never a block, and Save asks once more for a match another tab saved meanwhile. My own items
  only (`owned_matches()` under RLS); `works_i_own()` is ready for S15. The close-name threshold is a placeholder (0.45,
  `OWNED_NAME_THRESHOLD`) until the Eval after D1's import (`scripts/owned_threshold.py`). Its review (high) found 8,
  all fixed with tests: a card with a release or film never asks by name (Toy Story 3 isn't Toy Story 2), Save another
  copy waits while the card can't save, a scan miss asks by its barcode. Migrations
  `20261204160000_already_own_it.sql` and `20261204170000_already_own_it_review_fixes.sql` (in the cloud). $0.
- **S15a built** (batch run C part 4, branch `s15-sets`; [record](progress/s15a-sets.md)). Sets are private or catalog
  (Ethan, 2026-12-04): a set someone makes is owner-only and its pieces are names, never shared works; ready-made sets
  are shared and written only by the server. The Sets tab (a top-bar link until U1): set tiles with "8 of 13 · 62%"
  from one query (`set_progress()`, reusing AO's `works_i_own()` plus pieces filled by hand), Filter and sort (Show, a
  Done range, two steppers, five sorts). New set finds catalog sets and TMDB collections (through the catalog service;
  a collection becomes one shared set however many add it, even at once) or makes your own with numbered pieces and a
  tick to fill one. Migration `20261204180000_private_sets.sql` (in the cloud). $0.
- **S15b built** (batch run C part 5, branch `s15-set-page`; [record](progress/s15b-set-page.md)); with it **S15 is done**.
  A set's page (`/sets/<id>`, from the Sets tab's tiles): Have · Still need · Done, "In your collections", search, the
  pieces in number order with **missing tiles in their place**, a missing tile opens "Fill this piece", and More has
  Rename and Delete for your own set or Remove from my sets for a ready-made one. The item page now has **In sets** (name,
  "8 of 13", a strip, "This box is #4 to #7 · still need #1, #2, #3, #8 and #9", Add to a set) and **In collections**
  (a chip with the full path, Add to a collection), as components for U3 to move. Only sets on your Sets tab count (one
  function, for Ethan to confirm). A thing you filled a piece with by hand can be taken back out from the item page ("Take it
  out of this set", for Ethan to confirm). The queue load test (100 photos, 2 fake workers, $0) passed: each job done once, none
  lost or claimed twice, about 4 s ([LOAD_TEST](docs/LOAD_TEST.md)). No migration. $0.
- **CK1 built** (batch run C2 part 1, branch `c-check-fixes`; [record](progress/ck1-check-fixes.md)), the fixes from
  Ethan's check of batch C. A TMDB collection's set counts the films you own: the cause was sets seeded by the S15b walk
  with made-up pieces, reused by Add; now both paths make films by their TMDB ids through one function, the database
  refuses a collection piece that isn't a TMDB film, and a repair relinks broken sets. Merge into… starts with nothing
  chosen; Sets opens on All, closest to done; the Done range has ticks; Fold all and Open all are two buttons; an Items
  link in the top bar (under 430 px it steps out like About; the wordmark goes to Items); covers in their own table,
  up to four from anywhere inside, a 2 × 2 mosaic; a collection's Sets count only counts my tab's sets; "Remove from
  this collection" on the item page's chips. Its review (high) found 3, all fixed with tests: the wordmark keeps its
  word, a cover thing that leaves a collection stops being a cover, a piece the repair left can be renumbered.
  Migrations `20261204190000_check_fixes.sql` and `20261204193000_check_fixes_review.sql` (in the cloud). $0.
- **CK2 built** (batch run C2 part 2, branch `c-check-thanks`; [record](progress/ck2-thank-yous.md)): thank-yous are
  opt-in. An occasion has "Thank-yous for this occasion" (on from the start for weddings, showers and graduations, the
  two new kinds); a gift follows it unless its page sets "Needs a thank-you" for that one. An occasion's or a person's
  page shows every thing as tiles under a Thank-yous section: to send and Sent fold (Sent folded, each with its date),
  Select ticks several, and marking sent or undoing asks first in a sheet that starts on Cancel ("Sent on", today
  unless changed). Several at once is one call, all or none, a conflict naming which. The rule is one SQL function,
  `needs_thank_you()`, for G1 to replace. Migration `20261204200000_thank_yous.sql` (in the cloud). $0.
- **CK3 built** (batch run C2 part 3, branch `c-check-views`; [record](progress/ck3-collection-views.md)): a collection
  can have an uploaded cover photo (cleaned like item photos, private in my folder), filling its tile while set;
  removing it brings the chosen things back. A collection's page has the Show switch, By collection · Everything inside,
  with Filter and sort's Arrange by (Collection, Category, Item) and Order (A to Z, Z to A, Newest, Oldest), kept per
  collection on the device. The shared link is laid out like a collection's page: stat row, Show switch, Collections
  inside as tiles that open inside the link (`/s/<token>/<id>`, a back row), through `shared_collection_tree()`
  (catalog-safe fields only, no dates; an id outside the link is "This link doesn't work any more"). Reviewed
  (`/code-review` high, 9 findings fixed). Migrations `20261204210000_collection_views.sql` and
  `20261204213000_collection_views_review.sql` (in the cloud). $0.
- **Done:** S1 to S13, the category redesign, W1, W2 and W3 (the S13 fix plan). Records: PRs #1 to #9, PROJECT_LOG rows, [S13](progress/s13-intake-eval.md).
- **F1 merged** (S13 fixes 1, 7, 4; [PR #14](https://github.com/EthanHilton3/provenance/pull/14),
  [record](progress/f1-picklists.md)). Intake prompt v2 (now v3, measured in F3).
- **F2 merged** (S13 fix 2: new shared works take a cleaned title, and the format rewrite;
  [record](progress/f2-work-titles.md)). No migration.
- **F6 merged** (two formats on one disc: 4K UHD + Blu-ray, Blu-ray + DVD; [record](progress/f6-combo-formats.md)).
  Migration `20261203081434_category_tree.sql`, in the cloud. Intake prompt v3. Tree changes now go in a new generated
  migration (`scripts/build_category_migration.py --new`).
- **F3 done** (eval of prompt v3 and 1,024 px; [record](progress/f3-eval.md), [EVALUATION](docs/EVALUATION.md#re-run-on-prompt-v3-and-1024-px-2026-12-03-f3)).
  $0.15 of OpenAI. Fixes 1 and 7 confirmed with the real model; scores are the same as S13 within noise (exact item 9
  of 26 against 11; as is or 1 edit 18 of 26 in all three). 1,024 px reads the discs the same, so **the edge stays 768 px**.
  The harness has `--edge` and `--tag`. F3's review fixed a wrong strong match on a film set (fix 9: a match found
  only after set words were stripped is now always weak).
- **D1 tooling done** (the add-only demo importer, its manifest format and an offline test; [record](progress/d1-import-tool.md),
  [format](scripts/demo/README.md), [DEMO](docs/DEMO.md#demo-account-d1)). Adds through the real API in-process, never wipes
  or touches a password, skips what is there (a rerun adds nothing), checks every catalog id's title and year, local-only
  unless `--allow-remote`. The `inherited` occasion kind is fixed. Tried on local Supabase with fakes and a throwaway user,
  run twice. Real manifest, photos and cards are gitignored and do not exist yet. Next: P1 (stacked photos, so the
  manifest's jobs can list several), Ethan's photos and manifest, recording the cards (about $0.18), the local import (`npx supabase db reset` first), then D2 on the cloud.
- **P1 built** (several photos of one item, in batch run B; [record](progress/p1-multi-photo.md),
  [plan](docs/MULTI_PHOTO_PLAN.md)). Stack 2 to 4 photos of one item ("Same item", or "+ Another photo of this item"
  after a shot) and the AI reads them in one call for one card; "Add photo" on the card adds photos it doesn't read;
  every photo goes on the item, the main one (changeable) first. Migration `20261203193000_multi_photo_stacks.sql`
  (in the cloud); the daily limit now counts photos. Intake prompt v4: the S13 26 re-run scores the same as v3 within
  noise ($0.07, [EVALUATION](docs/EVALUATION.md#re-run-on-prompt-v4-2026-12-03-p1)); stacks not measured (no answer key
  for pairs yet). The D1 manifest's jobs take `photos[]`.
- **F5 built** (a box set links all its films, in batch run B; [record](progress/f5-film-sets.md)). A film title that
  names a set, or a card that says `tmdb_collection`, also searches TMDB's collections; the card offers the whole set
  as one choice (never preselected), its films ticked and untickable, beside the single films and "None of these". One
  release, all its films in order (`release_works`); the item page, the barcode lookup, "use it?" and the D1 manifest
  (`works: [...]`) handle several. Migration `20261203220000_release_sets.sql` (in the cloud). Prompt unchanged (v4), $0.
  Checked against TMDB-shaped fixtures; the live TMDB check is Ethan's. **Next: D1's import.**
- **F7 built** (a box set's films from the box, in batch run B2; [record](progress/f7-set-films.md)). The films printed
  on the box (`bundle_contents`) decide them: picking a TMDB collection ticks only the films the box lists (no match:
  nothing ticked; no list at all, as on the scan page: all, as in F5); with no collection, or "None of these", **Films
  in this box** looks each one up alone (strong ticked, weak a Not sure question with Skip, Add a film). "None of these"
  on a box of films never makes a work (card and API); the release is still shared, with its ticked films or none. No
  migration, prompt unchanged (v4), $0; fakes only.
- **T5 built** (the look picks, in batch run B2; [record](progress/t5-look-picks.md)). Every sheet's header is Continuity's:
  the title at the left, a round 44 px close button at the right, no "Cancel" in the header (a confirm keeps its two bottom
  buttons); the Edit panel's blur and dim, already built, are now the spec's words. `faint` has more contrast (light a touch darker, `#5E645C`; dark a touch lighter, `#9795A1`)
  and the colour check no longer exempts faint on `raised`. New hints: Add from photos says front and back is enough, the
  camera shows "2 of 4 · front and back is enough", a review card's Add photo slot says those photos are not sent to the AI,
  and Scan a barcode says "Most exact, if it has one." No migration, $0.
- **P2 built** (barcodes read off photos, and the daily counters, in batch run B2; [record](progress/p2-barcode-photos.md)).
  Add from photos reads a barcode off each photo on the device (the scan page's decoder, no network, no AI); a stack
  takes the first code its photos show and its tile says "Barcode read" ("Many items" never takes one; one code per
  stack). The worker looks the code up first, through the scan page's own lookup and budgets, as the job's owner, once
  per job; a hit is offered on the card ("Found by barcode ... read off the photo") and linked only on **Use it**
  ("Not this one" drops it; Save waits for one of them; Ethan, 2026-12-04), a miss or a spent budget changes nothing; a scan miss is never looked up again. Items shows "Photos
  read today: N of 200" and "Barcode lookups today: N of 20" under the two buttons, when one frees up at the limit, and
  when lookups are paused for everyone. Review: 9 findings, 9 fixed (a busy minute is asked again, the link's note
  shown, the release's format taken, a capped wait). Migrations `20261203230000_barcode_photos.sql` and
  `20261203233000_stack_barcodes_guard.sql` (in the cloud). Prompt unchanged (v4), $0; fakes only.
- **R1 built** (full price on the shared release, and the tag and gift icons, in batch run B2;
  [record](progress/r1-full-price.md)). A release has a full price (`msrp`, `msrp_currency`, ISO 4217, both or
  neither; the app sends USD only for now): a catalog fact every signed-in user reads, written only by the service-role `set_release_msrp()`, which
  fills it once and keeps it (`create_user_release()` takes it too). The review card, the scan page and the item's Edit
  have "Price paid" (private) and, when the item has a release, "Full price" beside it, read-only once the release has
  one ("$59.99, from the shared catalog"); a save that finds a price already there says it was kept. The item page shows
  Price paid, Full price and "You paid $39.99 · $20.00 off (33%)" in `good` with the tag icon, and "From" (giver and
  occasion) and "Thank-you" with the gift icon. A full price is more than 0 and at most 1,000,000, and one that can't be
  saved holds the Save. Review: 8 findings, 8 fixed. Migrations `20261204000000_release_msrp.sql` and
  `20261204001000_release_msrp_positive.sql` (in the cloud). Prompt unchanged (v4), $0; fakes only.
- **U6 built, front door only** (the front page and the log-in page, in batch run B2; [record](progress/u6-front-door.md)).
  A signed-out visitor to `/` lands on **/welcome** (Continuity's order: a top bar that stays put with the jar, the
  wordmark and a green **Log in**; the hero with the big bell jar, above the headline on a phone and 300 px to its right
  on a laptop; "How it works" in three steps with sample pictures; the three tab cards; "Private by default."; a closing
  Log in with TMDB's logo and notice, and Open Library; no IGDB until games have a catalog). Fixed sample data, no server calls. Any other private page
  signed out goes to **/login** and back; signed in, /welcome and /login go to Items; sign out lands on /welcome.
  The log-in page has the wordmark back to the front page, an 80 px jar over "Welcome back" (a panel with the big jar
  from 1024 px) and the Log in | Create account switch. One green Log in button everywhere. `/signin` redirects to `/login`.
  No migration, $0. U6's polish and deleting the legacy CSS stay open (After Dec 10).
- **T1 built** (Tailwind and the base of the Ledger look, in batch run B; [record](progress/t1-tailwind.md)). Tailwind 3.4
  with Continuity's role-colour preset; `theme/schemes.css` holds Ledger in light and dark (following the device); the old
  CSS variables are swept to roles; Fraunces and Inter; `scripts/check_colors.mjs` runs first in `npm run build` (4.5:1 in
  both schemes, no hex, palette class or `dark:`); `.field` is now `.form-row`; the bell jar is in the top bar and is the
  favicon. Looks as before apart from fonts, palette and logo. No migration.
- **T2 built** (Continuity's component layer, stacked on T1 in batch run B; [record](progress/t2-components.md)). Every button,
  card and field restyles from `style.css` with no template edits (`.btn*`, `.lit*`, `.card`, `.field` with `.input` as its
  alias, `.form-row` labels); page titles are `.page-title` and `<main>` is `page-col` (`page-col-wide` for the review screens);
  `Icon`, `TabIcon` (collections, items, sets, plus the badged two), `Button` and `Card` exist, the inline SVGs and text
  chevrons are gone, and `/kit` (dev only) shows them in light and dark. No migration.
- **T3 built** (feedback primitives, stacked on T2 in batch run B; [record](progress/t3-feedback.md)). `Message` (all 37 `.notice`
  uses; every one has an icon and a stop is an alert), `StatusChip`, `Chip` (the follow-up and Sealed/Opened answers),
  `Skeleton` (every "Loading…", with a 58 px `thumb-row`), `ProgressBar` (the upload bar), `Segmented` (sign-in, Sealed?, "Each
  photo shows") and `Switch` (in `/kit` only) exist; the legacy `.notice*`, `.seg*` and `.chip*` rules are gone; reduced motion
  stops the shimmer and the bar fill. No migration.
- **T4 built** (sheets, menus and rows, stacked on T3 in batch run B; [record](progress/t4-sheets.md)). `Sheet` (a pull-up sheet
  with the title left and a round close button (as Continuity's; T4 first built Cancel left and the title centred, changed in T5); a 560 px centred dialog from 1024 px; an Edit panel variant for U3; Tab trapped, one
  Escape stack, focus back to the opener, swipe at 110 px or a flick), `ConfirmSheet` (replaces the old one; a delete starts on
  Cancel; its error is a stop message in the body), `Menu` (the item page's More: Edit, Delete), `ListRow`, `DetailList` and
  `DetailRow` (the item page's fields), `Thumb` (58 px, radius 10, tinted fallback; Items' rows use it); all in `/kit`. No
  migration. T1 to T4 are done in batch run B. **Next: D1's local import once Ethan has photos and a manifest, then S14 / U1.**
- **V1 done (five rounds):** the concept canvas is published, private to Ethan ([record](progress/v1-concepts.md)).
  Round 2 has D Showcase, E Tag and ledger and F Poster, all with B's set slots, big photos and several photos per
  item. Ethan picked D, with item frame 3b.
- **V2 and V3 done (six rounds, Dec 3):** the look is locked in [VISUAL_DIRECTION.md](docs/VISUAL_DIRECTION.md)
  ([record](progress/v2-direction.md)). Ledger only, the bell jar with a gem, tabs **Collections · Items · Sets** (no Add
  tab; a floating + instead), a top bar on every page, one item page, Edit as a pull-up sheet, collections nested two
  deep. S14 and S15 are rewritten to match and re-estimated (DESIGN.md build plan).
- **V4 done (Dec 9):** Items and Collections that wow, mockups on a private canvas ([record](progress/v4-wow-mockups.md)).
  Ethan picked row E: today's spec plus **cutouts** (chosen per photo, made by a free local model, BiRefNet, about 42 s
  a photo, with a progress line on the item page), **framing** per photo for the cutout and the photo as taken,
  **tiles that grow** into the item page and a collection's new cover band, **photos as slides** (swipe, arrows),
  **Just added** on Items, the colour wash and "15 things" on collection tiles. In VISUAL_DIRECTION ("changed
  2026-12-09", §6.4 new); no token changes. CLAUDE.md E gains the cutout worker's one exception. Builds next as V4a
  then V4b (below).
- **V4a built** (branch `v4a-cutouts`, from main; [record](progress/v4a-cutouts.md)): a **Cut out** switch per photo
  on the add form, the review card and Edit (the main photo's on); a local worker, `python -m app.cutouts`, takes the
  background off with BiRefNet (no OpenAI, about 30 s a photo on the laptop's CPU, one at a time, main photos first;
  `backend/requirements-cutouts.txt`, the model file not downloaded by it); the item page's progress line, pulse and
  dots, "Waiting for the cutout worker", Try again and a 250 ms cross-fade; tiles, collection covers and the shared
  link show the cutout on its tint with a shadow. Framing is stored (for V4b) but not yet set anywhere. $0, fakes and
  one free real run. Migration `20261209120000_photo_cutouts.sql` (**pushed to the cloud on Ethan's yes, 2026-12-09**; the
  dry run showed only that one migration, so the cloud is up to date).
- **V4b built** (branch `v4b-look`, from main; [record](progress/v4b-look.md)): the look, no migration. Tiles **grow**
  into the item page's photo frame and a collection's cover band with a View Transition (320 ms, reversed on Back, a plain
  change under reduced motion); a tile press scales to .97; the item page's photos are **slides** (swipe on a phone,
  arrows and arrow keys on a laptop, "Main photo · 1 of 8", dots, a thumbnail row that follows) with a **Cut out · As
  taken** switch there; the colour wash; **Just added** on Items; the collection **cover band**; "15 things" and
  "Collections inside"; and **Adjust** in Edit (pinch or drag, a laptop slider, Reset, Done) saving the framing V4a stored.
  $0, fakes only.
- **V4 check fixes** (branch `v4-check-fixes`; [record](progress/v4-check-fixes.md)): from a browser walk of V4 on Ethan's own data. A grow
  now starts in under 0.15 s (it froze the page for about a second while the item or collection loaded): the tapped tile's picture is
  handed to the page it opens, which draws a stand-in frame or cover band at once. The in-app Back link now shrinks home (the
  lists draw what they showed last, kept in memory and cleared on sign-out). The item page no longer scrolls sideways on a
  phone; the thumbnail row has no scrollbar and Just added a quiet one; the back link says `‹ Nintendo`. No migration, $0.
  Next: mockups for reordering photos in Edit (first is main, with a star) and press and hold on tiles (select several, then
  move, remove or delete), before any build.
- **V4c built** (branch `v4c-items-tiles`, merged after V4's check fixes; [record](progress/v4c-items-tiles.md)):
  Items' groups are **tiles** (no more rows), and every small picture of a thing (folded peeks, thank-you rows, the tick
  list, set pickers) shows its **cutout**, framed over its tint; photo strips stay photos. A tile whose link ran out asks
  again. Spec change dated 2026-12-09; U4 trimmed to search and filters. No migration, $0, fakes only.

## Next, in order (to the Dec 10 deadline)

From DESIGN.md "Order from here (2026-12-02)"; detail in the
[sister-app plan](docs/sister-app/00-SYNTHESIS.md#schedule-to-dec-10-visual-first).

Re-planned 2026-12-03 after batch B: Ethan aims to finish by **Mon Dec 7**. Done: W1 to W3, V1 to V3, T1 to T4, F1 to
F3, F5, F6, P1, D1's tooling.

| Day | Work |
|---|---|
| Dec 3 night | **Batch run B2** ([plan](docs/BATCH_B2_PLAN.md)): F7 (a box set's films from the box), T5 (the look picks), P2 (barcodes read off photos, daily counters), R1 (full price on releases, a migration), U6 (front page and log-in, moved up; built) |
| Dec 4 | Merge #25 to #30, then B2's PRs; cloud push for B2's migrations; phone and desktop checks; **batch run C** (S14, Already own it?, S15; [plan](docs/BATCH_C_PLAN.md)) |
| Dec 5 | **Batch run C2 with G1** (several givers and groups, [plan](docs/G1_PLAN.md)); batch C's checks and the cloud dry run for its migrations; **D1 local import** (after batch C: its `db reset`s would wipe it); the close-name threshold Eval (~0.5 h, $0); U1 (top bar, three tabs, rail, floating +), U3 (the one item page, now with turning photos and full screen; [spec](docs/VISUAL_DIRECTION.md#the-item-page-9-one-for-every-list)) |
| Dec 7 | S16 deploy with D2 (cloud import); S17 report, S18 video |
| Dec 8–10 | Buffer; S19 submit |
| Dec 9 on | **V4a** cutouts and **V4b** the look: merged; V4's check fixes after them; **V4c** items as tiles (no migration) after those. The cloud has V4a's migration (pushed 2026-12-09), so the cutout worker can run on his photos. Not at the same time as batch run D: they share the local database |

**If a day slips, cut in this order:** T3 and T4 polish, then U1, then U3. Never cut S14, S15, S16 or S17 to S19, or
F1, F2, P1 and F5 before D1's import.
S14 and S15 grew in V3 (2.5 to 4 and 4.5 plan hours); Ethan keeps all of both before Dec 10 (Dec 3).
**After Dec 10:** F4 (edition question), U2 (add-items sheet and Review, with P1's stacking), U4 (Items search and filters; its tile was built in V4c), U5 (with P1's photo strip and "Add photo"), U6's polish and the legacy CSS, D3 and D4 if not done, W4 (review
catch-up, S9 to S12).
**Consistency audit** (2026-12-09, [doc](docs/CONSISTENCY_AUDIT.md)): 21 findings by payoff, with what touches batch E.
Its #1 and #2 (every item at once; the 1,000 cap on tick lists) go with E1, #4 (one FoldGroup) at the start of E2, and
#3 (one single-pick list) and #6 (the place words) with E4's mockups. Its 375/1280 px walk was done in the map session
(2026-12-11): every check confirmed its finding.

## Waiting for Ethan's check (by hand)

- V4c items as tiles: Items' tiles and folded peeks with real cutouts, an occasion's thank-you rows, the tick list and a
  set's piece picker, a framed thing's thumbnail beside its tile ([record](progress/v4c-items-tiles.md#for-ethan-to-check)).
- V4b the look, on the phone and the laptop: the grows (an Items tile, a row, a collection tile, and Back), the slides and
  Cut out · As taken, Just added, the cover band, Adjust in Edit with a real pinch ([record](progress/v4b-look.md#for-ethan-to-check)).
- V4a cutouts, with the worker running: a new thing's main photo cut out and cross-faded in,
  the review card's switch, Edit's switch off and on, "Waiting for the cutout worker" with the worker stopped, a
  collection's cover and a shared link ([record](progress/v4a-cutouts.md#for-ethan-to-check)).
- Batch run U: U1 the frame on the phone (the tabs, Back keeping your place, the + on scroll, Account; Save and Cancel
  above the tab bar while editing) ([record](progress/u1-frame.md#for-ethan-to-check)); U2 the add sheet's counts, a
  stack, the close question, the Review line updating by itself, a barcode miss to a photo, the camera's "2 of 4"
  ([record](progress/u2-add-review.md#for-ethan-to-check)); U3: Turn, full screen by hand
  (pinch, double tap, pull down), Make main, Edit in two tabs, Delete, and the "Needs a thank-you" switch beside its
  words ([record](progress/u3-item-page.md#for-ethan-to-check)); U-check, after its migration's push: Upload and read
  lands on Review, Add photos with several, a reload keeps them, read again on a card with a question, Edit in More
  ([record](progress/u-check-fixes.md#for-ethan-to-check)).
- G1: on a wedding gift give it a group and a person; on its page mark one of the group's people sent and undo it;
  in Edit tick someone else in for this gift; Change who's in it on the group's page (the old gifts keep who was in
  it); a person's page with "With ‹group›"; Items by Person; delete a group
  ([record](progress/g1-givers.md#for-ethan-to-check)).
- CK3: upload a cover on a collection inside another and see its tile; remove it; Everything inside with each Arrange by
  and Order; share a collection and open it signed out on the phone, into a collection inside and back
  ([record](progress/ck3-collection-views.md#for-ethan-to-check)).
- CK2: on a wedding's page mark one thank-you sent with another date, then two at once with Select, then undo one; turn
  a birthday's switch on and off; on a gift's page turn "Needs a thank-you" on and off
  ([record](progress/ck2-thank-yous.md#for-ethan-to-check)).
- CK1: the top bar on the phone (the wordmark, Collections, Sets, Sign out; the wordmark goes to Items), a film series
  with its box saved ("3 of 3"), cover photos from a collection inside, Remove from a chip, Sets on All with the Done
  ticks ([record](progress/ck1-check-fixes.md#for-ethan-to-check)).
- S15b: open a set's page and fill a piece from its missing tile; the item page's In sets and In collections; two
  choices: which sets count (only your tab is built) and where "Remove from this collection" goes
  ([record](progress/s15b-set-page.md#for-ethan-to-check)).
- S15a: add a film series from New set, make your own set and fill two pieces, check another account can't see it, and
  two choices: collection Sets counts (the review leans to only sets on my tab), and About leaving the narrow top bar
  until U1 ([record](progress/s15a-sets.md#for-ethan-to-check)).
- S14a: a collection two deep with things at each level (the counts), a shared link opened in a private window on the
  phone, Stop sharing, and two choices: the photo URLs on a shared page, and where "Remove from this collection" goes
  ([record](progress/s14a-collections.md#for-ethan-to-check)).
- T1: the app in light and dark against the old look (fonts, palette and the bell jar should be the only changes), the
  jar's glass edge on paper, the top bar at 320 px, and no box that lost its tint
  ([record](progress/t1-tailwind.md#for-ethan-to-check)).
- On the phone, in light mode: is the palest grey text readable, and does the bell jar's glass show on paper? (Ethan's
  laptop screen washes out very light colours, so this check is on the phone.)
- T2: `/kit` (run `npm run dev`) in light and dark, then Items, an item, Add item, Add from photos and a card: buttons,
  cards and fields should look like Continuity's, the tab icons are the ones you drew, page titles are bigger (34 px)
  ([record](progress/t2-components.md#for-ethan-to-check)).
- T3: `/kit` again (messages, chips, segmented controls, switch, skeletons, the bar), then a wrong password on Sign in, a
  too-long name on Add item and a stack with "Many items" chosen: each shows a message with an icon
  ([record](progress/t3-feedback.md#for-ethan-to-check)).
- T4: `/kit` (sheets, menu, rows, thumbnails; both schemes), then an item: the ⋯ menu (Edit, Delete), Delete starts on Cancel, a
  swipe down on the sheet's handle on a phone, and Escape
  ([record](progress/t4-sheets.md#for-ethan-to-check)). Its Cancel-left question is answered: the header is Continuity's (T5).
- T5: `/kit` sheets (title left, round close, none on the saving or Escape-only sheet), an item's Delete confirm (starts on
  Cancel), Add from photos (the new line, and after a camera shot "1 of 4 · front and back is enough"), Items' Scan a
  barcode card, and the palest grey text in light and dark on your phone ([record](progress/t5-look-picks.md#for-ethan-to-check)).

- F5: live TMDB for the three S13 sets (the Lord of the Rings trilogy, the two Pokémon 4-film sets: their collection
  offered first, nothing chosen), then a set saved with a film unticked ([record](progress/f5-film-sets.md#for-ethan-to-check)).

- F7: the yellow and purple fake photos (DEMO "Box sets from the box"), then a real box's back with the real model and
  live TMDB: are its films listed and the right ones ticked? ([record](progress/f7-set-films.md#for-ethan-to-check)).

- P2: on the phone, Add from photos with a real disc's back (barcode showing): the tile says "Barcode read" quickly
  (the iPhone decodes with the ponyfill: how long does a 12 MP photo take?), and the card offers the release
  ([record](progress/p2-barcode-photos.md#for-ethan-to-check)).

- U6: signed out, open the app on the phone and on the laptop, light and dark: the front page, scroll (the bar stays),
  Log in from the top and the bottom, log in, sign out ([record](progress/u6-front-door.md#for-ethan-to-check)).
  Say if the words or the sample pictures should change.
- B2 answers: a barcode photo's card waits for **Use it**, a card's photo hint says up to 15, Edit's full price has no
  currency picker, the scan page's box set ticks nothing and points to a photo of the back
  ([record](progress/b2-answers.md#for-ethan-to-check)).

- R1: save a card with both prices, open the item (tag rows and the saving line, gift rows once it has a giver), then
  Edit another item of the same release: Full price is read-only ([record](progress/r1-full-price.md#for-ethan-to-check)).

- P1: the camera's "+ Another photo of this item" on the phone, "Same item" and unstack, a real front-and-back stack
  with the real model, Add photo and Make main on a card ([record](progress/p1-multi-photo.md#for-ethan-to-check)).
  For D1's photo shoot: 6 to 10 front-and-back pairs with an answer key, to measure stacks (about $0.02).

- V3: read [VISUAL_DIRECTION.md](docs/VISUAL_DIRECTION.md) against the canvas's "V2: one system" page, and the new S14
  and S15 scopes in DESIGN.md ([record](progress/v2-direction.md#for-ethan-to-check)).
- D1 photos: shot and sorted into `demo-photos/` (gitignored), notes written ([record](progress/d1-photos.md)) and
  order history matched ([record](progress/d1-order-match.md)).
- Purchase history (D5) and the photo review (D1): the merged list is `demo-data/all-purchases.csv` and the notes are
  merged and valid (private; [record](progress/d5-purchase-history.md)). Before D1's import: the bundle price split,
  the questions at the top of the private gaps file, and the blank fields in the notes
  ([record](progress/d1-photo-review.md#for-ethan-to-check)). Also open: one preorder.
- Purchase history, source files in `demo-data/` still to check (after a fix, rerun `demo-photos/build_purchases.py`):
  - Email: rows marked "some sold", and anything wrongly left out ([record](progress/d5a-gmail-purchases.md#for-ethan-to-check)).
  - Nintendo: rows with no line price, and add-ons ([record](progress/d5-nintendo.md#for-ethan-to-check)).
  - eBay: sales marked "probably" or not Ethan's, refunds and noted purchases ([record](progress/d5-ebay.md#for-ethan-to-check)).
  - Textbooks: the four rows ([record](progress/d5-bookstore.md#for-ethan-to-check)).
  - Walmart: rows marked shipped or returned, and which undelivered 2021 orders Ethan has
    ([record](progress/d5-walmart.md#for-ethan-to-check)).
  - Amazon registry gifts: the rows marked returned ([record](progress/d5-amazon.md#for-ethan-to-check)).
- D1 tooling: the dry run on the sample, the manifest format in [scripts/demo/README.md](scripts/demo/README.md), and the
  skip rule (name and category) ([record](progress/d1-import-tool.md#for-ethan-to-check)).
- ~~Phone camera button, HEIC from the phone, the real model and real catalogs on the cloud~~: checked 2026-12-03 on
  Ethan's phone through the tunnel (with F6's combo disc and F3's film-set card). Still open: light mode
  ([PR #4](https://github.com/EthanHilton3/provenance/pull/4), [DEMO S12](docs/DEMO.md#known-rough-edges-2)).
- S11 barcode: real phone camera and iPhone Safari, the tunnel, phone-width layout, real barcode-test photos
  ([PR #5](https://github.com/EthanHilton3/provenance/pull/5)).
- Live UPCitemdb in the browser; one lookup from the backend passed
  ([PR #5](https://github.com/EthanHilton3/provenance/pull/5), [DEMO S11](docs/DEMO.md#known-rough-edges-1)).
- S13: judge's grades not reviewed; group photos not measured; browser file picker; bulk uploads
  ([record](progress/s13-intake-eval.md#for-ethan-to-check)).
- F2: the "Shared as a new title" line on a real card ([record](progress/f2-work-titles.md#for-ethan-to-check)).
- F3: the judge's grades are model grades, not reviewed; run `review.py` if you want corrected scores
  ([record](progress/f3-eval.md#for-ethan-to-check)).
- ~~F6: a real combo disc and the Format choices on the phone; CLAUDE.md E's `--new` line~~: done 2026-12-03.
- ~~F3: a film set shows its films with nothing chosen~~: checked 2026-12-03 on the real app.

## Open bugs

S13 ([fix list](docs/EVALUATION.md#bugs-and-fix-list-by-payoff), by its numbers; planned as F1 to F5 in
[S13_FIXES_PLAN.md](docs/S13_FIXES_PLAN.md)):

1. ~~The model's free text is saved in pick-list fields, and shared.~~ Fixed in F1.
2. ~~With no catalog result, the AI's search text becomes a shared work.~~ Fixed in F2.
3. ~~Multi-film sets find nothing, and a set can link only one film.~~ Fixed in F5 (TMDB collections, one release with
   all its films); the live TMDB answers for the three S13 sets are Ethan's check.
4. ~~Shelf photos file kitchen appliances under Electronics.~~ Fixed in F1; the real model is not measured.
5. Follow-up questions miss editions.
6. Disc format misread at 768 px. Tried at 1,024 px in F3: no better (a Blu-ray box set is still read as DVD, a
   steelbook's format is not read), so the edge stays 768; what helps is a question (F4), not a pixel size.
7. ~~A building set's number is saved as its edition.~~ Fixed in F1, confirmed in F3.
8. ~~Design doc photo sizes.~~ Done.
9. ~~A strong catalog match can be wrong: the Lord of the Rings trilogy photo preselected the 1978 animated film.~~
   Found in F3, fixed in F3's review (F2's set-word stripping; such a match is now weak). Finding every film of a set
   is still F5.

Found while recording the final report's demo (2026-12-10, [record](progress/s17-final-report.md)), not fixed:

10. A book with no Open Library match (Dune) is offered as a new shared title made from the AI's search text, ISBN
    included (like S13's #2, which F2 fixed for other paths).
11. A barcode card's Name is the raw UPC listing ("Metroid Dread: Special Edition Nintendo Switch [Physical]
    045496598013") instead of a clean title.
12. The AI filed a novel (Dune) under Books › Textbooks.

Known rough edges:

- Only the work's title is cleaned, not the release's; some console names are left on a game title on purpose
  ([DEMO F2](docs/DEMO.md#known-rough-edges-4)).
- The local shared catalog holds the F3 eval's rows (and the harness's test users), including a release wrongly
  linked to the 1978 Lord of the Rings film (local only): `npx supabase db reset` before D1's local import.
- Whole-number fields accept decimals ([DEMO S8](docs/DEMO.md#known-rough-edges), DESIGN.md "Backlog, before S16").
- No search or filter on Items ([DEMO S8](docs/DEMO.md#known-rough-edges)); planned as U4.
- A photo added on a review card stays unattached if the card is left open and never saved or discarded (P1).
- A job request that fails can leave a stored photo with no item or job; after a tap the next question moves under the
  finger; a batch's waiting list has no fixed order ([DEMO S10](docs/DEMO.md#known-rough-edges-s10)).
- Group grid rows don't match catalogs or share; single photos can't go to a general category
  ([DEMO S10](docs/DEMO.md#known-rough-edges-s10), [DEMO S12](docs/DEMO.md#known-rough-edges-2)).
- No release view on the item page; two simultaneous scans of a new code can spend two lookups
  ([DEMO S11](docs/DEMO.md#known-rough-edges-1)).
- Some duplicate releases are missed and there is no merge tool; UPCitemdb releases have no embedding
  ([DEMO S12](docs/DEMO.md#known-rough-edges-2)).

## Still for Ethan to decide

- **The app's map into `VISUAL_DIRECTION.md`** (2026-12-11): the dated change proposed in the
  [map record](progress/plan-app-map.md#proposed-change-to-visual_directionmd-not-written-waits-for-ethans-yes) (tabs
  Items · Collections · Sets · Wanted with Items home, the search button and rail field, the View button, the notice
  line, Just added folding). Written once Ethan says yes.

- Still open from batch run B2: where "Most exact, if it has one." sits on Items' Scan a barcode card (a third line, as
  built, or in place of its second line); Ethan decides in the manual check.

Answered 2026-12-04 for batch C2 ([plan](docs/BATCH_C2_PLAN.md#ethans-answers-asked-and-answered-2026-12-04)): only
sets on his Sets tab count, everywhere; "Remove from this collection" is in CK1; G1 builds the From picker.

Answered 2026-12-04 for batch C ([plan](docs/BATCH_C_PLAN.md)): a set someone makes is **private**; Already own it?'s
close-name threshold is a **placeholder** (0.45) until an Eval after D1's import.

Answered 2026-12-04 ([record](progress/b2-answers.md)): a box with no list from it ticks no film, and the scan page
says a photo of the back ticks them; no collection hides the single films (kept); a card takes 15 added photos; a
photo's barcode hit waits for **Use it**; full price is USD only; a shared full price stays fill-once for now; no IGDB
credit yet; a signed-out private page goes to log-in and back (kept).

Decided 2026-12-03 in V2 ([list](docs/sister-app/00-SYNTHESIS.md#decided-2026-12-03-in-v2)): the Showcase look in
Ledger, the bell jar with a gem, tabs Collections · Items · Sets with a floating +, Edit as a sheet. These replace the
Dec 2 tabs. Still in force from Dec 2: no invented demo details, stop on "Saved", cleaned work titles.

## Later

- Mascot, Continuity's six themes in an Appearance picker, 30-day trash ([plan](docs/sister-app/00-SYNTHESIS.md#decisions-still-open)); date, unit and
  required field types (DESIGN.md "Backlog, before S16").
- Catalog cover art as an optional extra picture on an item (TMDB posters, Open Library covers), never replacing the
  owner's own photo; check each source's terms first (from V1).
- TMDB needs a separate agreement before commercial use ([DEMO S12](docs/DEMO.md#known-rough-edges-2)).
- **Provenance's own release database** (Ethan, 2026-12-04): every release in the world, films, TV, books and video
  games, built by its users: anyone can suggest an edit or a correction to a shared release (including a full price,
  today filled once) and the catalog is made by everyone together, as Discogs and MusicBrainz are. Where the data comes
  from: users' confirmed cards (already), open data that may be imported in bulk (check each licence), APIs for
  look-ups only within their terms (TMDB, IGDB, UPCitemdb), an AI web search only as a suggestion a person confirms,
  never scraping a site that forbids it. **First step: a Plan session that plans the planning** (the questions to
  answer, the sources to check, what to read), after Dec 10.
- **Gifting and purchase capture** ([plan](docs/GIFTING_CAPTURE_PLAN.md), 2026-12-09): forwarded receipts as order
  cards, gift lists, ownership history and a Given filter, wishlists for occasions shared with people or links (marks
  hidden from the owner by RLS until the reveal), offers and claim links between accounts. Sessions GC0 to GC9, 46
  plan hours; Ethan's answers are in it (2026-12-10). **Where it lives** (the map, 2026-12-11): one **Wanted** tab,
  For me (wants, GC3) · For others (gift ideas, GC2), joining the bar with GC3. GC0 (the mockups) is next for it.
- Price paid in other currencies (today USD only; the database's `msrp_currency` already takes any ISO code).
- Limited editions in the Items lede ("N things · M limited editions", VISUAL_DIRECTION §7 Items): nothing records one
  yet (S14b review).
- U1 must give About a home on a phone (the account sheet, say): it leaves the top bar under 430 px since S15a. Items
  leaves it there too since CK1 (the wordmark goes to Items); U1's tab bar gives it back.
- From the photo review (D1): a figures category under video games; cushions in their own category, not with rugs and
  curtains; bought, delivered and opened dates on an item; joint ownership of an item; an edition number field for
  discs; facts about a coin (its metal, say) looked up once and shared.
- From the Dec 9 demo (Ethan, 2026-12-09). **Planned as batch E** ([plan](docs/BATCH_E_PLAN.md)): E1 every item at
  once and thumbnails, E2 nested Category, All, date sorts and a switch to hide Just added, E3 places in the
  database, E4 places on screen, E5 a When timeline, E6 lending. **A Plan session on the app's map comes
  first** (tabs, Items as home, one search, a wishlist); E1 and E3 can be built meanwhile; E2, E4, E5 and E6 wait
  for it. Still later: fuller filter and sort. **Words shared with the gifting plan** (2026-12-10): "Given" means
  only "I gave it away" (GC1); how a thing came is Bought or A gift (E5's split); given, sold and gone things are
  hidden in E2, E4 and E5 unless Items' Show filter says so.
  **Mockup picks** (2026-12-11, [table](docs/BATCH_E_PLAN.md#ethans-picks-on-the-mockups-2026-12-11-in-chat)): all 18
  open choices answered (e.g. "Recently added", places 4 levels deep, the chart's Count: Things · Spent).
  **The map** (2026-12-11, [plan](docs/BATCH_E_PLAN.md#the-apps-map-decided-2026-12-11), [record](progress/plan-app-map.md)):
  tabs **Items · Collections · Sets · Wanted** (Items home and first; Wanted with GC3); a search button in the top bar
  and a search field in the rail open one Search page (new part **E7**); a **View button** replaces Items' switch
  (six views); one **notice line** (Review, due back); **Just added folds**; **Lent out** is a page under Items.
  Next: one mockup session (E5 redrawn, laptop widths, E2's Filter and sort sheet, the View menu, the Search page,
  Wanted's icon, the `VISUAL_DIRECTION.md` changes), then E1 → E2 → E7 → E3 → E4 → E5 → E6.
  - **Where a thing is kept** (a box, a room, a house). Items already have a private `location` column, which the
    backend accepts, but no screen shows it.
  - **Faster pictures in the lists:** a small thumbnail made when a photo or cutout is saved (and once for the old
    ones), sent with the item list instead of one request per tile; the item page shows the small one first, then the
    full photo.
  - **Every item at once:** no "Load more" on Items; the rest load by themselves (today the groups are built from only
    the pages loaded).
  - **A plain view of Items:** a look change (V4c took the rows out), so mockups and a dated change to
    VISUAL_DIRECTION.md come first.

## Decisions still in force

- **Single photos go to Luna, group photos to one whole-photo Sol call, no tiling** (Nov 23). DESIGN.md.
- **Duplicate threshold 0.028 plus the format rule** (S12). [Evidence](docs/DUPLICATE_THRESHOLD.md).
- **The look is [VISUAL_DIRECTION.md](docs/VISUAL_DIRECTION.md)** (Dec 3); a change to it is a new decision. Every
  UI session builds to it and fixes older text that disagrees (CLAUDE.md D).
- **Tailwind 3.4; mockups before any screen is rebuilt; light and dark stay** (Dec 2).
  [Plan](docs/sister-app/00-SYNTHESIS.md#already-decided-by-ethan).
- **The demo account is Ethan's own collection on the cloud**; the import only adds, and never changes the password
  (Dec 2). Same section.
- **Build plan stays in DESIGN.md; PROJECT_LOG is the index of records** (plan default, applied in W1).
- **Cloud pushes only after a dry run and Ethan's yes for that push.** CLAUDE.md E.
- **PROJECT_LOG hours are actual, never the estimate.** CLAUDE.md G.
- **Clock time is counted once in PROJECT_LOG** (Dec 9): sessions that ran at the same time split that time
  between their rows. The whole log was checked and 16 rows cut (71.0 to 62.25 h, [audit](progress/log-overlap-audit.md));
  the release-database rows on PRs #59 to #62 still need their hours changed before merging.
- **Batch runs** (Dec 3): one unattended session can run several parts in a row, with subagents building and
  reviewing. Local commits need no yes, but pushes, PRs and merges still do. Agent time counts as actual hours.
  CLAUDE.md K. Planned groups: A (F6, F3, D1's tooling), B (P1, F5, T1 to T4), B2 (F7, T5, P2, R1, U6), C (S14, Already own it?, S15).
