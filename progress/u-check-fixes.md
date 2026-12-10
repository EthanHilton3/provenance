## U-check: fixes from Ethan's check of batch U (built and checked)

Branch `u-check-fixes`, from `u3-item-page` at da72ae8 (a fourth stacked PR after batch U's three). Test/fix session.
Migration: `20261209100000_reread_intake_job.sql` (pushed to the cloud on 2026-12-09 after the merge (PRs #63 to #66),
a dry run and Ethan's yes; the remote list shows all 33).
Intake prompt: unchanged. Commits 241f69e (code) and 3dff594 (log), merged in #66 after #63 to #65 (batch U).

Worked in a separate worktree (`..\provenance-ucheck`): another session switched the main folder to its own branch
(`v4-wow-mockups`) a few minutes in. Nothing of that session's was touched.

### What was built

- **1. Upload and read opens Review.** Once every photo is sent, the sheet closes and Items goes to `/intake`, where the
  photos show as being read, then ready (`afterUpload` in `lib/addItems.js`; the sheet now says how many are left). With
  some left in the sheet (an upload failed) Items and the sheet stay, as before.
- **2. Several photos on a review card.** Its slot is **Add photos**, `multiple`, up to the card's 15 (`addPlan`): sent one
  after another ("Adding 2 of 5…"), with a line for any that failed or didn't fit (`addedSays`). A photo the browser can't
  preview (HEIC on a laptop) is shown from the server's JPEG, signed straight after the upload.
  The iPhone's Choose photos picking one at a time: **not reproduced, so no code change.** The code has `multiple` on
  that input (and on the photo step's), and a desktop browser picks several. On Ethan's iPhone (iOS 18.7, Safari, not
  from the home screen) a test page with six versions of the input (plain, no `accept`, the app's hidden-input label,
  listed types, the app's sheet with the camera input focused, `multiple` set by script) took all 4 photos he picked in
  every box, and so did the app itself (this branch, through a tunnel): Choose photos picked several. What happened on
  the day is not known; if it comes back, note the app's address, Safari or the home-screen icon, and which button.
- **3. Added photos after a reload.** The card kept only their ids, so after a reload they were blank. New
  `GET /api/photos?ids=a,b` (`photos.py` `sign_photos`): fresh signed URLs for my photos, in the order asked, as the user
  (RLS), each with whether it is on an item or in a job. The card asks on load (`restoreAdded`, `keptMain` in
  `lib/stacks.js`): gone photos and ones saved elsewhere are dropped, so saving can't fail on them; if the ask fails they
  stay blank, as before. No migration.
- **4. Add a photo and read again**, under the AI's question on a single card that waits for its owner (`rereadOffer`):
  the new photos (as many as fit under 4) are uploaded and sent to `POST /api/intake/jobs/{id}/reread`; the database
  function `reread_intake_job()` adds them after the job's own, logs the read and puts the job back in the queue with its
  card cleared. The card keeps the photos added on it and drops the old reading and the owner's changes
  (`keepOnReread`); the page shows "Waiting for the AI…" and the new card opens by itself. The worker needed no change (it
  sends a job's photos up to its `photo_count`).
- **The daily limit, fixed on the way** (the review's first finding): a new table `intake_reads` gets a row for every
  extra read (read again, and Try again), and `intake_photos_today()` and `intake_limits_today()` add them up. Before, a
  retry only set `retried_at`, so a job retried twice in a day counted once.
- **5. Edit first in the item page's More**, then Delete (`ITEM_MENU` in `lib/itemPage.js`), with a dated line in
  VISUAL_DIRECTION.
- **Docs:** VISUAL_DIRECTION §7 "Items" (Changed 2026-12-09: Review after upload, Add photos, read again) and "The item
  page" (Edit in More); BATCH_U_PLAN's U2 line that said Items' line shows the upload; DEMO (U2 step 3, U3 step 6, a
  new section); PROGRESS (U3's migration pushed on 2026-12-08 on Ethan's yes; this branch).

### Decided here (tell me if you want it the other way)

- **Read again only under the AI's question** (as asked), not on every card, and on a single card only (a shelf photo is
  one photo by design). The database also takes a failed card (another photo can help); the card doesn't offer it yet.
- **New photos only.** Photos added on the card ("for you, not the AI") stay out of the read; read again uploads its own.
- **The owner's changes are replaced** by the new reading, and the card says so beside the button. Keeping them would mean
  merging two readings field by field.
- **The limit counts every extra read in full**, and a card made the same day counts its added photos twice (once in its
  `photo_count`, once in the read): over by at most 3 per card, never under.
- **Try again is logged too**, in the same table, to fix the same undercount there.
- **Upload goes to Review with `push`**, so Back returns to Items.

### Where it differs from the plan

- The prompt said fix 3 needs no migration: it doesn't. Fix 4 needed one (a new function, a log table, and three
  functions redefined: `intake_photos_today`, `intake_limits_today`, `retry_intake_job`). Nothing existing was edited.

### Checks

- DB 450 passed (17 new in `tests/db/test_reread.py`), backend 877 passed and 15 skipped (19 new: signing in
  `test_photos.py`, read again in `test_intake_confirm.py`), frontend 574 pass (12 new, in `lib/stacks.test.js`,
  `lib/uCheck.test.js`, `lib/addReview.test.js`, `lib/itemPage.test.js`); `npm run build` passes.
- One full DB run had 1 failure that I couldn't name (the output was cut short); three runs after it passed in full, and
  the new tests passed 5 times in a row.
- Browser walk: local Supabase (migration applied, then `db reset` after the review), backend 8002, vite 5175, the fake
  worker, a throwaway local user; Ethan's 8001 and 5174 were not running and weren't touched. Laptop width, dark, and the
  card at 390 px. Walked: More › Edit opens the panel; Choose photos with two → Upload and read lands on Review, both read;
  Add photos with three at once, a reload shows all four photos (signed URLs, none blank); read again (a change to the
  name replaced, 2 photos read, 3 added kept, "2 more fit"); after the review fixes, read again with four picked and room
  for three (job 4 photos, read logged with 4, "One photo was left out" on Review, the button gone at 4).
- Found by the walk: nothing. The worktree's CRLF checkout made an old source test (G1's) fail; the files were checked
  out again with LF and it passes (not a code change).
- Paid check (Ethan ran it: the safety check rightly kept me from reading the OpenAI key): local Supabase, a made-up
  paperback (front with only the title, back with author, publisher, year and ISBN, drawn for the test). The real model
  read the front, then read again with the back added: the job went back to the queue with 2 photos, the read was logged
  with 2, and the new card has the author, year, ISBN, publisher and format, all of which are only on the back. Second read
  $0.000945; the first, one photo, under that: about $0.002 in all, under the $0.05 cap.
- Seen on the way, not changed: a job's `usage` holds its last read only, so a card read again keeps no record of the
  first read's cost (Try again already worked this way).

### Review (`/code-review` high): 5 findings, 5 fixed

1. **Important:** the daily limit undercounted a card read again several times in a day (each read overwrote
   `retried_at` and `photo_count`); my migration comment claimed the opposite. The `intake_reads` log. Tested (older
   job read three times counts 9; a read older than a day drops out; two Try agains count twice; the limits reply).
2. **Important:** Add photos stayed usable while a card was being sent to be read again; a photo added then could be left
   on no item and in no job. Add photos, Make main and Remove now wait on `locked`. Tested.
3. **Important:** a read again whose reply was lost after the database took it left the old draft, which would hide the
   new reading. On a failure the card asks how the job is (`rereadWent`); if it went, it carries on as on success, and only
   otherwise deletes the uploaded photos. Tested.
4. (Nit) photos past 4 were dropped silently: Review now says "One photo was left out: a card is read from at most 4."
   Tested.
5. (Nit) the record and PROGRESS weren't written at review time: written.

### Not checked, and not done

- The read-again button on a real phone, and the real model asking a question first (the paid check sent the read through
  the API; the walk's question came from the fake), the cloud (the migration is local).
- Light mode for the new button and lines (they use the same tokens as the card's other controls).
- The new GET /api/photos with a real HEIC upload on a laptop (the signing after upload is covered by code, not walked).

### For Ethan to check

1. Done in this session: the iPhone picker (all six boxes and the app pick several) and the paid check.
2. If picking one at a time comes back, note the app's address, Safari or the home-screen icon, and the button.
3. After the merge and the migration's push: on your phone, Choose photos and Upload and read: you land on Review.
4. On a card: Add photos with three at once; reload: all of them show.
5. On a card where the AI asks something: Add a photo and read again with the back of the box: "Waiting for the AI",
   then a new card read from both.
6. An item's More ⋯: Edit, then Delete.

### Later

- Offer read again on a failed card too (the database already allows it).

**Model:** Opus. **Hours:** 1.75: 00:12 to 01:10, then on 2026-12-09 09:17 to 09:33 and 11:29 to 11:45 with a few minutes between
(the phone and paid checks; pauses over 15 minutes removed). **OpenAI spend:** about $0.002 (Ethan's run).

**Hours, adjusted 2026-12-09:** 1.0 in the log (was 1.75). 64 of its 90 minutes ran at the same time as the V4 mockups session, so that time is split with that row. See [the overlap audit](log-overlap-audit.md).
