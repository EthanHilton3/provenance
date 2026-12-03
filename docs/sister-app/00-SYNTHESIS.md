# Sister apps: synthesis and session plan

Status: final, 2026-12-02. Merges the four reviews of continuity-redesign into one ordered plan for Provenance. Once
Ethan approves the order, the sessions go into DESIGN.md's build plan (or `PROGRESS.md` "Next", after W1).

| Report | Topic |
|---|---|
| [01-workflow-and-docs.md](01-workflow-and-docs.md) | CLAUDE.md, PROGRESS.md and progress/, plan files, commits, review habit |
| [02-demo-account-and-data.md](02-demo-account-and-data.md) | Demo account and seeded data (see its "Decisions from Ethan" at the end) |
| [03-design-system.md](03-design-system.md) | Tokens, components, the Tailwind adoption plan, "sister, not twin" |
| [04-ux-navigation.md](04-ux-navigation.md) | Navigation, screen map, flows, wireframes; walked live in both apps ([screens/](screens/)) |

## The picture in one paragraph

Continuity feels like an app and Provenance feels like a website. Provenance is also built without written rules. The
fix is the same in both cases: copy Continuity's frame. Both apps are Vue 3.5, which makes this much cheaper than
expected. Continuity's components (Button, Card, Sheet, Menu, Message, Skeleton, the header, tab bar and rail) port
almost line for line once Tailwind 3.4 is in. Provenance's button classes already have Continuity's names, so
pasting the component layer restyles all 68 buttons without touching a template. The big gaps are:

- no CLAUDE.md or progress record;
- no demo data (the account starts empty);
- no app frame: a top bar, a home page of link cards, and Back links that always go to the same page;
- no search on My things, even though "do I own this?" is the core question;
- code review is rare: one logged, and S9 to S12 have never been reviewed.

## Already decided by Ethan

*(Updated the same day with Ethan's second round of answers; they supersede anything above or in the reports.)*

- **Tailwind: yes.** Use 3.4 to match Continuity, with a shared `tailwind.sister.js` preset plus Provenance's own
  config ([03 §4](03-design-system.md)).
- **The demo account is Ethan's own collection, not a fictional persona.** It is a real user on the **cloud** project
  that Ethan will keep using. Personal photos are fine in it. A few invented details (a signed book, a price) are
  fine so every field has data, but each is tagged so it can be found and removed later.

- **Light and dark both stay.** Continuity's plan adds a light mode later, so the light variants designed here can
  become Continuity's.
- **Existing items in the cloud account stay.** The import adds alongside them.
- **More photos: yes.** D1 starts by producing a coverage list (categories and fields that none of Ethan's photographed
  items use), and Ethan photographs what they own from it, after W1. Only what's still uncovered after that gets invented,
  including signed items, and each invented detail is tagged.
- **Spending on recording the AI's cards is fine** (about $0.18; stop at $0.50).
- **The UX redesign should be dramatic.** Showing off an item and a collection is the highlight of the app, so it
  should feel entertaining, rewarding and engaging, not just a port of Continuity's screens. **Before** any screen is
  rebuilt, Claude makes concept mockups as Claude artifacts with a few directions to compare and nitpick (track V
  below). The direction chosen there replaces report 04's wireframes for My things, the item page, collections and
  sets. Report 04's frame stays: the tabs, rail, header, Account sheet, sheets and the rules in [04 §4.4](04-ux-navigation.md).
- **Themes are undecided** (Ethan is torn): either a Provenance palette of its own, or the same six themes as Continuity.
  The concept round shows both on the same screens so the choice is made by looking (see V1).
- **The concept artifact may use Ethan's real item photos** (private to Ethan on claude.ai).
- **The three directions stand for now:** museum, binder and cards, editorial.
- **W1 comes before any new photos are taken or uploaded.** The coverage list and the photo shoot start after W1.
- **The visual changes are the main event before Dec 10** (second update, same day). Tailwind, the shared components
  and the showcase screens fit before the deadline if the look is settled first and the collections and sets pages are
  built once, in the new design (see "Schedule to Dec 10").

What follows from the account decision changes report 02's design:

1. **The import adds and never wipes.** It runs against Ethan's real account and skips anything already there. The
   wipe and reseed flow (02's `--wipe`) only runs against a separate throwaway test account, if one is still wanted.
2. **The script must never rotate the password** of the real account. Continuity's `create_demo_user.py` does
   rotate it. The importer signs in with a password typed at run time (`getpass`) and stores nothing.
3. **The input stays out of git**, because the repo is public: the photos, the manifest with real names, and the
   recorded model cards. Only the scripts and an offline test that uses a small sample are committed. The test 02
   proposed for "no real names in the manifest" becomes "the manifest path is gitignored".
4. **The cloud has to come first.** S12's migration is local only, so pushing the migrations is part of the import
   session. As always: dry run, `--remote`, and Ethan's yes for that push.
5. **The test account** for walks that create and delete things is optional. Fake-model walks on local Supabase
   already cover most of that.

## Decided 2026-12-02, after F1

These supersede anything above or in the reports.

- **Tabs: Add · Items · Collections** (Ethan likes it; V1 mocks it, final after the mockups). Replaces Add · My things ·
  Sets · Who & When.
  - **Items:** everything owned, grouped by category, occasion or person. An occasion's or person's page holds its
    items, rename, merge, delete and the thank-yous still to send. No Who & When tab; S14 builds these groupings and
    pages instead.
  - **Collections:** two views, yours (hand-picked) and Sets (checklists with progress and gaps). S15 adds the Sets view.
- **No invented demo details.** Only real details are imported, so no "demo detail" tag; D1's coverage list may leave
  fields empty.
- **After saving a review card:** stop on "Saved · Next photo" (U5).
- **Edit as a sheet or page:** decided after the mockups (U3).
- **If Dec 4–6 runs short:** T3 and T4 polish gives way first, before U1.
- **Whole-number fields** accepting decimals: after Dec 10.
- **S13 fixes:** F2 uses a cleaned title for new shared works. Two formats on one disc (F6) comes before D1: F2, F6, F3,
  then D1 ([plan](../S13_FIXES_PLAN.md)).

## How the four reports were merged

- **The design and UX reports overlapped on the screens.** 03's S24 to S26 (the shell, then restyling each view)
  and 04's S20 to S25 (rebuilding each screen) would have touched every view twice. In the merged plan:
  - track **T** is 03's foundation only: Tailwind, tokens and the shared components;
  - track **U** is 04's screen sessions, and each one also moves that screen's scoped CSS to utilities;
  - deleting the legacy CSS and the final check pass go in the last U session.
- **The demo sessions are renumbered** to D1 to D4 and reshaped for the real-account decision.
- **S14 and S15 are built once, in the new design.** The concept round (V) and the foundation (T1 to T4) come first,
  so S14 builds the collection page as a showcase (U7's collection half) and S15 builds the set pages the same way
  (U7's set half). Nothing is built plain and then redesigned.
- **W2 is folded into W1.** It's a 15-minute docs tidy.
- **Hours.** All estimates are in the plan's units. So far Provenance's actual hours have been about 45% of the
  estimate (S6 to S12: 16 h planned, 7 h logged), so the actual time will probably be about half. PROJECT_LOG
  always records the actual time.

## Sessions, by track

| ID | Session | Plan h | Depends on | Detail |
|---|---|---|---|---|
| **W1** | CLAUDE.md, PROGRESS.md, `progress/` with a template; S13 as the first record | 0.75 | none | [01 §4–6](01-workflow-and-docs.md) |
| **W2** | *(folded into W1)* Docs tidy: one run guide (commit RUNNING.md), port 8001 everywhere, status lines, "Order from here" in DESIGN.md | 0.5 | W1 | [01 §6](01-workflow-and-docs.md) |
| **W3** | S13's fix list (EVALUATION.md) as plan parts with build prompts | 0.25 | S13 | [01 §6](01-workflow-and-docs.md) |
| W4 | *(optional)* `/code-review high` catch-up on S9 to S12: leases, the confirm lock, barcode upsert, advisory lock, grants | 1–1.5 | W1 | [01 §6](01-workflow-and-docs.md) |
| **F1–F3** | S13 fixes before the import: F1 pick-list values, set numbers, shelf kinds; F2 shared works from cleaned titles; F3 eval of the new prompt and 1,024 px (about $0.25). Added 2026-12-02 by W3 | 3 | W3 | [S13_FIXES_PLAN](../S13_FIXES_PLAN.md) |
| F5 | Multi-film sets: a box set links all its films (a migration). **Moved up 2026-12-03**, after P1 and before D1's import | 2 | P1 | [S13_FIXES_PLAN](../S13_FIXES_PLAN.md) |
| F4 | *(after Dec 10)* the edition question first | 0.75 | F1 | [S13_FIXES_PLAN](../S13_FIXES_PLAN.md) |
| **P1** | Several photos of one item: stack 2 to 4 photos for one AI call (A), and "Add photo" on the card (B); plain controls on today's screens, restyled in U2 and U5. Added 2026-12-03 | 3 | F6, F3, D1 tooling merged; **before D1's import** | [MULTI_PHOTO_PLAN](../MULTI_PHOTO_PLAN.md) |
| **D1** | Coverage list first (categories and fields no photographed item uses), which Ethan shoots from; then import tooling and a **local** import into a local account with Ethan's email: manifest (gitignored), recorded cards (about $0.18 once), add-only importer through the real API, invented details tagged, the `inherited` occasion-kind fix, offline manifest test | 2 + 1 Ethan | S13; **the import step (recorded cards onward) waits for F1–F3, F6, P1 and F5 to merge** | [02 design, S13a](02-demo-account-and-data.md), with the changes above |
| **D2** | **Cloud:** dry run, then push migrations (Ethan's yes), then a dry run of the import against the cloud, then the import into Ethan's real account (real UPCitemdb and embeddings), then check counts on the phone | 0.75 | D1 | [02 S16a](02-demo-account-and-data.md), brought forward |
| D3 | Import extension: people, gift history, collections, a share link | 0.5 | S14 | [02 S14a](02-demo-account-and-data.md) |
| D4 | Import extension: a Ghibli set with gaps, thank-you states, "Already own it?" triggers; `demo_smoke.py` | 1 | S15 | [02 S15a](02-demo-account-and-data.md) |
| **V1** | **Concept round:** a Claude artifact with 3 directions (below), each on the same screens with Ethan's real items. Light and dark, phone and laptop, real motion. Each shown in a Provenance palette of its own and in Continuity's six themes | 1.5 | none (code untouched) | this file, "Track V" |
| **V2** | **Nitpick rounds:** narrow to one direction, iterate on Ethan's comments in the artifact; repeat until it's right | 0.5 per round | V1 | |
| **V3** | **Lock it in:** `docs/VISUAL_DIRECTION.md` (tokens, themes decision, motion, the showcase screens as specs), and rewrite U3, U4 and the S14/S15 tab shapes to match | 0.75 | V2 | |
| **T1** | Tailwind 3.4 in; `schemes.css` (light and dark); sweep of about 170 variables; class collisions renamed; fonts; colour and contrast check in the build | 2 | none | [03 S20](03-design-system.md) |
| **T2** | Continuity's component layer (all buttons, cards and fields restyle), Icon, Button, Card, page-col, `/kit` | 2 | T1 | [03 S21](03-design-system.md) |
| T3 | Feedback primitives: Message (replaces 37 `.notice`), StatusChip, Chip, Skeleton, ProgressBar, Segmented, Switch | 2 | T2 | [03 S22](03-design-system.md) |
| T4 | Sheet, ConfirmSheet, Menu, ListRow, DetailList, Thumb | 2.5 | T3 | [03 S23](03-design-system.md) |
| U1 | **The frame:** header with wordmark and Account, bottom tabs and side rail, Account sheet (About and Sign out move in), page titles, history-aware Back | 3.5 | T4 | [04 S20](04-ux-navigation.md) + 03 S24 |
| U2 | **Add tab and waiting tray** (the photo queue docked above the tabs) | 3.5 | U1 | [04 S21](04-ux-navigation.md) |
| U3 | **Item page** on Continuity's entry layout; Edit in a sheet; Delete via ⋯ | 3.5 | U1 | [04 S22](04-ux-navigation.md) + 03 S25 |
| U4 | **My things:** search (`pg_trgm`), Filter, chips, List/Grid, filters kept in the address | 4 | U1 | [04 S23](04-ux-navigation.md) + 03 S25 |
| U5 | **Confirmation card** and group grid in the family style; sticky Save bar | 4 | U2 | [04 S24](04-ux-navigation.md) + 03 S26 |
| U7 | **Collections and sets as showcases:** the collection page, set completion ("7 of 9", what's missing), the rewarding moments chosen in V (a completed set, a new item landing). **Built inside S14 and S15**, not as its own session | 4 | V3, T4 | V3's spec |
| U6 | Front door, sign-in, motion, Home Screen install; **delete the legacy CSS**; full check pass (runs last) | 3.5 | U1–U5, U7 | [04 S25](04-ux-navigation.md) + 03 S26 |

New work in total: W about 1.5 h (plus 1–1.5 optional), F about 5.75 h (3 before Dec 10), D about 5 h, V about 3 h, T 8.5 h, U 26 h, so **about 44 plan
hours, probably 20 to 24 actual.** The remaining class plan (S14 to S19, "Already own it?", the backlog) is about 12.5
plan hours.

## Track V: the concept round

The goal is to settle the look before any code changes, by comparing directions side by side. Every direction is
built around the moments that matter most:

1. **The item as a showpiece.** Opening one thing should feel like picking it up off the shelf: a big photo or cover
   art, colour pulled from it, its story (where it came from, who gave it, when), and its edition and condition as
   details worth reading.
2. **The collection as a display.** "Ghibli shelf" or "Zelda 40th" seen all at once, impressive at a glance.
3. **Progress and reward.** A set filling in ("7 of 9", the missing ones shown as gaps), completing a set, and a
   new item landing after the AI card is confirmed.
4. **My things at scale.** 150+ items that are fun to scroll and quick to search.

Three starting directions, deliberately far apart (refine or swap any of them before V1):

- **A. Museum / display case.** Fits the name: *provenance* is a museum word. Items sit on plinths under a spotlight,
  each with a placard (title, edition, provenance line: "Gift from Mom · Christmas 2025"). Collections are gallery
  rooms or display cases; a set's missing pieces are empty plinths with a faint outline.
- **B. Collector's binder / trading cards.** Every item is a card that flips to show its back (details, barcode,
  history). Condition and rarity appear as card badges, and sets are binder pages with empty sleeves that fill in. The
  most game-like and rewarding of the three; completing a page gets a moment.
- **C. Editorial / gallery wall.** Magazine layouts: a full-bleed cover hero, a serif title and a pull-quote from
  your notes, collections as masonry walls whose colour is tinted by the art. The calmest and most "premium"; closest
  to Continuity's existing feel.

In each direction, V1 renders: My things (grid and list), a collection page, a set with gaps, an item page, and the
"saved" moment after a confirmation card, on a phone and a laptop, in light and dark. A switch on the page swaps the
palette between **Provenance's own** and **Continuity's six themes**, which answers the theme question by looking. It
uses Ethan's real item names, categories and photos (approved), uploaded to a private artifact.

V2 runs on Ethan's comments: narrow to one direction (or mix: B's cards with A's placards, say), then nitpick
spacing, type, motion and copy until it's right. V3 writes the result down so the T and U sessions build exactly
that.

## Schedule to Dec 10 (visual-first)

Ethan wants the visual changes to be the main work before the deadline. Everything below is in **real hours**,
estimated at about 45% of plan hours for build sessions. The report and video (S17, S18) don't compress that way.
That makes about 21 real hours over 9 days, with the only slack on Dec 10; F1 to F3 (added 2026-12-02) add about 1.5.

| Day | Work | Real h |
|---|---|---|
| Dec 2–3 | **W1** (with W2 folded in), **W3**, the **D1 coverage list** (Ethan starts photographing) | ~1 |
| Dec 3 | **V1**: the concept artifact; Ethan reviews and comments | ~1.5 |
| Dec 4 | **V2 → V3**: pick and lock the direction and the themes; **T1 + T2** (Tailwind, colours, fonts, buttons, cards, fields); **F1, F2** (S13 fixes) | ~3.5 |
| Dec 4–5 | **P1** (several photos of one item, [plan](../MULTI_PHOTO_PLAN.md); added 2026-12-03), then **F5** (multi-film sets, moved up), both before D1 records cards | ~2.5 |
| Dec 5 | **F3** (eval, before D1 records cards), then **T3 + T4** (messages, skeletons, sheets, menus, rows, thumbs); **D1** import on local, only after F1–F3 merge | ~3.5 |
| Dec 6 | **S14: collections, occasions and people, built in the new design**, the collection page as a showcase (U7's first half); D3 if time | ~2.5 |
| Dec 7 | **U1** (the frame: tabs, rail, Account sheet) and **U3** (the item page as a showpiece) | ~3 |
| Dec 8 | **Already own it?** and **S15: sets in the new design** (U7's second half); **S16 deploy** with **D2** (migrations and the cloud import) | ~3.5 |
| Dec 9 | **S17** report, **S18** video (re-run the import's report first) | ~3.5 |
| Dec 10 | **S19**: buffer, submit | ~1 |

**If a day slips, cut in this order:** U1 (the frame), then U3 (the item page), then T3 and T4 polish, then F3's 1,024 px run. Never cut
S14, S15, S16 or S17 to S19, or F1 and F2 before D1's import. T1 and T2 alone still give every screen the family look.

**After Dec 10:** F4 (S13 fix 5), U2 (Add tab and the waiting tray, with P1's stacking), U4 (search and filters on My things), U5 (the confirmation card, with P1's photo strip and "Add photo"),
U6 (front door, polish, deleting the legacy CSS), D3 and D4 if not done, then W4 (the review catch-up). These screens
already use the new components by then; only their layout waits.

## Decisions still open

Each has the reports' recommendation as the default. **Bold** ones block a session soon.

| # | Question | Default | Blocks |
|---|---|---|---|
| 1 | **Themes:** Provenance's own palette, Continuity's six, or both (Continuity's six in the picker, Provenance's own as the default)? Decided by looking at V1, by Dec 4 | Lean: both | T1 |
| 2 | **Tag for invented details** | A note "demo detail" on each | D1 |
| 3 | Home tab: **Add** (like Lorekeeper, scan-first in a store) or **My things** (the collection as the first thing you see, which suits a showcase app)? Revisit after V1 | Revisit after V1 | U1 |
| 4 | Tab names: Add · My things · Sets · Who & When | As listed | U1 |
| 5 | Edit as a full-height sheet or a page? | Sheet | U3 |
| 6 | Wordmark: the archive-tag mark (draft in [03 §6.4](03-design-system.md))? Change the favicon too? | Yes to both | U1 |
| 7 | Build plan stays in DESIGN.md; PROJECT_LOG acts as the progress index (no INDEX.md) | Yes | W1 |
| 8 | Cloud pushes: keep "Claude runs it after your yes for that push", or Continuity's "Ethan runs every live step"? | Keep Provenance's | W1 |
| 9 | Review level: `/code-review high` on sessions touching migrations, locks, RLS or intake; lighter elsewhere | Yes | W1 |
| 10 | Public repo: records leave out family names, prices and locations | Yes | W1 |
| 11 | After saving a review card: stop on "Saved · Next photo", or keep the automatic jump? | Stop (Continuity's pattern) | U5 |
| 12 | A mascot ("Archivist", sketched in Continuity's plan)? Several themes? A 30-day trash in both apps? | Later | none |

## Housekeeping

- **`screens/` is gitignored:** it shows Continuity's demo account and Ethan's own items, and the repo is public.
  The screenshots stay on this computer.
- **`RUNNING.md`** is committed in W1 (W2's step 1).
- **Memory rules move into CLAUDE.md:** two of Claude's memory rules (logged hours are the actual time; cloud
  pushes need a dry run and Ethan's yes) are written into the CLAUDE.md draft. Once W1 lands, they can be removed
  from memory.
