# Batch run U: the frame, adding and Review, the one item page

Written 2026-12-07 at the start of the batch. Three parts from the sister-app plan
([00-SYNTHESIS "Sessions, by track"](sister-app/00-SYNTHESIS.md#sessions-by-track) U1, U2, U3), built to
[VISUAL_DIRECTION.md](VISUAL_DIRECTION.md). Where [04-ux-navigation.md](sister-app/04-ux-navigation.md) S20 to S22
disagree with the spec, the spec wins: no Add tab, no waiting tray, no theme picker.

| Part | Branch | What | Builder, reviewer | Plan h |
|---|---|---|---|---|
| U1 | `u1-frame` (from main) | The frame: top bar, three tabs, the rail and its review notice, the back row, the floating +, the Account sheet, page titles, history-aware Back; Collections becomes home | Sonnet high, Opus `/code-review medium` | 3.5 |
| U2 | `u2-add-review` (from U1) | The add-items sheet behind Items' +, with P1's stacking ([MULTI_PHOTO_PLAN](MULTI_PHOTO_PLAN.md) row "(U2)"); the Review line on Items; the Review page | Sonnet high, Opus `/code-review high` (it touches intake) | 3 + 1 |
| U3 | `u3-item-page` (from U2) | The one item page: frame 3b, thumbnails and Make main, Turn and full screen, details, In sets, In collections; Edit as a pull-up sheet (a panel on a laptop); a photo's stored turn (a migration) | Opus high, Opus `/code-review high` | 4.25 |

**Cap: $0.** Fakes only (fake worker, fake catalogs pointed at a dead local port, `EMBEDDINGS_FAKE=true`), no live
tests, no cloud push. U3's migration stays local and waits for a dry run and Ethan's yes. Local commits on the three
branches; no push, PR or merge (CLAUDE.md K).

**Each part** meets CLAUDE.md G 1 to 4 before the next starts: every suite and `npm run build`, a browser walk at 390
and 1280 px in light and dark, the review with real findings fixed each with a test (a difference from the spec is a
real finding), a record in `progress/`, PROGRESS.md and DEMO.md, its start and end times. Text found disagreeing with
the spec is fixed in the same branch and noted in the record.

## Walking it without touching Ethan's app

Ethan's own app may be running on 8001 and 5174 against the cloud. Leave it alone. Each walk runs a second pair on
**8002 and 5175** against **local** Supabase (`npx supabase start`), with the local keys from `npx supabase status -o env`
passed as process environment (it wins over `.env`; nothing in `.env` is opened or changed):

- Backend (`backend\`): `SUPABASE_URL=http://127.0.0.1:54321`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` (local),
  `OPENAI_API_KEY=''`, `EMBEDDINGS_FAKE=true`, `TMDB_URL`, `OPENLIBRARY_URL` and `UPCITEMDB_URL` at
  `http://127.0.0.1:9` (dead); `..\.venv\Scripts\python -m uvicorn app.main:app --port 8002`.
- Worker: the same environment, `python -m app.worker --fake`.
- Frontend (`frontend\`): `API_TARGET=http://127.0.0.1:8002`, `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` (local);
  `npx vite --port 5175`.

These ports are for the walk only; nothing in code or docs changes from 8001 and 5174. Stop all three after each walk.

## U1: the frame

Spec: §3 (wordmark), §4 (tab icons, the floating +), **§5.1, §5.2**, §6.1 (titles), §8. Port from Continuity
(`..\continuity\frontend\src`): `components/AppHeader.vue`, `BarTitle.vue`, `BottomNav.vue`, `SideRail.vue`,
`AccountSheet.vue`, `lib/shell.ts` (as `lib/shell.js`), `lib/scrolledTitle.ts`, keeping Provenance's tokens and the
T2 to T4 components (`TabIcon`, `Icon`, `Sheet`, `Button`, `Message`).

1. **Routes.** Collections is home at `/`; Items moves to `/items` (every link meaning Items follows); `/collections`
   redirects to `/`. Each route has `meta.title` and `meta.tab`; the browser tab reads "Items · Provenance". A
   catch-all "Nothing here" page with a link home replaces the silent redirect.
2. **Phone (under 1024 px):** the top bar (wordmark → Collections, the page name fading in once `[data-page-title]`
   scrolls under it, the account initial → Account sheet) and the tab bar (Collections · Items · Sets, the tab lit on
   its sub-pages: a collection, a set, an item, an occasion, a person, a group, Review).
3. **Laptop:** the rail (248 px, `side`): wordmark, the three pages, the **review notice** when photos wait ("2 photos
   waiting for you", a dot, "Review them" → `/intake`), the account at the foot. The count comes from one small module
   (`lib/review.js`) that U2's Review line reuses: jobs waiting for you, refreshed on navigation and while the tab is
   visible, never polling faster than today's intake list.
4. **The back row** (a component): on a collection, a set, an item, an occasion, a person, a group and a review card.
   "‹ Parent name": history back when the previous entry is this app's, otherwise the parent's address (the item's
   list, Collections, Sets). Right: the page's buttons. On a laptop, "‹ Parent name" is a link above the title.
   `scrollBehavior` restores the list position going back.
5. **The floating +** (a component) on Collections, Items, Sets and inside a collection, phone only, hiding on scroll
   down and back on scroll up or stop (200 ms; still under reduced motion), its `aria-label` naming the action. The
   laptop keeps the labelled button beside the title (already built in batch C). Items' + goes to the type-it-in form
   until U2.
6. **The Account sheet:** you (initial, email); On your phone (Add to Home Screen steps); Your data (photos private,
   what goes to OpenAI, shared catalog against private things); **About** (today's `AboutView` text, moved in);
   Credits (the TMDB logo and notice, Open Library, UPCitemdb); Sign out. `/about` and `/account` open it over home.
   The top bar's About and Sign out go.
7. **Every page** gets one `page-title` with `data-page-title` and keeps its lede. `App.vue` lays out header, page
   column and tab bar under 1024 px and the rail from 1024; the bare pages (front door, log-in, shared link) are
   untouched.
8. **Tests:** `tabFor`/`titleFor` and the back-row fallback (unit), the review count's rules, the floating +'s
   show/hide rule. **Walk:** every signed-in page at 320, 390 and 1280 px: the frame is there, the right tab is lit,
   Account opens from anywhere and closes with Escape, the close button and a swipe, focus comes back; Back from an
   item returns to the same scroll position.

## U2: adding and Review

Spec: **§7 "Items [7, 8]"** (the Review line and the Add items sheet, with the 2026-12-03 additions), §5.1 (sheets),
§8; MULTI_PHOTO_PLAN §2 (how stacking reads).

1. **The Add items sheet** behind Items' + (and its laptop "Add items" button): **Take a photo** (primary, large; the
   camera), with "Front and back is enough to identify it. Add detail photos later, on the card." and "Photos read
   today: 150 of 200"; **Choose photos** (the library, several at once); **Scan a barcode** (→ `/scan`) with "Most
   exact, if it has one." and "Barcode lookups today: 10 of 20"; **Type it in** (→ `/items/new`). Under them: "Photos
   are read for you and come back as cards to check, under Review."
2. **Photos picked → the sheet's next step** (same sheet, its title "Photos to read"): P1's stacking restyled (after a
   camera shot "+ Another photo of this item" and "Next item", "2 of 4 · front and back is enough"; select and "Same
   item"; a stack as one tile with a count; tap to unstack), One item · Many items, the occasion, and **Upload and read
   N** at the bottom. The barcode read off photos (P2) and the scan page's "not in the catalog, take a photo" path come
   here too (the barcode kept with the item). After uploading the sheet closes and Items' Review line shows them
   (changed 2026-12-09 after Ethan's check: Review opens instead).
   The upload logic moves out of `IntakeView` into a component and a lib module; its rules and tests stay.
3. **The Review line** at the top of Items (44 px, `accent` at 16% over `card`, a dot, "2 photos waiting for you",
   "Review" underlined) → the Review page. Items' two intake cards go.
4. **The Review page** (`/intake`, title "Review", back row "‹ Items"): today's waiting list in the new components
   (`ListRow`, `Thumb`, `StatusChip`): Review, Try again, Add by hand, Discard; the polling rules unchanged. A review
   card (`/intake/:id`) gets the back row "‹ Review"; the card itself is U5's.
5. **Old addresses still work:** `/intake?barcode=…` and `/intake?saved=…` land where they make sense.
6. **Tests:** the sheet's lines and counts, the step change, the stacking rules through the new component (the old
   tests kept), the Review line's words. **Walk:** with the fake worker, a single photo, a stack of 3 (unstack one),
   Many items, a barcode miss from `/scan` carried to a photo, the Review line, Review, a card, Discard.

## U3: the one item page

Spec: **§7 "The item page [9], one for every list"** (all eight parts and the back row), §5.1 and §5.2 (Edit as a pull-up
sheet, a 480 px panel on a laptop with the page dimmed and blurred), §2.3, §4 (tag and gift icons), §8; 04 S22 steps 6
and 7 (the 409 flow inside the sheet, Delete on Cancel).

1. **The page** rebuilt in the spec's order: the photo frame (3b) with its tag, **Turn** (this view only) and **Full
   screen**; thumbnails (58 px) with the shown one ringed, an add-photo slot and **Make main**; the title and subline;
   the details in two columns (prices with "You paid … off", From chips, the thank-yous card from G1, a box's
   contents); **In sets** and **In collections** (the S15b components, moved). On a laptop two columns (the frame and
   thumbnails 420 px left).
2. **Full screen:** the photo on black, `object-fit: contain`, pinch and double-tap zoom on a phone, swipe and arrow keys
   between photos, "2 of 5", Turn, close (Esc, swipe down). Focus is trapped and returned.
3. **Edit** as a pull-up `Sheet` (a right panel on a laptop) with the add form's fields, photos with Main and **Turn**;
   swiping down with changes asks first; the 409 `ConflictPanel` inside the sheet. **Delete** in More, a danger
   `ConfirmSheet` that starts on Cancel ("The item and its 2 photos will be gone for good.").
4. **The stored turn (migration, Opus):** a new migration adds the turn to a photo (0, 90, 180 or 270; default 0; the
   file in storage is never rewritten, so it can be undone), sets it only for the owner's own photos (RLS unchanged,
   or a function that checks the owner), and returns it everywhere a photo's address is returned (the item, Items'
   covers, tiles and mosaics, a set's tiles, the shared link), so every tile, thumbnail and frame shows it turned. The
   worker turns a photo before the AI reads it again. DB tests: the check, another owner refused, the turn in each
   reply; backend tests for the replies and the worker's turn.
5. **Tests:** the turn arithmetic and the CSS for a turned cover (unit), the full screen's keys and index, the Edit
   sheet's ask-first rule. **Walk:** an item with three photos: Turn in view (forgotten on leaving), full screen with
   keys, Make main, Edit and turn one for good (the tile and thumbnail follow), a 409 from a second tab inside the
   sheet, Delete on Cancel; at 390 and 1280 in light and dark.

## The end

One report (CLAUDE.md K): branches and commits, test counts, $0, hours per part (each part its own PROJECT_LOG row,
unattended agent time counted, Ethan's review time added to U3's), U3's migration waiting for a dry run, and what
Ethan checks by hand. The tunnel and the worker are not left running.
