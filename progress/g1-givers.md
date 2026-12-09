## G1: several givers, and groups that give (built and reviewed, waits for Ethan's check)

Branch `g1-givers`, stacked on `c-check-views` (CK3, batch run C2 part 3). Builds [docs/G1_PLAN.md](../docs/G1_PLAN.md)
as batch run C2's fourth part, to VISUAL_DIRECTION §7 "Items" (G1), "The item page" part 6 (changed 2026-12-04) and §4
(the group icon). Migrations: `20261204220000_givers_and_groups.sql`, then the review's
`20261204223000_givers_review.sql` and `20261204224000_auth_delete_triggers.sql` (all local only). Intake prompt: unchanged.
Commit: see the batch report. No PR (the lead opens them).

### What was built

- **The data:** `people_groups` (a name, 1 to 60, unique per owner in any case), `people_group_members` (up to 30, in
  order) and `item_givers` (one row per item and person: `via_group_id`, `position`, and that person's own
  `thank_you_sent` and `thank_you_sent_on`, with CK2's date trigger moved onto it). Owner-only RLS on all three
  (`(select auth.uid())`), same-owner composite keys, anon refused. Every `items.giver_id` became a row, carrying its sent
  tick and date (an undated pre-CK2 tick stays undated), then `items.giver_id`, `thank_you_sent`, `thank_you_sent_on`,
  their check, trigger and `items_giver_idx` were dropped.
- **The rule:** `needs_thank_you(needed, occasion's switch, sent)` per (item, person): the item's own choice, else the
  occasion's switch, and that person's row not sent.
- **Writes (security invoker, pinned search_path; the owner's people lock first, then rows in id order):**
  `save_group(p_group_id, p_name, p_members) → {id, name, members}` (make, rename, change who's in it; past gifts never
  change), `delete_group(p_group_id) → integer` (its gifts, kept as gifts from each person), `set_item_givers(p_item_id,
  p_version, p_givers) → {id, version, givers}` (replaces them all; a group pick gives its members now or the `people`
  named; a stale version is PT409; each kept person keeps their thank-you; bumps the version),
  `mark_thank_yous(p_rows, p_sent, p_on) → [{item, person, version, sent, sent_on}]` (rows `{item, person, version}`, all
  or none, each item's version bumped once), `merge_people` (moves rows and places in groups, folding a shared gift:
  sent if either was), and `confirm_intake_job` taking a card's `givers` (through `set_item_givers`, same transaction).
- **Reads:** `givers_of(item)` ([{person, name, group, group_name, sent, sent_on, to_send}] in order),
  `people_summaries()` (now `things`, `from_them`, `with_group`, `thanks_to_send`), `group_summaries()`, and
  `grouping_things(occasion, person, group)` behind `occasion_things`, `person_things` and `group_things`, each thing with
  its `givers` and `needs_thank_you` (whether it wants thank-yous at all). No shared function reads the three tables
  (a DB test lists every function that does).
- **Backend:** `/api/groups` (list, make, `PATCH` name and/or members, delete answering `{things}`), `GET /api/groups/{id}`
  (the group and its things); items take `givers` on create and update and read them on `GET` (`backend/app/givers.py`);
  `POST /api/thank-yous` takes `rows: [{item, person, version}]`; people's page adds `groups`; intake confirm takes a
  card's `givers`. The demo manifest gains `groups: [{key, name, members}]` and `givers: [key | {group, people}]` on an
  item (`giver` still one key); the planner and importer make groups after people and mark every giver sent for
  `thank_you_sent`.
- **Frontend:** the From picker (`FromPicker.vue`, `PeopleTicks.vue`) on the add form, Edit (with "Who was in it for this
  gift" under a picked group) and the review card; the item page's From chips and Thank-yous card (a row per person,
  a group's people folded under "‹group› · N of M sent", Mark sent and Undo through CK2's sheet); a group's page and Who's
  in it (`GroupingView.vue` kind `group`, route `/groups/:id`); a person's page with "In ‹group›", "From ‹name›" and
  foldable "With ‹group› · N"; per-person thank-you rows on every page; Items by Person with a group heading (group
  icon) and a thing under every heading. Rules in `lib/givers.js`, the store in `lib/groups.js`.

### Decided here (tell me if you want it the other way)

- **Items by Person reads each thing's givers from the list call** (`givers:item_givers(person_id,via_group_id,position)`)
  and works out the headings in the browser, rather than a new SQL function. One call, as before.
- **A save with givers is one call, all or nothing** (since the review): `save_item(item, version, values, givers)` saves
  the item's own columns and its givers in one transaction, for Add and Edit. If the givers can't be saved (someone
  deleted or merged meanwhile, a group emptied) nothing is saved and the page keeps its version, so the retry goes
  through. (The build first used two calls, the fields then the givers; the record said "a stale page saves neither",
  true of a stale version but not of a refused giver, which left the fields saved and the retry a 409.) A save without
  givers is the plain update, as before.
- **A mark, a giver change, a merge, and deleting a group or a person bump the thing's version** (another tab editing it
  sees the change). The review added the deletes: a deleted group's gifts change from "via the group" to each person.
- **`save_group` with no name or no members leaves that part as it is,** so Rename and Who's in it are separate calls.
- **A group pick's `people` are its members now, or people this gift already had with that group** (Edit shows the ones
  who have left, so a gift can keep who was in it); anyone else is refused (the review; it took any of my people).
- **A group with no one in it can't be picked** (greyed, "No one yet"); `set_item_givers` refuses it as `empty-group`.
- **A person's lede says "1 thing from them · 2 with a group"** (the board said "from her"; the app doesn't know).
- **Delete a person now says** "they just won't be one of the givers. They leave any group they are in."
- **The demo manifest's `thank_you_sent` marks every giver of that thing sent,** dated the import day.
- **The many-items review grid** has no From picker; the one-item review card, Add and Edit do (the plan named those).
- **The sample manifest** is unchanged (its one-giver items still work).

### Where it differs from the plan

- Nothing left out. The plan's "with the counts the confirm needs" is `group_summaries().things`, which Delete reads.
- `people_summaries()` keeps `things` (every gift they are a giver of) beside the new `from_them` and `with_group`.
- Text that disagreed and was fixed here: DEMO.md's CK2 and R1 demos (they set a giver with `giver_id`), DESIGN.md's ERD
  and "Thank-yous left" query.

### Checks

- DB 409 passed (29 new in `tests/db/test_givers.py`: RLS on all three tables and anon refused, another owner's person,
  group and item refused, the data move from `giver_id` (run against old-shape rows), a group gift's rows and a lone
  person also in it, a member change leaving past rows, rename, delete group, merge with a shared gift and places in
  groups, a stale version, a held people lock, confirm with givers and with another owner's person, summaries and page
  rows, only private functions read the tables; `test_thank_yous.py` rewritten per person, with several-at-once and one
  conflict). The data move was also run for real with `npx supabase migration up` on seeded old-shape data before the
  reset.
- Backend 822 passed, 15 skipped (new `tests/test_givers.py`: the group routes, items' givers on read and save,
  a stale save, thank-yous on (item, person), confirm with givers; 4 new manifest tests).
- Frontend 473 passed (21 new in `src/lib/givers.test.js`: the picker's picks and ticks, Who was in it, the folded group
  rows, a thing under two headings, the person page's sections, the group's words, the screens' wiring;
  `groupings.test.js` and `fullPrice.test.js` follow the per-person rows); `npm run build` passes (check_colors ok).
- Browser walk (Claude in Chrome, local Supabase, fakes only, external catalogs pointed at a dead local port; a
  throwaway user seeded through the API with Trigun Deluxe 1 and Trigun Maximum Deluxe 1 to 5 as one set, The Hobbit in
  Books, a wedding, five made-up people, "Aunts and Uncles", a gift from the group, one from two people, one from a lone
  person, one from part of the group with a lone person): Items by Person (group heading with its icon, a thing under
  two headings); the item page's From chips and the group fold; Mark sent with the sheet, then Undo's words; Edit's
  From picker and "Who was in it for this gift" (ticked Aunt May in: "1 of 3 sent", Uncle Bob's kept); the group's page,
  Who's in it (took Aunt May out, added Cousin Al: past gifts still list her), Select and Mark 2 sent; a person's page
  (In the group, From, With the group folding with its peek); Add with New group… and New person from the search, saved
  with both as chips; turned "Needs a thank-you" on (the rows appeared); deleted a group (the gift lists each person).
  1280 px, and 390 px (frames) in dark and light (light by switching the dark rules off in the frames). Fixed from the
  walk: the item page's Thank-yous heading sat on the baseline (the page's `h2` rule); now centred.
- After the review: DB 421 passed (10 in `test_givers_review.py`, 2 in `test_user_delete.py`), backend 828 passed,
  15 skipped, frontend 478 passed (5 in `src/lib/giversReview.test.js`), `npm run build` passes. Re-walked locally: Items
  by Person's count, Edit with a refused giver then the retry, and a 409 with changed givers.
- Paid runs: none. $0.
- Failures that are not this session's: deleting a local user through the auth admin API failed ("permission denied for
  table collections" for `supabase_auth_admin`). A bug from S14a, fixed here: see "Also fixed" below.

### Review (`/code-review` high): 11 findings, 11 fixed

Three important, six nits, two from earlier sessions. SQL in `20261204223000_givers_review.sql` (the G1 migration is not
edited); DB tests in `tests/db/test_givers_review.py`, each failing before its fix.

1. **Important: Edit saved the fields, then the givers, in two calls.** A refused giver (deleted elsewhere) left the
   fields saved and the page on the old version, so the retry was a 409 against your own change. Now `save_item()`
   saves both in one transaction, for Add too (which had inserted, then deleted on failure). Tests: DB (an edit with a
   gone person saves nothing and the retry on the same version saves both; a new item with a gone group isn't made;
   version and column checks), backend (one call; a refusal has no `saved` and says why), frontend (the retry goes on
   the same version; a refusal reloads the picker's lists and keeps `base`). Walked: deleted a picked person behind the
   page, Save said so and saved nothing; took them out, Save went through.
2. **Important: merging people made up a date.** When only the merged person's thank-you was sent, undated (before
   CK2), the kept row flipped to sent and the date trigger filled today. Now the merged row is re-keyed to the kept
   person instead. DB test: kept row sent, `sent_on` null.
3. **Important: "Show N things" counted a thing once per heading** (Items by Person). Now `countThings()` counts unique
   ids. Unit test; walked: headings summing 14, "Show 12 things".
4. **Nit: a group with no one in it saved no one, silently, and bumped the version.** Now PT422 `empty-group`, in plain
   words from the API, and the picker greys such a group and won't tick it. DB, backend and frontend tests.
5. **Nit: after a 409 the page kept the old givers** (the conflict's row had none). The API's 409 `current` now carries
   `givers`; the conflict panel lists a "From" change; "Save my changes on top" shows their givers when it doesn't send
   its own. Backend and frontend tests; walked (the panel showed "From: Aunts and Uncles → Aunts and Uncles, Cousin
   Al", and the saved page both).
6. **Nit: taking a group chip out in Edit and ticking it again** sent the group as it is now, dropping past members'
   rows and their sent thank-yous. Ticking a group the item had brings back who was in it for this gift. Unit test.
7. **Nit: a group pick's `people` could be any of my people.** Now only its members, or people this gift already had
   with that group (`not-in-group`); someone not mine is still "No such person". DB test.
8. **Nit: deleting a group or a person changed things' givers without a new version.** `delete_group` and a new
   `delete_person()` (the API's person delete uses it) bump those things under the people lock, in id order. DB and
   backend tests.
9. **Nit: Add caught `BaseException` and awaited a cleanup a cancel could kill.** Gone with 1: there is nothing to clean up.
10. **From CK2: marking an already-sent thank-you sent again overwrote its date.** It keeps its date now. DB test.
11. **From S14b: `merge_occasions` moved items in no set order.** It locks them in id order first, as `merge_people`
    does. DB test reads the function (a two-session deadlock test wasn't practical); noted here.

### Also fixed: a bug from S14a

Deleting a user (Supabase's auth service, as `supabase_auth_admin`) failed with "permission denied for table
collections": the cascade fires `collection_items_touch()`, `collections_touch_parents()` and
`collections_touch_after_delete()`, which were security invoker and write to tables that role can't touch. They are
security definer now (search path still empty), and nobody can call them directly (execute revoked from public, anon
and authenticated). Migration `20261204224000_auth_delete_triggers.sql`, its own commit. `tests/db/test_user_delete.py`
seeds a user with one of everything (nested collections with a cover, things in them, a photo, an occasion, people, a
group and its gift with a sent thank-you, a set with pieces) and deletes them as the auth service does; no other
trigger failed. This matters before the cloud push: without it, deleting an account in the cloud fails.

### Not checked, and not done

- A review card confirmed with givers in the browser through the fake worker (the API and DB tests cover confirm with
  givers and with another owner's person); a real phone; the real model; the cloud (the migration is local).
- The many-items review grid has no From picker (above).

### For Ethan to check

1. On a wedding gift, Edit → From: tick "Aunts and Uncles" and one person, Save: From shows both chips; the group opens
   its page.
2. On its page, open the group's thank-you row, Mark sent on one person with another date, then Undo: "‹group› · 1 of N
   sent" and back.
3. Edit again: under the group, untick someone for this gift only; their thank-you row goes, the others keep theirs.
4. On the group's page, Change who's in it: take one out, add one. The old gifts still show who was in it.
5. A person in the group: "In ‹group›", "From ‹name›", "With ‹group› · N" folding.
6. Items, group by Person: the group's own heading, a thing under two headings.
7. Delete a group: its gifts stay, from each person.

### Later

- A From picker on the many-items review grid, if wanted.

**Model:** Opus (builder subagent). **Hours:** 2026-12-04 21:50 to 23:30 (build, review, fixes, the lead's
final test run; unattended agent time, CLAUDE.md K): **1.75 h**, plus Ethan's review of the batch when it is measured. **OpenAI spend:** $0.
