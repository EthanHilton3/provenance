## Plan: batch run C planned (S14, Already own it?, S15) (done)

Branch `plan-batch-c`, from main at 9053323 (batch run B2 merged, PRs #33 to #37). Plan session, no app code.
Migration: none. Intake prompt: unchanged (v4).

### What was done

- Asked Ethan the two open questions (below) and recorded the answers in
  [VISUAL_DIRECTION.md](../docs/VISUAL_DIRECTION.md) (§7 Sets, §9), DESIGN.md's build plan (S15, Already own it?) and
  PROGRESS.md.
- Wrote [BATCH_C_PLAN.md](../docs/BATCH_C_PLAN.md): five stacked parts (S14a, S14b, AO, S15a, S15b) with branches,
  builder and reviewer models, review levels, the spec sections per part, tests and walks, cap $0. The batch run
  prompt is in the session's reply and below.

### Ethan's answers (2026-12-04)

- **A set someone makes is private** (owner-only). Catalog sets stay readable by all and written only by the server;
  a made set's pieces the catalog doesn't know are names with no work, never new shared works (F7's rule).
- **Already own it?'s close-name threshold is a placeholder** (0.45, in config) for batch C; an Eval after D1's import
  sets the real one from his own items.

### Decided here (tell me if you want it the other way)

- **S14 and S15 are each two parts** (S14a and S14b, S15a and S15b), so each review sees a smaller diff. Branches:
  `s14-collections`, `s14-occasions-people`, `already-own-it`, `s15-sets`, `s15-set-page`.
- **"Two deep" means three levels** (top level is depth 0, Trigun in Anime and manga › Manga is depth 2), as the
  spec's example shows. A per-owner lock keeps two moves at once from making a fourth level.
- **Before U1, new pages are reached from a link in today's top bar** and use the labelled add button beside the title
  at every width; U1 makes Collections home and adds the floating +.
- **The thank-you tracker moves from S15 to S14b**, since it lives on an occasion's and a person's page.
- **Share by link sits in a collection's More menu**, beside the spec's Rename, Change the cover photos, Move and
  Delete; the spec doesn't place it. The shared page uses the front door's top bar and shows the main photos.
- **Cover photos** are `collection_items.cover_rank` (1 to 3); with none chosen, the three newest things.
- **Ready-made sets come from TMDB collections** (F5's lookup) and any catalog sets already in the table; picking one
  makes the catalog set once, server-side. A private `user_sets` table says which sets are on my Sets tab, and
  `set_piece_items` lets me fill a piece with one of my things by hand.
- **Models:** Opus builds every part with a migration, lock or RLS change (S14a, S14b, AO, S15a), each reviewed at
  `/code-review high`; Sonnet builds S15b (UI, no migration), reviewed at medium. Reviewers are fresh Opus subagents.
- **AO also writes `scripts/owned_threshold.py`** (precision and recall per threshold from a labelled CSV), so the
  threshold Eval is quick.

### The batch run prompt

Model: Opus. Reasoning: high.

```
Batch C: S14 collections, Already own it?, S15 sets
Batch run, unattended (CLAUDE.md K). Branches stacked in order from plan-batch-c (main if its PR is merged): s14-collections, s14-occasions-people, already-own-it, s15-sets, s15-set-page. Opus lead.
Read CLAUDE.md, PROGRESS.md, docs/BATCH_C_PLAN.md (each part's section and "Done, for each part"), DESIGN.md "Data model (ERD)", and the VISUAL_DIRECTION.md sections the plan names per part (give them to both subagents).
Parts S14a, S14b, AO, S15a, S15b, one at a time: builder and reviewer models and review levels as the plan's table; G 1 to 4 per part; timestamp each part. Cap $0: fakes only, no live tests, no cloud push.
Stop on tests broken after two fix attempts, a paid call, or a choice that is Ethan's. End with one report (K) and propose the pushes and PRs; wait.
```

### Not checked, and not done

- No app code, so no tests run.
- The batch's agent hours (~8.25) are a guess; they go in PROJECT_LOG as measured.

### For Ethan to check

1. Read [BATCH_C_PLAN.md](../docs/BATCH_C_PLAN.md)'s table and "Decided here" above, then start the batch with the
   prompt.

**Model:** Opus. **Hours:** 0.5: 01:28 to 01:41 and 12:10 to 12:15 MST on 2026-12-04 (the pause between removed), rounded up (session
timestamps).
**OpenAI spend:** $0.

**Hours, adjusted 2026-12-09:** 0.25 in the log (was 0.5). Its first part ran at the same time as the release-database plan and RDB1 (open PRs), so that time is split with them. See [the overlap audit](log-overlap-audit.md).
