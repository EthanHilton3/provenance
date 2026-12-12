Status: Current (2026-12-09). Plan session; no app code changed.

# Consistency audit: the app against itself

The question was where the app does one job two ways, what breaks at the sizes Ethan expects within a year (2,000
things, 200 people, long names, a laptop), which words are unclear, and where accessibility falls short.

Checked against `VISUAL_DIRECTION.md` sections 2, 5, 6 and 7, which win where they disagree with the code. Line numbers
are for `main` at `71c4b44`, each found again with a search before it went in here.

**How it was done.** Every view and component under `frontend/src` was read (about 11,500 lines, in three slices:
the frame and list pages, the item page and its sheets, intake and the front door). Colour pairs came from
`scripts/check_colors.mjs --report`, plus a small script for the pairs it doesn't check (non-text edges, tinted rows,
photo overlays).

**Not covered at first.** The walk at 375 px and 1280 px did not happen past one laptop look at Collections: the dev
server was not reachable from Chrome. Nothing was measured on a real phone, with a screen reader or at 2,000 real
things. The scale findings come from the code: page sizes, caps, and what is drawn for each row. **The walk was done
in the map session (2026-12-11)**: every check confirmed its finding ([results](#the-walk-done-2026-12-11)).

**Batch E tags.** **[E1]** to **[E6]** mark a finding that a part of [batch E](BATCH_E_PLAN.md) touches. Fix it in that
part, or settle it before the part's mockups. **Look change** marks a fix that changes how a screen looks, which needs
Ethan's yes and a dated line in `VISUAL_DIRECTION.md` first (CLAUDE.md D).

## The short list, by payoff

| # | Finding | Size | Batch E |
|---|---|---|---|
| 1 | Items searches, groups and counts only the things loaded so far (50 a page) | M | **E1** fixes it |
| 2 | The tick lists stop at 1,000 things and draw every row | M | **E1** (extend it to pickers) |
| 3 | Picking one from a list is done five ways; long native selects have no search | L | **E4, E6** |
| 4 | Foldable groups are copied three times and have drifted | S | **E2, E4, E5** |
| 5 | An item's occasion can't be changed after it is saved | S | – |
| 6 | "Where from" sits right above "From", and they mean different things | XS | **E4** (words) |
| 7 | Light scheme: edges of fields, chips and the AI-unsure mark are under 3:1; tile names over light cutouts too | S | look change |
| 8 | Review shows only the newest 100 photos, and never reaches the oldest | S | – |
| 9 | The Segmented switch and several chips and buttons are under 44 px | S | **E2, E5** |
| 10 | The five questions on a review card are laid out five ways | M | – |
| 11 | 58 hand-made `btn` buttons skip `Button` (busy states differ) | M | – |
| 12 | Tile names are never cut off, so a long name covers the photo | XS | **E2** (All) |
| 13 | Words: things or items, five "no results" lines, mixed verbs, jargon | S | **E2, E4, E6** |
| 14 | Closing a sheet with work in it asks first in some sheets, not others | S | **E4, E6** |
| 15 | Yes/no fields use four different controls | S | – |
| 16 | Five empty states | S | **E4, E6** |
| 17 | Edit: 15 photos push the fields far down; no way to add a photo; Add and Edit differ | M | – |
| 18 | Laptop: the scan page stays phone-shaped; two layouts switch at odd widths | S | – |
| 19 | Keyboard and screen reader gaps (seven, listed) | S | **E4** (Select) |
| 20 | Smaller copies that have drifted (rename sheets, search fields, tick rows, photo tags…) | S | **E4, E6** |
| 21 | Where the code and the spec disagree (three) | XS | – |

Sizes are rough: XS is under 15 minutes, S under an hour, M a session, L more than one.

## The one way to do each job

The pattern to keep for each recurring job, so new work (batch E above all) reaches for one thing. The findings below
point back here.

| Job | Keep | Not |
|---|---|---|
| A sheet | `ui/Sheet` (dialog role, focus trap, Esc, a centred dialog from 1024 px) | hand-made overlays (`IntakePhoto.vue:17`) |
| Ask before destroying | `ui/ConfirmSheet` with `danger`, starting on Cancel | closing with no question |
| A button | `ui/Button` (`busy` keeps its words and shows the spinner; `to` for links) | `class="btn …"` and swapped "Saving…" text |
| Pick several things | `ui/TickList` | copied tick rows (`FromPicker`, `PeopleTicks`, `GroupingView`) |
| Pick one from a long list | **one searchable single-pick list** (TickList with `max` 1, or the rows-and-search shape E4 builds for places) | native `<select>` of everything |
| Pick people | **E6's chip field** (no list until you type; Continuity's `PeoplePicker`) | today's full list of everyone |
| Choose between 2 and 4 options | `ui/Segmented` | a `<select>` (Sets' sort) |
| Yes or no | `ui/Switch` (Segmented only when "Not recorded" is a third answer) | native checkboxes, a chip tapped again to clear |
| A chip | `ui/Chip` (needs a `to` prop to link) | `.from-chip`, `.member-chip` |
| A row that opens something | `ui/ListRow` | hand-made rows |
| A group heading that folds | **a new `ui/FoldGroup`** (§6.3) | the three copies today |
| A thumbnail | `ui/Thumb` | hand-made `<img>` with an "IMG" placeholder |
| An empty page or section | **a new `ui/EmptyState`** (icon, Fraunces title, one line, one action), built from Collections' | the five versions |
| A search field | **a new `ui/SearchField`** (ListTop's: 44 px, radius 14, labelled) | the same class string pasted four times |
| A question on a review card | `OwnedQuestion`'s shape: an info `Message` with an icon, a semibold lead, small `Button` answers | the other four shapes |
| Progress or status | `Message live="status"`, one live region per batch | an `aria-live` on every row |

## Findings

### 1. Items only knows the things it has loaded [E1]

`views/ItemsView.vue:115` (`PAGE = 50`) and `:129` load 50 things a page. Search, the groups, their counts, the
folded peeks and "Show N things" all work on what has been loaded. The lede says "50 things loaded so far" (`:212`).

At 2,000 things, a search for an old one finds nothing until **Load more** (`:76`) has been pressed about 40 times.
Ethan's Books-showed-1-of-6 complaint is this.

- **Keep:** one full list, then group, as E1 plans.
- **Fix:** E1 as written. When it lands, take "loaded so far" out of the lede and add the limited count the spec asks
  for (#21).

### 2. The tick lists stop at 1,000 and draw every row [E1]

`lib/collections.js:372` (`allItems`, `cap = 1000`) feeds New collection (`NewCollectionSheet.vue:71`), Fill this
piece (`FillPieceSheet.vue:51`) and New set (`NewSetSheet.vue:251`). Things past the newest 1,000 can't be picked; the
sheet says so (`moreThings`, `lib/collections.js:387`).

`ui/TickList.vue:22` draws every row, and search filters the whole list on each key. `:72` and `:73` call
`modelValue.includes` for each row, so the cost grows with rows times picks. Each opening of those sheets also reads
every page again (5 requests in a row at 1,000).

- **Keep:** TickList.
- **Fix:** have TickList use E1's one full list, cached for the visit, and drop the cap. Draw only the rows near the
  screen (or the first 100 and "Keep typing to narrow it"). Hold the picks in a `Set`.
- **E1** lists "pickers" for thumbnails only; add the cap and the row drawing to its scope.

### 3. Picking one from a list is done five ways [E4, E6]

| Where | How |
|---|---|
| Occasion (review card, batch line, scan) | native `<select>`, "+ New occasion…" last (`OccasionPicker.vue:8`, `:11`), then an inline form with raw buttons (`:30`, `:31`) |
| Merge into… (a person or occasion) | native `<select>` of every one (`GroupingView.vue:185`) |
| Move a collection | native `<select>` (`CollectionView.vue:130`) |
| Inside (New collection) | native `<select>` (`NewCollectionSheet.vue:12`) |
| Add to a collection, Add to a set | `ListRow` lists with no search (`ItemCollections.vue:37`, `AddToSetSheet.vue:20`, `:28`) |
| Fill this piece, a set's checklist | TickList with `max` 1 (`FillPieceSheet.vue`, `NewSetSheet.vue:90`) |
| Category | its own combobox (`CategoryPicker.vue`), which works well |

At 300 occasions or 200 people a native select is a long wheel with no search, and on a laptop it stays a phone-style
picker. "New occasion" works nothing like "New person" in the From picker (a soft button that opens a sheet).

- **Keep:** one searchable single-pick list with "New …" as a button that opens a sheet. E4 is about to build this
  shape for places ("as the From picker is: a search, the tree, New place"), and E6 replaces the From picker with a
  chip field.
- **Fix:** decide the single-pick component **in E4's mockups**, build it once in E4, and move occasions, Merge into,
  Move, Inside and Add to a collection or set onto it. Category stays as it is.
- E4's **Move to…** must not be a native select.

### 4. Foldable groups are copied three times [E2, E4, E5]

The heading button, chevron, count and three-photo peek are written out in `views/ItemsView.vue:56`,
`components/CollectionBody.vue:83` (its CSS from `:189`) and `views/GroupingView.vue:83`. They have drifted apart:

- **padding:** `0 4px` in two of them, `0 12px 0 16px` in GroupingView;
- **peek ring:** `ground` in two, `card` in GroupingView;
- **reduced-motion rule:** only GroupingView has its own;
- **layout:** GroupingView puts its groups inside a `card` with the count in the name ("· 4"), against §6.3's heading
  on the page with a hairline and a separate 13 px count.

The group names are buttons, not headings, so heading navigation skips every group on Items.

- **Keep:** §6.3.
- **Fix:** a `ui/FoldGroup` (a 48 px heading button inside an `h2` or `h3`, `aria-expanded`, the peek, a slot for the
  tiles), used by all three. **Do it at the start of E2:** nested Category (E2), the Place grouping (E4) and When (E5)
  all nest it two levels deep.

### 5. An item's occasion can't be changed after it is saved

`lib/item.js:23` (`ITEM_FIELDS`) has no `occasion_id`, and `components/ItemForm.vue` has no occasion field. Yet the item
page shows the occasion in its From row (`lib/item.js:201`). Review cards, the batch line and the scan page set it
through `OccasionPicker` (`IntakeCard.vue:107`, `IntakeGrid.vue:26`, `PhotoBatch.vue:56`, `ScanView.vue:76`).

An occasion set by mistake on a review card can't be fixed anywhere, and a thing typed in by hand can't have one.

- **Fix:** add the occasion to ItemForm beside From, using the picker from #3, and send `occasion_id` in the patch.
  Check the backend accepts it on an update.
- If this was on purpose, say so in the spec. I found no note that it was.

### 6. "Where from" above "From" [E4]

`components/ItemForm.vue:70` labels the `source` text field "Where from", with the placeholder "Gift, eBay, Target…"
(`:71`). Right under it is **From** (`:76`), the givers. A first-time user will type a giver into the first, or "Gift"
and skip the second.

E4 adds a third place word, "Kept in".

- **Fix (words only):** "Bought at", placeholder "eBay, Target, a yard sale" (and `ITEM_FIELDS` `:33`). Settle it with
  E4's words so that "From" means who gave it, "Bought at" where it was bought, and "Kept in" where it is now.

### 7. Light-scheme edges and tile names fall under the contrast bar [look change]

`check_colors.mjs` passes: every text pair is 4.5:1 or more in both schemes. It does not check non-text edges (WCAG
1.4.11 asks 3:1 where an edge is what shows a control) or text over photos. Measured from `theme/schemes.css`:

| Pair | Light | Dark |
|---|---|---|
| `field` (an input) against `ground` | 1.11 | 1.19 |
| an input's `ring-line/25` edge | 1.69 | 2.28 |
| `chip` (an unselected chip or segment) against `ground` | 1.09 | 1.30 |
| `flag-line` (the AI-unsure dashed edge) against `flag` | **2.08** | 3.14 |
| the missing piece's dashed `faint` at 70% against `ground` | 2.97 | 3.77 |
| text on the Review line (`accent` 16% over `card`): text, muted, accent | 12.8, 5.5, 4.9 | 10.7, 5.2, 6.3 |
| text on the rail (`side`): muted, faint | 5.9, 5.1 | 7.6, 6.4 |

The AI-unsure mark is **not** colour alone: it has a dashed edge and a "?" note in words (`style.css`, `.flag-note`).
Inputs carry visible labels. So the low edges make things harder to find, not impossible to use. Still, an empty input
on paper is nearly invisible.

**Tile names.** The overlay (`ui/Tile.vue:144`) runs from clear to black at 78% across about 80 px. The name sits
near the middle of it, at roughly 40% black. White there over a white background works out at about **2.7:1**. In light
mode a cutout tile sits on its tint at 20% on white, so names over light cutouts are likely under 4.5:1. This is a
calculation, not a measurement on screen.

- **Fix:**
  - add the non-text pairs at 3:1 to `check_colors.mjs`;
  - darken the input edge (about `line/45` in light) and `flag-line` in light (about `#A88437`);
  - start the tile overlay's ramp higher (black at about 55% where the name sits), or give the name a soft shadow.
- All three are palette or look changes: mockups and a dated spec line first.

### 8. Review shows only the newest 100, and never reaches the oldest

`views/IntakeView.vue:118` and `views/ReviewView.vue:82` ask for `limit: 100`. The server sorts newest first
(`backend/app/intake.py:240`).

- With 200 photos waiting, the counts in the rail, the Review line and the lede stop at 100, with no word that there
  are more.
- `ReviewView.vue:98` picks the next card as the oldest *of the newest 100*, so the oldest 100 wait until every newer
  one is done.
- `ReviewView.vue:74` calls `countWaiting()` on every poll while a card is being read, which fetches the whole list
  with its signed photo links every 2 seconds.
- **Fix:**
  - a count from the server, and "Showing 100 of 200";
  - ask the server for the oldest `needs_review` job;
  - count once when the page opens and after a save.
- At 100 or more waiting, IntakeView's single long list (`:35`) wants grouping by status ("Needs you", "Being read"),
  with the same FoldGroup as #4.

### 9. Tap targets under 44 px [E2, E5]

| Where | Size |
|---|---|
| `ui/Segmented.vue:50` `.tab`, and `.pill` `:55` (the group's padding isn't part of the button) | 38 px high |
| `ui/Chip.vue:12`, a tappable `compact` chip | 36 px |
| `views/ItemDetailView.vue:594`, the From chips on the item page (collection chips on the same page are 44) | 36 px |
| `components/NewSetSheet.vue:67`, remove a piece | 36 px wide |
| `components/IntakeStacks.vue:85`, remove a photo | 32 px |
| `components/IntakeGrid.vue:335` `.cat`, and the `.flag-note` buttons `:48` | 32 px |
| `ui/Switch.vue:5`, with no clickable row around it on the thank-you switch | 30 × 52 |
| `ui/RangeSlider.vue:67`, the handles | 22 px |

Segmented carries Show, Group by and Sort on every list page. E2 makes it five ways and E5 six.

- **Fix:**
  - `min-height: 44px` on the segment itself;
  - a 44 px hit area (a pseudo-element) where the look must stay smaller;
  - make a switch's whole row its `<label>`.
- **E2/E5:** check the five- and six-way switch at 375 px with 44 px segments in the mockup. Six won't fit as
  segments; the plan already says so.

### 10. Five layouts for a question on a review card

| Question | Shape |
|---|---|
| The barcode offer | a plain card (`IntakeCard.vue`, from the comment at `:12`) |
| Which film is this | a card with a `.label` (`CatalogMatch.vue:25`) |
| Already in the catalog | an info `Message` with a `<strong>` lead and raw buttons (`DuplicatePrompt.vue:7`, `:9`) |
| Already own it | an info `Message` with `Button` answers (`OwnedQuestion.vue:9`) |
| The AI asks | a tinted panel with its own uppercase eyebrow, off the type scale (`FollowUps.vue:7`) |
| Changed in another tab | a warn `Message` (`ConflictPanel.vue:6`) |

A card can stack three of these, and they read as unrelated widgets, so it isn't clear which need an answer before
Save.

- **Keep:** OwnedQuestion's shape (the table above).
- **Fix:** move the other four onto it; "The AI asks" uses the `.eyebrow` class.

### 11. Hand-made buttons

58 `class="btn …"` buttons in 20 files skip `ui/Button`. The most are in IntakeCard (10), IntakeGrid (9), ScanView (6)
and PhotoBatch (6). Their busy states are swapped words ("Saving…", `IntakeCard.vue:136`; "One moment…",
`SignInView.vue:52`), not Button's spinner and `aria-busy`. Some have no `type` (`ItemsView.vue:32`).

Log in, which the spec says is "the same green primary button everywhere", comes in three versions: the top bar, the
hero with a glow, and the form's raw button.

- **Fix:** `Button` everywhere, `:to` for links, and one large size for the hero, the footer and the log-in form. A
  mechanical change; good for a subagent.

### 12. Tile names are never cut off [E2]

`ui/Tile.vue:72` uses `break-words` with no line limit. A 60-character name with no spaces wraps to 5 lines, which is
taller than a Just added tile (128 px wide) and covers the picture.

- **Fix:** three lines at most (`line-clamp-3`) with `overflow-wrap: anywhere`. The link's accessible name keeps the
  whole name.
- Matters most for E2's All grid and E4's place pages.

### 13. Words

| Same job | Today | Use |
|---|---|---|
| What you own | "things" in lists and search; "item" in `ItemsView.vue:43` ("Add your first item"), `IntakeView.vue:18` ("Saved 2 items"), `IntakeGrid.vue` ("items found", then "things it couldn't identify" at `:20`) | **things**; "Items" only as the tab's name and "Add items" |
| Nothing found | "No collection called" (`CollectionsView.vue:35`), "Nothing here called" (`CollectionBody.vue:57`, `GroupingView.vue:162`), "Nothing in here called" (`CollectionBody.vue:71`), "Nothing called" (`TickList.vue:19`) | "Nothing called “x”." |
| Taking out | "Remove from this collection" (`ItemCollections.vue`), "Take it out" (`ItemSets.vue:35`), "Take out" (`FromPicker.vue:13`) | "Remove from …" (the spec's word) |
| Confirm a new thing | "Make it · N things", "Make the set", "Add them" (`FromPicker.vue:87`), "Add occasion" (`OccasionPicker.vue:31`), "Move it" (`CollectionView.vue:134`), "Merge" (`GroupingView.vue:191`) | "Make it …" for every New … sheet; plain verbs otherwise |
| The main photo | "Main" (`EditItemSheet.vue:17`) and "Make main" (`ItemPhotos.vue:103`) | Make main |
| The camera | "Take photo" (`PhotoPicker.vue:10`), "Take a photo" (the Add sheet) | Take a photo |
| Typing it in | "Add by hand" (`IntakeView.vue:50`, `ScanView.vue:53`), "Type it in" (the Add sheet) | Type it in |
| Tick everything | "Select all / None" (`IntakeGrid.vue:29`, `:30`), "Tick all / Untick all" (`CatalogMatch.vue:58`, `:59`) | Select all / Select none |
| Sorting | "Sort things" (`ItemsView.vue:15`), "Sort by" (Sets), "Order" (a collection) | **Sort by** everywhere; E2 adds date sorts, so settle one option set then |

**Unclear words:**

- **"Arrange by … Item"** (`lib/collections.js:117`) means one list with no groups. Say "One list".
- **"release"** (`DuplicatePrompt.vue:9`, `CatalogMatch.vue`, `BoxFilms.vue:14`): say "this edition" (DVD, Blu-ray)
  and explain "the shared catalog" once.
- **Raw worker errors** are shown as they are (`IntakeCard.vue:63`, `lib/intake.js:461`). Map them to plain
  sentences.
- **"(general)"** after a parent category (`CategoryPicker.vue`) is never explained.

### 14. Leaving a sheet with work in it [E4, E6]

These ask first:

- Edit: "Discard your changes?", "Keep editing" (`EditItemSheet.vue:59`)
- Add items, with photos picked (`AddItemsSheet.vue:48`)
- Discarding a review card (`IntakeCard.vue:141`, `IntakeGrid.vue:96`, `IntakeView.vue:59`)

These lose the work with no question:

- New set with pieces typed (`NewSetSheet.vue:8`)
- New collection with things ticked (`NewCollectionSheet.vue:5`)
- New person and New group (`FromPicker.vue:81`, `:90`)

Removing a row on the AI's list (`IntakeGrid.vue:70`) and an added photo (`IntakeCard.vue:46`) take effect at once,
with no undo.

The three discard questions are worded three ways:

- "Discard this photo?" / "Discard this card?"
- "Nothing is saved to your things" / "nothing is saved" / "the whole list"

- **Keep:** ConfirmSheet `danger`, starting on Cancel, whenever the draft isn't empty.
- **Fix:** one title, "Discard this photo?", and one sentence. For single rows, remove with an Undo in a `Message`.
- E4's place sheets and E6's Lend sheet should follow this from the start.

### 15. Yes/no fields, four ways

| Field | Control |
|---|---|
| A category's yes/no fields | native checkboxes (`CategoryFields.vue:25`, `:46`) |
| Sealed | Segmented, with "Not recorded" as a real third answer |
| Condition | chips tapped again to clear (`ItemForm.vue:51`), a pick-one |
| Cut out, Needs a thank-you | `Switch` |

- **Fix:** Switch for category yes/no fields. Keep Sealed and Condition as they are, since they aren't plain yes/no.

### 16. Empty states, five versions [E4, E6]

| Where | Version |
|---|---|
| `CollectionsView.vue:29` | TabIcon 48, Fraunces, 38ch |
| `SetsView.vue:41` | the same, 40ch |
| `CollectionView.vue:51` | `Icon box`, stroke 1 |
| `GroupingView.vue:166` | an icon per kind |
| `ItemsView.vue:41` | Icon 56, a 1.25rem heading, scoped CSS |

The shared page uses a plain line (`SharedCollectionView.vue:51`). Item-page sections use muted lines in their own
words ("Not in any set yet.", `ItemSets.vue:14`; "Not in any collection yet.", `ItemCollections.vue:15`).

- **Fix:** `ui/EmptyState` built from Collections'. E4 (a place with nothing in it, "Not placed") and E6 (Lent out,
  nothing out) both need it.

### 17. Edit and the add form

- **15 photos push the fields down.** Each photo in Edit is an 88 px thumbnail with four buttons and a switch
  (`EditItemSheet.vue:11` to `:31`), and two fit across the 480 px panel. So 15 photos are about 8 rows (around
  1,800 px) before Name.
  - Fix: a sideways strip as on the item page, with the selected photo's actions under it, or one compact row per
    photo with a More menu.
- **Edit can't add a photo.** The section is hidden when there are none (`:11`). The add form puts photos after the
  fields, with PhotoPicker's two buttons (`AddItemView.vue:23`). The spec says Edit has "the same fields as the add
  form".
  - Fix: one photo block shared by both, with photos first and the item page's dashed add slot.
- **Two columns at the window's width, not the panel's.** `ItemForm.vue:165` switches to two columns at a window
  width of 520 px, so inside the 480 px Edit panel on a laptop the date and price pairs are squeezed to about 216 px
  each.
  - Fix: a container query on the form.

### 18. Laptop width

- **The scan page stays phone-shaped.** `ScanView.vue` is one column, and the camera box is 4:3 at full width
  (`BarcodeScanner.vue:141`), about 850 × 640 at 1280 px. A review card goes to two columns from 1024 px.
  - Fix: cap the camera at about 480 px and use the review card's two columns.
- `IntakePhoto.vue:55` switches at 900 px, not the frame's 1024.
- Everything else in the frame holds: no floating + from 1024 px, the title buttons, 5-column grids, sheets as
  centred dialogs, Edit as a 480 px panel, the 420 px item-page column. That is from the code, plus one look at
  Collections at 1920 px.

### 19. Keyboard and screen reader [E4]

- **`IntakePhoto.vue:17`, a hand-made full-screen dialog.** Focus is never moved into it, so its Esc handler never
  fires. Tab isn't kept inside, and focus isn't returned. Use the item page's `PhotoViewer` or Sheet's focus handling.
- **`ui/Menu.vue:19`, `focus:outline-none`.** The only replacement is an 8% tint, too faint to see.
  - Fix: `focus-visible:ring-2 ring-inset ring-accent`, as ListRow does.
- **`ui/ListTop.vue:45`, the laptop filter panel.** It is `role="dialog"` but doesn't close when focus leaves it.
  - Fix: close on focus-out, as Menu does.
- **`item/ItemPhotos.vue:43`, Cut out · As taken.** A hand-made `radiogroup` with both options in the Tab order and no
  arrow keys.
  - Fix: Segmented's roving tabindex and keys.
- **Live regions.** There is one per row (`IntakeStacks.vue:19`, `:24`; `UploadList.vue:12`), so 40 uploading photos
  are 40 announcements. The scan page's "Looking up…" (`ScanView.vue:43`) is `aria-busy` on a plain paragraph, and its
  "no match" section (`:47`) mounts with its content, so neither is reliably read out.
  - Fix: one `role="status"` per batch or page.
- **`GroupingView.vue:70`, Select.** The button becomes "Cancel" but keeps `aria-pressed`, so it is read as "Cancel,
  pressed". **E4's Select in Items** should fix the pattern: keep "Select" with `aria-pressed`, or "Cancel" without it.
- **Smooth scrolls ignore reduced motion** (`EditItemSheet.vue:193`, `CategoryPicker.vue:78`). The CSS rule doesn't
  reach JS.
  - Fix: `motionWanted()`, as ItemPhotos does.

**Checked and fine:**

- Every Sheet is a modal dialog with a trap, Esc and focus return.
- Every icon-only button found has an `aria-label`.
- The scan page works without a camera.
- Images carry `alt`.
- The step pictures on the front page are `aria-hidden`.
- Reduced motion is honoured in CSS (`style.css`).
- Long names wrap, apart from tiles (#12).

### 20. Smaller copies that have drifted [E4, E6]

| Copied | Where | Fix |
|---|---|---|
| The Rename sheet | `CollectionView.vue:86`, `SetView.vue:57`, `GroupingView.vue:172` (max length 120, 120, 60) | one `RenameSheet` (E4's places need a fourth) |
| Back inside a sheet | `AddToSetSheet.vue:9` (no fill), `NewSetSheet.vue:11` (`chip` fill) | a `back` slot in Sheet |
| The search field's markup | TickList, FromPicker, PeopleTicks, NewSetSheet | `ui/SearchField` |
| Tick rows | TickList `:83` (74 px), FromPicker `:214` (56 px), PeopleTicks, GroupingView `:525` | TickList with an optional picture (E6's chip field replaces FromPicker's) |
| The back row | `SharedCollectionView.vue` hand-makes one | BackRow taking a route |
| Photo tags | four sizes (the spec's 24 px / 11 px in IntakePhoto, 16 px / 10 px in Edit's "Main", 12 px in IntakeStacks, 10 px on the front page) | one `.photo-tag` |
| Thumbnails | UploadList's 52 px, radius 8, with "IMG" as the placeholder | `Thumb` |
| Skeleton grids | eight files rebuild TileGrid's classes | `TileGrid` around the skeletons |
| Section headings on the item page | 17 px with an icon (`ItemDetailView.vue:111`), the global 16 px `h2` (`ItemSets.vue:7`) | 17 px 600, the count 13 px muted |

**Type sizes off the scale.** 14 px is used in `Segmented.vue:50`, `Chip.vue:12` and the form labels, and there are
odd rem sizes across intake. Either add a 14 px label size to §2.2 or move these to 15 and 13.

### 21. Where the code and the spec disagree

- **Items' lede.** The spec says "N things · M limited editions"; the code says "N things (loaded so far)"
  (`ItemsView.vue:212`). Fix it with E1.
- **Groups on a person's or occasion's page sit in cards, with the count in the name** (`GroupingView.vue:83`).
  §6.3 says on the page with a hairline. FoldGroup (#4) fixes it.
- **A set's list top has no filter button** (`SetView.vue:32`). §6.1 says every list page has one, and §7 "A set"
  names only search. Ethan decides; then fix the spec text or the page.

## The walk (done 2026-12-11)

Run in the map session ([record](../progress/plan-app-map.md)): local Supabase, a throwaway local user with 20 things
(made-up photos, the fake cutout worker, one fake review card; $0), Chrome with the app in a 375 px and a 1280 px frame
(the window itself reported 1920 px, so the first laptop looks were redone in the frame). Both schemes, light forced
with `data-scheme`. Every check confirmed its finding:

| Check | 375 px | 1280 px | Finding |
|---|---|---|---|
| A 60-character name on a grouped tile | 4 lines, covering about 40% of the tile; the first line sits where the overlay is still light | 5 lines, about half the tile (157 px tile) | #12 confirmed |
| A pale cutout in light mode | On the 128 px Just added tile, white "Watercolour" over a pale cutout is hard to read; a white teacup tile's edge nearly vanishes into the paper | (not looked at) | #7 confirmed on screen (it was a calculation) |
| An empty input, an unselected segment, an AI-unsure field (light) | Faint but findable: the search field's edge, the white segments on paper, the AI-unsure tint with its "?" note | (not looked at) | #7 as written: harder to find, still usable |
| Segmented on Items | Segments 38 px high (Fold all and Open all 44, group headings 48) | (same code) | #9 confirmed. The map replaces Items' switch with a 44 px View button |
| Edit with 15 photos | Name starts about 2,080 px down the sheet | Name about 2,075 px down the 480 px panel; date and price inputs squeezed to 209 px | #17 confirmed, a little worse than the 1,800 px estimate |
| The scan page | (not looked at) | The card is 848 px wide, so the 4:3 camera would be about 816 × 612 (worked out from the card; no camera here) | #18 confirmed |
| Keyboard | (not looked at) | Review's full-screen photo: focus stays on the button behind it and Escape does nothing. The laptop filter panel stays open after focus moves to a tile behind it | #19 confirmed, both |

Not covered: a real phone, a screen reader, 2,000 things, dark-scheme contrast measured on screen.
