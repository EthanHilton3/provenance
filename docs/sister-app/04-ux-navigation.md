# 04: UX, navigation and flows (Continuity → Provenance)

> **Superseded in part (2026-12-03):** the look is now [VISUAL_DIRECTION.md](../VISUAL_DIRECTION.md), which wins where
> this report differs. Its tabs (Add · My things · Sets · Who & When), the Add tab as home, the waiting tray and
> the "‹ My things" back links are replaced: tabs Collections · Items · Sets, no Add tab, a Review line on Items, and a
> back row. Its flows, states and copy notes still apply where the spec is silent.

*Analyst 4 of 4, written 2026-12-02. Topic: the app as a user experiences it: navigation, page structure, layout,
button placement, feel, states, phone against laptop, and the main flows. Design tokens and the component library are a
separate report. This one assumes Ethan's decision that Provenance adopts Tailwind and Continuity-style components
(`Button`, `Card`, `Sheet`, `ConfirmSheet`, `Message`, `Skeleton`, `Segmented`, `Chip`, `Menu`, `DetailList`/`DetailRow`,
`TabIcon`).*

**Sources:** both routers, shells and every view in `continuity-redesign/frontend/src` and `provenance/frontend/src`;
Continuity's `REDESIGN_PLAN.md` (sections 1, 2, 7, 8, 11, 12, 13 and 17), `SPEC.md` (sections 2 and 9), the Lorekeeper
voice file (`shared/lorekeeper_voice.json`); Provenance's `docs/DESIGN.md`, `docs/DEMO.md` and `PROJECT_LOG.md`.

## How the live walkthrough went

Both apps were walked in Chrome on 2026-12-02 at laptop width (1920 px window) and at phone width. The window could not
be resized, so phone width was shown by putting the app in 390 × 844 px frames on the same origin. Media queries apply
to the frame, so the phone layout is real. Screenshots are in [`screens/`](screens/).

- **Continuity:** the `continuity-redesign` frontend against the **main branch's** backend on a spare port. The redesign
  backend needs the step 0l migration (`experiences.date_precision`), which hasn't been run, so its Previously and Next
  Time pages failed with a schema error. That error is not a finding: it comes from the migration that hasn't been run
  (the coordinator confirmed this). The main-branch backend matches the current schema, so the redesign pages load
  with real demo data. The browser already had a session for the Continuity demo account. **Seen live:** the side rail and
  tab bar, the slim header (page name appears once the title scrolls under it), Lorekeeper (the chat feed with cards
  and schedules, plus a goal card still waiting for an answer), Previously (List · Detailed, the Filter panel), an opened
  entry (hero, ⋯ menu, the Edit sheet opened and cancelled), Next Time, a goal page, Who & Where, Stats, and Account (a
  centred dialog on a laptop, a bottom sheet on a phone). **Inferred from code:** the signed-out front door
  (`/welcome`), Login, title pages, the Calendar view, the recording sheet, log-card states (`ProposalCard`), delete and
  Add-all confirms, and most empty states. Nothing was saved, added or discarded.
- **Provenance:** my own frontend and backend on spare ports, against the **local** Supabase stack (no cloud). I signed
  in as the local S13 harness user (26 items in 15 categories). The intake harness keeps its password in a local file;
  it went to the clipboard and was never shown or copied, and I cleared the clipboard afterwards. **Seen live:** sign-in,
  My things, item detail, Add an item, Add from photos (nothing waiting), Scan (no camera on this PC), About, and a
  review page in its "Already saved" state. **Inferred from code:** the photo confirmation card (`IntakeCard`), the
  group grid (`IntakeGrid`), the scan "found" card, `CatalogMatch`, `DuplicatePrompt`, the edit conflict panel, the
  photo viewer and the delete confirm. Every server I started is stopped. Servers that were already running on 8000 and
  5174 (someone else's) were left alone.

## Summary

- **Continuity feels like an app; Provenance feels like a site.** Continuity has a fixed frame: a slim header with the
  wordmark and an Account button, a four-tab bar at the bottom on a phone, and a 248 px side rail on a laptop. Provenance
  has a top bar with "About" and "Sign out" text buttons, a home page that acts as a hub, and "‹ Back" links fixed to
  certain pages. Adopting Continuity's frame is the biggest single step toward "one family".
- **The IA maps one to one.** Lorekeeper (the AI input) ↔ **Add** (photos, scan, by hand, and what's waiting for you).
  Previously (the record) ↔ **My things**. Next Time (goals with progress) ↔ **Sets** ("7 of 9", what's missing).
  Who & Where (company and places) ↔ **Who & When** (who gave it, which occasion). Account replaces About and Sign out
  in both.
- **The intake loop should copy the Lorekeeper's "waiting tray".** Unreviewed photos sit at the bottom of the Add page
  in thumb reach ("3 photos for a yes · Review"), in the same place Continuity keeps unsaved cards. Today they're a list
  under the upload form, and the home page shows the count as a second line of text.
- **Item detail should follow Continuity's entry page:** cover art on a tint, an eyebrow line (category path), a serif
  title, the catalog link as the first card (as the goal card is on an entry), then grouped detail rows with icons,
  then Edit and Delete. Edit becomes a sheet and the rarer actions move to a ⋯ menu. Today editing swaps the whole page
  for a form, and Delete and Edit sit below the photos (below the fold on a phone).
- **Browsing needs Continuity's toolbar:** search ("/" on a laptop), one Filter control, filters as removable chips and
  in the address, and List or Grid plus Detailed or Simple. My things has no search or filter today. Category groups
  stay, as the grouping (Previously groups by day).
- **States:** take Continuity's rules. Skeleton outlines instead of "Loading…". `Message` with an icon and a Try again
  action. Empty states with one line and one button that leads to the AI path. Lists that slide when something changes.
  A page name in the browser tab ("My things · Provenance"). Provenance's copy is already plain and kind. It needs one
  voice file, as Continuity has, and a tagline.
- **On a laptop, Provenance wastes most of the screen** (a 640 px column inside 1920 px). Continuity centres a 920 px
  column (1040 px for grids) next to the rail and puts grids two or three across. The rail's second section (Continuity
  lists your goals) can list Provenance's waiting photos or sets.
- **Plan:** six new sessions of 3 to 4 hours each (about 21.5 hours, S20 to S25 below), after the Tailwind and components
  session from the tokens report. S14 and S15 change shape to build the Who & When and Sets tabs. Before the Dec 8 to
  10 demos only the shell, the Add tab and the item page realistically fit (about 10 hours).

## 1. Continuity's IA

### 1.1 Nav model

| Width | Frame | What's in it |
|---|---|---|
| Phone and iPad (< 1024 px) | **Slim header** (52 px + safe area, fixed, blurred) | Wordmark (to home) at left; the page's name fades into the centre once the big title scrolls under the bar; **Account button** (round, your initial) at right |
| | **Bottom tab bar** (56 px + safe area) | Four equal tabs, each an icon in a pill that fills faintly in the accent when active, the word always under it, a small bounce on tap |
| Laptop (≥ 1024 px) | **Side rail** (248 px, fixed) | Wordmark; the four tabs; **Goals** (the active goals, each with a status dot and %, plus a one-line key); **Account** (initial and email) pinned at the bottom. No header |
| Every signed-in page | **Large serif page title** + one-line lede, scrolls with the page | "Previously / Everything you watched and read, newest first." Marked `data-page-title` so the header can pick it up |
| Browser tab | `Page · Continuity` | Set after each navigation; a goal or entry page uses its own name once loaded |

- **Tabs:** Lorekeeper (`/`) · Previously (`/previously`) · Next Time (`/next-time`) · Who & Where (`/people`). One `TABS`
  array drives both the tab bar and the rail, and each tab lists the routes that keep it lit (an entry keeps Previously lit,
  a goal keeps Next Time lit).
- **Account is never a tab.** It is a sheet over whatever page you're on (a bottom sheet on a phone, a 560 px centred
  dialog on a laptop), built like Apple Settings: you at the top, then short groups of one-line rows that open their
  own page inside the sheet, with Back. The old `/about` and `/account` addresses open it.
- **Page transitions:** pages cross-fade (`<Transition mode="out-in">`). Each page starts at the top, except that going
  back to a list restores where you were.
- **Signed-out:** `/` shows the front door (`/welcome`); any other page goes to `/login?redirect=…` and comes back
  after.

### 1.2 Screen map

| Route | Purpose | Primary action | Secondary actions | Reached from | Back |
|---|---|---|---|---|---|
| `/welcome` | Front door for visitors: tagline, played 3-step example, tiles | Log in | How it works (anchor) | Signed-out `/` | n/a |
| `/login` | Log in (Lantern beside the form on a laptop) | Log in | Show password, back to front door | Any page signed out | Front door link |
| `/` Lorekeeper | Talk or type what you watched; replies carry cards to confirm | **Talk** (big mic) / Send | Clear history, Earlier messages, Misheard? Edit, Why? panel, tray Add all / Discard all | Tab 1, wordmark | n/a (tab) |
| `/previously` | Your record, newest first, grouped by day | Open an entry | Search, Filter, List/Calendar, Detailed/Simple, Stats, entry ⋯ (Edit, Open the goal, Delete) | Tab 2 | n/a (tab) |
| `/previously/entry/:id` | One entry: every stored detail | Edit (sheet) | Delete, ⋯ menu, goal card → goal, title → title page, place → filtered Previously | An entry row, a goal's "finished on" link | Round ‹ (history back, restores scroll) |
| `/previously/title/:id` | Everything you've logged for one title | Open a night | Goals as rings, episode grid | Entry title, search "Titles" group | Round ‹ |
| `/previously/stats` | Week · Month · Year · All time numbers | Change period | Movies · TV · Books chips, ‹ › stepper | Stats button beside Previously's title | "‹ Previously" |
| `/next-time` | Goals in progress as cards; paused, finished and dropped folded away | **Start a new goal** (card at top → Lorekeeper with box focused) | Open a goal, Resume a paused one | Tab 3 | n/a (tab) |
| `/goals/:id` | One goal: %, bar, target, left to go, next up, schedule, items | Update schedule | ⋯ (settings: rename, target, pause, drop, delete), Show all nights, Select → log with the Lorekeeper, season grids | A goal card, the rail, an entry's goal card | "‹ Next Time" |
| `/people` Who & Where | Groups, everyone, everywhere, with "usually" | Open a name (sheet: rename, merge, delete) | Search, + New group, + Add, Who/Where switch (phone) | Tab 4 | n/a (tab) |
| Account (sheet) | Look, asking first, Home Screen, your data, about and credits, log out | Rows that open sub-pages | Switches change in place | Header or rail button, `/about`, `/account` | Sheet's own Back / close |

### 1.3 Key flows

**Log a night (the main loop):**
1. Lorekeeper page, empty state: Lantern, a greeting ("Pull up a chair. What did you get through?"), the hint
   "Tap the mic and talk, or type below. Nothing is saved until you add it.", and a big **Talk** button.
2. Talk opens the **recording sheet** (live caption, mic level, pause, cancel; only Escape or its own buttons close it,
   so a stray tap can't lose what you said). Or type in the composer docked above the tab bar.
3. While it works: thinking lines from the voice file ("Leafing through the archives...", "Looking up {title}...").
4. The reply (serif, revealed word by word) holds **log cards**. Each card is a sentence whose details are buttons:
   tap one to edit just that detail in place; "All details" lists every row; "+" chips add a missing one. Anything that
   needs you (no date, a duplicate, a best guess) says so in words and with an icon.
5. **Add** on the card, or the **tray** above the composer ("2 for a yes · Discard all · Add all"), which asks first
   unless "Don't ask again" was ticked (that choice is saved in Account).
6. Each card turns into "✓ Added to your lore" in place. Lantern looks pleased for 2 seconds. Cards nobody answered stay
   above the chat under "Still waiting from earlier today" until you add or discard them.

**Fix an entry:** Previously → tap a row, or ⋯ → Edit → a full-height sheet with the poster in its title, every detail
editor, and Save / Cancel pinned at the bottom → the list re-reads, and the changed row slides into place.

**Delete:** ⋯ → Delete → `ConfirmSheet`, danger style, focus on Cancel, "This can't be undone." If the delete would lower
a goal, the sheet says which goal and by how much, and the button becomes "Delete anyway" / "Keep it".

**Start a goal:** Next Time → "Start a new goal" card → the Lorekeeper page with the box focused and a suggested
sentence → a goal card in the reply → Add goal. The app hands you to the AI page rather than showing a form.

### 1.4 Interaction patterns

| Pattern | Continuity's rule |
|---|---|
| Pages or sheets | **A page** for anything with an address you might return to or share (an entry, a title, a goal, stats). **A sheet** for doing something to the thing on screen (edit, delete confirm, rename or merge, group edit, account, recording). Sheets are dialogs: focus trap, Escape, tap outside, swipe down on the handle, locked page behind, focus back to the opener. A centred dialog from 1024 px |
| Adding | Always through a card you confirm ("Nothing is saved until you add it"). One at a time on the card, or all at once in the tray |
| Editing | Tap the detail itself (a card), or Edit → sheet (a saved entry). Only touched fields are sent |
| Deleting | ⋯ menu (Delete last, under a line, warm colour) → danger ConfirmSheet with the consequence in words |
| Confirming | `ConfirmSheet`: the yes first and full width, then the quieter safe choice; "Don't ask again" where it applies, mirrored in Account |
| Undo | None. Discards and deletes are confirmed instead. "Clear the chat?" says "Nothing is deleted: your lore, goals and unsaved cards all stay." |
| ⋯ menu | A real menu button (arrow keys, Escape), opens upward near the tab bar |
| Back | A round ‹ on hero pages (history back, scroll restored), a text "‹ Parent" on sub-pages (goal → Next Time, Stats → Previously) |
| AI | The AI proposes; code decides and you confirm. Progress lines, a "Why?" expander (tools, cost, time), "Misheard? Edit" on the latest message, and which-one choices you tap |
| Laptop extras | `/` focuses search, Space to talk, hover lifts rows and cards, a centred column |

### 1.5 Copy and voice

- **One voice file** (`shared/lorekeeper_voice.json`) holds every progress and personality line, read by the page and
  the server. Its rule: "Light flavor, never a full fantasy character, never emojis. Goal reports and plans stay plain."
- Short, warm, second person: "Look right?", "Nothing is saved until you add it.", "The pages are blank so far.",
  "No goals yet.", "Cards you never answered stay above the chat until you add or discard them."
- **Errors in plain words** with the way out beside them ("Try again", "Discard it"). Each status says what it means in
  words as well as colour and shape ("Falling behind. Stay on target!", "On target", "Gathering dust").
- The tagline ("Keep your lore straight.") ends the Account sheet and the front door.

### 1.6 States

| State | Continuity |
|---|---|
| Loading | `Skeleton` outlines the size of the real content (entries, cards, lines), with an aria label ("Loading your lore"). No "Loading…" text |
| Empty | Lantern + one serif line + one button that leads to the AI ("The pages are blank so far." → "Tell the Lorekeeper about your night"; "No goals yet." → "Start a new goal" with a sentence to try) |
| Nothing matches | A small card: "Nothing matches." + "Clear search and filters" |
| Error | `Message tone="stop"` with an icon (wifi-off) and a "Try again" action on the right; announced as an alert |
| Success | In place, on the thing itself ("✓ Added to your lore", "Plan saved · Open the goal"), plus a screen-reader status line |
| Motion | 100 to 250 ms; press 97%, sheets slide, lists slide in and fold away, bars fill, numbers count up; all off under reduced motion or the Animations switch |

## 2. Provenance's current IA

### 2.1 Nav model

- **Top bar** (signed in): "Provenance" wordmark (to `/`) at left; **About** and **Sign out** as small text buttons at
  right. No tabs, no rail, no account button.
- **Home is a hub:** My things starts with two big link cards ("Add from photos", "Scan a barcode") above the list,
  plus a floating **+ Add item** button.
- **Back:** each sub-page has a "‹ Back" / "‹ My things" / "‹ Photos" link to a fixed route (not history back).
- **Width:** one 640 px column (`.page`), 1040 px only on the review page (`meta.wide`). System light or dark theme.
- **Browser tab:** always "Provenance". Unknown addresses silently go to `/`.

### 2.2 Screen map

| Route | Purpose | Primary action | Secondary actions | Reached from | Back |
|---|---|---|---|---|---|
| `/welcome` | The front page (built in U6, [VISUAL_DIRECTION §7](../VISUAL_DIRECTION.md)): what it is, three steps with pictures, the three tabs, Private by default, credits | Log in | How it works | `/` signed out, sign out | n/a |
| `/login` (was `/signin`) | Log in or create an account (a Segmented switch; the jar over "Welcome back") | Log in / Create account | Switch tab, back to `/welcome` | Log in on the front page; any private page signed out (it brings you back) | The wordmark to `/welcome` |
| `/` My things | Every item, grouped by leaf category (foldable, remembered) | Open an item | Add from photos card, Scan card, + Add item FAB, Load more | Wordmark, most "Back" links | n/a |
| `/items/new` | Add an item by hand, with optional photos | Save item | Take photo / Choose photos, More details | FAB, empty state, scan miss | "‹ Back" → `/` |
| `/items/:id` | One item: category path, fields, photos | Edit (replaces the page with a form) | Delete, Take / Choose photos, photo viewer (Delete photo) | A list row | "‹ My things" → `/` |
| `/intake` | Upload photos (one or many items each, optional occasion); "Waiting for you" list | Upload and read N photos | Review, Try again, Add by hand, Discard (per photo) | Home card, scan miss ("Photograph the box") | "‹ Back" → `/` |
| `/intake/:id` | Check the card (single) or Check the shelf (group) | Save item / Save N items | Discard, follow-up chips, CatalogMatch, DuplicatePrompt, Edit row, + item the AI missed | Review on `/intake` | "‹ Photos" → `/intake`; saving auto-advances to the next photo |
| `/scan` | Scan, type or pick a photo of a barcode; found → a card at once | Save item | Scan another; on a miss: Photograph the box / Add by hand | Home card | "‹ Back" → `/` |
| `/about` | What Provenance is; TMDB, Open Library, UPCitemdb credits | none | Links | Top bar, CatalogMatch "Credits" | "‹ Back" → `/` |

### 2.3 Key flows

**Add from photos:** My things → Add from photos card → pick photos → One item / Many items → optional occasion →
"Upload and read 4 photos" → rows poll ("Checking…") → **Review** → photo beside the form, the AI's question and one-tap
answers on top, unsure fields marked, CatalogMatch below → Save item → the next waiting photo opens by itself → after
the last one, back to `/intake?saved=N` ("Saved 4 items. See my things").

**Shelf:** Many items → Review → "6 items found. Untick anything you don't want to save." → ticks, inline names,
Sealed / Opened chips, Edit opens a row's full form, ✕ removes, "+ Add an item the AI missed" → sticky "Save 5 items".

**Scan:** Scan a barcode → camera / typed number / photo → found: a release header and the same card parts, with
"Scan another" and "Save item"; after saving, "Saved <name>. Scan the next one." and the scanner is back. Miss: "Photograph
the box" or "Add by hand", keeping the barcode.

**Edit and delete:** item → Edit (the page becomes a form with a sticky Save / Cancel) → "Saved." banner; a 409 shows
the conflict panel. Delete → ConfirmSheet ("The item and its 1 photo will be gone for good.").

### 2.4 Interaction patterns, copy and states

- **Pages for everything.** The only sheets are `ConfirmSheet` (a bottom sheet without a focus trap; Escape works only
  while focus is inside it) and the full-screen photo viewer.
- **Adding** is a form per item on every path (photo card, scan card, by hand), with good guidance: "AI guess" marks,
  "The AI asks …", one-tap follow-ups, "Nothing is linked until you choose".
- **Copy** is already close to Continuity's voice: "The AI fills in the card; you check it", "Check the card",
  "Waiting for you", "Nothing catalogued yet", "Start with one thing you'd hate to lose track of". It speaks of
  "the AI" rather than a character, and has no single voice file.
- **States:** "Loading your items…" / "Loading…" / "Preparing the card…" text. Errors are `notice-error` with a "Try
  again" button (good). The empty state has an icon, a title and "Add your first item", which leads to the by-hand form,
  not to photos. Success is a banner at the top of the page ("Saved.", "Saved 4 items.").
- **Seen live on a phone:** the two hub cards take the top 240 px before any item. The "+ Add item" button floats over
  the list and covers group headings. Delete and Edit on an item sit below the photos, under the fold. On a laptop
  the content is a 640 px strip in the middle of the screen.

## 3. Gap table

| Pattern | Continuity | Provenance | Verdict | Why |
|---|---|---|---|---|
| App frame | Header + 4-tab bar (phone), side rail (laptop) | Top bar with text links | **Adopt** | The single strongest "same family" signal, and thumb reach for the main actions |
| Account | A sheet over any page: Look, data, about, credits, log out | `/about` page + Sign out button | **Adopt** | About's credits and sign-out get one home; TMDB credit rules are met the same way |
| Page titles | Large serif title + lede; the header shows the name once scrolled; "Page · App" browser tab | `h1` per page; tab always "Provenance" | **Adopt** | Orientation, history menu, screen readers |
| Back | History back with scroll restored; "‹ Parent" on sub-pages | Links to fixed routes | **Adopt** | Back from an item today loses your place in a long list |
| Home | The AI input page (Lorekeeper) | A hub with two link cards and a FAB | **Adapt** | The Add tab becomes the hub, so My things can be a clean list. Which tab is home is an open question |
| Waiting tray | Unsaved cards docked above the composer: count, Add all / Discard all | Waiting list under the upload form; count on the home card | **Adapt** | Same place and words: "3 photos for a yes · Review". Photos need review one by one, so no Add all |
| Confirmation card | A sentence of tappable details, "All details", "+" chips, Best guess tag | A full form beside the photo, follow-up chips | **Adapt** | Items have many category fields, so keep the form, but add the summary sentence on top with the flagged details tappable |
| After saving a card | The card turns into "✓ Added" in place; you stay | Jumps to the next photo by itself | **Adapt** | Show "Saved · Next photo (2 more)" for a moment, so the save is visible and nothing jumps under your thumb |
| Search | Search box, `/` shortcut, title matches first | None | **Adopt** | "Do I own this?" is the core question (DESIGN.md) |
| Filters | One Filter panel, closed sections, chips, in the address | None (fold groups only) | **Adopt** | Category, occasion, condition, sealed, has photo, where from |
| Views | List / Calendar · Detailed / Simple | List only | **Adapt** | List / **Grid** (cover art, like Next Time cards) · Detailed / Simple |
| Grouping | By day, sticky day headings with totals | By category, foldable cards | **Adapt** | Keep category groups with a sticky heading and count; fold state stays per device |
| Detail page | Hero with art tint, eyebrow, serif title, the goal card first, grouped `DetailList` with icons, history link, Edit / Delete | Breadcrumb, flat rows, photos, Delete / Edit at the bottom | **Adopt** | Same skeleton; the "goal card" slot becomes the catalog match ("In the shared catalog as …"), later "You have 2 copies" |
| Edit | A sheet (full height on phone, a dialog on laptop) | The page turns into a form | **Adopt** | Keeps your place; the conflict panel moves into the sheet |
| ⋯ menu | On rows and detail pages | None | **Adopt** | Edit, Add photos, Delete (last, warm) |
| Delete confirm | Danger ConfirmSheet, focus on Cancel, the consequence in words | ConfirmSheet with the consequence | **Adopt** the component | Focus trap, Escape, swipe, focus on the safe choice |
| Undo | None | None | **Skip** (for now) | Neither app has it; a trash is a later product decision |
| AI progress | Lines from the voice file, thinking mood, "Why?" panel | "Checking…", status text per job | **Adapt** | Progress lines per job ("Reading the box…"); "Why?" on the card (model, cost, time, sureness): good for the demo and the report |
| Voice file | `shared/lorekeeper_voice.json` | Strings inline | **Adopt** | One place for tone; the backend can share it |
| Character | Lantern with moods | None | **Open question** | Continuity's unused "Archivist" sketch fits Provenance; it is optional |
| Loading | Skeletons | "Loading…" text | **Adopt** | No jump when content arrives |
| Empty | Mascot or icon + one line + a button that leads to the AI | Icon + line + "Add your first item" (by hand) | **Adapt** | The button should lead to Add from photos; by hand second |
| Errors | `Message` with icon + Try again | `notice-error` + Try again | **Adopt** the component | Already the same idea |
| Success | In place + screen-reader status | Banner at the top of the page | **Adopt** | Feedback where you're looking |
| Motion | Press, sheet slide, cross-fade, lists that move, tab bounce | Fold chevron only | **Adopt** | Cheap once the components exist |
| Laptop layout | Rail; 920 / 1040 px column; grids 2 to 3 across; dialogs | 640 px column; review 1040 | **Adopt** | Half the screen is empty today |
| Rail second section | Your goals with status dots | n/a | **Adapt** | Waiting photos now; your sets once S15 lands |
| Front door | `/welcome` with a played example, no server calls | Sign-in card only | **Adapt** | Provenance keeps sign-up; show a sample confirmation card |
| Login | Its own page, show password, plain errors, character | Sign in / Create account tabs | **Adapt** | Keep both modes; match the look and the error words |
| Home Screen install | Manifest, icons, Account row with the steps | None | **Adopt** | The camera flows are phone-first |
| Stats | Its own page | None | **Skip** for now | A later "your collection in numbers" page could reuse it |
| Title page | Every night of one title | None | **Adapt later** | Becomes a **work page** ("Spirited Away: DVD and Blu-ray") with Already own it? and S15 |
| Unknown address | n/a | Silent redirect to `/` | **Adapt** | A short "Nothing here" message with a way home |

## 4. Proposed Provenance IA as a sister app

### 4.1 Nav structure

Same frame, same rules, same components as Continuity:

| Slot | Continuity | Provenance (proposed) | Route |
|---|---|---|---|
| Tab 1, home | Lorekeeper (talk to the AI) | **Add**: photos, scan, by hand, and what's waiting for you | `/` (or `/add`, see open questions) |
| Tab 2 | Previously (the record) | **My things**: the collection | `/things` |
| Tab 3 | Next Time (goals with progress) | **Sets**: collections and "what am I missing?" (S15) | `/sets` |
| Tab 4 | Who & Where | **Who & When**: occasions and the people things came from (S14) | `/who-when` |
| Header / rail foot | Account sheet | **Account sheet**: Look, your data and privacy, Home Screen, about and credits, sign out | `/about`, `/account` open it |
| Rail second section | Your goals | **Waiting for you** (photos to review), later **Your sets** with % | n/a |

Until S14 and S15 build tabs 3 and 4, the tab bar shows only the tabs that have a page (built from one `TABS` list, as
Continuity's is). Ship with Add and My things, add Who & When in S14 and Sets in S15. No placeholder tabs.

### 4.2 Screen map (where each feature lives)

| Feature today | Where it lives | Route | Page or sheet |
|---|---|---|---|
| Collection browse (`ItemsView`) | My things tab, with search, Filter, List / Grid, Detailed / Simple | `/things` (filters in the query) | Page |
| Item detail (`ItemDetailView`) | Opened from My things, a set, an occasion, a search | `/things/:id` | Page; Edit, Delete, photo viewer as sheets |
| Add by hand (`AddItemView`) | Add tab, third action; also "Add by hand" after a scan miss or a failed photo | `/add/new` | Page (a long form) |
| Intake upload and job list (`IntakeView`) | Add tab: the upload card is the top action, the waiting list is the **tray** at the bottom | `/` | Page; upload options (one or many, occasion) in a sheet |
| Confirmation card and group grid (`ReviewView`, `IntakeCard`, `IntakeGrid`) | Opened from the tray or the rail | `/add/review/:id` | Page (photo + form need the room), sticky Save / Discard bar above the tab bar |
| Barcode scan (`ScanView`) | Add tab, second action | `/add/scan` | Page; the found card uses the same card layout as review |
| Catalog match (`CatalogMatch`, `DuplicatePrompt`) | Inside every card, first section after the summary; on the item page as the "goal card" slot | n/a | Section; "Search again" in a sheet |
| Occasions (`OccasionPicker` today) | Who & When tab: occasions as cards (like Who & Where's groups), people as rows ("gave you 4 things · Christmas") | `/who-when`, `/who-when/occasion/:id` | Page; rename, merge, delete in a sheet (like NameSheet) |
| Sets (S15) | Sets tab: set cards with a ring ("7 of 9"), complete ones folded away; set page with an owned or missing grid | `/sets`, `/sets/:id` | Page |
| About and credits (`AboutView`) | Account sheet → "About Provenance" and Credits rows | `/about` opens the sheet | Sheet |
| Sign in / sign up | Front door + sign-in page | `/welcome`, `/login` (`/signin` redirects) | Pages, outside the frame |

### 4.3 Wireframes

**Phone frame (every signed-in page)**

```
┌──────────────────────────────────┐
│ ◆ Provenance      My things   (E)│  ← slim header: wordmark · page name once the title
├──────────────────────────────────┤     scrolls away · Account button (your initial)
│                                  │
│   (page content)                 │
│                                  │
├──────────────────────────────────┤
│  [+]       [▦]      [◎]     [♥]  │  ← tab bar: icon in a pill, word under it
│  Add    My things   Sets  Who&When│
└──────────────────────────────────┘
```

**Add (tab 1, home)**, the counterpart of the Lorekeeper page:

```
┌──────────────────────────────────┐
│ Add                              │  ← serif page title
│ Photograph it; the AI fills in   │  ← lede
│ the card and you check it.       │
│ ┌──────────────────────────────┐ │
│ │ [camera]  Take photos        │ │  ← primary, big (opens camera or library)
│ │ One item or a whole shelf    │ │
│ └──────────────────────────────┘ │
│ ┌─────────────┐ ┌──────────────┐ │
│ │ ▥ Scan a    │ │ ✎ Add by     │ │  ← secondary, side by side
│ │   barcode   │ │   hand       │ │
│ └─────────────┘ └──────────────┘ │
│ RECENTLY ADDED                   │  ← eyebrow
│ ▢ Sagrada · Board games     2h   │
│ ▢ Monopoly: Avatar …        2h   │
│                                  │
│┌────────────────────────────────┐│
││▣▣▣ 3 photos for a yes  Review ›││  ← the waiting tray, docked above the tab bar
│└────────────────────────────────┘│     (hidden when empty; "Reading 2…" while the AI works)
├──────────────────────────────────┤
│  Add   My things   Sets  Who&When│
└──────────────────────────────────┘
```

After "Take photos" picks files, a sheet asks the two batch questions (Each photo shows: One item / Many items;
All from an occasion), then uploads. Failed photos show in the tray as "1 couldn't be read · Add by hand".

**My things (tab 2)**, the counterpart of Previously:

```
┌──────────────────────────────────┐
│ My things                 [Stats]│  ← Stats is a later, optional button
│ 26 things in 15 categories.      │
│ ┌──────────────────────┐ ┌──────┐│
│ │ Search names, notes… │ │Filter││  ← "/" on a laptop
│ └──────────────────────┘ └──────┘│
│ [ List | Grid ] [Detailed|Simple]│
│ (Board games ×) (Christmas 2025 ×) Clear all
│ ─ GAMES & PUZZLES › BOARD GAMES 2│  ← sticky group heading with count, taps to fold
│ ▢ Monopoly: Avatar          ⋯    │
│   Opened · Hasbro Gaming         │
│ ▢ Sagrada                   ⋯    │
│ ─ HOME DECOR › CANDLES        1  │
│ ▢ Mainstays Starlit Skies   ⋯    │
├──────────────────────────────────┤
│  Add   My things   Sets  Who&When│
└──────────────────────────────────┘
```

Grid view: covers 3 across on a phone, 5 to 6 on a laptop, the name under each. Empty: an icon, "Nothing catalogued
yet.", and "Photograph your first thing" (to Add), with "or add one by hand" as a quiet link.

**Item page**, the counterpart of the opened entry:

```
┌──────────────────────────────────┐
│ (‹)                          (⋯) │  ← round back (history) · menu: Edit, Add photos, Delete
│ ░░░ tint from the cover ░░░░░░░░ │
│ ┌──────┐ BOARD GAMES · GAMES &   │  ← eyebrow: category path
│ │cover │ Monopoly: Avatar: The   │  ← serif title
│ │      │ Last Airbender          │
│ └──────┘ Opened · Like new       │
│ ┌──────────────────────────────┐ │
│ │ ◎ IN THE SHARED CATALOG      │ │  ← the "goal card" slot: catalog match,
│ │   Monopoly (2023, Hasbro)  › │ │     later "You have 2 copies"
│ └──────────────────────────────┘ │
│ WHAT IT IS                       │  ← DetailList groups with icons
│ ▸ Players                 2–6    │
│ ▸ Format           Board game    │
│ EDITION AND CONDITION            │
│ ▸ Sealed               Opened    │
│ WHERE IT CAME FROM               │
│ ▸ Occasion     Christmas 2025 ›  │  ← opens My things filtered by it
│ ▸ Where from             Target  │
│ PHOTOS 1          + Add photos   │
│ [img][   ][   ]                  │
│ ┌──────────────┐┌──────────────┐ │
│ │     Edit     ││    Delete    │ │  ← Edit primary, Delete soft and warm
│ └──────────────┘└──────────────┘ │
└──────────────────────────────────┘
```

Edit opens a full-height sheet: the cover in the title, `ItemForm` inside, Save / Cancel pinned at the bottom, and
the conflict panel inside the sheet after a 409.

**Confirmation card (review and scan)**

```
┌──────────────────────────────────┐
│ ‹ Add            2 more to review│
│ Check the card                   │
│ ┌──────────────────────────────┐ │
│ │ [photo]  Spirited Away       │ │  ← summary sentence (EntryRow analog):
│ │          4K steelbook · (Sealed?)│     flagged details in the accent, tap to jump
│ │          · Christmas 2025    │ │     to that field
│ │          [Best guess]        │ │
│ └──────────────────────────────┘ │
│ ⓘ The AI asks: 4K UHD or Blu-ray?│  ← Message tone=info
│ (4K UHD) (Blu-ray) (Sealed) (Opened)│ ← one-tap chips
│ ◎ Which film is it? ……………………… │  ← CatalogMatch section
│ ▸ All details (category fields) ▾│  ← the form, folded by group
│ › Why? Luna · $0.0003 · 4.1 s    │  ← expander, like Continuity's
│┌────────────────────────────────┐│
││  Discard         [ Save item ] ││  ← sticky bar above the tab bar
│└────────────────────────────────┘│
└──────────────────────────────────┘
```

After Save, the summary card shows "✓ Saved to your things · Open it", and the bar becomes "Next photo (2 more) ›".
The page doesn't jump on its own. The group grid keeps its rows, as `ListRow`s with a tick, and uses the same sticky
bar ("Discard · Save 5 items").

**Laptop (≥ 1024 px)**

```
┌───────────────┬─────────────────────────────────────────────────────────┐
│ ◆ Provenance  │            My things                         [Stats]    │
│               │            26 things in 15 categories.                  │
│ + Add         │            [Search names, notes…  /][Filter] [List|Grid] │
│ ▦ My things   │            ─ BOARD GAMES ─────────────────────────── 2   │
│ ◎ Sets        │            ▢ Monopoly: Avatar …            Opened  ⋯     │
│ ♥ Who & When  │            ▢ Sagrada                               ⋯     │
│               │            ─ CANDLES ─────────────────────────────── 1   │
│ WAITING       │            ▢ Mainstays Starlit Skies               ⋯     │
│ ▣ Shelf photo │                    (920 px column, centred)             │
│ ▣ IMG_2041    │                                                         │
│               │                                                         │
│ (E) Account   │                                                         │
│ e@example.com │                                                         │
└───────────────┴─────────────────────────────────────────────────────────┘
```

Grid views go 5 to 6 covers across; Who & When shows occasions above, and people and occasions side by side (like Who
& Where); the review page puts the photo left and the card right (1040 px).

**Who & When (S14)** and **Sets (S15)** follow Who & Where and Next Time:

```
Who & When                          Sets
The people and days your things     What you're collecting, and
came from.                          what's missing.
[Find a person or occasion]         ┌───────────────────────────┐
OCCASIONS              + New        │ ◔ Trigun Maximum          │
┌───────────┐┌───────────┐          │   7 of 14 volumes · 7 to go│
│Christmas  ││Our wedding│          └───────────────────────────┘
│2025 · 12  ││2024 · 31  │          ┌───────────────────────────┐
│3 thank-yous to send     │          │ ◑ Studio Ghibli on 4K     │
└───────────┘└───────────┘          │   5 of 9                  │
PEOPLE                 + Add        └───────────────────────────┘
(M) Mom   gave 9 things · Christmas  ▸ Complete 2
(J) Jake  gave 3 things · birthdays
```

### 4.4 Rules carried over word for word

- A page for anything with an address you'd come back to; a sheet for an action on what's on screen.
- Primary action at the bottom in thumb reach on a phone (a sticky bar above the tab bar), at the end of the content on
  a laptop. Two buttons side by side: the primary on the left, the soft or danger one on the right.
- Delete is last in a ⋯ menu, under a line, in the warm colour, and always asks with the consequence in words.
- Every status in words and with an icon or shape, never colour alone.
- No "Loading…" text: skeletons. No banner for success: say it on the thing.
- 44 px targets, 16 px inputs (Safari doesn't zoom), reduced motion respected.

## 5. Proposed implementation sessions

These come **after** the Tailwind and shared-components session from the tokens report, which builds `Button`, `Card`,
`Sheet`, `ConfirmSheet`, `Message`, `Skeleton`, `Segmented`, `Chip`, `Menu`, `DetailList`, `DetailRow` and `TabIcon`.
They are numbered **S20 to S25**, after the current plan's S19, so they don't clash. Renumber them when the four reports
are merged into the build plan. Hours are estimates in the plan's own units.

**Suggested order with the existing plan:** S13 (the intake milestone) as planned → Tailwind and components → **S20
shell** → **S21 Add tab** → **S22 item page** → S14 (in its new shape) → Already own it? → S15 (new shape) → **S23
browse** → **S24 card** → **S25 front door and polish** → S16 deploy. If only about 10 hours fit before the demos, do
S20, S21 and S22; they change the first impression most.

### S20: The sister shell (about 3.5 h)

- **Scope:** `AppHeader`, `BottomNav`, `SideRail`, `AccountSheet`, `lib/shell.js` (`TABS`, `tabActive`,
  `openAccount`, `setPageTitle`), route `meta.title`, page cross-fade, scroll behaviour, history-aware back.
- **Steps:**
  1. Port `lib/shell.ts` and the three frame components from Continuity, with Provenance's wordmark. Tabs to start
     with: Add and My things.
  2. `App.vue` frame: header and tab bar below 1024 px, rail from 1024 px, `.frame` padding, `<Transition mode="out-in">`
     keyed by route name.
  3. Every page gets a `page-title` with `data-page-title` and a lede; route titles give "My things · Provenance".
  4. `AccountSheet`: you (initial, email), Look (theme row, if the tokens report keeps a picker), On your phone (Home
     Screen steps), Your data (photos private, what goes to OpenAI, shared catalog vs private items), About Provenance
     and Credits (TMDB logo and notice, Open Library, UPCitemdb), Sign out. `/about` and `/account` open it.
  5. Remove the top bar's About and Sign out. Remove the FAB.
  6. Back: round ‹ (history back, or the parent if there is no history) on detail pages; "‹ Parent" on sub-pages.
     `scrollBehavior` restores the list position going back to My things.
  7. A catch-all "Nothing here" page with a link home, instead of the silent redirect.
- **Acceptance:** at 320, 390 and 1280 px every signed-in page has the frame. The tab bar lights the right tab on
  sub-pages. The browser tab names the page. Account opens from anywhere, closes with Escape, swipe and the close button,
  and returns focus. The TMDB credit is in Account. Back from an item returns to the same scroll position. Unit tests
  for `tabActive` and `titleFor`. Walked in the browser.

### S21: The Add tab and the waiting tray (about 3.5 h)

- **Scope:** a new `AddView` at `/` that merges the hub cards, the upload card and the waiting list. `/intake` →
  `/add/...` routes (with redirects from the old addresses).
- **Steps:**
  1. Big primary "Take photos" (camera or library), then "Scan a barcode" and "Add by hand" side by side.
  2. A batch sheet after picking photos: One item / Many items (with the cost and time line), occasion, and Upload.
  3. **The tray**, docked above the tab bar like the Lorekeeper's: stacked thumbnails, "N photos for a yes", Review
     (opens the oldest), a "Reading N…" state while the AI works, and failed ones ("1 couldn't be read") opening a sheet
     with Try again, Add by hand and Discard. The polling rules stay as they are.
  4. "Recently added" (the last 5 items) under the actions, with skeletons while loading.
  5. Progress and status lines move to a `shared/provenance_voice.json` (or `frontend/src/lib/voice.js`) with a short
     `_about` rule, as in Continuity.
  6. The rail's second section on a laptop lists waiting photos.
- **Acceptance:** from a cold start a photo can be uploaded in 3 taps. Unreviewed photos are visible from the Add tab
  without scrolling on a 390 px phone, and on a laptop from any page (the rail). Old `/intake` and `/scan` links still
  work. Fake-model walk from DEMO.md passes. Unit tests for the tray's counts.

### S22: The item page (about 3.5 h)

- **Scope:** `ItemDetailView` rebuilt on Continuity's entry page layout.
- **Steps:**
  1. Hero: cover art on a tint (`ArtTint` from the cover photo), round back, ⋯ menu (Edit, Add photos, Delete).
  2. Eyebrow (category path), serif title, a one-line status (sealed, condition).
  3. The catalog card in the goal-card slot: "In the shared catalog as …" (or nothing).
  4. `DetailList` groups with icons: What it is (category fields), Edition and condition, Where it came from (occasion
     links to My things filtered by it, source, acquired), Notes as a quote block.
  5. Photos strip; the viewer as a `Sheet` with Delete photo.
  6. Edit in a full-height `Sheet` (dialog on laptop) with `ItemForm`. `ConflictPanel` lives inside the sheet. "Saved."
     becomes a status on the page's top card, not a banner.
  7. Delete via the danger `ConfirmSheet`, focus on Cancel, "The item and its 2 photos will be gone for good."
- **Acceptance:** at 390 px Edit is one tap away without scrolling (the ⋯ menu) and Delete never sits under the thumb
  first. The 409 flow still works inside the sheet (the two-tab walk from DEMO.md step 10). Keyboard: the menu works
  with arrow keys and the sheet traps focus. Skeleton while loading. Not-found and error states use `Message`.

### S23: My things browsing (about 4 h)

- **Scope:** search, filters, views on My things, and a small backend change for search.
- **Steps:**
  1. Backend: `GET /api/items?q=` (pg_trgm on name, notes, franchise, brand) and filters (category with its children,
     occasion, condition, sealed, source, has photo). Keyset pagination stays as it is.
  2. Toolbar: search (`/` focuses it on a laptop), Filter (an inline panel on a phone, as in Previously, with sections:
     What, Edition, Where from, Photos) and "Show N things". Active filters as removable chips with Clear all. Every
     filter in the query string, so Back and reload keep them.
  3. `Segmented`: List / Grid and Detailed / Simple, remembered on this device.
  4. Category groups get sticky headings with counts, and stay foldable.
  5. States: skeleton rows, "Nothing matches. Clear search and filters", and the empty state with "Photograph your
     first thing".
  6. Lists slide when an item is added or removed (`TransitionGroup`).
- **Acceptance:** "do I own X?" answered in one search from a cold start. Filters survive reload and Back. Grid shows
  covers 3 across at 390 px and 5 or more at 1280 px. DB test that search never returns another user's items. Backend
  and frontend tests for the query parameters.

### S24: The confirmation card in the family style (about 4 h)

- **Scope:** `IntakeCard`, the scan found card and `IntakeGrid` share one layout.
- **Steps:**
  1. Summary card at the top (photo, name, the details as a sentence). Flagged values are drawn in the accent and tapping
     one scrolls to its field and focuses it. Add a "Best guess" tag where the AI was unsure.
  2. The AI's question as `Message tone="info"`; one-tap answers as `Chip`s.
  3. The form folded by group under "All details" (open when something is flagged).
  4. A "Why?" expander: model, cost, time, sureness (from the job row; no new data).
  5. A sticky Save / Discard bar above the tab bar; after saving, "✓ Saved to your things · Open it" and "Next photo
     (2 more) ›" instead of the automatic jump.
  6. Group grid: `ListRow` rows with a tick, the same sticky bar, "Select all / None" as chips.
  7. Discard asks first, with "Don't ask again" mirrored by a switch in Account, as Continuity's Discard all does.
- **Acceptance:** at 390 px, Save is always reachable with the keyboard open. Every DEMO.md S10 to S12 step still
  passes with the fake model. Two-tab save still shows "Already saved". No colour-only flags.

### S25: Front door, sign-in and polish (about 3 h)

- **Scope:** `/welcome`, the sign-in page, motion, Home Screen install, the check pass.
- **Steps:**
  1. `/welcome` for signed-out `/`: wordmark, tagline ("Know exactly what you own, and where it came from."), one
     line, **Create an account** and Log in, then three steps shown with fixed sample data and no server calls: take a
     photo → check the card → it lands in My things (and an occasion).
  2. The sign-in page in Continuity's style: show password, plain error words ("That email and password don't match."),
     "Signing in…", a link back to the front door. Sign-up stays.
  3. Motion: press 97%, sheets slide, tab bounce, lists move; all off under reduced motion.
  4. Manifest, icons and the Apple meta tags. Account's "Put Provenance on your Home Screen" row.
  5. Check pass: 320 and 390 px on iPhone Safari, 1280 and 1440 px in Chrome, keyboard and screen reader on Add →
     review → My things → item.
- **Acceptance:** a signed-out visit to `/` shows the front door, and any other page goes to sign-in and back.
  Opened from the Home Screen it runs full screen. No layout shift on load. Reduced motion stops every animation.

### Shape changes to existing sessions

- **S14 (collections, occasions and people views):** build it as the **Who & When** tab on Who & Where's layout.
  Occasions are cards (like groups) with an item count and, for gift occasions, "N thank-yous to send". People are rows
  ("gave you 4 things · usually at Christmas"). Tapping one opens a sheet to rename, merge or delete, with a preview in
  words, as `NameSheet` does. An occasion's card opens My things filtered by it. Add the tab to `TABS`.
- **Already own it? (before S15):** its "Open the one I have" goes to the item page; the "You have this" mark on the group
  grid uses `StatusChip`. Later, the item page's catalog card can say "You have 2 copies".
- **S15 (sets and "what am I missing?"):** build it as the **Sets** tab on Next Time's layout: set cards with a ring and
  "7 of 14 · 7 to go", complete sets folded away, and a "Start a set" card at the top. A set page follows the goal page:
  big %, bar, rows (What counts, Left to get), and an owned or missing grid like the season grid, where an owned square
  opens its item. The rail's second section switches to Your sets with %.

## 6. Open questions for Ethan

1. **Home tab:** should Provenance open on **Add** (like Continuity's Lorekeeper, and the scan you'd use in a store) or on
   **My things** (the collection)? This report recommends Add, for the family match and because the in-store "do I own
   this?" check starts with a scan.
2. **A character?** Continuity's redesign sketched an **Archivist** that never shipped (boards 21 and 22). It could be
   Provenance's Lantern: it would name the Add tab, fill empty states, and show moods while the AI reads a photo. Or
   Provenance could stay character-free and use "the AI".
3. **Tab names:** Add (or Intake, Catalog it), My things (or Collection), Sets (or Collections, Missing), Who & When (or
   Occasions). "Who & When" mirrors "Who & Where" on purpose.
4. **Light theme:** Continuity is dark only with six palettes; Provenance follows the system's light or dark. Does the
   family share the dark look and the theme picker? This overlaps with the tokens report.
5. **Edit as a sheet or a page:** item forms are long (category fields). A full-height sheet keeps your place;
   a page is simpler for very long categories. This report recommends the sheet, as Continuity's Edit is.
6. **Default grouping on My things:** by category (today), or newest first like Previously, with category as a filter?
7. **After saving a review card:** keep the automatic jump to the next photo, or stop on "Saved · Next photo"?
8. **Front door before the demos:** Provenance has open sign-up, so a front door helps a classmate trying it. Worth the
   time before Dec 8, or after?
9. **Trash or undo:** neither app has one. Is a 30-day trash worth adding to both later?
10. **Session order and budget:** S20 to S25 are about 21.5 hours on top of the plan. Which ones go before the demo, and
    should the Who & When and Sets tabs wait for S14 and S15 as proposed?

## Screenshots

| File | Shows |
|---|---|
| [continuity-desktop-lorekeeper.jpg](screens/continuity-desktop-lorekeeper.jpg) | Side rail, Lorekeeper with a goal card still waiting for an answer, docked composer |
| [continuity-desktop-previously.jpg](screens/continuity-desktop-previously.jpg) | Previously toolbar (search, Filter, List/Calendar, Detailed/Simple, Stats), day groups, rail goals with the key |
| [continuity-desktop-entry.jpg](screens/continuity-desktop-entry.jpg) | Entry hero, goal card first, grouped detail rows |
| [continuity-desktop-entry-actions.jpg](screens/continuity-desktop-entry-actions.jpg) | Entry bottom: history link, Edit / Delete |
| [continuity-desktop-next-time.jpg](screens/continuity-desktop-next-time.jpg) | Start a new goal card, goal cards 3 across, folds |
| [continuity-desktop-goal.jpg](screens/continuity-desktop-goal.jpg) | Goal page: "‹ Next Time", ⋯, %, bar, rows, schedule |
| [continuity-desktop-account-dialog.jpg](screens/continuity-desktop-account-dialog.jpg) | Account as a centred dialog on a laptop |
| [continuity-desktop-who-where.jpg](screens/continuity-desktop-who-where.jpg) | Who & Where: groups, Who and Where side by side |
| [continuity-phone-previously-lorekeeper-nexttime.jpg](screens/continuity-phone-previously-lorekeeper-nexttime.jpg) | Phone: header, tab bar, Previously, chat with the page name in the header, Next Time |
| [continuity-phone-whowhere-entry-stats.jpg](screens/continuity-phone-whowhere-entry-stats.jpg) | Phone: Who & Where with Who/Where switch, entry hero, Stats |
| [continuity-phone-entry-menu-account-sheet.jpg](screens/continuity-phone-entry-menu-account-sheet.jpg) | Phone: entry ⋯ menu (Delete last, warm), Account bottom sheet |
| [continuity-phone-filter-edit-sheet.jpg](screens/continuity-phone-filter-edit-sheet.jpg) | Phone: Filter panel with sections, Edit sheet with Save / Cancel pinned |
| [continuity-phone-chat-goal.jpg](screens/continuity-phone-chat-goal.jpg) | Phone: plan-saved card in chat, goal page |
| [provenance-desktop-my-things.jpg](screens/provenance-desktop-my-things.jpg) | Provenance today: top bar, hub cards, category groups in a 640 px column |
| [provenance-desktop-item.jpg](screens/provenance-desktop-item.jpg) | Item detail today: breadcrumb, flat rows, photos, Delete / Edit |
| [provenance-phone-mythings-intake-scan.jpg](screens/provenance-phone-mythings-intake-scan.jpg) | Phone: My things with the FAB over the list, Add from photos, Scan |
| [provenance-phone-item-add-about.jpg](screens/provenance-phone-item-add-about.jpg) | Phone: item detail (actions below the fold), Add an item, About |
