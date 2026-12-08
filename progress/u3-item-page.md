## U3: the one item page, with a photo's stored turn (built, waits for review and Ethan's check)

Branch `u3-item-page`, from `u2-add-review` at ac96768. Builds [BATCH_U_PLAN.md](../docs/BATCH_U_PLAN.md) "U3: the one item page" to VISUAL_DIRECTION "The item page [9], one for every list".
Migration: `supabase/migrations/20261207100000_photo_turn.sql` (local only, waits for a dry run and Ethan's yes). Intake prompt: unchanged.
Commit: pending (the lead commits).

### What was built

- **The stored turn** (migration): `photos.turn smallint not null default 0`, checked to 0, 90, 180 or 270. The storage file is never rewritten. No RLS change: the owner-only `photos_owner` policy already covers the column. Two security-invoker functions: `photo_turns(paths)` (only the turned ones, only mine) and `make_main_photo(id)` (locks the item's photos, renumbers in one statement, PT404 for a photo that isn't mine, is loose or is gone). Revoked from public and anon.
- **Backend:** `PATCH /photos/{id}` `{turn}` (as the user, through RLS; 404 when gone) and `POST /photos/{id}/main`. Every photo address carries its turn: item photos, intake jobs, the collection top list's mosaics, a collection's things and "everything inside", sets' tabs and pieces, occasions and people, and the shared link. The worker turns a photo (`images.turned_jpeg`, Pillow) before the AI reads it.
- **Drawing a turn** (`lib/turn.js`, pure and unit-tested): the image is laid out the other way round in a size container (`.turn-box`, `100cqh` by `100cqw`), then rotated, so `object-fit` covers or contains exactly as an unturned one. Tile (single photo and mosaic), Thumb, the frame, the viewer and the Edit sheet all use it; every list passes the turn.
- **The item page** (`views/ItemDetailView.vue`, `components/item/ItemPhotos.vue`): back row (‹ Items, Edit, More ⋯ with Delete); frame 3b to the recipe (280 / 470 px, blurred copy, field wash, contained 84% by 88% with a drop shadow, "Main photo · 1 of 3"); Turn and Full screen as round buttons; 58 px thumbnails ringed in accent, the dashed add slot, Make main; title in Fraunces 24 / 36 with "category · format"; details in two columns (fields, From, the thank-you switch, prices, the saving line in `good`, notes); the thank-yous card, in-box contents, In sets and In collections. Laptop: two columns, 420 px on the left (sticky).
- **Full screen** (`components/item/PhotoViewer.vue`): black, contained, "2 of 5", Turn, close; arrows and Escape; swipe sideways, pull down to close, pinch, double tap and ctrl-wheel zoom (clamped, panning kept inside); focus moves in, Tab is trapped, focus returns; body scroll locked; reduced motion respected. Rules in `lib/itemPage.js`.
- **Edit** (`components/item/EditItemSheet.vue`): the pull-up Sheet (a 480 px right panel on a laptop, the page dimmed and blurred) with the photos (Main, Turn, Delete), the add form, the 409 ConflictPanel inside it, Cancel and Save. Closing with changes asks first ("Discard your changes?", starts on Keep editing). Condition is now chips (in ItemForm, so the add form and review card get them too).
- **Delete** in More: a danger ConfirmSheet starting on Cancel, "The item and its N photos will be gone for good."

### Decided here (tell me if you want it the other way)

- **The turn lives on the photo, not the item,** and is saved as its own small write, last one wins. It is an absolute value, so two tabs can't build up a wrong turn, and a photo change doesn't bump the item's version (no 409 from turning a photo).
- **One lookup, `photo_turns`, instead of re-creating six SQL functions that return photo paths.** It is called after signing and fails soft (a failure means unturned, never a broken page).
- **No new RLS and no definer function:** the owner policy already says exactly who may set a turn.
- **In Edit, turns and Main are held in the sheet and saved after the item saves;** if a photo save fails they stay in the sheet to try again. On the page, Make main saves at once (atomic `make_main_photo`).
- **The view's turn is the page's running count**, shared by the frame and full screen, and reset on leaving the page or after a photo save. It never turns tiles or thumbnails.
- **Deleting one photo moved into Edit** (at once, with a confirm). More holds only Delete.
- **Copies made by confirm** (a group photo's other items) start unturned. **The shared link shows the turn.**
- **A non-main photo's tag reads "Photo 2 of 3".** The item route is now wide.

### Where it differs from the plan

- None in scope. Condition chips reach the add form and review card too, because ItemForm is shared.

### Checks

- DB 433 passed (12 new in `tests/db/test_photo_turn.py`), backend 856 passed and 15 skipped (27 new in `test_photo_turn.py`, plus set, set page and collection tests), frontend 558 pass (16 new in `lib/itemPage.test.js`); `npm run build` passes.
- Browser walk: local Supabase, backend 8002, vite 5175, laptop width (dark) and 390 px iframes in dark and light. Covered: Turn in view and forgotten on leaving; full screen with arrows and Escape, focus back; swipe and pull-down by pointer events; Make main; Edit turning the main photo for good, with Items' tile, the collection tile, the Collections mosaic, the set tile and the thumbnail all following; closing with a change asks first; a 409 from a second tab inside the sheet, then "Save my changes on top"; Delete starting on Cancel, then deleting.
- The walk found and fixed, each with a test: (1) **the page was blank**: the immediate `props.id` watch ran before the view state was declared; moved to the end of setup. (2) **Turned photos were squashed in 4:5 tiles**: the base `img { max-width: 100% }` capped a sideways photo; `turnStyle` now lifts the cap. (3) **Focus was lost after Make main** (the button hides itself); it now goes to the new main photo's thumbnail.
- Paid runs: none. Failures that are not this session's: none.

### Review: pending (the batch lead runs it)

### Not checked, and not done

- A real phone (touch pinch, double tap, swipe by hand), the real worker and model reading a turned photo, the cloud, and the migration on the cloud.
- Not walked: adding photos from the page's add slot, deleting a photo inside Edit, a photo that vanished during a save (404), reduced motion, the Tab trap by hand (these have unit or source tests).
- Spec differences left: in Edit at 390 px the photos sit two to a row (each 88 px photo has three 44 px buttons under it); full screen's next button overlaps the photo on a phone.

### For Ethan to check

1. After the dry run and your yes, push the migration, then turn a sideways photo in Edit and save: every tile and thumbnail shows it upright, and the photo in storage is unchanged.
2. On your phone, open an item: tap Turn (the page only), leave and come back (it's forgotten), open full screen and swipe, pinch, double tap and pull down.
3. Make another photo main from the page: Items and the collection tiles show it.
4. Edit an item in two tabs and save both: the second shows "This item changed since you opened it" inside the sheet.
5. More ⋯, Delete: the sheet starts on Cancel and says how many photos go with it.

### Later

- Fit Edit's photos three to a row on a phone (smaller buttons or a menu per photo).

**Model:** Opus. **OpenAI spend:** $0.
