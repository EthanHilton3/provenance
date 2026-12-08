## U2: adding and Review (built, waits for review and Ethan's check)

Branch `u2-add-review`, from `u1-frame` at e43382b. Builds [BATCH_U_PLAN.md](../docs/BATCH_U_PLAN.md) "U2: adding and Review" to VISUAL_DIRECTION sections 5.1, 7 "Items [7, 8]" and 8, and MULTI_PHOTO_PLAN section 2.
Migration: none. Intake prompt: unchanged.
Commit: pending (the lead commits).

### What was built

- **The Add items sheet** (`components/AddItemsSheet.vue`, rules in `lib/addItems.js`), behind Items' floating + on a phone and the "Add items" button beside the title on a laptop. Step one: **Take a photo** (primary, 64 px tall, camera input) with "Front and back is enough to identify it. Add detail photos later, on the card." and "Photos read today: N of 200"; **Choose photos** (library, several); **Scan a barcode** (to `/scan`) with "Most exact, if it has one." and "Barcode lookups today: N of 20"; **Type it in** (to `/items/new`); then "Photos are read for you and come back as cards to check, under Review." The counts come from `lib/limits.js` as before; at the limit the line says when one more is allowed and turns to the warning colour (`lookups paused for everyone` too); with no counts the lines are left out.
- **"Photos to read"** (the sheet's second step, `components/PhotoBatch.vue` + `lib/photoBatch.js`): the upload half of the old Add from photos page, moved out of `IntakeView` with its code unchanged: camera follow-up ("+ Another photo of this item", "Next item", "2 of 4 · front and back is enough"), select and "Same item", a stack as one tile with a count, tap to unstack, remove, One item · Many items (with its explanation), the occasion picker, P2's barcode read off photos ("Barcode read", "Reading barcode…", the second copy's note), and the kept barcode from the scan page with "Don't keep it". **Upload and read N** is the sheet's footer button (`PhotoBatch` exposes `bar` and `start`; `batchBar` gives the words and whether it can be pressed). Picking photos on step one moves to step two in the same sheet; removing the last photo moves back (unless a barcode is waiting for its photo). After the upload the sheet closes and Items asks for the review count at once.
- **Closing with photos picked asks first:** Escape, the close button, a tap outside and a swipe all go through `onSheet`; with photos picked and not uploading it opens a ConfirmSheet ("Close without reading them?", "Close and drop them" / "Keep them", starts on Cancel). While uploading the sheet has no close button (the Sheet's `dismissible`).
- **The Review line** (`components/ReviewLine.vue`) in Items' list top (the `after-stats` slot, between the lede and the search): 44 px, `accent` at 16% over `card`, a dot, the words, "Review" underlined, to `/intake`. Words from `reviewLine` in `lib/review.js`. `review.reading` (queued and processing jobs) is new beside `review.count`. While some are being read Items asks again every 5 s (visible tab only) so the line turns into "waiting for you" by itself. Items' two intake cards are gone.
- **The Review page** (`views/IntakeView.vue`, `/intake`, title "Review", back row "‹ Items"): rows of `Thumb`, a title, `StatusChip`s and the buttons Review, Try again, Add by hand, Discard (ConfirmSheet, as before). The row words are `jobRow` in `lib/intake.js`. The polling rules are untouched. No upload controls; empty state "Nothing is waiting for you" with **Add items** (to Items with the sheet open). A review card keeps U1's "‹ Review" back row (the card is U5's and untouched).
- **Old addresses:** `/intake?barcode=<code>` goes (router `beforeEnter`, `legacyIntake`) to `/items` with the sheet open on its photo step carrying the code; the scan page's "Photograph the box" links there directly. Items takes `add` and `barcode` out of its own address as the sheet opens, so a reload or Back doesn't reopen it. `/intake?saved=<n>` still shows "Saved n items" on the Review page.
- Small: page title for `/intake` is "Review" (`PAGES`); Back's name for `/intake` is "Review" (`backRow.js`); `PhotoPicker` takes `autofocus`; the catalog's set hint names "Items, Add items, Take a photo" instead of the old page.

### Decided here (tell me if you want it the other way)

- **The Review line shows while photos are still being read, and for failed ones.** Waiting (a card to check, or failed) comes first: "2 photos waiting for you"; only reading: "1 photo being read"; both: "2 photos waiting for you · 1 being read". The spec said only "photos waiting"; without this, after Upload and read the line would stay empty for the 5 to 30 s the AI takes, and a failed photo would sit unseen. The rail's notice still counts only photos waiting for you, as the spec's section 5.2 says.
- **The count is of jobs, as it always was:** a stack of 3 photos is "1 photo". The Review rows say "3 photos · 1 item" for it.
- **Review rows are not `ListRow`.** `ListRow` is one button or link for the whole row, and a row here needs Review, Try again, Add by hand and Discard side by side. The rows are built from `Thumb` and `StatusChip` in a `card` list with `ListRow`'s hairline and 12/14 px padding.
- **A row's title** says what the AI found ("Spirited Away", "7 found on the shelf"), "Ready to check" with no name, or for a failed one "Couldn't read this photo" with the reason beneath.
- **The sheet's state lives in `PhotoBatch`, closed means dropped.** Closing (after the question) drops the picked photos' previews; nothing was uploaded yet. Photos uploaded but not yet turned into jobs (the job request failed) count as picked: closing asks too.
- **Items' empty state's "Add your first item" opens the sheet** (it was a link to the type-it-in form), so the empty page leads to the photos first, as 04's empty-state row says.
- **`/intake?barcode=` with a code that fails its check digit** stays on the Review page (no sheet); the scan page only sends valid codes.

### Where it differs from the plan

- The plan's step 4 says rows in `ListRow`; see above.
- Nothing else: every line of the spec's "+ → Add items" paragraph is in the sheet.

### Checks

- DB 421 passed (no migration), backend 828 passed, 15 skipped (no change to backend code), frontend 532 passed (27 new, in `lib/addReview.test.js`; 12 old source tests re-pointed from `IntakeView`/`ItemsView` to `PhotoBatch`, `AddItemsSheet`, `lib/photoBatch.js` with the same patterns), `npm run build` passes (colour check too).
- Browser walk: local Supabase with fakes (backend 8002, fake worker, frontend 5175, throwaway local users; Ethan's 8001 and 5174 untouched; my three servers stopped). Laptop (the full tab, 1568 px, dark) and a 390 px same-origin iframe (dark and light, by removing the dark media rules): the sheet from the title button and the floating +; a stack of 3 from the library (selected, "Same item (3)", one tile "3 photos", tap, three tiles again); the close question (Keep them left the photos); upload with no worker ("3 photos being read"), then the worker started and the line became "3 photos waiting for you" by itself, with the rail notice; the Review page, a card ("‹ Review"), Discard on three, the empty state and its Add items (opens the sheet, address cleaned); Many items (the explanation, the stack warning, upload, "7 found on the shelf" rows); a camera shot then "+ Another photo of this item" ("1 of 4", "2 of 4", "Barcode read"); a barcode miss from `/scan` (typed number, dead catalog) then "Photograph the box"; the old `/intake?barcode=` address; "Don't keep it"; removing the last photo going back to step one; the counters moving (3 of 200 after three photos).
- Found and fixed in the walk: the scan page's "Photograph the box" opened the sheet on its first step (Items mounted with the sheet already open, so the watcher on `modelValue` never fired; now `immediate`); initial focus on the photo step landed on "Don't keep it" (now the camera button). Both tested.
- Paid runs: none. $0.
- Failures that are not this session's: none.

### Review (`/code-review` high): 11 findings, 10 fixed

The skill ran at high over `e43382b..65743a2` (9 findings), then a check by hand of the move against the old `IntakeView`
(2 more). Each was confirmed in the code before fixing. Held up: stacks of 2 to 4 in One item mode only, the order shot, the
codes read off photos and the kept barcode's use, the at-limit lines, Try again for unqueued photos, the occasion, taps while
busy, the close question (Escape, close button, outside tap, swipe), the Review page's own polling, `?saved=`.

1. **Important:** some photos failing to upload closed the sheet anyway: the rest were sent, `uploaded` closed it, and the
   failed photo and its "didn't upload" message went unseen (the old page stayed). The sheet now closes only when nothing is
   left (`closesAfterUpload`); otherwise it stays with the message and Try again, and Items' line still counts the ones sent.
   Tested; walked (one upload forced to fail: the sheet stayed, "Upload and read 1 photo" then sent it and closed).
2. **Important** (found by hand): leaving Items while "Uploading…" (Back, or any route change) unmounted `PhotoBatch`, which
   emptied the upload list, so `queue()` found nothing ready and the photos were uploaded with no job. The unmount now only
   revokes the previews and keeps the entries (`releasePreviews`), as the old page did. Tested; walked (left mid-upload: the
   job was made).
3. **Important:** a barcode kept from the scan page outlived the sheet: closed without its photo, the next + opened on
   "Photos to read" with the old barcode, and the next photo would carry it. Items drops it whenever the sheet closes.
   Tested; walked.
4. **Important:** an upload finishing while an ask for the counts was in flight could leave the Review line without the new
   photos (the in-flight answer predates them, `forgetReview` only reset the gap, and with `reading` 0 nothing asked again).
   `forgetReview` during an ask now makes that ask followed by a fresh one. Tested.
5. **Minor:** Items' reading poll ran every 5 s for as long as any job stayed queued (all day with the worker stopped). It is
   now a timeout that slows by half to the rail's 15 s while nothing changes and is back to 5 s on a change; one timer, none
   after Items is gone (`readingDelay`). Tested.
6. **Minor:** the Review line's dot pulsed only when nothing waited, against its own comment; it now pulses whenever
   something is being read. Tested.
7. **Minor:** the close question said the photos "haven't been sent yet", untrue for photos uploaded whose job request
   failed; now "haven't been read yet". Tested.
8. **Minor:** an old `/intake?barcode=` followed while already on Review stayed there (`beforeEnter` skips a query change);
   `onBeforeRouteUpdate` applies the same rule. Tested; walked.
9. **Minor** (found by hand; accessibility): a step change removed the focused control (Take a photo, a tile's Remove), so
   focus fell to the page behind the modal sheet. It now goes back into the sheet: the step's `data-autofocus`, else the
   sheet itself. Tested as source; walked (after picking: the dialog; after removing the last: Take a photo).
10. **Older:** Try again on the Review page didn't tell the rail and Items' line (Discard did); it calls `noteJobs` now. Tested.
11. **Not fixed:** DEMO.md still walks "Items › Add from photos" (lines 56, 159, 305). The batch brief leaves DEMO.md to the
    lead's end-of-batch pass.

Walk for the fixes: local Supabase, backend 8002 and frontend 5175 (no worker), a local walk user, a new Chrome tab; Ethan's
8001 and 5174 untouched; my two servers stopped. Three test jobs were left queued under that local user.
After the fixes: frontend 542 passed (10 new in `lib/addReview.test.js`), `npm run build` passes; backend and DB not re-run
(no backend or migration change).

### Not checked, and not done

- A real phone: the camera input (`capture`), HEIC photos, a swipe-down on the sheet's handle (the close question after a swipe), the tab bar and sheet with a real home indicator.
- The real worker, the real model, real catalogs (the barcode miss used a dead local catalog), the cloud.
- Unstacking one photo from a stack of 3 leaves three singles (that is what P1 always did: unstack is all-or-nothing); the plan's "unstack one" is read that way.
- A laptop sheet at a window shorter than about 700 px scrolls inside (seen at 729 px: the footer stays, the middle scrolls).
- Reduced motion: the Review dot's pulse stops under it (CSS, tested as source), not seen.
- DEMO.md still describes the old Add from photos page (not edited here, per the brief).

### For Ethan to check

1. Items on your phone: tap +. The sheet says Take a photo first and large, then Choose photos, Scan a barcode, Type it in, and the counts match what you used today.
2. Choose two photos of one thing, tick both, "Same item": one tile with "2 photos". Tap it: two tiles. Tap the close button: it asks. "Keep them" leaves everything as it was.
3. "Upload and read": the sheet closes and a line at the top of Items says "1 photo being read", then "1 photo waiting for you" without you doing anything. Tap Review: the row has Review and Discard.
4. Scan a barcode the catalog doesn't know, tap "Photograph the box": the sheet opens on the photo step with the barcode message.
5. Take a real photo with the camera, then "+ Another photo of this item": the count reads "2 of 4".

### Later

**Model:** Sonnet. **Hours:** 0.75 (batch run U, unattended agent time measured from the lead session's timestamps; see the batch report). **OpenAI spend:** $0.
