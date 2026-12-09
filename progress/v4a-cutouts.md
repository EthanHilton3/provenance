## V4a: cutouts (built, waits for Ethan's check and a cloud push)

Branch `v4a-cutouts`, from main at f89feb0. Builds VISUAL_DIRECTION §6.4 "Cutouts and framing" (choosing, making them,
progress; Adjust is V4b) and §6.2's cutout tile, as planned in [the V4 record](v4-wow-mockups.md).
Migration: `supabase/migrations/20261209120000_photo_cutouts.sql` (local only, waits for a dry run and Ethan's yes).
Intake prompt: unchanged. Commit: see the branch (one local commit), no PR yet.

### What was built

- **The data** (migration): on `photos`, the switch `cutout_wanted` (default off), `cutout_status` (none, queued,
  working, done, failed), `cutout_path`, `cutout_error` (at most 300 characters), `cutout_changed_at`,
  `cutout_attempts`, `cutout_run_after` and a lease (`cutout_locked_by`, `cutout_locked_at`); and the framing numbers
  for V4b, `cutout_zoom/x/y` and `taken_zoom/x/y` (null is the default; all three or none; zoom 1.0 to 3.0, x and y -1
  to 1). The cutout path must start with the owner's id and is unique; done needs a file.
- **The rules** (a trigger, `photos_cutout_rules`): the owner sets the switch and the framing; only the service role
  writes status, path, error, tries and the lease (anyone else gets 42501 "Only the cutout worker sets a cutout"),
  except **Try again** (failed to queued while the switch is on, which resets the tries). Switching on queues a photo
  with no cutout (or a failed one) and keeps a done one done; switching off returns queued or failed to none and keeps
  the file. A queued photo that is attached to an item later is moved to the back of the queue at that moment.
- **The queue**: `claim_cutout(worker, lease)` in the intake worker's style (`for update skip locked`, a lease, 3 tries),
  only photos on an item, **main photos first, then the oldest item, then position**; `fail_stale_cutouts(lease)` puts
  a dead worker's photo back or fails it after the last try. Both service role only.
- **Showing them**: `photo_turns(paths)` (U3's lookup) now also returns the cutout path (only when wanted and done) and
  both framings. The photos bucket accepts `image/webp`.
- **No orphan files**: deleting a photo removes its cutout file too (and one written during the delete); deleting an
  item removes every photo's cutout. The worker removes a file it uploaded when its write finds the photo changed or
  gone, and the old file when it replaces a cutout.
- **The worker** (`backend/app/cutouts.py`, `python -m app.cutouts`, `--once`, `--poll`, `--fake`): claims one photo,
  downloads the stored file, cuts it with BiRefNet (`birefnet-general` through rembg, from the optional
  `backend/requirements-cutouts.txt`; the model's folder comes from `REMBG_HOME`, else rembg's default; it never
  downloads the model and refuses to start without it), trims to the object with a 2% margin, scales to at most 1024
  px on the long side and saves WebP with alpha (quality 80) as `{owner}/{photo}-cutout-{random}.webp`. Its write is
  scoped to its own lease and status, so a late or stolen claim writes nothing. A failure waits 30 s, then 60 s, and
  gives up after 3 tries ("… Gave up after 3 tries."). It never loads `app.ai` or OpenAI. `--fake` cuts by the colour
  of the photo's edges (else an ellipse) and refuses a Supabase that isn't local.
- **Enqueueing**: the add form's upload sends each photo's switch (`?cutout=`); without it, an item's first photo is on
  and the rest off. Confirm takes `cutout_photo_ids` and turns them on for the new item's photos, after the save, best
  effort. Edit saves each change with `PATCH /photos/{id}` (`cutout_wanted`, and the framings for V4b).
  `POST /photos/{id}/cutout/retry` is Try again.
- **The switches**: Cut out per photo on the add form (the main photo's on), the review card (single cards; on) and
  Edit (`lib/cutouts.js` `newCutoutPick`, `cutoutIds`; `lib/itemPage.js` `photoChanges` carries them).
- **The item page** (`ItemPhotos.vue`, `ItemDetailView.vue`): under the frame a 4 px bar (accent on chip) and "Cutting
  out 1 of 2 · about 1 min left" (42 s a photo), or "Waiting for the cutout worker" when nothing has moved for two
  minutes; "Couldn't cut this one out" with Try again; the thumbnail being cut pulses (1 to .6, 1.2 s), waiting ones
  have a faint dot; a done cutout cross-fades in over the photo (250 ms; instant for one already done on arrival). It
  checks every 5 s while anything is queued or working and the tab is visible, keeps the signed URLs it has (no
  flicker), and stops on leaving.
- **Tiles** (`Tile.vue`, `tilePicture` in `lib/cutouts.js`): a thing whose main photo has a cutout shows it in the
  default box (4% sides, 6% top, 20% bottom), over the tint at 20% on field, with the spec's drop shadow; each version
  with its own framing (none saved yet: V4b). Collection pages (things and "everything inside"), the 2×2 collection
  covers, occasions, people, groups, a set's pieces and the shared link all send the cutout and framing.
- **Reduced motion**: no cross-fade, no pulse, no bar transition.

### Decided here (tell me if you want it the other way)

- **The cutout is made from the stored file and never turned;** it is drawn turned by the photo's turn, like the photo.
  A turn after the cutout needs no new cutout.
- **Shared links show cutouts.** It is the same photo with less in it, signed with the service role only for things in
  the shared collection, the same as their photos. Nothing about the item is added.
- **Main photos first across all items, then the oldest item:** a new item's main photo jumps ahead of an older item's
  second photo, so tiles fill first.
- **Group and shelf cards get no switch;** their items' photos are copies, and the main photo's default (on) applies.
- **U3's `photo_turns` was widened** rather than adding another lookup, so every list still makes one call.
- **A cutout file's name is new on every run** (a random part), so a browser never shows an old cutout from its cache.
- **Try again is the only status the owner can write.** Switching off a queued or failed photo returns it to none.
- **3 tries, a 300 s lease, 30 s back-off doubling.** 1024 px on the long side and WebP quality 80 keep files small; the
  real run's was 28 KB (a flat test graphic; the spec expects 70 to 120 KB for real photos).
- **Items is still rows of thumbnails** (U4's tiles aren't built), so the cutout doesn't show there yet.
- **The full-screen viewer shows the photo as taken.** The item frame shows the cutout when it's on and done; the Cut
  out · As taken switch there is V4b.
- **The review card's switch is saved after the item,** best effort: if that one write fails the item is still saved
  and Edit can turn it on.
- **The framing API is here already** (`PATCH /photos/{id}` with `cutout_framing`, `taken_framing`) so V4b needs no
  migration.
- **A set list's three-photo mosaic is unchanged** (the spec keeps it as photos).
- **The page checks every 5 s** and keeps the URLs it has for the same files, so nothing reloads while it waits.
- **A done write that fails removes the new file** (review fix 1). In the rare case the write landed but its answer was
  lost, the photo shows as taken until it is cut out again; an orphan file would have stayed for good.

### Where it differs from the plan

- None in scope. Adjust and the As taken switch are V4b, as planned.

### Checks

- DB 476 passed (26 new in `tests/db/test_cutouts.py`; the bucket test now expects WebP too), backend 925 passed and 14
  skipped (47 new in `backend/tests/test_cutouts.py`), frontend 593 (19 in `lib/cutouts.test.js`; the U3 Tile and
  binding tests updated for the cutout layers); `npm run build` passes.
- **Real model run** on `frontend/src/lib/fixtures/plain-box.jpg` (1200 × 1500): model load 7.6 s, the cutout 30.0 s on
  this laptop's CPU, out 746 × 1024 RGBA WebP, 28 KB; a clean edge round the box. Free, no OpenAI.
- **Browser walk**, local Supabase, the fake intake worker and `app.cutouts --fake --once`, at 1920 px and 390 px (the
  page in a 390 px frame): the add form's switches (first on, second off), save, "Cutting out 1 of 2 · about 1 min
  left" with dots, "Waiting for the cutout worker" after two minutes, the worker's run, the cross-fade (0.25 s), the
  thumbnails, Edit's switches (one off: the thumbnail goes back to the photo as taken), a failed photo with Try again,
  the review card's switch (on) and confirm queueing it, the collection's tiles and its 2×2 cover.
- **Found in the walk and fixed:** after Try again on a photo with an older cutout, the page kept the old signed URL,
  whose file the new run had removed, so the frame faded to nothing. `mergePhotos` now keeps a URL only for the same
  file. Tested (`a cutout made again takes the fresh URL`).
- Paid runs: none. $0.
- Failures that are not this session's: `giversReview.test.js` and `uCheck.test.js` look for `\n` in two `.vue` files
  and fail on a CRLF checkout (`core.autocrlf=true`) also at main; they pass once the files are LF, as they are in git.
  The counts above are with those two files LF in the working tree (re-written by this session; no content change).

### Review fixes (a fresh high-level review of db8386d; no security holes found)

1. **The worker's done write failing after the upload** left the file orphaned for good. The file is now removed.
   Tested (`a failed done write removes the uploaded file`).
2. **Deleting an item while a photo is being cut out** could leave a cutout written between the read and the delete.
   When any photo is queued or working, the photo rows are deleted first, returning their cutout paths, and a late file
   is removed; a write after that matches no row and the worker removes its own file. Tested (two tests).
3. **"Waiting for the cutout worker" while the worker was busy on other items:** the list now gives
   `cutout_queue_moved_at` (the last move of any of my cutouts) while a photo waits, and the line measures against it.
   The estimate still counts this item's photos only. Tested (backend and frontend).
4. **Confirm switches the cutouts on right after the commit,** before the full price and the job's re-read, so a failure
   there can't drop them. Tested.
5. **The add form's switches** are left unset until touched, so the server's default (on for the photo that ends up
   main) applies; the switch shows that default (`entryCutout`). Removing the first photo or a failed first upload no
   longer leaves the main photo off. Tested.
6. **Another item opened in the same page** no longer cross-fades its old cutout in: ItemPhotos is keyed by the item id,
   and the "nothing has moved" clock resets per item. Tested.
7. **Kept signed URLs** are replaced after 50 minutes (they last an hour), and an older answer arriving after a newer
   ask (a poll after a delete) is dropped by a sequence number. Tested.

Counts after the fixes: DB 476, backend 930 passed and 14 skipped, frontend 597; `npm run build` passes.

### Not checked, and not done

- A real phone; the real model in the walk (one scripted run only); many photos queued on the real model; the cloud
  (the migration is local).
- The shared link's cutouts were tested in the backend tests, not clicked through.
- The fake cutter is rough on a photo the thing fills (it keeps the wrong part); the real model is the one to judge.

### For Ethan to check

1. After the cloud push: install `backend\requirements-cutouts.txt`, run `python -m app.cutouts` beside the app, add a
   thing with two photos: the main photo is cut out within about a minute and the item page cross-fades to it.
2. A review card: Cut out is on under the photo; confirm, and the new thing's tile becomes the cutout.
3. Edit: turn Cut out off on a photo with a cutout, Save: its thumbnail and tile go back to the photo; on again is instant.
4. Stop the worker with photos waiting: after two minutes the item page says "Waiting for the cutout worker".
5. A collection's cover and a shared link: the cutouts on their tint, with room for the names.

### Later

- V4b: the Cut out · As taken switch, Adjust (framing), the grows, slides and the rest of §6.
- Items tiles with cutouts when U4 builds the tiles.

**Model:** Opus. **Hours:** 1.25 (11:42 to 12:53, unattended build, review and fixes; no pauses) (from session timestamps, pauses over 15 minutes removed). **OpenAI spend:** $0.
