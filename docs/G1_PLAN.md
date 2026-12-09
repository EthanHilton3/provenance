# G1: several givers, and groups that give

Written 2026-12-04 in a Plan session, after Ethan answered four questions with mockups in front of him (the "G1:
givers and groups" design canvas, boards 1 to 5; private to Ethan, described here and in
[VISUAL_DIRECTION.md](VISUAL_DIRECTION.md), changes marked "G1, 2026-12-04"). [Record](../progress/plan-g1.md).

**Why:** D1's photo review found gifts that two households put money toward, and the app can hold only one giver
(`items.giver_id`). Ethan wants several givers on one item, each with their own thank-you, and named groups of people,
as in Continuity ("Aunts and Uncles"), that can be the giver and show by the group's name.

**Where it goes:** a fourth part of batch run C2, after CK3, branch `g1-givers` stacked on `c-check-views`, before D1's
local import (Ethan, 2026-12-04). Builder Opus high, reviewer Opus `/code-review high` (a migration, locks, RLS, and
intake confirm). About **4.5 agent hours**; cap $0, fakes only.

## Decided with Ethan (2026-12-04)

1. **Thank-yous: one per person.** Every giver of an item has their own thank-you row. A group gives as its people: a
   gift from Aunts and Uncles is one row for each person who was in it, each marked sent on its own (board 1, 3).
2. **A member's page: their own section.** Aunt Sue's page shows "From Aunt Sue" first, then a foldable "With Aunts
   and Uncles · N" for the group's gifts she was part of; the lede reads "1 thing from her · 4 with a group". Her
   thank-you rows for those gifts show on her page and on the group's (board 4).
3. **Membership changes keep each gift as it was.** A gift remembers who was in the group when it was saved. Adding
   or taking someone out of a group changes its gifts from then on, never the ones before. On one gift, Edit has "Who
   was in it for this gift" to untick someone (board 5). Renaming a group renames it everywhere.
4. **Timing:** right after C2, before D1's import, so the import can bring in several givers and groups. CK2 leaves
   out the single-giver "From" picker (C2's question 3): G1 builds the picker, for several givers and groups.

## Data model

One idea carries all three answers: **an item's givers are rows of people, and a row may say which group it came
with.** A group gift writes one row per member at the time; those rows are both the record of who was in it and each
person's thank-you. Changing the group later never touches them.

New tables, all private (owner-only RLS, `(select auth.uid())`, same-owner composite keys as `(owner_id, id)`, like
`people` and `items`):

| Table | Columns | Rules |
|---|---|---|
| `people_groups` | id, owner_id, name, created_at | name 1 to 60 characters, trimmed; unique per owner ignoring case; `unique (owner_id, id)` |
| `people_group_members` | owner_id, group_id, person_id, position | primary key (group_id, person_id); position 0 to 29, unique per group; both keys same-owner, cascade |
| `item_givers` | owner_id, item_id, person_id, via_group_id, position, thank_you_sent, thank_you_sent_on, created_at | primary key (item_id, person_id); item and person same-owner, cascade; `via_group_id` same-owner, **on delete set null**; `thank_you_sent_on` only with `thank_you_sent`; indexes (owner_id, person_id) and (owner_id, via_group_id) |

Moved and dropped, in the same migration: every `items.giver_id` becomes an `item_givers` row carrying
`items.thank_you_sent` and CK2's `items.thank_you_sent_on`; then those three columns and `items_giver_idx` go.
`items.thank_you_needed` (CK2) stays on the item: whether a gift wants thank-yous is one choice per item, and to send
means that choice is on and the person's row is not sent. The functions that read `giver_id` are replaced first
(`people_summaries`, `grouping_things`, `occasion_things`, `person_things`, `merge_people`, and CK2's rule and its
several-at-once function). The cloud has none of S14b, CK2 or G1 yet, so its data moves the same way when the dry run
and Ethan's yes come.

**Functions** (security invoker, pinned `search_path`; every write takes the owner's advisory lock first and then
rows in id order, the S14b order, so it can't deadlock with a merge):

- `save_group(group, name, member ids)`: makes or changes a group, 1 to 30 people, in one transaction. Never touches
  `item_givers`.
- `set_item_givers(item, version, givers)`: `givers` is a list of `{person}` or `{group, people?}`; a group with no
  `people` takes its members now. Replaces the item's rows, keeps the thank-you state of a person who stays, bumps
  the item's version, and refuses a stale version (409, as an item save does). A person picked alone and also inside
  a picked group is one row, with the group.
- `mark_thank_yous(rows, sent, on)`: CK2's several-at-once, keyed by (item, person) with each item's version; a
  conflict on any saves none and says which.
- `merge_people(keep, merged)`: the merged person's rows move to the kept one; where both gave the same item, one row
  stays, sent if either was (the earlier date). Group memberships merge the same way.
- `delete_group(group)`: its gifts stay, as gifts from each person who was in it (the rows lose `via_group_id`).
- Reads: `people_summaries()` (things from them, things with a group, thank-yous to send), `group_summaries()`
  (people, things, thank-yous to send), `group_things(group)`, and `person_things(person)` and `occasion_things()`
  returning each thing's givers as `[{person, name, group, group_name, sent, sent_on}]`. For Items grouped by Person,
  one row per thing and heading: a group gift once under the group's name, each lone giver once under theirs.

Givers are private. The shared link, shared releases and every catalog function never read these tables.

## What to build

Spec: [VISUAL_DIRECTION.md](VISUAL_DIRECTION.md) §7 "Items [7, 8]" and "The item page [9]" part 6 (G1 changes), and
§4 (the group icon).

1. **Migration** as above, with DB tests.
2. **Backend:** `/groups` (list, make, change name and members, delete, with the counts the confirm needs), the item's
   `givers` on read (in order, a group's people under it) and on save through `set_item_givers`, the thank-you routes
   on (item, person), `people` and groupings updated, and **intake confirm** taking `givers` from the review card.
   The demo manifest gains `groups: [{key, name, members}]` and `givers: [keys]` on an item (a group key gives its
   members; `{group, people}` for some of them); `giver` still works as one key.
3. **Frontend:**
   - **From picker** (board 2), on the add form, Edit and the review card: chosen givers as chips, "Find or add a
     person or group", Groups (with who is in each) then People, ticks, New person and New group…; "Pick as many as
     gave it. Each gets their own thank-you."
   - **The item page** (board 1): From as chips, a group by its name with the group icon (opens its page); the
     thank-yous card with one row per person, a group's people folded under "Aunts and Uncles · 4 of 6 sent", Mark
     sent and Undo through CK2's Sent on sheet. In Edit, under a group: "Who was in it for this gift" (board 5).
   - **A group's page** `/groups/<id>` (board 3): eyebrow Group, the name, "6 people · 4 things from the group", the
     members as chips and "Change who's in it", the thank-yous section as CK2 (a row per person and thing, Select),
     then the things as tiles. More: Rename, Delete (says its gifts stay, from each person).
   - **Who's in it** sheet (board 5): take out, add someone, and "The 4 gifts so far stay as they were".
   - **A person's page** (board 4): "In Aunts and Uncles" links, "From Aunt Sue", then "With <group> · N" per group,
     folded like §6.3.
   - **Items by Person:** a group is a heading of its own (with the group icon); a thing shows under every heading it
     belongs to.
4. **Tests:** DB (RLS on all three tables and another owner's people, groups and items refused; the data move from
   `giver_id`; a group gift's rows; a member change leaving past rows alone; delete group; merge people with a shared
   item; a stale version refused; several-at-once with one conflict); backend (the routes, confirm with givers, the
   manifest); frontend (the picker, the folded group rows, a thing under two headings, the person page's sections).

## Estimate and fit

| Piece | Agent h |
|---|---|
| Migration, functions, DB tests | 1.25 |
| Backend, confirm, import manifest | 0.75 |
| Frontend (picker in three places, item page, group page, Who's in it, person page, Items by Person) | 1.75 |
| Review and fixes | 0.75 |
| **G1** | **4.5** |

Plus about 0.5 h of Ethan's check. **It fits before Dec 10** if it runs with C2 unattended (about 9 agent hours for the
four parts) and U1 and U3 move into the Dec 8 to 10 buffer, as the cut order already allows. S14 to S19 are untouched.
Its migration joins C's and C2's in one cloud dry run before S16.

## Not in G1

Merging two groups; a group inside a group; groups as a "Who" shortcut that saves only the people (Continuity's
picker); joint ownership of an item; dates on membership.

## Risks

- **Dropping `items.giver_id`** touches every reader of it; the builder greps for `giver` in SQL, backend, frontend
  and scripts before the drop. A missed reader is a test failure, not data loss (the rows are moved first).
- **Items by Person with a thing under several headings** changes `groupings.js`, which assumed one key per thing.
- **CK2 then G1 rewrite the same thank-you code.** CK2 keeps its rule in one SQL function so G1 changes it once.
