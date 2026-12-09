## Plan G1: several givers and groups that give (done)

A Plan session, no app code. Branch `g1-givers-and-groups-plan` from main (made in its own worktree, since the main
folder held another session's uncommitted log edits). Migration: none. Intake prompt: unchanged.

### What was done

- Read Continuity read-only: its groups (`people_groups`, `people_group_members`, `groups.py`) and NAMES_PLAN
  sections 1 to 3. Continuity has two patterns: a group as a shortcut that saves only its people ("changing a group
  never rewrites the past"), and a group as the owner itself (`owner_group_id`, shown by the group's name). G1 uses
  both: a gift shows the group's name, and keeps who was in it.
- **Mockups** on a design canvas ("G1: givers and groups", five phone boards in Ledger light): the item page with
  several givers and per-person thank-yous, the From picker with groups and people, a group's page, a member's page,
  and changing who is in a group.
- **Asked Ethan four questions** and wrote the [plan](../docs/G1_PLAN.md): the data model, functions, screens, tests,
  estimate and fit. Added G1 as the fourth part of [batch run C2](../docs/BATCH_C2_PLAN.md), took the From picker out
  of CK2, recorded the look in VISUAL_DIRECTION (marked G1, 2026-12-04), and added G1 to DESIGN.md's build plan.

### Ethan's answers (2026-12-04)

1. Thank-yous for a group gift: **one per member**, not one for the group.
2. A member's page: **its own section**, "With Aunts and Uncles · N", after their own gifts.
3. Membership changes: **keep each gift as it was**, editable per gift.
4. When: **right after C2**, before D1's import.

### Also answered: batch run C2's two open questions

Recorded in [BATCH_C2_PLAN.md](../docs/BATCH_C2_PLAN.md) as CK1 items 8 and 9 (CK1 now ~1.5 agent h): **only sets on
my Sets tab count, everywhere** (a collection's Sets count too), and **"Remove from this collection"** on the item
page's In collections (also added to VISUAL_DIRECTION, part 8 of the item page).

### Decided here (tell me if you want it the other way)

- **One table for givers and thank-yous** (`item_givers`, a row per person, with the group it came with): answers 1
  and 3 together need no separate snapshot table.
- **`items.giver_id`, `thank_you_sent` and `thank_you_sent_on` move into `item_givers` and are dropped**, instead of
  being kept beside it, so there is one place to read givers from.
- **Whether a gift wants thank-yous stays one choice per item** (CK2's `thank_you_needed`), not per person.
- **Deleting a group keeps its gifts**, as gifts from each person who was in it. **An empty group stays** (its past
  gifts still carry its name) but can't be picked until it has someone.
- **A person picked alone and also in a picked group** is one giver, with the group.
- **No merging groups in G1**, and no group inside a group.
- **The boards are recorded in VISUAL_DIRECTION** from your answers; your yes to the commit approves them.

### Checks

- No code changed, so no tests, browser walk or review. Paid runs: none.
- The plan was checked against today's schema: `items.giver_id` and its readers (`people_summaries`,
  `grouping_things`, `occasion_things`, `person_things`, `merge_people`, `items.py`, `groupings.js`, `item.js`, the
  demo manifest).

### Not checked, and not done

- CK2 isn't built yet, so G1's steps on its columns and functions follow CK2's plan, not its code.
- The canvas is private to Ethan; its boards are described in the spec, not linked from this public repo.

### For Ethan to check

1. The five boards on the canvas, against the spec text marked G1.
2. The decided-here list above.

**Model:** Opus. **Hours:** 0.5: 18:37 to 19:00 MST on 2026-12-04 (reading, mockups, questions, plan). **OpenAI
spend:** $0.
