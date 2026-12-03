## P1: several photos of one item (built, waits for Ethan's check)

Branch `p1-multi-photo`, from main at 5356882 (batch run B, part 1). Builds [MULTI_PHOTO_PLAN](../docs/MULTI_PHOTO_PLAN.md)
section 3 (A: stacks; B: "Add photo" on the card), with the plain controls of section 2.
Migration: `20261203193000_multi_photo_stacks.sql` (local only). Intake prompt: v3 to v4.
Commit: see the branch (one commit). PR: none yet.

### What was built

- **Stacks in the database** (`20261203193000_multi_photo_stacks.sql`). `create_intake_jobs()` takes `p_stacks`, a list of
  photo lists: each 1 to 4 photos, more than one only in single mode, every photo in one stack only. Each stack is one
  job; its photos get `position` 0, 1, 2... in the order given (the first is the main one). `p_photo_ids` still works.
  A barcode goes with one stack. New `intake_jobs.photo_count`; the daily limit (`intake_photos_today()`, and
  `retry_intake_job()`) now counts photos, not jobs, so a stack of 3 counts 3. `confirm_intake_job()` takes
  `p_main_photo` and `p_extra_photos`: every photo of the job and the added ones go onto the item in one transaction,
  main at position 0, the rest in order; added photos must be the caller's, on no item and in no job (404 / 409); both
  only when one item is saved. Grants and photos RLS unchanged.
- **API** (`backend/app/intake.py`). `POST /api/intake/jobs` takes `stacks` (or `photo_ids`), validated the same way
  before the database is called. Every job reply lists `photos` in order with signed URLs (one signing call for all);
  `photo` is still the main one. A group job lists only its original photo, not its items' copies. Confirm takes
  `main_photo_id` and `extra_photo_ids` (at most 10, one item only).
- **Worker and prompt** (`backend/app/worker.py`, `ai.py`). The worker reads every photo of the job in order (at most 4;
  a group job reads its first), downloads each and calls the model once. `propose()` takes a list: one photo is sent
  as before; a stack is "N photos of one thing I own, in order..." with "Photo 1 of N:" before each image, each at
  768 px. The system prompt says several photos are all of the same one thing (read every one: barcode, ISBN, format
  logos, edition) and that the same thing seen twice counts once. `PROMPT_VERSION` 4. The fake model already answered by
  the first image, so a stack is answered by its first photo.
- **D1 importer** (`scripts/demo/`). A job lists `photos[]` (each `file`, `sha256`; 1 to 4 in single mode, 1 in group);
  the old single `photo` still reads as a stack of one. The importer uploads each, links them in order with
  `position`, and sets `photo_count`; a failure removes every photo it uploaded. The manifest's intake cap and the
  planner's last-day cap count photos; an imported job found with fewer photos than its `photos[]` is a problem. The
  sample's game job is now a front-and-back stack (new `sample/images/sample-game-back.jpg`) and its cards say v4.
- **Add from photos** (`IntakeView.vue`, new `IntakeStacks.vue`, `lib/stacks.js`). The one-line explainer ("Each photo
  is its own item. Front and back of one thing? Stack them."); after a camera shot, "+ Another photo of this item" and
  "Next item"; library photos as 4:5 tiles you tap to select, then "Same item" stacks them; a stack is one tile with a
  "3 photos" badge, tap it to unstack. The button says "Upload and read 2 items (4 photos)". Only "One item" photos
  stack (stacks in "Many items" block the upload with a message). A stack is sent only once all its photos are up.
  The waiting list shows "3 photos · 1 item" on a stack's row, with the main photo as its thumbnail.
- **Review card** (`IntakeCard.vue`). A photo strip under the big photo: 58 px thumbnails, the shown one ringed in
  accent, "Main" on the first, "Main photo · 1 of 3" under the photo; selecting another shows **Make main** (and
  **Remove** for an added one); a dashed **Add photo** slot uploads a photo the AI does not read ("Added photos are
  saved with the item. The AI doesn't read them."). The choice and the added photos are kept in the card's draft;
  discarding the card deletes the added photos too. Save sends only what differs from the job's own order.

### Decided here (tell me if you want it the other way)

- **The daily limit counts photos, not jobs** (new `intake_jobs.photo_count`). A stack pays for every photo's tokens, and
  the limit was written as "200 photos a day". A retried stack counts its photos again.
- **`claim_intake_job()` is unchanged.** "The claim returns every photo" is done by the worker's photo read (all of the
  job's photos ordered by position), which is where the photos were read before; changing the claim's return type would
  have touched every worker.
- **"Add photo" uploads at once, unattached, and confirm attaches it** (`p_extra_photos`), rather than uploading after
  save through `POST /api/items/{id}/photos`. One transaction, and an added photo can be the main one. The cost: an added
  photo on a card left open and never saved or discarded stays unattached (like a failed job request today).
- **Main and added photos only for one item.** A group photo's items each get a copy of the shelf photo, as before.
- **At most 10 added photos per card.** Not in the plan; a bound like every other list.
- **Tap a stack to unstack it, all at once,** back to single photos in place. Adding a photo to an existing stack is
  unstack and stack again (or the camera's "+ Another photo of this item"). A stack cannot be selected for "Same item".
- **A barcode goes with one item, which may be a stack** (front and back of the box with the code kept).
- **The fake model needed no change:** it already answers by the first image, which is the stack's first photo.
- **The sample manifest's cards say prompt v4.** They are made up, not recorded; the check refuses any other version.
- **The eval ran after a `db reset`** (wipes local data), as F3 did, for a clean shared catalog.

### Where it differs from the plan

- The plan's "the claim ... return every photo in order" is the worker's read, not the claim (above).
- The plan says the importer's `photos[]` replaces `photo`; both read (cheap), and a job lists one or the other.

### Checks

- DB 149 passed (14 new, `tests/db/test_multi_photo.py`: order kept, the cap of 4, refused in group mode, another
  owner's photo in a stack, a photo in two stacks, both lists at once, the daily limit counting photos and a retried
  stack, a barcode with one stack, confirm copying every photo with the first as main, Make main, added photos after the
  job's and as main, added photos checked, one item only, discard returning every photo), after `npx supabase db reset`.
- Backend 479 passed, 15 skipped (32 new: stacks in the API and their validation, photos listed in order with one
  signing call, a group job's original only, confirm's main and added photos, `propose()` with a stack at 768 px in one
  call and labelled, at most 4, the worker reading and sending every photo, a foreign photo in a stack, the fake model by
  first photo, the manifest's `photos[]`, its cap and planner, the importer uploading and linking a stack in order).
- Frontend 109 passed (7 new: `lib/stacks.js` and the API client); `npm run build` passes.
- Browser walk (local Supabase, fake worker, fake catalogs, `EMBEDDINGS_FAKE`, a throwaway local user), laptop width:
  chose 4 photos, stacked 3 with "Same item", unstacked by a tap, stacked again, uploaded "2 items (4 photos)"; the
  waiting list showed "3 photos · 1 item"; the card showed the strip (Main, 1 of 3), Make main on the third, saved; the
  item page shows the 3 photos with the chosen one first (database positions 0, 1, 2 checked). On the single mug card,
  Add photo, saved: the item has 2 photos, the job's first. Phone width (390 px, in a same-origin frame because the
  window could not be resized): the camera's "+ Another photo of this item" made a 2-photo stack, uploaded and reviewed;
  the tiles were too big at two a row, so their minimum went from 104 to 84 px (three a row); a stack in "Many items"
  shows the message and blocks the upload.
- Paid run: the S13 26 at prompt v4, 768 px (`gpt-6-luna` cards, `gpt-6-sol` judge), **$0.0725** (cards $0.0056,
  judging $0.0669), ledger $0.3631 to $0.4356 against a $0.30 cap for the part. Same as F3 within noise; stacks not
  measured. [EVALUATION](../docs/EVALUATION.md#re-run-on-prompt-v4-2026-12-03-p1). Outputs `exports/s13/v4-768/`,
  `exports/s13/dry-v4/` (free fake run), `summary_p1.json` (gitignored).

### Review

Pending (fresh reviewer).

### Not checked, and not done

- Whether the back photo helps the real model, and a stack's cost per item: no answer key for pairs yet (the plan's 6
  to 10 pairs, about $0.02, at D1's photo shoot).
- A real phone camera (the "+ Another photo" input uses `capture`, as Take photo does), HEIC photos added on a card (no
  preview in Chrome; the thumbnail is blank), the tunnel, the cloud. The migration is local only.
- "Make main" on the item page itself (VISUAL_DIRECTION §7) is U3's; only the card has it.
- The demo importer was not run against a database in this part (its offline tests cover `photos[]`).

### For Ethan to check

1. On the phone, Add from photos: Take photo, then "+ Another photo of this item", then "Next item": one tile with
   "2 photos", then a new tile for the next shot.
2. Choose 3 photos from the library, tap two, "Same item": one tile with "2 photos"; tap it: two tiles again.
3. A real front-and-back stack of a disc or book (costs about a tenth of a cent): the card shows both photos, and the
   AI's card uses what is on the back (barcode, format, edition).
4. On a card, Add photo, Make main on it, Save: the item page shows it first.

### Later

- The 6 to 10 answer-keyed front-and-back pairs, to measure stacks (at D1's photo shoot).
- U2 and U5 restyle the stack tiles and the photo strip in the new design.

**Model:** Opus. **Hours:** pending, measured by the batch run. **OpenAI spend:** $0.0725.
