## U6: the front page and the log-in page (built, waits for Ethan's check)

Branch `u6-front-door`, stacked on `r1-full-price` (batch run B2, the last part). Builds [BATCH_B2_PLAN](../docs/BATCH_B2_PLAN.md) "U6: the front
page and the log-in page" to [VISUAL_DIRECTION](../docs/VISUAL_DIRECTION.md) §7 "The front door" (with §1 "Changed 2026-12-03", §2 and §3) and
the canvas board "Q6, take 3" (read in full: the page, and the earlier "Q6" board for the log-in sketch).
Only the front door moves up. U6's polish and deleting the legacy CSS stay open (After Dec 10).
Migration: none. Intake prompt: unchanged (v4). OpenAI spend: $0.
Commit: see the branch. PR: none yet.

### What was built

- **`/welcome`** (`views/WelcomeView.vue`), Continuity's `WelcomeView.vue` in plain JS with Provenance's tokens, bell jar and words.
  In order: a **top bar that stays at the top** (`sticky`; the jar and wordmark left, a green **Log in** right); the **hero** (eyebrow,
  Fraunces headline "Know exactly what you have.", one line, **Log in**); **How it works**, three numbered steps each with a picture
  made of real-looking cards; **Collections, Items and Sets** as three cards with the tab icons; **Private by default.**; and
  **"Ready when you are."** with Log in and the credits. Same content on a phone and a laptop; from 1024 px only the layout widens:
  words left and the **300 px jar right** over a soft accent glow (one jar, above the headline on a phone), steps and tab cards in threes.
- **The three pictures** (`components/welcome/StepScan.vue`, `StepCard.vue`, `StepAddsUp.vue`): front and back with a barcode and
  "Barcode read from the back"; a box set's review card with its three films ticked and Edit and Save; two sets' progress and a
  wedding-gifts row with "3 thank-yous left". All from `lib/frontDoor.js`, made-up data, `aria-hidden`, nothing in them can be pressed.
  Built from the Icon and TabIcon components and the scheme's own colours (the colour check bans a hex in a component, so
  the "photos" are gradients of `flag-line`, `raised` and `mark-body`).
- **One Log in look:** every Log in on the front page is `Button` with its default (the green primary), in the top bar, the hero
  and the closing; the log-in form's button is the same `btn btn-primary`. A test counts them.
- **The log-in page** (`views/SignInView.vue`, rewritten, same file): the wordmark top left with a back chevron (to `/welcome`), an
  80 px jar over "Welcome back" and "Log in to see your collection.", then the form; **Create account stays** as the Segmented
  switch (the headline becomes "Make your account"). From 1024 px a panel (`side` ground, the big jar, the headline and the line)
  sits beside the form. The old messages are kept (Supabase not set up, session ended, check your email).
- **The rule** (`lib/gate.js`, used by `router.js`): signed in, `/welcome` and `/login` go to Items; signed out, the home address goes
  to `/welcome`, any other private page goes to `/login?redirect=…` (and back after logging in); sign out lands on `/welcome`; a 401
  (an expired session) still lands on `/login` with "Your session ended." `/signin` redirects to `/login`.
- **Bare pages:** `meta.bare` on `/welcome` and `/login` makes `App.vue` draw them full width with their own bar instead of the app's
  bar and page column.
- **Credits:** `components/TmdbCredit.vue` (TMDB's logo and its notice, unmodified) is shown in the footer and on the About page,
  which had its own copy; the footer adds Open Library and IGDB.
- **`components/Wordmark.vue`:** the jar and "Provenance" (Fraunces 600) as a link, with an optional back chevron.

### Decided here (tell me if you want it the other way)

- **The wordmark is 20 px (22 from 1024 px) on the front door,** as the Q6 board draws it, not §3's 19 and 21 (those are for the app frame).
  The lead ruled this in review; the spec's two sizes could be one line each if you'd rather they matched.
- **The log-in address is `/login`, the route's name `login`** (was `/signin`, `signin`), to match the words; `/signin` redirects to it
  and keeps its query. The backend client and sign-out use the new name.
- **A private page other than the home address goes to the log-in page, not the front page.** The plan says signed-out visitors go
  to `/welcome`; `/` does. A link to one item would lose where you were going if it went to the front page. A one-line change in
  `gate.js` if you want every private page to land on `/welcome`.
- **The eyebrow is `accent`, not `accent-dim`** (Continuity uses `accent-dim`). `accent-dim` on paper is about 4:1; `accent` passes 4.5:1
  in both schemes. It is a touch brighter than the board's dark mock.
- **"3 thank-yous left" is `warn-text`** (the board's yellow is not a role), and the sample photos are role gradients, not the
  board's browns.
- **The top bar's Log in is the small size (44 px tall)** where the board draws 40: every button is at least 44 px (T2).
- **Words:** the board's first drafts, kept as they are. The closing credit line is the board's "Film details come from TMDB, books from
  Open Library, games from IGDB" split into TMDB's required notice, one line for Open Library and one for IGDB.
- **The glow follows the jar** (a radial gradient behind it) rather than a spot measured on the whole page, which missed the jar in a
  centred 1160 px column on a wide window. Paper shows it as a grey-green halo, a little muddier than dark; lower it if you dislike it.
- **The log-in page's laptop panel repeats the front page's headline and line** (the board's sketch had the jar and "headline" with no
  words); a "Private by default" line sits under the form.
- **No "show password", no "How it works" link in the bar:** Continuity has both, the board has neither.
- **The About page's missing import is fixed.** `AboutView` used `<Icon>` for its Back chevron with no script block, so it rendered as an
  unknown element; it imports `Icon` now (a one-line fix on the way, since the TMDB credit moved out of it).

### Where it differs from the plan

- Nothing dropped. The plan's "IGDB" credit is in, although video games have no catalog yet (see Questions).
- The log-in page's headline switches to "Make your account" in Create account mode; the board shows only Log in.

### Checks

- Frontend 291 tests (21 new in `lib/frontDoor.test.js`, from 270; 17 with the build, 4 in the review fixes); `npm run build` passes (the colour check: 2 schemes, 81 source files);
  backend 621 passed, 15 skipped; DB 242 passed. No migration, so no `db reset`.
- New tests: the redirect rules (signed out home to `/welcome`, other private page to `/login` with `redirect`, public pages stay,
  signed in `/welcome` and `/login` to Items), that the router runs it after the session is read, sign out landing on `/welcome` and a
  401 on `/login`; the page's sections and their order, three steps, the three tabs, the pictures' sample, the credits (TMDB logo and
  notice, Open Library, IGDB, About reuses the credit); the jar's place and size; that nothing is hidden at one width and not the
  other; one Log in look (three buttons, no `variant`, the form's button the same class); the log-in page's wordmark, 80 px jar,
  Segmented switch and laptop panel; and that `/welcome` imports no api, auth, supabase or catalog code, calls no `fetch` and loads
  nothing from elsewhere, with sample data that holds no price, email or name.
- Browser walk (Chrome, local Supabase, the throwaway local user it needed, deleted afterwards; the dev frontend points at the cloud project by
  default, so it was restarted with the local URL and key in the environment, and the real session in the other origin was never used):
  - **1280-wide laptop (the window was 1920 px), dark and light:** top bar, hero (words left, 300 px jar right, glow), three steps and
    pictures in a row, three tab cards in a row, Private, closing with the credits; Log in from the top bar and from the bottom both
    land on `/login`; the log-in page with its jar panel; a wrong password shows "Invalid login credentials" in the page; **log in
    lands on Items**; `/welcome` while signed in goes to Items; About shows the credit and its Back chevron; **sign out lands on
    `/welcome`**; `/items/abc` signed out goes to `/login?redirect=/items/abc`; `/` goes to `/welcome`; "Your session ended." shows on
    `/login?expired=1`.
  - **390 px (same-origin iframes), dark and light:** the front page top, middle (step 2 and 3) and bottom (tabs, Private, closing, credits)
    with the bar staying put at scroll 900 and at the bottom, no sideways overflow; the log-in page.
  - **No network calls:** reloading `/welcome` signed out made only file requests for the page's own components, no `/api` and no auth call.
  - Found and fixed in the walk: the laptop glow sat to the right of the jar (it was a spot on the whole page).
- Not covered by the walk: a real phone (the iPhone's notch and the address bar under `env(safe-area-inset-*)`, the on-screen keyboard
  over the form), the cloud project, a screen reader, and the Create account path to a real confirmation email (local Supabase would
  not take a new address in the walk: it said the address was invalid or rate-limited, so Create account was seen with its
  headline and its error message but not completed).

### Review (`/code-review medium`): 5 findings, 5 fixed or ruled

1. **Important:** the "One moment…" label in `SignInView.vue` was saved as Windows-1252 (byte 0x85), so the button showed a replacement
   character. Re-saved as UTF-8; every file this branch touched checked. Test: *every text file under src is valid UTF-8* (fails on the old file).
2. **Important:** `gate()` tested `fullPath === '/'`, so signed-out `/?ref=x` or `/#top` went to `/login?redirect=…`. It tests the route
   name (`items`) now, as Continuity does. Test: *signed out, the home address goes to the front page whatever follows it*.
3. (Nit) The About back link said "Back to my things"; it says "Back to Items", and the `/` row of 04's route table says Items.
   Test: *the About page's back link says Items*. Other screens' "My things" (Items' title, Add item, Intake, Scan and the item page's
   back links) are not this branch's; they are U4's and U1's to rename (Later).
4. (Nit, ruled by the lead) The Wordmark stays at the board's 20 px, and 22 px from 1024 px, on the front door and log-in page; §3's
   19 and 21 px are for the app frame. No code change.
5. (Pre-existing) The rule only ran on navigation, so a log-in or log-out in another tab left the wrong page showing. Fixed (it was small):
   `followSession()` in `lib/gate.js` runs the rule again when the session appears or goes, started in `router.js`. Test: *a log-in or
   log-out in another tab moves this one*.

### Not checked, and not done

- Motion (a page-in), the Home Screen install and deleting the legacy CSS: U6's polish, After Dec 10.
- The front page has no `<title>` or description of its own; the app's one title is used.

### Questions for Ethan

- **IGDB:** the footer says "Game details come from IGDB" (the plan and the board ask for it), but video games have no catalog yet.
  Keep it now, or add it when the catalog lands?
- **A private page signed out:** `/login` with a way back (chosen), or always the front page?

### For Ethan to check

1. Signed out (a private window, `npm run dev` pointed at local or the cloud): open the app. It lands on the **front page**, not a form.
2. Phone, then laptop, light then dark: the jar, the headline, the three steps and their pictures, the tab cards, Private by default, the
   closing and the credits. Is the wording right? Do the sample pictures read as cards? Is the glow behind the jar too muddy on paper?
3. Scroll: the top bar stays. **Log in** in the bar, under the headline and at the end are the same green button.
4. Log in: the page has the wordmark back to the front page, the jar over "Welcome back"; Create account is the other tab. Log in with
   your real account: Items. Sign out: the front page.
5. Open `/welcome` while signed in: it goes to Items. Open an item's link signed out: the log-in page, then the item.

### Later

Rename "My things" on Items, Add item, Intake, Scan and the item page's back links (U4 and U1), the page's own title and description, a "How it works" link in the bar, show password (all three are in Continuity), and the polish and the legacy CSS (U6's rest).

**Model:** Sonnet (builder). **Hours:** 0.75 (batch run B2, agent time 20:36 to 21:15 on 2026-12-03, with the batch's report; Ethan's review of the report to be added). **OpenAI spend:** $0.
