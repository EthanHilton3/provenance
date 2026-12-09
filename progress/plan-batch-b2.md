## Plan: batch B's questions answered, batch run B2 planned (2026-12-03)

**Session:** Plan, after batch run B (branch `plan-batch-b2`, on `t4-sheets`). **Hours:** 2.0: 16:15 to about 18:15 MST on 2026-12-03, no pause over 15 minutes, rounded up (measured from the session's timestamps; Ethan corrects as needed).

**Hours, adjusted 2026-12-09:** 0.75 in the log (was 2.0). The transcript shows a 54-minute gap (16:22 to 17:16, the iPhone cable for D1's photos), so 66 minutes were measured, not two hours; 50 of them overlap D1's photo transfer and sorting and are split with that row. See [the overlap audit](log-overlap-audit.md).

### What was done

- Answered batch B's twelve questions with Ethan, using a private comparison canvas ("Provenance: batch B look
  questions": the sheet header, the Edit panel, thumbnail sizes, the tag and gift icons, faint text on `raised`, and the
  front page in three takes).
- Recorded the decisions: [VISUAL_DIRECTION.md](../docs/VISUAL_DIRECTION.md) §1 "Changed 2026-12-03, after batch B" and
  the sections they change (§2.1 faint, §4 icons, §5.1 sheets, §5.2 the Edit panel, §7 Items, the item page, and the new
  "The front door"); [00-SYNTHESIS](../docs/sister-app/00-SYNTHESIS.md#decided-2026-12-03-after-batch-b) and its schedule,
  re-planned to finish by Mon Dec 7; PROGRESS.md.
- Wrote [BATCH_B2_PLAN.md](../docs/BATCH_B2_PLAN.md): F7, T5, P2, R1, U6.
- On Ethan's yes: pushed P1's and F5's migrations to the cloud (dry run first; the same two), pushed the six batch B
  branches and opened PRs #25 to #30, stacked.

### Decided here (tell me if you want it the other way)

- **Part names:** F7 (box-set films, an S13-style fix), T5 (look picks), P2 (photos), R1 (releases), and U6 keeps its
  plan ID. "Batch run C" keeps its planned meaning (S14, Already own it?, S15), so this one is B2.
- **A set's films come from `bundle_contents`**, which the model already returns: no prompt change, no eval, no spend.
- **Barcodes read off photos still send the photos to the model** (the card's other fields come from it), so a photo
  counts toward the 200 and a lookup toward the 20.
- **Full price is filled once per release** and kept after, like a release's films.
- **The faint values** are the smallest change that passes 4.5 : 1 on `raised` (light `#5E645C`, dark `#9795A1`).
- **Q10:** the Items list was already 58 px after T4 (the question was written against T3); no change.

Ethan's review of batch B's report (15:24 to 16:15) is on T4's row, as K says (T4 now 1.25).
