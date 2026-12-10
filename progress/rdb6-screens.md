## RDB6: screens for correcting the shared catalog (mockups done; Ethan picked A)

Branch `rdb6-screens`, from `rdb4-coverage`. Part 4 of RDB batch 1 (batch run, CLAUDE.md K). Plan session: mockups
only, no app code, no migration. The dated change in `VISUAL_DIRECTION.md` waits for Ethan's pick (CLAUDE.md D).

### What was done

- **A private design canvas on claude.ai,** "Provenance RDB6: correcting the shared catalog", owned by Ethan and not
  shared: <https://claude.ai/artifact/71AaMvmFrTDTr487gUXjfz>. Built to `VISUAL_DIRECTION.md` "2. Tokens", "5. The
  frame", "6. Shared components" and "The item page", with the Ledger values from `schemes.css`. 14 artboards in four
  rows, each row with a note naming the choice:
  1. **Where "Suggest a correction" lives** (pick one): A in the More menu; B a quiet line under Details with "from
     TMDB" credits beside sourced facts; C a "Catalog facts" group at the foot of Edit.
  2. **The correction sheet:** a low-risk fix ("Applies now. You can undo it from History."), a risky one (full
     price: "A reviewer checks this first."), a new member's ("2 of 5 approved", with a Why?), the contributor terms
     shown once, and the risky sheet again in the dark scheme.
  3. **History and notices:** a release's history by day, editors shown only as "a member", "a reviewer" or "You";
     Your suggestions (waiting, approved, not accepted) from the Account sheet; the notice after a merge.
  4. **The review queue (Ethan only):** the Account sheet with "Catalog review · 3 waiting", the queue on a phone, and
     on a laptop a queue with a detail pane, the reviewer's view of who sent it, and keyboard keys.

### Decided here (tell me if you want it the other way)

- **No new tab:** Your suggestions and Catalog review open from the Account sheet, as the spec allows no other tabs.
- **Every correction sheet starts with a "Fact" picker,** since none of the entry points names a field.
- **Sheet titles at 20 px Fraunces** (today's `Sheet.vue`); the spec gives no size.

### Checks

- No code, so no test runs. The reviewer checked every artboard's markup, every colour against `schemes.css`, the
  contrast of the risky pairs, and Ethan's rules and editor privacy, from the files (nothing rendered).

### Review (a fresh reviewing agent): 3 important, 10 nits fixed; 3 nits left for the pick

1. **Important:** the laptop rail's "Reviewing" notice was 4.29:1; now `card` with the accent ring (about 6:1).
2. **Important:** the white shortcut key on the Approve button was 3.98:1; now on `accent-deep` (about 10:1).
3. **Important:** History and Your suggestions showed the same person as both trusted (Undo) and a new member (2 of 5);
   now two different cases.
- Nits fixed: the audience line ("seen by every member"), C's claim that small fixes apply at once for everyone, the
  reviewer's own suggestions shown as waiting, Edit repeated in More, missing Turn and Full screen buttons and
  thumbnails, Full price before Price paid, bare app bars and back rows behind the sheets, a queue card with no
  buttons, 12 px captions raised to 13, and the dark artboard moved into its row.
- Left: options A and C show no credit beside TMDB facts on the item page (only B meets F3 there; part of the pick);
  the Edit button is 36 px high in the 44 px back row (check against today's app); the sheet title size.

### Candidate dated spec changes (after Ethan's pick)

1. The item page's catalog entry point (A, B or C), and credit lines beside sourced facts (13 px, `faint`).
2. New sheets: Suggest a correction, Contributor terms (two buttons at the foot), Catalog history, Your suggestions.
3. A back chevron in a sheet opened from another sheet.
4. Account sheet rows: Catalog review (reviewers only, with a count), Your suggestions, About and credits.
5. A Catalog review page (not a tab): filter chips and a stat lede in place of the list top; on a laptop a list with
   a detail pane and keyboard keys; a second rail notice for corrections.
6. A merge notice card on the item page, and whether the account initial gets a dot.
7. Status pills (Waiting, Approved, Not accepted, each with an icon) and the new member's 5-step strip.

### Not checked, and not done

- Not seen rendered by the agents (the canvas type says not to verify by rendering); Ethan's look is the check.
- No `VISUAL_DIRECTION.md` change until Ethan picks.

### For Ethan to check

1. Open the canvas and pick A, B or C in row 1 (B is the only one that shows credits on the item page).
2. Read the row notes' other choices: button words, Why? folded or open, the Not accepted reasons, and whether
   "Approve with a change" is in the first build.

### Ethan's pick (2026-12-09, in chat)

- **Row 1: A, the More menu.** Written into `VISUAL_DIRECTION.md` "The item page" as a dated change. Options B and C
  are not built.
- **Still open:** A puts no credit beside TMDB facts on the item page (F3). Listed in `VISUAL_DIRECTION.md` "9. Open,
  and later" for Ethan to decide before TMDB facts show there.
- Rows 2 to 4 (button words, Why?, the Not accepted reasons, Approve with a change) are not picked yet; they wait for
  RDB7, along with the 11 questions in `RELEASE_DB_DESIGN.md`.

**Model:** Opus (building and review agents). **Hours:** 0.75 (agents 13:20 to 13:38, 0.5; Ethan's review of the
canvas, 0.25, per Ethan). **OpenAI spend:** $0.

**Hours, adjusted 2026-12-09:** 0.5 in the log (was 0.75). The agents' 13:20 to 13:38 ran beside batch C's
sessions, so that time is split between the rows; Ethan's review of the canvas overlaps nothing logged and
stays. See [the overlap audit](log-overlap-audit.md).

### Finishing the batch (2026-12-09)

- The four branches had been committed on 2026-12-04 but never pushed. Ethan picked A (above) and gave his review
  time; main was merged down the stack (`rdb1-sources`, then each branch into the next), keeping both sides of the
  PROJECT_LOG rows and of VISUAL_DIRECTION "9. Open, and later" (main had answered S15). Total 62.0, then 62.5.
- Pushed, and stacked PRs opened: #59 (RDB1), #60 (RDB3), #61 (RDB4), #62 (RDB6). Ethan merges them in order.
- **Hours:** 0.5 (one session, about 17 minutes, no pauses; measured from the session's timestamps). $0.
- **Hours, adjusted 2026-12-09:** 0.25 in the log (was 0.5). 00:18 to 00:33 on Dec 9 ran beside the U check fixes and
  the V4 mockups, so the time is split three ways. See [the overlap audit](log-overlap-audit.md).
