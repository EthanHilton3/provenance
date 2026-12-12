# Batch E: faster Items, nested groups, places, a timeline, one search

From the Dec 9 demo. Ethan's answers were given in chat on 2026-12-09 (a Plan session that put the questions to him).
No app code here. The app's map (tabs, Items as home, search) was settled on 2026-12-11 ([below](#the-apps-map-decided-2026-12-11)).
**The look changes (E2, E4, E5, E6, E7) need mockups and a dated change to `VISUAL_DIRECTION.md` before they are
built** (CLAUDE.md D). E1 and E3 change no screen's look and can be built first.

**Shared with the gifting plan** ([GIFTING_CAPTURE_PLAN](GIFTING_CAPTURE_PLAN.md), 2026-12-10):
- **Given means one thing:** you gave the thing away ([GC1](GIFTING_CAPTURE_PLAN.md#1-ownership-history-and-the-given-filter-gc1)).
  How a thing came to you is **Bought** or **A gift**; when it came is **Got it**. No part here says "given" for a
  thing someone gave you.
- **Things you no longer have:** once GC1 is in, a thing you gave away, sold or lost is hidden from Items unless
  Items' **Show** filter (Have · Given · Sold · Gone · All) says so. E2, E4, E5 and E6 each say what that means for
  them. Whichever of a part and GC1 lands second makes its reads take the filter.

## Ethan's answers (2026-12-09, in chat)

| Question | Answer |
|---|---|
| Items expected within a year | 500 to 2,000 |
| Thumbnail link life | 7 days, reused between visits so the phone keeps them. Full photos keep the hour |
| The complaint behind "Load more" | Grouped by category, Books showed 1 of 6 until Load more at the bottom. **Every group must be complete from the first draw** |
| Item page photo | The small thumbnail at once, then the full photo when it arrives |
| How a place is written | **Nested places**, made once and picked: Home › Basement › Box 3 |
| Do boxes move? | Yes: moving Box 3 moves everything in it |
| Where a place is set | The item page and Edit; once per batch at intake; on each review card; several at once in Items |
| What a place is for | A thing's place on its page; a page per place; a Place grouping in Items; search by place |
| Where places live | No new tab: Items' **Place** grouping, and the item page's "Kept in …" line, open a place's page |
| Deleting a place that holds things | A choice: move them up a level, move them to another place, or leave them with no place |
| Kinds of place (house, room, box) | Just a name for now; icons per kind go in Later |
| QR labels for boxes | Later |
| Place grouping headings | The top places, with the places inside as foldable groups, mirroring the nesting; "Not placed" last |
| A plain view of Items | **An ungrouped tile grid**, reached as a fifth grouping: Category · Occasion · Person · Place · **All** |
| Category grouping | **Nested:** the parent category is the heading and its subcategories fold inside it; both levels fold |
| Things filed on the parent itself | Loose tiles under the parent heading, **below** its subgroups (so the subgroups are reached first) |
| Subgroups when a parent opens | Open; each fold is remembered on the device |
| Fold all / Open all | Both levels |
| Just added in All | Kept, for the same page top everywhere (sorting will come, so All won't always be newest first) |
| Just added, off | A switch to hide the Just added row (the account sheet) |
| Sort by date | Newest logged, or by when you got it, newest or oldest first (E2); "newest logged" is named **Recently added** (picks, 2026-12-11) |
| A timeline | A **When** grouping in Items with a chart of when things arrived; see E5 |
| Lending | Record lending a thing to a person, with an optional back-by date and a history; see E6 |

## Ethan's picks on the mockups (2026-12-11, in chat)

The canvas's open choices, all answered. Each part below is written to them.

| Part | Choice | Pick |
|---|---|---|
| E2 | Things filed on the parent itself | A caption above them, **"In Books itself · 3"** |
| E2 | A subgroup's heading | **Smaller and indented**: 15 px, 14 px in, no hairline |
| E2 | Hide Just added | **For the account**, on every device |
| E2 | The sort "Newest first" | Renamed **"Recently added"**, beside "Got it: newest first" and "Got it: oldest first" |
| E2 | The five-way switch at 375 px | Fine at five. At six: **the View button** (map session, 2026-12-11) |
| E4 | A place's page | Its own things as tiles, and **each place inside as a row** ("Box 3 · 14 things") |
| E4 | Delete, "Leave them without a place" | The places inside **move up to the top** |
| E4 | How deep places nest | **4 levels** (house › room › shelf › box) |
| E5 | Six groupings on a phone | **The View button's menu** (map session, 2026-12-11) |
| E5 | The chart's settings | **Trimmed:** Count: Things · Spent; Split by: None · Bought / A gift · Category. Full price, Place and Person go to Later |
| E5 | Two "Show"s on one screen | The chart's becomes **"Count"**; Items' Show filter (GC1) keeps its word |
| E5 | Colours; months to years | As planned: green Bought, violet A gift, hatched "about"; bars turn to years past about 6 years |
| E6 | When the due-back line shows | **Overdue, or due within 7 days** |
| E6 | The loan card | Accent tint; **warn with "Overdue"** when late |
| E6 | Back by | **No rush · In 2 weeks · In 1 month · Pick a date** |
| E6 | Lend several at once; people by search | **Both as planned**, the From picker included |

## The app's map (decided 2026-12-11)

Settled in the map session (Ethan, 2026-12-11, in chat; [record](../progress/plan-app-map.md)). He picked **map A** of
three on the design canvas "Provenance: the app's map" (A: four tabs; B: Items · Shelves · Wanted; C: five tabs with a
People tab). Already answered on 2026-12-09: Items is home, on **All**; places, people, occasions and the timeline stay
views inside Items, each heading opening its page.

- **The tabs: Items · Collections · Sets · Wanted**, in that order, in the phone's tab bar and the laptop rail. Items
  is home: the app opens on it and the wordmark goes to it. **Wanted joins when GC3 builds it**; until then the bar is
  Items · Collections · Sets (Items first from E2). Four tabs are 94 px each at 375 px. **Wanted's icon** is drawn in the
  next mockup session (a ribbon bookmark was drawn; Ethan left it open).
- **One search:** a **search button** in the phone's top bar on every signed-in page (between the wordmark and the
  account initial), and a **search field at the top of the laptop rail**. Both open the **Search page** (`/search`):
  **Your things** first (tiles), then **In the catalog** (a row per shared release, with **I have it**, the add form
  prefilled, and **Want it**, to Wanted · For me). Each list keeps its own scoped search ("Search Books", "Search sets").
- **Items' top**, top to bottom: title and lede; **one notice line** (Review and lending together: "2 photos to review
  · 1 overdue", each part a link, hidden when neither has anything; GC8's "Waiting for you" joins it); the list top
  (search, the **View button**, the filter button); the quiet line; then **Just added as a foldable group** (its
  three-photo peek when folded, kept per grouping on the device like any group; the account's Hide Just added switch
  still hides it); then the groups.
- **The View button** replaces the grouping switch: a 44 px button in the list top, between the search and the filter
  button, saying the view ("Category ▾"). It opens a menu of **All · Category · Occasion · Person · Place · When**, each
  row with a hint ("Books › Manga, folding inside"): a sheet on a phone, a menu under the button on a laptop. Picking
  closes it. It has room for a seventh. `Segmented` stays for two to four choices elsewhere (a collection's Show,
  Wanted's For me · For others).
- **Wanted holds wants and gift ideas:** **For me** (your wishlist, lists for occasions, a set's missing pieces folded,
  then everything wanted; GC3) and **For others** (gift ideas by occasion, then person, "Mom · 2 of 3 bought"; GC2's
  one Gifts list). A `Segmented` at the top; the + follows it (**Add a want**, **New gift idea**). Price tracking, when
  it comes, is a line on a want; each source's terms are checked first (Later).
- **Lent out is a page under Items** (`/lent`; Items stays lit in the bar, and it has no +). Reached from the notice
  line, the Place grouping's **Lent out** group, a person's page and the item page's loan card. **Borrowed** (things
  lent to you, Later) becomes its second section once accounts can share.
- **People and occasions** stay pages reached from Items' groupings (and Wanted · For others). No People tab: the bar
  keeps its fifth slot free, which map C showed as a People tab for when accounts connect (GC6). Later, if that grows.

Not picked: **B** (Collections and Sets behind one Shelves tab: Sets a tap further, a new word) and **C** (five tabs:
a full bar, and due-back leaving Items for People).

The look changes go into `VISUAL_DIRECTION.md` as a dated change once Ethan says yes (proposed in the record). What
moves in each part is written in E2, E4, E5, E6 below and in the gifting plan's GC0.

## E1: every item at once, and thumbnails (no look change)

**Model: Opus** (a migration, storage, a backfill). Branch `e1-fast-items`.

- **All the item data first, then the groups.** Items asks for every item in one call (a list-only select of the
  columns the tiles, groups and search need; the server's 200 cap goes for this call, or it pages in a loop before
  drawing). The groups are built only when every item is in; the page seen last still draws at once from `pageCache`
  and is replaced when the full list arrives. **"Load more" goes.** At 2,000 items the list is about one request.
- **The main photo comes with the list.** Each item in the list carries its main photo's thumbnail URL, turn and
  look (cutout, framing), signed in one batch, as occasion and person pages already do (`groupings.py`). The
  per-tile `listPhotos` calls in `lib/photos.js` go from the lists (the item page keeps its own call).
- **Thumbnails.** When a photo is saved, a small copy is saved too (about 400 px on the long side, WebP, about
  15 times smaller than today's 2048 px JPEG); when a cutout is made, a small cutout too. A migration adds the paths;
  a one-time script makes them for the photos and cutouts that exist (local first; cloud with Ethan's yes). A photo
  with no thumbnail yet falls back to the full one.
- **Link life.** Thumbnails are signed for 7 days and the same URL is reused until near its end (kept with the
  item list on the device), so the browser's cache holds the pictures between visits. Full photos stay at an hour.
- **The item page** shows the thumbnail at once in the photo frame (the tile grows into it), then the full photo
  when it has loaded. No flash: the full one fades in over the small one.
- **Everywhere but the item page uses thumbnails:** Items' tiles and folded peeks, Just added, collection mosaics and
  tiles, sets, occasion, person and group pages, the shared page, pickers.
- On a phone, 2,000 tiles: the grid only lays out tiles near the screen if a test on a real phone shows a stall
  (measure first; `v-visible` already holds the pictures back).

Done when: Books shows all 6 on the first draw; a second visit to Items downloads no pictures it has already shown
(network panel); tests for the list call, the backfill and the fallback.

## E2: nested Category grouping, All, and the Just added switch (a look change)

**Model: Sonnet** after the mockups are picked. Branch `e2-items-groups`. Needs E1 (complete groups).

- **Category** groups by the parent category (19 of them); its subcategories are foldable groups inside it, open
  when the parent opens. Things filed on the parent itself are loose tiles **below** the subgroups. The parent's count
  is everything under it; its three-photo peek takes from everything under it. Fold all / Open all work on both
  levels. Folds are kept per grouping on the device, as today (§6.3).
- **All**: the **first** view in the View menu, and the one Items opens on (Ethan, 2026-12-09). No
  headings: every thing as tiles, newest added first. Just added stays above it.
- **Loose tiles** have a caption above them, "In Books itself · 3", so they don't read as the last subgroup's.
  **Subgroup headings** are smaller and indented: 15 px, 14 px in, no hairline (picks, 2026-12-11).
- **The View button** ([the map](#the-apps-map-decided-2026-12-11)) replaces the switch: "Category ▾" in the list
  top, between the search and the filter button, opening a menu of All · Category · Occasion · Person (Place arrives
  with E4, When with E5). A sheet on a phone, a menu under the button on a laptop; 44 px (audit #9).
- **From the map** (2026-12-11), also in E2: **Items is home** (the app opens on it, the wordmark goes to it) and comes
  **first** in the tab bar and rail (Items · Collections · Sets); the Review line becomes **the notice line** (Review
  now, lending from E6); **Just added is a foldable group** (folded: the three-photo peek; kept per grouping on the
  device). The search button in the top bar and the rail's search field come with E7.
- **Hide Just added:** a switch in the account sheet, **kept for the account** (every device). Stored with the
  account, not in the browser; the build picks where (auth user metadata needs no migration).
- **Sort by date** (Ethan, 2026-12-09), in Items' Filter and sort sheet (§6.1): **Recently added** (`created_at`,
  today's order; "Newest first" today, and "newest logged" in the answers above; named 2026-12-11), **Got it: newest
  first**, **Got it: oldest first**. "Got it" is when the thing came to you, bought or a gift: the occasion's date when the item has an
  occasion, else `acquired_on` (the schema's rule). It is never "Given", which means you gave it away (GC1). Things
  with neither date go last. No migration. The quiet line says the sort ("Sorted by got it, oldest first"). Imported
  things all share their import's `created_at`, so "Got it" is the sort that means something for them.
- **Given, sold and gone things** ([GC1](GIFTING_CAPTURE_PLAN.md#1-ownership-history-and-the-given-filter-gc1)):
  hidden from All, every group, its count and peek, Just added and both kinds of sort unless **Show** says so. Show
  sits in the same Filter and sort sheet, above Sort.

Mockups (artifacts) first: the nested Books heading open and folded at phone and laptop widths; a subgroup inside;
loose tiles below; the five-way switch at 375 px; the account sheet switch. Drawn at 390 px and picked (2026-12-11);
**still to draw:** the laptop width, the Filter and sort sheet (Show above Sort, the three sorts), the View button and
its menu, the notice line and Just added folded (drawn on the map canvas at 390 px; redrawn to the spec).

## E3: places in the database (no look change)

**Model: Opus** (a migration, RLS, moves). Branch `e3-places`.

- A `places` table: id, owner, name, parent (nested, as collections are), created and updated. **Owner-only** (RLS),
  never on a shared page, as `location` is today. **At most 4 levels** (house › room › shelf › box; picks, 2026-12-11).
- `items.place_id` (nullable). The old `location` text column stays as it is (unused by any screen; leave it alone,
  or carry any text into a place by hand).
- **A move is one step:** moving Box 3 under Attic changes its parent; its things follow because they point at the
  box. A move into its own inside is refused.
- **Delete** takes the choice: up a level (things and places inside go to the parent), to another place, or no
  place (its things lose their place; the places inside move up to the top). One database function, all or nothing.
- **Several at once:** one call sets the place of a list of the owner's items.
- **Intake:** a batch's place goes on the upload (as the batch occasion does) and each review card starts with it;
  the card can change it; confirm saves it. The model never sets or proposes a place.
- API: list places (the tree with counts), create, rename, move, delete with its choice, a place's page (its things
  and the places inside), set a place on one or several items. Search by place: a thing matches a search for any
  place on its path.

Done when: DB tests for RLS (another user can't read, move into or delete), moves (no loops), each delete choice,
and the batch place through confirm.

## E4: places on screen (a look change)

**Model: Sonnet** after the mockups. Branch `e4-places-ui`. Needs E3, and E2 for the View button.

- **The place picker** (Edit, the add form, a review card, the Add sheet's batch line, Move to…): a search, **Recently
  used** (up to 5), **All places** browsed one level at a time, **Not placed**, and **New place** (inside the place
  open, or from what was typed when nothing matches).
- **The item page:** a row in Details, as From is: the pin icon, "Kept in", "Home › Basement › Box 3" (each part opens
  that place) and **Move to…**; "Not placed" with **Choose a place** when it has none. Places nest at most 4 levels.
- **Once per batch:** on the Add items sheet, "Put them in: Box 3" (optional), carried to each card.
- **The Place grouping** in Items (**Place** in the View menu): top places as headings, the places inside as foldable groups (as nested Category),
  loose things in a place below its inner places, "Not placed" last.
- **A place's page** (`/places/<id>`, as an occasion's): eyebrow "Place", the path, the name, "3 places inside · 41
  things", then the places inside as **rows** ("Box 3 · 14 things", each opening its page) and its own things as
  tiles (picks, 2026-12-11). Rename, Move to…, Delete (the three
  choices, in a sheet that starts on Cancel), New place inside.
- **Select in Items:** as on an occasion's thank-yous: a quiet **Select** button by the quiet line (it reads **Cancel**
  while selecting); tiles take a tick; a bar floating above the tab bar with **Move 3 to…**, **Lend…** (E6) and
  **Tick all**.
- **Search** finds things by any place on their path.
- **Given, sold and gone things** ([GC1](GIFTING_CAPTURE_PLAN.md#1-ownership-history-and-the-given-filter-gc1)):
  hidden from the Place grouping, a place's page, its counts ("41 things") and a search by place unless Items'
  **Show** says so, as in collections.

Mockups (artifacts) first: the picker, the item page line, the batch line on the Add sheet, the Place grouping, a
place's page, the delete sheet, and Select with Move to… on a phone. Drawn at 390 px and picked (2026-12-11); **still
to draw:** the laptop width.

## E5: the timeline, a When grouping (a look change)

**Model: Sonnet** after the mockups (the chart's maths is plain counting). Branch `e5-timeline`. Needs E1 (every item
in the list, with its occasion's date) and E2 (nested groups, the View button).

Ethan's answers (2026-12-09): a **When** grouping in Items, not a page of its own; the bars can count things, split
bought and gifts, money spent, and by category ("and anything else you can think of"); a date that is only "about"
counts in its month in a lighter, hatched tone; things with no date are a "No date · N" link beside the chart.

**Words** (2026-12-10): the split was "Bought or given"; it is **Bought / A gift**, its two series **Bought** and **A
gift**, since **Given** means given away (GC1).

- **When** is the sixth row of the View menu (the map, 2026-12-11): "The chart, then years and months".
- **The chart** at the top of When: one bar per month (per year when the span passes about six years, or a Months ·
  Years switch), on one axis. **Count:** Things · Spent. **Split by:** None · Bought / A gift · Category (the top
  categories, past seven folded into Other). Trimmed on 2026-12-11: Full price and splits by Place and Person go to
  Later. The chart's setting is **Count**, not Show, so it never meets Items' Show filter (GC1) on one screen. Tapping a bar shows "Dec 2025 · 14 things · 9
  gifts, 5 bought" and opens that month below. A legend for two series or more; a table view behind the chart for
  screen readers.
- **Colours** (checked with the dataviz validator, 2026-12-09): Bought `#13805A` and A gift `#7B55D6` on light; `#3FAE82`
  and `#A08CF0` on dark. Both pass every check (CVD ΔE 20.4 light, 16.1 dark). Ledger's accent `#2F6B57` reads too grey
  for a series. Category splits use the validated eight-hue order, never cycled.
- **Spent** counts only things with a price, and says so ("From 140 of 212 with a price"). Private like every price.
- **Below the chart:** the things grouped by year, the months folding inside (as nested Category), newest first, or
  oldest first when the sort says so.
- **Given, sold and gone things** ([GC1](GIFTING_CAPTURE_PLAN.md#1-ownership-history-and-the-given-filter-gc1)): the
  chart, its "No date" count, Spent's "From 140 of 212" and the groups below count only what Items' **Show** shows
  (Have at first). When Show takes them in, a thing you gave away counts in the month it came to you, split by how it
  came (Bought or A gift), never as "given". The chart's own setting is **Count** (Things · Spent), so the two never
  share a word (2026-12-11).
- **Ideas for later, from the same data:** a running total (the collection growing, its own small chart, never a second
  axis); "On this day" (what you got on this date in past years); a year-by-day heat strip that shows seasons
  (birthdays, holidays); logged against got (how far behind the logging is).

Mockups: the When grouping at 390 px with the chart split Bought / A gift, a tapped bar, the hatched "about" months,
the No date link, and the six-way switch. Picked (2026-12-11); **still to redraw:** Count in place of Show, the
trimmed settings, When in the View menu, and the laptop width.

## E6: lending (a migration and a look change)

**Model: Opus** (a migration, RLS, one open loan per thing). Branch `e6-lending`. Needs E3 and E4 (places, the Place
grouping, Select).

Ethan's answers (2026-12-09): a lent thing **keeps its home place**; "back by" is **optional** ("no rush" never
nags); due and overdue loans show as **a line on Items** and on **the person's page**; what is out shows as a **Lent
out** group in the Place grouping, a **Lent out page** (with the history), on **each person's page** and on **the item
page** (its loan history). Phone notifications and "lent to me" are Later (below).

- **Database:** a `loans` table: owner, item, person (the same `people` as givers), lent on, back by (nullable),
  returned on (nullable), a note when lent and when returned. At most **one open loan per thing** (a unique index
  where returned on is null). Owner-only (RLS); never on a shared page. Returning sets the date; a loan is never
  deleted by returning it (it is the history). Deleting a person who has a loan asks first (as merging people does).
- **Lend:** from the item page (**Lend…** in More, and on the place card), and from Select in Items (several things to
  one person at once). A sheet: who, lent on (today), back by (No rush · In 2 weeks · In 1 month · Pick a date), a note.
- **Picking a person, as Continuity does** (Ethan, 2026-12-09; Continuity's `PeoplePicker` / `TokenField`): **no list
  of people until you type**, since the list will grow long. A search field ("Search or add a name"); matches appear
  under it as you type (up to 6, the typed letters bold, a hint such as "gave you 6 things"); picking one makes it a
  **chip above the field**, and tapping the chip takes it out. When nothing matches, the only choice is **New person
  "‹what you typed›"**. Lending takes one person (picking another replaces the chip).
  **The From picker changes the same way** (the add form, Edit, a review card): today it lists every group and person
  as tick rows (G1); it becomes the chip field (several chips), with groups as matches too (the group icon), and "Pick
  as many as gave it" under it. A change to G1's look, so it goes in `VISUAL_DIRECTION.md` with the E6 picks.
- **The item page:** above "Kept in", a card in the accent tint, "Lent to Sam since Dec 2 · back by Jan 5" (overdue in `warn`, with the
  icon and the word "Overdue", never colour alone) and **Mark returned** (a sheet: returned on, today; a note). Below
  the details, **Lending history**: each loan, person, from and to.
- **Items:** lending joins **the notice line** (the map, 2026-12-11): "2 photos to review · 2 due back" (or "1
  overdue", in `warn` with the icon), when any are due within 7 days or overdue; its part opens the Lent out page. The Place grouping gets a **Lent out** group (with who has each, in the meta
  line), after the places and before Not placed.
- **The Lent out page** (`/lent`), a page under Items (Items stays lit in the bar; no +): "Out now" grouped by person
  (each thing, since when, back by), then **History** (past loans, newest first). Reached from the notice line, the
  Place grouping's Lent out group, a person's page and the item page's loan card. **Borrowed** joins it as a second
  section when things lent to you come (Later).
- **A person's page:** "Lent to ‹name› now" (overdue first) and "Borrowed before" (past loans).
- **With GC1** ([its lending row](GIFTING_CAPTURE_PLAN.md#1-ownership-history-and-the-given-filter-gc1)): a given,
  sold or gone thing can't be lent (Lend… is not offered, and Select skips it); giving a lent thing to its borrower
  closes the loan ("Sam keeps it"). Whichever of E6 and GC1 lands second builds this. A given thing's past loans stay
  in its history and on the Lent out page.

Mockups: the Lend sheet, the item page's loan card and history, the Items line, and the Lent out page. Picked
(2026-12-11). Where the Lent out page lives: a page under Items (the map, 2026-12-11).

## E7: one search (a look change; from the map, 2026-12-11)

**Model: Sonnet** after the mockups; `/code-review high` (it reads the shared catalog). Branch `e7-search`. Needs E1
(every item loaded, so your things are searched in full) and E2 (Items first).

- **Where:** a **search button** in the phone's top bar on every signed-in page (`aria-label` "Search everything"),
  and a **search field at the top of the laptop rail**. Both open the **Search page** (`/search`), the cursor in its
  field. Each list keeps its own scoped search.
- **Your things** first, as tiles (a sideways row past 8, "See all N" opening Items with the search filled in): name,
  release title, category, and with E4 a place on the path.
- **In the catalog:** shared releases that match, a row each (58 px thumbnail, title, kind and edition), with **I have
  it** (the add form, prefilled with the release) and, once GC3 is built, **Want it** (to Wanted · For me). **Catalog
  facts only**, never `created_by` or anything private (as the shared page). A new read endpoint over `releases` (and
  their works), paged; the scoring is the build's to pick and test (trigram on titles is a start). Not TMDB or Open
  Library: `/catalog/search` stays for intake.
- **Given, sold and gone things** (GC1): Your things follows Items' **Show** filter (Have at first).
- The 36 px row buttons get a 44 px hit area (audit #9).

Mockups: the Search page at 390 and 1280 px (drawn at 390 on the map canvas), the bar's button and the rail's field.

## Built from what the app already has (checked 2026-12-09)

The mockups were checked against today's components; every part builds from these, never a look-alike:

- **Sheets** are `Sheet.vue` (title 20 px Fraunces, round close, the action at the bottom). **Asking before a delete** is
  `ConfirmSheet` (the action first, Cancel under it with the focus, no close button), its choices in the slot.
- **Chips** are `Chip.vue` (44 px when tappable); **chosen people** are the From picker's giver chip (name and a 44 px
  Take out button). **Rows** are `ListRow`; **picking things** is `TickList`; **switches** are `Switch.vue`;
  **two to four choices** are `Segmented`; **Items' views** are the View button's menu (the map).
- **Group headings** are Items' `group-head` (§6.3) at every level; nesting indents at most two levels (14 px each),
  and a deeper group shows its path in the heading ("Box 3 › Shoebox"). Today's inline parent ("Movies & TV › Blu-ray")
  goes when Category nests.
- **The notice line** at the top of Items (Review and due back in one line) is `ReviewLine`'s shape, in the
  `after-stats` slot.
- **A place's page and the Lent out page** use `ListTop` (title, lede, search, quiet line), eyebrow section heads and
  foldable groups, as an occasion's or a person's page (`GroupingView`); a long history is folded at first, as "Sent ·
  N" is.
- **Select** in Items is GroupingView's: a quiet **Select** button (it reads **Cancel** while selecting) and a bar that
  floats above the tab bar (**Move 3 to…**, **Lend…**, **Tick all**).
- **Icons** come from `icons.js`: `pin` for a place, `swap` for a loan, `clock` for due and overdue. No new icon.
- **Words:** "Kept in" (label), "Move to…" (action), "Not placed", "Lent out", "Back by", "No rush", "Mark returned",
  "Find or add a person". The sort "Newest first" becomes **"Recently added"** beside the two "Got it" sorts. How a
  thing came is **Bought** or **A gift**; **Given** is only for giving it away (GC1).
- **On the item page**, "Kept in" is a row in Details (as From is), and the loan is a card (as the thank-yous are).
- **Scale:** no picker lists everything. People: search first (no list until you type). Places: search, **Recently
  used** (up to 5) and **All places** browsed one level at a time. The chart: past about six years, bars are years; a
  month is reached by dragging along the chart (a crosshair), not by hitting an 8 px bar, and the table view lists
  every month.
- **Laptop (1024 px and up):** sheets are dialogs, the grid has 5 columns, the chart is wider (more months before it
  turns to years). Each build session walks its screens at 375 and 1280 px.

## The consistency audit's findings that join these parts

[CONSISTENCY_AUDIT.md](CONSISTENCY_AUDIT.md) (2026-12-09) tags findings **[E1]** to **[E6]**; each part reads its own
and fixes them in the same branch:
- **E1:** #1 (one full list; take "loaded so far" out of the lede) and #2 (tick lists drop the 1,000 cap and draw only
  the rows near the screen).
- **E2:** starts with #4 (one foldable-group component, used by Items, collections and grouping pages), #9 (Segmented
  and chips to 44 px), #12 (tile names cut to two lines), #13 (words).
- **E4:** #3 (one searchable single-pick list, built once for places and reused for occasions and Merge into; never a
  native select), #6 ("Where from" vs "From"), #14 (leaving a sheet with work asks first), #16 (one empty state), #19
  (keyboard and screen reader, Select included), #20.
- **E6:** #3 and #20 as E4, and the chip field for people.
The audit's walk at 375 and 1280 px was done in the map session (2026-12-11): all seven checks confirmed the findings;
the numbers are in [the audit](CONSISTENCY_AUDIT.md#the-walk-done-2026-12-11).

## Order

The map was settled on 2026-12-11 ([above](#the-apps-map-decided-2026-12-11)). Next, one mockup session: E5 redrawn to
the picks, the laptop widths, E2's Filter and sort sheet, the View button and menu, the notice line, Just added
folded, E7's Search page, Wanted's icon, and the dated changes into `VISUAL_DIRECTION.md` (the map's, once Ethan says
yes). Then:
E1 → E2 mockups and spec change → E2 → E7 → E3 → E4 mockups and spec change → E4 → E5 → E6. E1 and E3 can be built while
the mockups are being picked. The Wanted tab comes with the gifting plan's GC3.

## Later (from this plan)

- An icon per kind of place (house, room, shelf, box, bin).
- Printable box labels with a QR code that opens the place's page; the scan page reads a place's code.
- Filter and sort in Items (Ethan: "eventually … really fleshed out"), which All will follow.
- **Things lent to you**, with the lender's back-by date: comes with sharing between accounts and joint ownership
  (things that live in two accounts), which is not designed yet (Ethan, 2026-12-09).
- **Reminders on the phone** when a loan is due (a push notification or an email): the app has no notifications yet.
- **More for the When chart** (trimmed from E5, 2026-12-11): Count by Full price; Split by Place and by Person.
- **A People tab** (map C, 2026-12-11): people, occasions, thank-yous to send and Lent out in one tab, the bar's fifth
  slot. Worth another look when accounts connect (GC6).
- **Price tracking** on a want, from sources whose terms allow it (check each first; some need an agreement or cost).
