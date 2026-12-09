## CK2: thank-yous, opt-in per occasion, dated, several at once (built and reviewed, waits for Ethan's check)

Branch `c-check-thanks`, stacked on `c-check-fixes` (CK1) at 0a4b954. Builds [BATCH_C2_PLAN.md](../docs/BATCH_C2_PLAN.md)
"CK2: thank-yous", items 1 to 4, to [VISUAL_DIRECTION.md](../docs/VISUAL_DIRECTION.md) §7 "Items" (changed 2026-12-04)
and §7 "The item page" part 6 (the G1-marked parts left to G1).
Migration: `20261204200000_thank_yous.sql` (local only). Intake prompt: unchanged.
Commit: see the batch report. PR: none yet (batch run).

### What was built

- **The rule, in one place:** `needs_thank_you(p_giver_id uuid, p_needed boolean, p_occasion_thank_yous boolean)`
  returns whether a thing needs a thank-you: it has a giver and its own choice, else its occasion's switch, is on.
  `people_summaries()` (its `thanks_to_send` count) and the page rows (`grouping_things()`, `occasion_things()`,
  `person_things()`) all call it. G1 replaces it once when the giver and the sent state move to one row per giver.
- **Occasions:** the kinds `graduation` and `shower`; `occasions.thank_yous`, "Thank-yous for this occasion", filled by
  a trigger when an insert leaves it out (on for weddings, showers and graduations, off for every other kind), existing
  rows set by kind. `PATCH /api/occasions/{id}` takes `thank_yous` as well as `name`; `POST` takes it or leaves it to the
  kind. The new-occasion form (OccasionPicker) gains a **Kind** choice, so the defaults can be reached from the app.
- **Items:** `thank_you_needed` (null follows the occasion; true or false is this thing's own choice) and
  `thank_you_sent_on`, set to today by a trigger when `thank_you_sent` becomes true without a date (a review card's
  confirm, a plain edit) and cleared when it is undone; a check keeps a date only with the tick. Both are on the item
  create and edit bodies (the date at most a day ahead).
- **Several at once:** `mark_thank_yous(p_items jsonb, p_sent boolean, p_on date)` and `POST /api/thank-yous`
  (`{items: [{id, version}], sent, sent_on}`, 1 to 500, each once, ids in the body). One transaction: the owner's
  occasion and people advisory locks (the ones the merges take), the items `for no key update` in id order, each version
  checked; a stale one saves none and the 409 names them ("“Mixer” was changed somewhere else since this page opened,
  so nothing was saved..."); another owner's thing (or one gone) saves none (404). The page's single Mark sent and Undo
  use the same call.
- **The occasion's and the person's page** (`GroupingView.vue`): every thing as tiles, and above them **Thank-yous**
  with the gift icon: the occasion's switch (on an occasion's page, when it is on or any thing there has a giver),
  then, when any thing needs one, two §6.3 foldable groups, **Thank-yous to send · N** (open) and **Sent · N** (folded;
  each row "Sent December 1, 2026 · From …"), each row with Mark sent or Undo. **Select** turns the to-send rows into
  ticks, with "Mark N sent" and "Tick all" in a bar that sticks to the bottom while the list scrolls. Marking or undoing
  opens a `ConfirmSheet` that starts on Cancel (new `start-on-cancel` prop, the plain primary button) with **Sent on**
  (today on the device unless changed); undo says the date is cleared. After a save, a conflict or a switch the page is
  read again; a conflict's message is shown and scrolled to.
- **The item page:** under "From", **Needs a thank-you** with a switch and a line ("As “Our wedding”", "On for this
  one; “Birthday 2025” has thank-yous off"); a flip saves at once through the version check. The Thank-you row shows
  "Sent December 1, 2026" (or "Sent" for one marked before CK2), or "Not sent yet" only while it needs one. `GET
  /api/items/{id}` reads the occasion's switch with its name.

### Decided here (tell me if you want it the other way)

- **A flip on the item page that matches the occasion goes back to following it** (null), rather than storing the
  same value as the item's own choice. So there is no separate "Follow the occasion" button, and an item turned off and
  on again at a wedding follows the wedding again.
- **The occasion's switch shows when it is on or any thing there has a giver,** even when nothing needs a thank-you
  (otherwise a birthday's switch could never be reached). It is never on a person's page: it belongs to the occasion.
- **Sent is a record** (changed in the review, as Ethan asked for sent ones kept as a record): it lists every gift
  whose thank-you was sent, whatever its switch says now, and the section shows when any thing needs one or any was
  sent. Turning a switch off hides only the ones to send; a sent one keeps its date and its Undo, which then says "It
  is no longer marked sent" (it doesn't go back to send, since it no longer needs one).
- **"Sent on" is required by the API** when marking sent (the device's today by default, so the date is the user's
  calendar, not the server's). A date more than a day ahead, or before 1900, is refused. **Server-filled dates are the
  UTC day; the app always sends the device's date.** The database fills one (`current_date`, the UTC day) only when
  `thank_you_sent` turns true without a date: a review card's confirm or an item edit that sends the tick alone. No
  screen does that today; the item create and edit bodies already take `thank_you_sent_on` with the tick, so a later
  screen sends the device's date (review finding 4; nothing more built).
- **Select is for marking sent only;** Undo is one at a time (the plan names several at once for marking).
- **A Kind choice on the new-occasion form** (Other by default): without it no occasion made in the app could be a
  wedding, shower or graduation, so the defaults would never apply. The plan named only the migration's kinds.
- **The mark takes both of the owner's merge locks** (occasions, then people), so a merge and a mark run one after the
  other instead of deadlocking; tested with a held "merge" that changes the things in the other order.
- **Undated thank-yous from before CK2 stay undated** (shown as "Sent"); no date is made up for them.
- **Thank-yous at an inheritance:** no special case any more; the Inherited kind's switch starts off like every kind but
  the three.

### Where it differs from the plan

- The kind choice on the new-occasion form (above) is extra to the plan.
- Text fixed to the spec in this branch: DEMO.md's S14b steps 3 and 4 and its rough edge on inheritances (they described
  the old tick), DESIGN.md's ERD (occasions' and items' new columns), its CK2 note, "Thank-yous left" and the People
  note. BATCH_C_PLAN's S14b item 5 is left as the record of what S14b was asked to build.

### Checks

- DB 373 passed (new `tests/db/test_thank_yous.py`: kinds and the switch's default by kind; the rule across giver,
  item choice and occasion switch; the pages and the count following a switch flip and an item's choice; the date set,
  kept and cleared, and the check; several marked at once and undone, versions bumped once; a conflict on two of three
  saves none and names them; another owner's thing refused with nothing saved, RLS on plain SQL; bad calls refused; anon
  closed, no owner refused; a mark waiting on a merge's lock ends in a conflict, never a deadlock. Two S14b tests
  updated for the new rule and column).
- Backend 773 passed, 15 skipped before the review (new `tests/test_thank_yous.py`: one call with ids in the body, undo without a date,
  the conflict on one of several and on two in plain words, a thing not mine, bad bodies refused before the database,
  500 at most, a token needed, the switch on and off, the new kinds, an item's own choice and back to following, the
  item page reading the switch, a date ahead refused. Updated: the S14b page rows, the item select, the kinds test now
  reading the newest migration).
- Frontend 433 passed before the review (new or changed: to send and Sent, the switch's showing, row lines with dates, today on the
  device, the sheet's words, the body sent, the item page's choice and its flip, the kinds against the migration, the
  page's template (groups, folds, Sent folded, the switch, Select, the sheet starting on Cancel, one call), the item
  page's switch, ConfirmSheet's `startOnCancel`); `npm run build` passes.
- Browser walk, local stack and fakes only (`EMBEDDINGS_FAKE=true`, no OpenAI key, catalog URLs pointed at dead local
  ports), a throwaway account seeded through the API: Trigun Deluxe 1 and Trigun Maximum Deluxe 1 to 5 as one set, The
  Hobbit in Books (not children's), a wedding and a birthday, four made-up people as givers, one wedding thing with no
  giver. At 1280 px dark: the wedding's page (switch on, "Thank-yous to send · 5", Sent folded with a photo peek, every
  thing as tiles); Mark sent on Quilt with the date changed to December 1 (focus on Cancel, checked); Select, two
  ticks, "Mark 2 sent" after editing one in another tab: nothing saved, "“Stand mixer” was changed somewhere else..."
  (wording then made singular, below); Undo on Quilt (date cleared, checked through the API); the switch off (groups
  gone, switch kept); Stand mixer's page: "As “Our wedding”", turned on, "On for this one; ... off" and "Not sent yet";
  the counts through the API. At 1280 light: Aunt Rose's page (no switch, both things to send with their occasion). At
  390 px (in a frame) light and dark: the wedding's page, Select with two ticked and the bar, the sheet in dark with
  "Sent on" today and focus on Cancel, Mark 2 sent, Sent opened with both dated; the birthday's page (switch off, no
  groups); a birthday gift's page with its switch turned on. No sideways scroll at 390.
- Found and fixed in the walk: the conflict message said "them ... it" for one thing (now "It shows as it is now: try
  again if it still needs it" for one, "They show..." for several; tested); the error sat above the fold after a
  conflict (now scrolled to); the Select bar could scroll away on a long list (now sticks to the bottom); the switch's
  off line read badly (now "Off: a gift here needs one only if you turn it on for that gift").
- **The cloud was reached once, by mistake.** My first backend start for the walk did not export the local values, so
  it read `.env` and pointed at the cloud project. The seed's first call (`GET /api/categories` with a local token) went
  to the cloud's auth, was refused (401), and nothing was read or written. I stopped it and restarted both servers with
  `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`
  from `npx supabase status -o env` (127.0.0.1), as DEMO.md's S10 setup step 2 says; the whole walk ran local.
- Paid runs: none. $0.

### Review (`/code-review` high): 6 findings, 6 fixed

No migration (no SQL changed). DB 373 passed, backend 774 and 15 skipped, frontend 435; `npm run build` passes.

1. **Important:** on the item page, a "Needs a thank-you" flip that met a newer version rebuilt the item from the
   conflict's row, which has no occasion (name or switch): after a merge in another tab the line said "It has no
   occasion" and the next flip saved `true` as the item's own choice instead of following. The conflict now reads the
   item again (`api.getItem`, with its occasion's name and switch), so the line and `nextNeeded()` use the occasion it
   has now. Tested (the view's conflict path).
2. **Sent is a record:** Sent listed only things that still need a thank-you, so turning a switch off hid dated sent
   ones and their Undo. `thanksSent()` now lists every gift marked sent; the section shows when any needs one or any was
   sent; Undo on one that no longer needs one says it is no longer marked sent. Tested (switch off keeps Sent and Undo,
   the undo words). Decided here updated.
3. **A sent date dropped silently:** the item create and edit bodies took `thank_you_sent_on` for a thing not marked
   sent, and the database cleared it without a word. Now a 422: on create without the tick, on an edit whose body sets
   the tick off, and on an edit that sends only the date for a thing not sent (read first; nothing written). Tested.
4. **Server-filled dates are the UTC day:** noted in Decided here; the create and edit bodies already take a client
   date with the tick, and no screen uses the server-filled path. No code.
5. **Merging occasions with different switches:** Merge into… now adds "Its things will follow ‹kept›'s thank-yous:
   on/off, unless one is set on its own page." when the picked occasion's switch differs. Tested.
6. **A real family name in DESIGN.md's People bullet:** replaced with a made-up one. The files this branch touched were
   searched for other family names: none (the GitHub account in PR links is the repo's own).

### Not checked, and not done

- A real phone, the cloud (the migration is local until a dry run and Ethan's yes), the frame U1 brings.
- The new-occasion Kind choice was not clicked in the browser (template and request tested).
- Undo of several at once (not built; see Decided here).
- Real concurrent merges and marks from two browsers (the DB test holds a merge's lock instead).

### For Ethan to check

1. A wedding's page: Mark sent on one gift with yesterday's date: it moves to Sent; open Sent: "Sent ‹yesterday› ·
   From …". The sheet opened on Cancel.
2. Select, tick two, Mark 2 sent: both move in one go. Undo one: it is back to send and its date is gone.
3. A birthday's page: the switch is off and there are no thank-yous; turn it on: its gifts are to send. Turn it off.
4. A birthday gift's page: "Needs a thank-you" off ("As ‹occasion›"); turn it on: the line says it is on for this one,
   and the gift shows on the birthday's page.
5. Add a new occasion from a review card with Kind Graduation: its page starts with thank-yous on.

### Later

- G1: several givers and groups, a thank-you per person, the From picker; it replaces `needs_thank_you()` and
  `mark_thank_yous()`.

**Model:** Opus. **Hours:** 2026-12-04 19:57 to 20:47 (build, review, fixes; unattended agent time, CLAUDE.md K): **1.0 h**.
**OpenAI spend:** $0.
