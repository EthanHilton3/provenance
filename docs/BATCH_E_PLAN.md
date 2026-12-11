# Batch E: faster Items, nested groups, places, a timeline

From the Dec 9 demo. Ethan's answers were given in chat on 2026-12-09 (a Plan session that put the questions to him).
No app code here. **The look changes (E2, E4) need mockups and a dated change to `VISUAL_DIRECTION.md` before they are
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
| E2 | The five-way switch at 375 px | Fine at five. What replaces it at six (with When) is **the map session's call** |
| E4 | A place's page | Its own things as tiles, and **each place inside as a row** ("Box 3 · 14 things") |
| E4 | Delete, "Leave them without a place" | The places inside **move up to the top** |
| E4 | How deep places nest | **4 levels** (house › room › shelf › box) |
| E5 | Six groupings on a phone | **The map session's call** |
| E5 | The chart's settings | **Trimmed:** Count: Things · Spent; Split by: None · Bought / A gift · Category. Full price, Place and Person go to Later |
| E5 | Two "Show"s on one screen | The chart's becomes **"Count"**; Items' Show filter (GC1) keeps its word |
| E5 | Colours; months to years | As planned: green Bought, violet A gift, hatched "about"; bars turn to years past about 6 years |
| E6 | When the due-back line shows | **Overdue, or due within 7 days** |
| E6 | The loan card | Accent tint; **warn with "Overdue"** when late |
| E6 | Back by | **No rush · In 2 weeks · In 1 month · Pick a date** |
| E6 | Lend several at once; people by search | **Both as planned**, the From picker included |

## First: the app's map (a Plan session of its own)

Ethan, 2026-12-09, after the mockups: the app's organisation "needs to be rethought" before more lands on Items. **E1
and E3 do not depend on it** (speed, and places in the database) and can be built now. **E2, E4, E5 and E6 wait** for
the map session, which may move where their screens live.

Answered so far:
- **Items is the page the app opens to** (today it is Collections), on its **All** view.
- **One search for everything:** a search on every page finds your things first, then releases in the shared catalog
  ("In the catalog", with "I have it" and "Want it").
- **Places, people, occasions and the timeline stay views inside Items** (the grouping switch), each heading opening
  its page.

Open, for that session:
- **The tabs.** Today Collections · Items · Sets. Coming: a wishlist (wanted releases, a set's missing pieces), the
  catalog search, price tracking. Options raised: Items · Collections · Sets · Wishlist; Items · Collections · Wanted
  (sets inside Wanted); Items · Shelves (collections and sets) · Wanted.
- **Is Items too busy?** Planned for its top: title, Review line, due-back line, search, Just added, a six-way switch,
  the quiet line. Ethan asks whether **lending gets its own page**: what you have lent out and (with joint accounts)
  what you are borrowing, "with a bunch of info", instead of a line and a Place group on Items.
- **Price tracking** for wishlist releases, on stores the user picks: only from sources whose terms allow it (no
  scraping a site that forbids it; APIs may need an agreement or cost money). Check each first.
- Phone and laptop: the tab bar, the laptop rail, the search's place in the top bar.
- **Items' views switch at six** (with E5's When): chips that scroll sideways, a menu button, or fewer views (Ethan,
  2026-12-11, left to this session).
- **Where Lent out lives:** a page reached from Items' due-back line, or a place of its own beside borrowing (above).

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
- **All**: the **first** grouping, on the left of the switch, and the one Items opens on (Ethan, 2026-12-09). No
  headings: every thing as tiles, newest added first. Just added stays above it.
- **Loose tiles** have a caption above them, "In Books itself · 3", so they don't read as the last subgroup's.
  **Subgroup headings** are smaller and indented: 15 px, 14 px in, no hairline (picks, 2026-12-11).
- **The switch** becomes All · Category · Occasion · Person · Place (Place arrives with E4; until then, four). Five
  fit at 375 px (about 67 px a segment). What replaces it at six, when E5 adds When, is the map session's call.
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
**still to draw:** the laptop width and the Filter and sort sheet (Show above Sort, the three sorts).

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

**Model: Sonnet** after the mockups. Branch `e4-places-ui`. Needs E3, and E2 for the switch.

- **The place picker** (Edit, the add form, a review card, the Add sheet's batch line, Move to…): a search, **Recently
  used** (up to 5), **All places** browsed one level at a time, **Not placed**, and **New place** (inside the place
  open, or from what was typed when nothing matches).
- **The item page:** a row in Details, as From is: the pin icon, "Kept in", "Home › Basement › Box 3" (each part opens
  that place) and **Move to…**; "Not placed" with **Choose a place** when it has none. Places nest at most 4 levels.
- **Once per batch:** on the Add items sheet, "Put them in: Box 3" (optional), carried to each card.
- **The Place grouping** in Items: top places as headings, the places inside as foldable groups (as nested Category),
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
in the list, with its occasion's date) and E2 (nested groups, the switch).

Ethan's answers (2026-12-09): a **When** grouping in Items, not a page of its own; the bars can count things, split
bought and gifts, money spent, and by category ("and anything else you can think of"); a date that is only "about"
counts in its month in a lighter, hatched tone; things with no date are a "No date · N" link beside the chart.

**Words** (2026-12-10): the split was "Bought or given"; it is **Bought / A gift**, its two series **Bought** and **A
gift**, since **Given** means given away (GC1).

- **The switch** becomes All · Category · Occasion · Person · Place · When. Six don't fit as equal segments at 375
  px; whether chips that scroll sideways or a menu button replace it is **the map session's call** (2026-12-11).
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
trimmed settings, the switch once the map session decides it, and the laptop width.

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
- **Items:** a line like the Review line, "2 things are due back" (or "1 overdue"), when any are due within 7 days or
  overdue; it opens the Lent out page. The Place grouping gets a **Lent out** group (with who has each, in the meta
  line), after the places and before Not placed.
- **The Lent out page** (`/lent`): "Out now" grouped by person (each thing, since when, back by), then **History**
  (past loans, newest first).
- **A person's page:** "Lent to ‹name› now" (overdue first) and "Borrowed before" (past loans).
- **With GC1** ([its lending row](GIFTING_CAPTURE_PLAN.md#1-ownership-history-and-the-given-filter-gc1)): a given,
  sold or gone thing can't be lent (Lend… is not offered, and Select skips it); giving a lent thing to its borrower
  closes the loan ("Sam keeps it"). Whichever of E6 and GC1 lands second builds this. A given thing's past loans stay
  in its history and on the Lent out page.

Mockups: the Lend sheet, the item page's loan card and history, the Items line, and the Lent out page. Picked
(2026-12-11). Where the Lent out page lives (a page reached from Items, or more) is the map session's call.

## Built from what the app already has (checked 2026-12-09)

The mockups were checked against today's components; every part builds from these, never a look-alike:

- **Sheets** are `Sheet.vue` (title 20 px Fraunces, round close, the action at the bottom). **Asking before a delete** is
  `ConfirmSheet` (the action first, Cancel under it with the focus, no close button), its choices in the slot.
- **Chips** are `Chip.vue` (44 px when tappable); **chosen people** are the From picker's giver chip (name and a 44 px
  Take out button). **Rows** are `ListRow`; **picking things** is `TickList`; **switches** are `Switch.vue`;
  **two to five choices** are `Segmented`.
- **Group headings** are Items' `group-head` (§6.3) at every level; nesting indents at most two levels (14 px each),
  and a deeper group shows its path in the heading ("Box 3 › Shoebox"). Today's inline parent ("Movies & TV › Blu-ray")
  goes when Category nests.
- **Lines at the top of Items** (due back) are `ReviewLine`'s shape, in the `after-stats` slot.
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
The audit's walk at 375 and 1280 px is still to do; the map session or E2's mockups do it first.

## Order

The map session first (or beside E1 and E3); it now also decides the switch at six views and where Lent out lives.
Then one mockup session redraws E5 to the picks, adds the laptop widths and E2's Filter and sort sheet, and writes
the dated changes into `VISUAL_DIRECTION.md`. Then:
E1 → E2 mockups and spec change → E2 → E3 → E4 mockups and spec change → E4 → E5 → E6. E1 and E3 can be built while
the mockups for E2, E4, E5 and E6 are being picked.

## Later (from this plan)

- An icon per kind of place (house, room, shelf, box, bin).
- Printable box labels with a QR code that opens the place's page; the scan page reads a place's code.
- Filter and sort in Items (Ethan: "eventually … really fleshed out"), which All will follow.
- **Things lent to you**, with the lender's back-by date: comes with sharing between accounts and joint ownership
  (things that live in two accounts), which is not designed yet (Ethan, 2026-12-09).
- **Reminders on the phone** when a loan is due (a push notification or an email): the app has no notifications yet.
- **More for the When chart** (trimmed from E5, 2026-12-11): Count by Full price; Split by Place and by Person.
