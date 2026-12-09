## Plan: the release database's questions (done, waits for Ethan's read)

Branch `plan-release-db`, from main at b274f07 (in its own worktree, so `u6-front-door`'s uncommitted work was left
alone). Plan session: no app code, no migration. Intake prompt: unchanged.

### What was done

- **[RELEASE_DB_QUESTIONS.md](../docs/RELEASE_DB_QUESTIONS.md):** where the catalog stands today; the questions in six
  groups (scope, data model, editing and privacy, licences, getting the data in, the app), each tagged with the
  session that answers it and marked **Ethan** where the choice is his; a table of 18 sources to check, with a
  starting point marked unverified; what to read outside and inside the repo; and seven sessions in order, RDB1 to
  RDB7, all after Dec 10.
- **PROGRESS.md "Later":** one item pointing to the plan.
- **Ethan's answers to RDB2** (after the first commit, from plain explanations of how Wikipedia, MusicBrainz and
  Discogs review edits and of five licence options): recorded in the plan's "Answers". RDB2 is done; the next batch
  is RDB1, RDB3 and RDB4 with RDB6's mockups.

### Decided here (tell me if you want it the other way)

- **Session IDs RDB1 to RDB7,** because R1 is already the full price session.
- **The source table's "starting point" is what I believed before reading any terms,** marked unverified. Nothing was
  looked up on the web in this session; checking is RDB1's job, so a wrong belief here cannot become a decision.
- **Licences and Ethan's decisions come before the design** (RDB1 and RDB2 before RDB3): one licence answer (share-alike,
  non-commercial) can remove a source, and the business plan's "license the database later" depends on it.
- **Small builds first:** RDB7 (suggest a correction, full price first) is the smallest useful piece, and RDB5 (first
  import) proves the pipeline on one source and one kind only. Either can go first once RDB3's design is agreed.
- **Editor privacy is a named question (C3):** an edit to a release shows the editor owns it, and `created_by` is
  hidden today for that reason.

### Where it differs from the plan

- The prompt names PROGRESS.md "Later" (the release database item). That item is in `u6-front-door`'s uncommitted
  PROGRESS.md (the B2 answers), not on main yet, so it was read from there. When the B2 stack merges, keep both items;
  its "First step: a Plan session that plans the planning" is this session, so that sentence can then point here.
- PROGRESS.md says the release database comes after Dec 10; this plan ran early because Ethan asked. It adds nothing
  to the Dec 10 schedule.

### Checks

- No code changed, so no tests run. The doc's links and file names were checked against the repo.
- Paid runs: none.

### For Ethan to check

1. Read the **Ethan** questions in RELEASE_DB_QUESTIONS.md: any to drop, add, or answer now?
2. The source table: any source you know of that is missing.
3. The order of sessions: whether RDB1 should start right after Dec 10.

### Later

- Batch: RDB1, RDB3, RDB4 and RDB6's mockups (Opus orchestrator).

**Model:** Opus. **Hours:** 0.25 (2026-12-04, 01:12 to 01:31, with the answers). **OpenAI spend:** $0.
