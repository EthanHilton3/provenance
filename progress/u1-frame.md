## U1: the app frame (built, waits for Ethan's check)

Branch `u1-frame`, from main at d23e747. Builds [BATCH_U_PLAN.md](../docs/BATCH_U_PLAN.md) "U1: the frame" to VISUAL_DIRECTION sections 3, 4, 5, 6.1 and 8.
Migration: none. Intake prompt: unchanged.
Commit: pending (the lead commits).

### What was built

- **Collections is home.** `/` is Collections, Items is `/items`, `/collections` redirects to `/`. Every link that meant Items follows (back rows, "Open Items", delete and not-found go to `/items`). Each route takes its name and tab from one table, `PAGES` in `lib/shell.js` (`pageMeta`), so the bar, the browser tab ("Items · Provenance") and the lit tab can't disagree. The catch-all is a "Nothing here" page (`NotFoundView.vue`) with a link home. `gate.js` now sends a signed-out visitor on home (`collections`) to the front page. Front door, log-in and shared pages are untouched.
- **Phone frame.** `AppHeader.vue` (52 px + safe area, fixed, wordmark to Collections, page name fading in 150 ms once `[data-page-title]` is under the bar, account initial), `BottomNav.vue` (Collections, Items, Sets; TabIcon, pill, bounce; sub-pages light their parent). `lib/scrolledTitle.js` does the title follow (`titleGone` is the testable rule).
- **Laptop rail.** `SideRail.vue` (248 px, `side`): wordmark, three pages, the review notice ("2 photos waiting for you", dot, "Review them" to `/intake`), account at the foot. `style.css` sets `--pv-head-h`, `--pv-nav-h`, `--pv-rail-w` per width; `.app.framed` gives the page room (bar above, tab bar and + below, rail beside).
- **`lib/review.js`.** One count of jobs waiting (needs review or failed, the rule Items always used). `refreshReview` is asked on navigation, when the tab becomes visible and every 15 s while it stays visible (laptop only, from `App.vue`; added in review), never twice at once and never within 2 s of the last ask (the intake list's quickest poll). `noteJobs` lets the intake page feed it. Items now reads it instead of its own `countIntake`; U2 reuses it for the Review line.
- **Back row.** `BackRow.vue` + `lib/backRow.js`: "‹ name" does `router.back()` when `history.state.back` is a page of this app, otherwise goes to the parent's address; the link keeps the parent's `href`. The right slot holds the page's More menu / count. On a collection, set, item, occasion, person, group, add-by-hand, scan, the intake page and a review card. The old ad-hoc Back buttons and their `.back` styles are gone. `lib/scrollRestore.js` is the router's `scrollBehavior`: Back waits (up to 1.5 s) for the page to be tall enough, then restores the position.
- **Floating +.** `FloatingAdd.vue` + `lib/floatingAdd.js`: 56 px, radius 18, 18 px in, 16 px above the tab bar, hides on scroll down and returns on scroll up or after 160 ms stopped, 200 ms ease-out, never hides near the top or under reduced motion. On Collections ("New collection"), Items ("Add items", goes to `/items/new` until U2), Sets ("New set") and inside a collection ("Add to this collection", same action as Add). `ListTop`'s title button is now hidden under 1024 px.
- **Account sheet.** `AccountSheet.vue` (the `Sheet` component): you, On your phone (Home Screen steps), Your data, About (AboutView's text, view deleted), Credits (TMDB logo and notice, Open Library, UPCitemdb), Sign out. `/about` and `/account` draw home and open it (router `afterEach`); closing returns to `/`. The catalog card's "Credits" link now opens the sheet in place instead of leaving the card. No theme row.
- **Titles.** Every signed-in h1 carries `data-page-title` (`ListTop` and the pages' own).
- **Removed:** the old top bar and its under-430 px rules, `.fab`, `AboutView.vue`.
- **Review save bar** (`IntakeGrid.vue`) sits above the tab bar and beside the rail (`bottom: var(--pv-nav-h)`, `left: var(--pv-rail-w)`).

### Decided here (tell me if you want it the other way)

- **The back link's words say where the tap goes.** An item opened from a collection says "‹ Collection", not "‹ Items" (`backPlan`); only when history leads to the parent (or somewhere unknown) does it use the parent's name.
- **Account is one scrolling sheet, not pages inside it.** Continuity's sub-pages (Look, apps) have nothing to hold here.
- **`/about` and `/account` render Collections with the sheet open** rather than redirecting, so a signed-out visitor still goes through the gate and signs in first.
- **The rail's review count is fetched on a laptop only.** A phone gets it from Items' own line (U2).
- **Add by hand and Scan get a back row too** ("‹ Items"), since they had Back buttons.
- **Wordmark sizes:** 19 px in the bar, 21 px in the rail (spec section 3); the front door keeps its own sizes (`size` prop on `Wordmark.vue`).
- **Add-to-Home-Screen text** is Continuity's iPhone steps without the desktop branch.

### Where it differs from the plan

- The plan's U1 step 7 says every page keeps its lede; the item, intake, review, scan and add pages never had one, so none was added (U3 rebuilds the item page).
- Swipe-to-close on the Account sheet is `Sheet`'s existing handle drag; not exercised in the walk (no touch input).

### Checks

- DB 421 passed, backend 828 passed (15 skipped), no new ones (no migration). Frontend 501 passed (23 new, in `lib/shell.test.js`; 6 old tests rewritten for the new frame), `npm run build` passes (colour check too).
- Browser walk: local Supabase with fakes (backend 8002, frontend 5175, throwaway local user, 30 items, a collection two deep, a set, two failed intake jobs; Ethan's 8001/5174 untouched, my servers stopped). Phone widths were walked as same-origin iframes of 390 and 320 px inside the tab (the window can't be resized below the screen); the laptop at 1920 and at a 1280 px iframe. Every signed-in page (Collections, Items, Sets, a collection, a collection inside one, a set, an item, add by hand, scan, intake, a review card, Nothing here) at 390 and 320: bar present, right tab lit, one h1 with `data-page-title`, no sideways scroll, right + label, back row words. Items scrolled 1000 px: + slid away while scrolling and came back on stopping, bar title faded in, item then Back returned to 1000 px. Account: opens from an item page, focus inside, Escape and the close button close it, focus returns to the button, browser tab reads "Account · Provenance" then back; `/about` opens it over home and closing goes to `/`. Laptop: rail 248 px, bar, tab bar and + hidden, notice "2 photos waiting for you", Account as a centred dialog. Light and dark both looked at (light by removing the dark media rules in the iframe).
- Found and fixed in the walk: the + still showed on a laptop (scoped `display` beat `lg:hidden`); fixed with a media rule and a test. "Review them" was underlined; fixed.
- Paid runs: none. $0.
- Failures that are not this session's: before this branch, `giversReview.test.js` "a save the server refused..." failed on main in this checkout; it passes after the branch (nothing of mine targeted it; I did not find why).

### Review (`/code-review` medium): 5 findings, 5 fixed

Reviewed by hand at medium effort over `git diff d23e747 36c7b53` (the skill was skipped after it stalled). Routing (every old
`/` meaning Items, `/collections`, `/intake?barcode=`, `?saved=`, the gate, the bare pages), the back-row rule, the Account
sheet's focus return (Sheet's own) and the floating +'s rule held up.

1. **Important:** on a phone, bars that stick to the bottom of a page sat under the new fixed tab bar: the item page's Save
   and Cancel while editing (`bottom: 0`) and a thank-you list's Select bar (`bottom-3`) were covered while scrolling. Both
   now stick at `var(--pv-nav-h)` above it (a laptop, with no tab bar, keeps the home-indicator room). Tested (a source test
   also fails on any other signed-in `sticky` bar left at the bottom).
2. **Important:** the review count was asked only on navigation and when the tab came back into view, so a photo the worker
   finished while you stayed on a page never lit the rail's notice (the plan: "refreshed ... while the tab is visible").
   `App.vue` now asks again every 15 s (the intake list's slowest poll) while signed in, on a laptop, with the tab visible:
   one timer at most, cleared before each ask, stopped when hidden, signed out, narrowed or unmounted (`shouldPoll`). Tested.
3. **Important:** Back's scroll wait (up to 1.5 s for a list to fill) was never cancelled, so tapping a tab while the list
   was still loading let the old wait scroll the new page to the list's old position. A wait overtaken by a later
   navigation now gives up without scrolling. Tested.
4. (Nit) a count asked for just before sign-out could land after `clearReview` and show the previous person's number, and
   held up the next person's first ask; a session that ended without the sheet's Sign out (expiry, another tab) kept the
   count. A sign-out now drops the old answer, and `App.vue` clears the count whenever the signed-in user changes. Tested.
5. (Nit) the review screen's save bar lost its home-indicator room where there is no tab bar (an iPad from 1024 px). It
   keeps the safe area less the tab bar's height. Tested (source); not seen on a device.

Frontend 505 passed (4 new), `npm run build` passes. Not walked in the browser: the fixes are CSS positions and timers,
checked by tests and by the built CSS; the sticky bars above the tab bar and the 15 s notice are left for Ethan's check.

### Not checked, and not done

- A real phone, touch swipe to close the sheet, reduced-motion (the + staying put is tested as a rule, not seen), the review card's group grid with its save bar above the tab bar (needs a real group job), Items' Occasion and Person grouping pages from the new routes (links changed, pages not opened), a signed-out visit to `/about`, the real worker, the cloud.
- The item page still has Edit inside the page; "Edit, then More" in the back row is U3.

### For Ethan to check

1. On your phone: tap each tab, open an item from the Items list far down, tap "‹": you land where you were.
2. Scroll a list: the + slides away and comes back when you stop.
3. Tap the initial: Account opens; Escape (laptop) or the round close button closes it.
4. Bookmark an item, close the tab, open the bookmark: "‹ Items" goes to Items.
5. A laptop: the rail notice appears only when photos wait, and within about 15 s of the worker finishing one while you
   stay on a page.
6. On your phone: edit an item and scroll the form: Save and Cancel stay above the tab bar.

### Later

**Model:** Sonnet. **Hours:** 1.75 (batch run U, unattended agent time measured from the lead session's timestamps; see the batch report). **OpenAI spend:** $0.

**Hours, adjusted 2026-12-09:** 1.0 in the log (was 1.75). Not an overlap: the U1 reviewer stalled from 16:47 to 17:28 with no activity, a pause over 15 minutes that was counted; U1 is now 16:08 to 16:47 and 17:28 to about 17:40. See [the overlap audit](log-overlap-audit.md).
