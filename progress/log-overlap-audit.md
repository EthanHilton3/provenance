## Log audit: clock time counted once (done, waits for Ethan's check)

Branch `log-overlap-fix`, from main at 71c4b44. A data session on the log itself; no app code, no migration.

### What was done

- **Measured every logged row against the clock.** Read the Claude Code transcripts of every Provenance session
  (58 sessions and their subagents, plus the class-repo sessions from Nov 14 to 19), every record's hours line and the
  times of all 72 PRs, and gave each log row its clock windows (MST). Then counted, minute by minute, which rows claim
  the same time.
- **What was counted twice.** About 11.5 h of clock time sat in two rows at once and about 1.35 h in three (for
  example Dec 4, 12:38 to 13:38: S14a, the release-database batch and the purchase-history sessions). The purchase-history
  and demo-photos rows had already cut themselves down, so the log over-counted by about 9 h, almost all on three days:

  | Stretch | Logged | Clock time those rows cover | What overlapped |
  |---|---|---|---|
  | Dec 3 | 19.0 h | 13.3 h | Batch B ran while Ethan photographed the demo items; plan B2 overlapped getting the photos off the phone; V2/V3 ran beside the batch's check and the phone test |
  | Dec 4 | 11.0 h (13.75 with the open RDB PRs) | 8.4 h (8.7) | The purchase-history sessions beside batch C; the release-database batch beside batch C |
  | Dec 9 | 8.0 h | 5.3 h | U-check beside the V4 mockups; V4c beside the V4 check |

- **The changed rows** (hours in PROJECT_LOG; each record has a dated "Hours, adjusted" line under its old one):

  | Row | Was | Now | Why |
  |---|---|---|---|
  | 12/03 Visual direction (V2, V3) | 2.5 | 2.0 | 45 min shared with the phone test, 10 with the batch's check |
  | 12/03 Demo import tooling (D1 part 2) | 1.0 | 0.75 | Its review ran inside V2/V3's time |
  | 12/03 Cloud push and real-phone test | 1.0 | 0.75 | Shared with V2/V3 (this row has no record of its own) |
  | 12/03 P1 | 1.0 | 0.75 | 20 min while Ethan photographed |
  | 12/03 T3 | 0.5 | 0.25 | All of it while Ethan photographed |
  | 12/03 T4 and review | 1.25 | 0.75 | No activity 15:24 to 16:15; Ethan was photographing |
  | 12/03 Plan B2 | 2.0 | 0.75 | A 54-minute gap (16:22 to 17:16); 66 min measured, 50 of them during the photo transfer and sorting |
  | 12/03 F7 | 0.75 | 0.5 | 22 min during the photo sorting |
  | 12/04 Purchase history (D5) | 2.75 | 1.0 | Time when nothing else logged ran is 52 min, not 2.67 h |
  | 12/04 S14a | 1.25 | 0.75 | Ran beside the release-database batch |
  | 12/04 Plan batch C | 0.5 | 0.25 | Shared with the release-database plan and RDB1 |
  | 12/07 U1 | 1.75 | 1.0 | Not an overlap: a stalled reviewer, 16:47 to 17:28, was counted |
  | 12/09 Fixes from the check of batch U | 1.75 | 1.0 | 64 of 90 min beside the V4 mockups |
  | 12/09 Plan V4 mockups | 2.0 | 1.25 | The same 64 min |
  | 12/09 V4 check fixes | 1.0 | 0.75 | 32 min beside V4c |
  | 12/09 V4c | 0.75 | 0.5 | The same 32 min |

  **Total: 71.0 to 62.25.** The header of PROJECT_LOG now says that clock time is counted once.

- **Still to change, on the open release-database PRs (#59 to #62), before they merge:** Plan (release database)
  0.5 stays 0.5, RDB1 0.25 stays, RDB3 0.5 stays, RDB4 0.75 to 0.5, RDB6 0.75 to 0.25 (its 15-minute canvas review on
  Dec 9 falls inside U-check's and V4's time). Merged, they add 2.0 h instead of 2.75, and the total is 64.25. If they
  are closed without merging, the purchase-history row goes back up to 1.75, S14a to 1.25 and plan batch C to 0.5.

### Decided here (tell me if you want it the other way)

- **Shared time is split evenly between the rows that share it,** each row still rounded up to the quarter. The
  purchase-history row keeps the rule its own record set: it gives all shared time to the other rows.
- **Rows that share a little time but are not over the clock are left alone:** the barcode test and S6 (1.75 h logged
  in a 1.8 h stretch), F1 and the coverage list (6 minutes, absorbed by the rounding), and S13's last evening beside the
  sister-app review (15 minutes, and S13 was already logged 49 minutes under what was measured).
- **Rounding stays per row.** Rounding each sitting once instead would take off about 5 h more (Dec 3 alone would be
  13.5 h), but the log's header says the round-up covers work outside the sessions, so it is left as it was.
- **The old hours lines in the records stay,** with the adjusted figure added under them, so the history is readable.

### Not checked, and not done

- The demo photos have no capture times left (metadata is stripped), so when Ethan was photographing on Dec 3 is read
  from his messages in the transcripts (about 4.4 h, against the record's own 4.25 h). That row stays at 3.0.
- Time that was never logged: Ethan's check of batch U on Dec 8 (18:29 to 19:25), with nothing else running. Added to
  U3 on his yes (follow-up PR, U3 1.25 to 2.25, total 64.0 with this record's own row re-measured to 0.75), as rule K says.
- Continuity sessions were also running during about 27 h of the 56 h of Provenance clock time. Only matters if
  Continuity's hours are logged elsewhere for credit.

### For Ethan to check

1. The changed rows in PROJECT_LOG and the total, 62.25.
2. Done: the Dec 8 check of batch U is on U3.
3. The release-database rows on PRs #59 to #62, changed on `rdb6-screens` on his yes: RDB4 0.75 to 0.5, RDB6 0.75 to
   0.5, and the "Finishing RDB batch 1" row (00:18 to 00:33 on Dec 9, beside U-check and the V4 mockups) at 0.25. The
   00:18 stretch was that finishing session, not RDB6's canvas review, so RDB6 keeps its review time.

**Model:** Opus 5.5. **Hours:** 0.75 (15:01 to 15:25 and about 17:12 to 17:20 on 2026-12-09, the pause between removed, rounded up, from session timestamps; the second sitting added U3's check and the RDB hours). **OpenAI spend:** $0.
