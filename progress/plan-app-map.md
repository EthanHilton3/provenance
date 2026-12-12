## Map: the app's map, settled (done)

Branch `plan-app-map`, from main at fdd852b. Plan session (no app code). Edits `docs/BATCH_E_PLAN.md`,
`docs/GIFTING_CAPTURE_PLAN.md`, `docs/CONSISTENCY_AUDIT.md`, `docs/VISUAL_DIRECTION.md` (on Ethan's yes), `PROGRESS.md`
and `PROJECT_LOG.md`. Migration: none.
Intake prompt: unchanged. Mockups: a private design canvas, "Provenance: the app's map" (8 boards), owned by Ethan.

### What was decided

First the consistency audit's walk (below). Then four questions in chat, then three far-apart maps on the canvas
(phone 390 px and laptop 1280 px each, the real tab bar and rail, Ledger dark), and Ethan picked one.

| Question | Answer |
|---|---|
| Where the one search lives | **A search button in the phone's top bar and a search field at the top of the laptop rail**, opening one Search page (your things, then In the catalog). Lists keep their own search |
| Items' views at six | **One View button** ("Category ▾") in the list top, opening a menu of the six |
| Is Items too busy | **One notice line** (Review and due back together) and **Just added folds** like a group |
| Gift ideas and wants | **One place, two halves:** Wanted, For me · For others |
| The tabs | **Map A: Items · Collections · Sets · Wanted.** Not B (Items · Shelves · Wanted) or C (five tabs, with People) |
| Where Lent out lives | **A page under Items** (map A), from the notice line, the Place grouping, a person's page, the loan card |
| Tab order and the wordmark | **Items first;** the wordmark goes to Items |
| Wanted's icon | **Left to the next mockup session** (a ribbon bookmark was drawn) |

Each answer was the recommended option, apart from Items' top, where Ethan chose "Just added folds" (with the notice
line) over "Just added on All only".

### Written where

- `BATCH_E_PLAN.md`: "First: the app's map" became **"The app's map (decided 2026-12-11)"**. E2 takes the View
  button, Items as home and first, the notice line and Just added folding. E4's Place and E5's When become rows of the
  View menu. E6's due-back line joins the notice line, and the Lent out page sits under Items, with Borrowed as its
  later second section. A new part, **E7: one search** (the Search page, the bar's button, the rail's field, a read
  endpoint over shared releases). Order: one mockup session, then E1 → E2 → E7 → E3 → E4 → E5 → E6. Later gains a
  People tab (map C) and price tracking.
- `GIFTING_CAPTURE_PLAN.md`: where it lives (Wanted holds GC3 as For me and GC2 as For others; the tab joins with
  GC3). "Waiting for you" joins the notice line, Want it comes from E7's Search page, and GC0 gains screen 9, the
  Wanted tab. Answer 13 is filled in.
- `CONSISTENCY_AUDIT.md`: the walk's results replace "The walk still to do".
- `PROGRESS.md`: the batch E entry under Later, the audit line under Next, and the map under "Still for Ethan to
  decide" (its decided list).

### What moves, part by part

- **E2:** the switch becomes the View button (All, Category, Occasion, Person). It also brings Items as home and
  first in the bar and rail, the notice line (Review only, until E6), and Just added as a foldable group. Its
  mockups add the View button and menu, the notice line and Just added folded.
- **E4:** Place is a row in the View menu, not a fifth segment. Nothing else moves.
- **E5:** When is the menu's sixth row; "the switch at six" is gone from its mockups.
- **E6:** "2 things are due back" is a part of the notice line, not a line of its own. The Lent out page is under
  Items (no +, Items lit) and gains the item page's loan card as a way in.
- **E7 (new):** the Search page, the bar's search button, the rail's search field.
- **GC0:** draws the Wanted tab (For me, For others, both +, empty states) at both widths. Gifts and the wishlist
  need no tab of their own, and "Waiting for you" is drawn in the notice line.

### The change to `VISUAL_DIRECTION.md` (written 2026-12-12, on Ethan's yes)

Proposed first, then written on Ethan's yes in a second commit on this branch. A dated table in §1, after V4c's:

> **Changed 2026-12-11, the app's map** (Ethan's picks in the map session, map A on the private canvas "Provenance:
> the app's map"; [plan](BATCH_E_PLAN.md#the-apps-map-decided-2026-12-11)). **No token changes.**
>
> | Question | Decision |
> |---|---|
> | Tabs | **Items · Collections · Sets · Wanted**, home is **Items** (on All). Wanted joins with GC3. This replaces "Collections · Items · Sets, home is Collections" |
> | The wordmark | Goes to **Items** |
> | Search | A **search button** in the phone's top bar, and a **search field** at the top of the laptop rail, open one **Search page**: your things, then In the catalog (I have it, Want it). Lists keep their own search |
> | Items' views | A **View button** ("Category ▾", 44 px) in the list top opens a menu of All · Category · Occasion · Person · Place · When. This replaces the Segmented switch on Items |
> | Items' top | **One notice line** for Review, due back and "Waiting for you"; **Just added is a foldable group** |
> | Wanted | **For me · For others** (Segmented): wants and lists, then gift ideas. Its icon is drawn in the next mockup session |
> | Lent out | **A page under Items** (no +; Items stays lit), reached from the notice line, the Place grouping, a person's page and the loan card |

And the sections that follow from it:
- **§5.1:** the tab bar is four equal tabs, Items · Collections · Sets · Wanted (three until GC3). The app bar's right
  side has the search button (44 px, the search icon, "Search everything") before the account initial. The wordmark
  goes to Items.
- **§5.2:** the rail has, in order, the wordmark, the search field ("Search everything", 44 px), the four pages, the
  review notice and the account. The labelled button for Wanted is **Add a want** (For me) or **New gift idea** (For
  others).
- **§6.1:** "Items adds its Category · Occasion · Person switch (Segmented) between 2 and 3" becomes "Items adds its
  View button in row 2, between the search and the filter button".
- **§6.3:** Just added is a foldable group on Items, like the others (its peek when folded).
- **§7:** Collections loses "the home tab". Items: the Review line becomes the notice line, and Just added folds. New
  entries for **Search** (/search), **Wanted** (For me · For others) and **Lent out** (/lent), from the map canvas.
- **§4:** Wanted's tab icon, once drawn (a note says it is still to draw).
- As written, also: the floating + is on Wanted and never on Search or Lent out (§5.1); a page opened from a tab's page
  keeps that tab lit (§5.1); the rail's labelled button for Wanted follows its switch (§5.2).

### Decided here (tell me if you want it the other way)

- **The View button sits in the search row** (search · View · filter), not in the quiet line. It keeps the quiet line
  short at 375 px, and the button is 44 px next to the other two.
- **The Wanted tab appears with GC3,** not before. An empty tab with nothing to add until GC2 or GC3 is built would be
  a dead end. Until then the bar is Items · Collections · Sets.
- **One search is its own part, E7,** after E2. `/catalog/search` asks TMDB and Open Library for intake; the Search
  page needs a new read over the shared releases (catalog facts only), so it gets `/code-review high`.
- **"Waiting for you" (GC6, GC8) joins the notice line**, so Items' top keeps one line for things that ask something
  of you.
- **People stays without a tab;** map C's People tab goes to Later, for when accounts connect (GC6). The bar keeps a
  fifth slot for it.

### The consistency audit's walk

Local Supabase, a throwaway local user `walk-map@example.test` with 20 made-up things (generated photos, the fake
cutout worker, one fake review card, $0). Chrome loaded the app in a 375 px and a 1280 px frame: the window reported
1920 px, so the first laptop looks were redone in the frame. Light mode was forced with `data-scheme`. All seven
checks confirmed their findings (#7, #9, #12, #17, #18, #19); the numbers are in the audit, "The walk (done
2026-12-11)". The browser's local demo session was put back afterwards, and the servers were stopped. The walk user
and its things are still in the local database (a `db reset` clears them).

### Checks

- No tests: docs and the canvas only.
- The canvas boards were checked by adding up heights and widths, not looked at in a browser. The phone boards were
  raised to 1180 px so their captions fit.

### Not checked, and not done

- The canvas wasn't viewed rendered, and light mode wasn't drawn.
- The walk didn't cover a real phone, a screen reader, 2,000 things, or dark-scheme contrast measured on screen.

### For Ethan to check

1. The canvas "Provenance: the app's map": the Settled board and map A match what you picked.
2. `BATCH_E_PLAN.md`, "The app's map (decided 2026-12-11)" and the new E7, reads as you meant it.
3. `VISUAL_DIRECTION.md`, "Changed 2026-12-11, the app's map" and the new §7 entries (Search, Wanted, Lent out).

**Model:** Opus 5.5. **Hours:** 0.75 (Dec 11 00:24 to 00:31 MST, then 23:41 to about 00:05, from session timestamps, the pause of over 15 minutes between them removed; about 31 minutes, rounded up). **OpenAI spend:** $0.
