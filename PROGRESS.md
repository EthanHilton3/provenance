# Provenance: Progress

Current state only. Session records are in [progress/](progress/), linked from [PROJECT_LOG.md](PROJECT_LOG.md).

## Where things are (2026-12-03)

- **main:** everything through batch run A merged on 2026-12-03: F6, F3, D1's tooling and the P1 plan (branches
  `f6-combo-formats`, `f3-eval`, `d1-import-tool`, `plan-multi-photo`), after S13, the sister-app plan and the workflow docs.
- **Cloud database:** all 9 migrations applied, through F6's `20261203081434_category_tree.sql` (pushed 2026-12-03
  after a dry run and Ethan's yes; `npx supabase migration list --remote`). A worker started after the push has the
  combo formats. D2 still looks for releases shared before F6 from combo text, which a combo save now twins. The app
  is not deployed (S16).
- **Done:** S1 to S13, the category redesign, W1, W2 and W3 (the S13 fix plan). Records: PRs #1 to #9, PROJECT_LOG rows, [S13](progress/s13-intake-eval.md).
- **F1 merged** (S13 fixes 1, 7, 4; [PR #14](https://github.com/EthanHilton3/provenance/pull/14),
  [record](progress/f1-picklists.md)). Intake prompt v2 (now v3, measured in F3).
- **F2 merged** (S13 fix 2: new shared works take a cleaned title, and the format rewrite;
  [record](progress/f2-work-titles.md)). No migration.
- **F6 merged** (two formats on one disc: 4K UHD + Blu-ray, Blu-ray + DVD; [record](progress/f6-combo-formats.md)).
  Migration `20261203081434_category_tree.sql`, local only. Intake prompt v3. Tree changes now go in a new generated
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
- **V1 done (five rounds):** the concept canvas is published, private to Ethan ([record](progress/v1-concepts.md)).
  Round 2 has D Showcase, E Tag and ledger and F Poster, all with B's set slots, big photos and several photos per
  item. Ethan picked D, with item frame 3b, and a logo shortlist: the bell jar with a gem or with a sparkle (Dec 3). Then V2.

## Next, in order (to the Dec 10 deadline)

From DESIGN.md "Order from here (2026-12-02)"; detail in the
[sister-app plan](docs/sister-app/00-SYNTHESIS.md#schedule-to-dec-10-visual-first).

| Day | Work |
|---|---|
| Dec 2–3 | ~~W3 (S13 fix list into parts)~~ done, ~~D1 coverage list~~ done (Ethan starts photographing) |
| Dec 3 | ~~V1: concept mockups artifact~~ built; Ethan comments |
| Dec 4 | V2, V3: lock the direction and themes; T1, T2 (Tailwind, colours, fonts, buttons, cards, fields) |
| Dec 4–5 | ~~F1, F2, F6, F3~~ built: S13 fixes 1, 7, 4, 2 and the eval ([plan](docs/S13_FIXES_PLAN.md)); **before D1's import**, which writes the shared catalog |
| Dec 4 | **P1: several photos of one item** (stack the front and back for one AI call; "Add photo" on the card), after the batch branches merge, then **F5: multi-film sets** (a box set links all its films; moved up), both **before D1's import** ([P1 plan](docs/MULTI_PHOTO_PLAN.md), [F5](docs/S13_FIXES_PLAN.md)) |
| Dec 5 | T3, T4 (messages, sheets, menus, rows); D1 local import (tooling built; needs Ethan's photos and manifest) |
| Dec 6 | S14: collections, occasions, people, share link, built in the new design; D3 if time |
| Dec 7 | U1 (app frame), U3 (item page) |
| Dec 8 | Already own it?; S15 (sets, thank-yous, load test); S16 deploy with D2 (cloud import) |
| Dec 9 | S17 report, S18 video |
| Dec 10 | S19 buffer, submit |

**If a day slips, cut in this order:** T3 and T4 polish, then U1, then U3. Never cut S14, S15, S16 or S17 to S19, or
F1, F2, P1 and F5 before D1's import.
**After Dec 10:** F4 (edition question), U2 and U5 (they restyle P1's stack and photo-strip
controls), U4, U6, D3 and D4 if not done, W4 (review
catch-up, S9 to S12).

## Waiting for Ethan's check (by hand)

- V1: themes, home tab and edit as a sheet or a page are still open on the canvas's "What to decide" note; settle them in V2.
- D1: photograph from the [coverage list](docs/sister-app/05-coverage-list.md), section 1 first
  ([record](progress/d1-coverage-list.md)).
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
3. Multi-film sets find nothing, and a set can link only one film. F5, moved up before D1's import; until then save a
   set with "None of these" and the shared-catalog box unticked.
4. ~~Shelf photos file kitchen appliances under Electronics.~~ Fixed in F1; the real model is not measured.
5. Follow-up questions miss editions.
6. Disc format misread at 768 px. Tried at 1,024 px in F3: no better (a Blu-ray box set is still read as DVD, a
   steelbook's format is not read), so the edge stays 768; what helps is a question (F4), not a pixel size.
7. ~~A building set's number is saved as its edition.~~ Fixed in F1, confirmed in F3.
8. ~~Design doc photo sizes.~~ Done.
9. ~~A strong catalog match can be wrong: the Lord of the Rings trilogy photo preselected the 1978 animated film.~~
   Found in F3, fixed in F3's review (F2's set-word stripping; such a match is now weak). Finding every film of a set
   is still F5.

Known rough edges:

- Only the work's title is cleaned, not the release's; some console names are left on a game title on purpose
  ([DEMO F2](docs/DEMO.md#known-rough-edges-4)).
- The local shared catalog holds the F3 eval's rows (and the harness's test users), including a release wrongly
  linked to the 1978 Lord of the Rings film (local only): `npx supabase db reset` before D1's local import.
- Whole-number fields accept decimals ([DEMO S8](docs/DEMO.md#known-rough-edges), DESIGN.md "Backlog, before S16").
- No search or filter on My things ([DEMO S8](docs/DEMO.md#known-rough-edges)); planned as U4.
- A job request that fails can leave a stored photo with no item or job; after a tap the next question moves under the
  finger; a batch's waiting list has no fixed order ([DEMO S10](docs/DEMO.md#known-rough-edges-s10)).
- Group grid rows don't match catalogs or share; single photos can't go to a general category
  ([DEMO S10](docs/DEMO.md#known-rough-edges-s10), [DEMO S12](docs/DEMO.md#known-rough-edges-2)).
- No release view on the item page; two simultaneous scans of a new code can spend two lookups
  ([DEMO S11](docs/DEMO.md#known-rough-edges-1)).
- Some duplicate releases are missed and there is no merge tool; UPCitemdb releases have no embedding
  ([DEMO S12](docs/DEMO.md#known-rough-edges-2)).

## Still for Ethan to decide

- Themes (lean: both): by looking at V1, blocks T1. (Direction decided: D Showcase, frame 3b.)
- Home tab (revisit after V1). Edit as a sheet or a page (after the mockups), blocks U3.
- Wordmark and favicon (default yes), blocks U1. Logo: the bell jar with a gem or a sparkle, final pick in V2.

Decided 2026-12-02 ([list](docs/sister-app/00-SYNTHESIS.md#decided-2026-12-02-after-f1)): tabs Add · Items ·
Collections (final after V1), no invented demo details, stop on "Saved" after a review card, cleaned work titles.

## Later

- Mascot, more themes, 30-day trash ([plan](docs/sister-app/00-SYNTHESIS.md#decisions-still-open)); date, unit and
  required field types (DESIGN.md "Backlog, before S16").
- Catalog cover art as an optional extra picture on an item (TMDB posters, Open Library covers), never replacing the
  owner's own photo; check each source's terms first (from V1).
- TMDB needs a separate agreement before commercial use ([DEMO S12](docs/DEMO.md#known-rough-edges-2)).

## Decisions still in force

- **Single photos go to Luna, group photos to one whole-photo Sol call, no tiling** (Nov 23). DESIGN.md.
- **Duplicate threshold 0.028 plus the format rule** (S12). [Evidence](docs/DUPLICATE_THRESHOLD.md).
- **Tailwind 3.4; mockups before any screen is rebuilt; light and dark stay** (Dec 2).
  [Plan](docs/sister-app/00-SYNTHESIS.md#already-decided-by-ethan).
- **The demo account is Ethan's own collection on the cloud**; the import only adds, and never changes the password
  (Dec 2). Same section.
- **Build plan stays in DESIGN.md; PROJECT_LOG is the index of records** (plan default, applied in W1).
- **Cloud pushes only after a dry run and Ethan's yes for that push.** CLAUDE.md E.
- **PROJECT_LOG hours are actual, never the estimate.** CLAUDE.md G.
- **Batch runs** (Dec 3): one unattended session can run several parts in a row, with subagents building and
  reviewing. Local commits need no yes, but pushes, PRs and merges still do. Agent time counts as actual hours.
  CLAUDE.md K. Planned groups: A (F6, F3, D1's tooling), B (T1 to T4, after V2 and V3), C (S14, Already own it?, S15).
