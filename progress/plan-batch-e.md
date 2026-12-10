## Plan: batch E, from the Dec 9 demo (done; the screens wait for the map session)

No branch of its own yet: written in the working folder after the demo, beside the consistency audit (which switched
it to `plan-consistency-audit`). Plan session: no app code, no migration. Writes `docs/BATCH_E_PLAN.md`.

### What was planned

- **Questions put to Ethan** after the demo, one topic at a time, until each had a spec: faster pictures and every
  item at once, where things are kept (places), a plain view of Items (All), nested Category, sorting by date, a
  timeline, lending, and how people are picked. His answers are the table at the top of the plan.
- **Six parts:** E1 every item at once and thumbnails (no look change); E2 nested Category, All (first, and the
  default), date sorts, a switch to hide Just added; E3 places in the database; E4 places on screen; E5 a When
  timeline; E6 lending. E1 and E3 can be built now; E2, E4, E5 and E6 wait for a Plan session on the app's map.
- **Mockups** (a private Design canvas, four pages, 17 boards, phone width): nested Category, All, the account switch,
  the Place grouping, a place's page, the item page's Kept in, the place picker, the Add sheet's batch place, delete,
  Select, the timeline, the loan card and history, the Lend sheet (typing and picked), the Lent out page, the due-back
  line. Each page has a note of its open choices.
- **Checked against the app:** the boards were rebuilt to today's components (Sheet, ConfirmSheet, Chip at 44 px, the
  giver chip, group-head, ReviewLine, ListTop, GroupingView's Select, `pin`, `swap` and `clock` icons). The plan's
  section "Built from what the app already has" lists them, with the words and the scale rules.
- **The consistency audit's** [E1] to [E6] findings are mapped onto the parts.

### Decided here (tell me if you want it the other way)

- **The From picker becomes the chip field too** (no list of givers until you type), not only the Lend sheet: the
  same long-list problem. A change to G1's look, so it goes into VISUAL_DIRECTION.md with E6's picks.
- **Chart colours:** bought `#13805A`, given `#7B55D6` (dark `#3FAE82`, `#A08CF0`), checked with the dataviz
  validator; Ledger's accent is too grey for a series.
- **Loans keep the thing's home place**; one open loan per thing; returning keeps it as history.
- **The place picker** searches, shows recently used places and browses one level at a time (it listed the whole tree).
- **Split the batch** in two is suggested, not decided: E-a (E1 to E3), then E-b (E4 to E6).

### Not checked, and not done

- The boards are phone width only; laptop is written as rules in the plan. The boards were not rendered after the last
  fixes (heights worked out from the markup). Contrast on the boards was not measured (they use the app's tokens).
- A first independent review of the boards stalled and returned nothing; the check was done in this session instead.
- VISUAL_DIRECTION.md is unchanged: the picks come after the map session.

### For Ethan to check

1. Open the canvas's four pages and answer each page's note.
2. Run the map session (prompt in chat), then E1 and E3 (they don't wait for it).

### Later

Phone reminders for loans; things lent to you (with joint accounts); icons per kind of place; QR box labels; fuller
filter and sort; the timeline's running total, "On this day", heat strip, logged vs got; price tracking (terms first).

**Model:** Opus. **Hours:** 1.5 (Dec 9 16:47 to 17:41 and 18:04 to 18:40 MST, then Dec 10 09:54 to about 10:05 to commit; pauses over 15 minutes removed, from session timestamps, about 94 minutes. Clock time shared with two logged sessions is split evenly, as the log does: 12 minutes with the consistency audit and 8 with the log-overlap audit, so about 84 minutes, rounded up). **OpenAI spend:** $0.
