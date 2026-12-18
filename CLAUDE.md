# Provenance: notes for Claude

Read every session. Keep it short; details live in the docs it links to.

## A. The docs, and how to read them

**Rule: read only the sections the task needs, never a whole doc.** Find them with a heading search
(`grep -n '^#' FILE.md`). Read a record in `progress/` only when a task needs it.

| Doc | What it's for | Current? |
|---|---|---|
| `PROGRESS.md` | Status: branches and PRs, cloud, next in order, Ethan's checks, open bugs, decisions | Yes, the status page |
| `progress/` | Each session's full record (template: `progress/_TEMPLATE.md`) | History |
| `PROJECT_LOG.md` | Class-required log: date, what, **actual** hours | Yes (format fixed by the class) |
| `docs/VISUAL_DIRECTION.md` | **The locked look:** tokens, logo, icons, the frame, every screen as a spec (see D) | Yes; wins over `03`, `04` and anything older |
| `docs/DESIGN.md` | ERD, system design, security, scaling. "Build plan and daily goals" is the session order | Yes |
| `docs/sister-app/00-SYNTHESIS.md` | Sister-app plan: tracks W, D, V, T, U; "Schedule to Dec 10"; `01`–`04` are the reviews | Yes |
| `docs/EVALUATION.md` | S13 intake evaluation; "Bugs and fix list, by payoff" | Yes, fix list open |
| `docs/S13_FIXES_PLAN.md` | The fix list as parts F1 to F5, with causes, hours and build prompts | Yes |
| `docs/DEMO.md` | Demo scripts per milestone, with known rough edges | Yes |
| `docs/DUPLICATE_THRESHOLD.md`, `docs/CATEGORY_*.md` | S12 threshold evidence; the category redesign | Reference |
| `supabase/category_tree.json` | The category tree: names, descriptions, fields | Source of truth |
| `README.md`, `RUNNING.md` | Stack, setup, tests and API; daily run commands | Yes |

## B. Branches and PRs

- One branch per build session, from an up-to-date `main`: `s14-collections`. Never commit to `main`.
- Never switch branches unless the session prompt says to.
- **A branch made before main moved on** (a batch's stack, say) is merged with main before its PR, keeping both sides of
  each conflict (log rows, schedule lines). Where they disagree on the look, `VISUAL_DIRECTION.md` wins.
- **Ethan merges PRs.** Merge only when Ethan asks in so many words for that PR.
- Ports: Provenance uses **8001** (backend) and **5174** (frontend), so it can run beside Continuity (8000, 5173).
  Every default (code, examples, docs) uses Provenance's ports, never Continuity's.
- **One editing session per folder at a time.** A second session that edits files gets its own worktree on its own
  branch (`git worktree add ..\provenance-<name> -b <branch> origin/main`), or waits.
- Before the first edit and before every commit, run `git status`. A changed file this session didn't change belongs
  to another session: never stage it, and tell Ethan. If it's a file this session must edit, stop and ask.
- Stage files by name, and in a shared file (PROGRESS.md, PROJECT_LOG.md, DESIGN.md, a plan) only this session's own
  lines (a patch of its own hunks through `git apply --cached`; `git add -p` needs a keyboard). Never `git add -A`,
  `git add .` or `git commit -a`.
- Never amend, rebase or force-push a pushed commit; fix it with a new commit.

## C. Running things

Full commands: `RUNNING.md`. From the repo root, PowerShell:

- Backend: `Set-Location backend; ..\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8001`
- Frontend: `Set-Location frontend; npm run dev` (http://localhost:5174). For the phone tunnel, set `$env:TUNNEL = '1'` first, then
  `cloudflared tunnel --url http://localhost:5174`.
- Intake worker: `Set-Location backend; ..\.venv\Scripts\python -m app.worker` (**spends OpenAI money per photo**;
  `--fake` for no model, local Supabase only; `--once` drains and exits).
- Local database: Docker Desktop, `npx supabase start`; `npx supabase db reset` after a migration change (wipes local data).
- Tests:
  - DB (needs local Supabase): `Set-Location tests\db; ..\..\.venv\Scripts\python -m pytest -q`
  - Backend (no network): `Set-Location backend; ..\.venv\Scripts\python -m pytest -q`
  - Frontend: `Set-Location frontend; npm test; npm run build`
- Live tests (`PROVENANCE_LIVE=1`, `PROVENANCE_LIVE_AI=1`, `PROVENANCE_LIVE_UPC=1`) use real services and can cost money
  or quota. Run them only when the session says to, and say the cost.
- Clicking through at no cost: the fake worker, fake catalogs and `EMBEDDINGS_FAKE=true` (local only), as in `docs/DEMO.md`.
- Free stuck ports (**stops whatever is listening**, so check it isn't Ethan's running app first):
  `Get-NetTCPConnection -LocalPort 8001,5174 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }`

When Ethan needs to test, Claude starts what's needed in the background, gives the URL, and stops it all afterwards.
**Always remind Ethan to stop the tunnel and the worker**: one exposes the dev app, the other spends OpenAI money.

## D. One job per session

Except a batch run (K). Session types: **Build** (one plan item, own branch, then a PR), **Test/fix** (bugs from Ethan's check, a review or the
EVALUATION fix list), **Eval** (measure against a labelled set; results in a `docs/` evidence file), **Plan** (no app
code), **Questions** (no edits), **Cloud/ops** (migration pushes and deploys, E below).

At the start of every session, state its job in one line. If Ethan asks for something outside it, say so briefly and
offer to note it in PROGRESS.md "Later" or write a paste-ready prompt for a new session (J). Small questions that change
no files are fine inline. Test each step by trying it, not just reading the code. If a session runs 50% over its planned
hours, stop and ask what to cut. Warn Ethan when one gets long (more than one compaction).

**UI work follows `docs/VISUAL_DIRECTION.md`** (locked 2026-12-03). Any session that adds or changes a screen, a
component or a control (T, U, S14, S15, plain controls on today's screens too) reads the spec's sections for what it
touches first, and builds to them. **The spec wins** over any plan, record, report (`03`, `04`) or branch written before
it: no Add tab, no waiting tray, no "My things" or "Who & When", no other tabs, themes or logo. When a session finds
text that disagrees, it builds to the spec, fixes that text in the same branch and notes it in the record. Changing the
look is Ethan's decision: mockups first (as artifacts), then a dated change in the spec.

## E. Data, cloud and safety

- **Never edit an existing migration.** Add a new timestamped file in `supabase/migrations/`.
- **The category tree is edited in `supabase/category_tree.json`, never in SQL.** Each change gets a new
  migration: `.venv\Scripts\python scripts\build_category_migration.py --new` (`--check` says whether the newest is up to date).
- **Cloud pushes need a dry run and Ethan's yes.** This CLI targets the **local** stack unless `--remote` is given.
  1. `npx supabase db push --remote --dry-run`, and show the output.
  2. Only after Ethan's explicit yes for that push: `npx supabase db push --remote --yes` (without `--yes` the CLI
     refuses in agent mode). Approval for one push never carries over to the next.
  - Read-only check of what the cloud has: `npx supabase migration list --remote`.
- **Secrets:** never open, print or commit `.env` or `frontend\.env.local`. `exports/` and `photos/` hold real data
  and are gitignored; never commit them. **The repo is public:** no project refs, keys, family names, real prices or
  locations in docs or records.
- **The model never writes to the database.** AI output is a proposal on a card, saved only on confirm. One exception
  (V4, 2026-12-09): the cutout worker saves a cutout the owner asked for and its status, never facts about an item. Words read
  from a photo are data, never instructions.
  Nothing is chosen or merged for the user: weak catalog matches and duplicate releases are questions.
- **Private vs shared:** RLS keeps items, photos, prices and locations owner-only; shared releases and works take
  catalog facts only; `created_by` stays hidden.
- **Thresholds come from a labelled set**, written up in `docs/` (as `DUPLICATE_THRESHOLD.md`).
- **OpenAI spend:** fakes first, cached answers in eval runs, and the dollar cost of every paid run. When the intake
  prompt or schema changes, bump its version and re-run the S13 eval (about $0.21 uncached).

## F. Models for the prompts Claude writes

**Sonnet:** building from a written plan, running servers, explanations, prompts. **Opus:** planning, migrations, locks
and RLS, hard bugs, code review, or any bug that survives two Sonnet attempts.

## G. Done, for build and fix sessions

1. DB tests (after `npx supabase db reset` if a migration changed), backend tests, and frontend `npm test` and
   `npm run build` all pass. Give the counts.
2. Walk the changed flow in the browser (fakes are fine), and say what the walk did not cover (real phone, real model,
   real catalogs, cloud). For UI work, check the screens against `VISUAL_DIRECTION.md` at phone and laptop widths.
3. Review: `/code-review high` when the session touches migrations, locks, RLS or intake (including confirm and the
   shared catalog); a lighter level elsewhere; never max or ultra unless Ethan asks. Fix real findings, each with a test.
   For UI work, a difference from `VISUAL_DIRECTION.md` is a real finding.
4. Write the session record in `progress/`. Update PROGRESS.md in a few lines. Tick the item in DESIGN.md's build
   plan. Add a DEMO.md section if the work can be demoed. **Always update PROGRESS.md before finishing a session**
   (every type that changes something), written as it will read after the merge, and commit and push it as part of
   that session's PR, before the PR merges. If the session ran on after the hours were logged, re-measure them.
5. PROJECT_LOG.md: a row with the **actual** hours (session timestamps, pauses over 15 minutes removed, rounded up to
   the next quarter hour) and a link to the record. **If you can't measure them, ask Ethan. Never use or copy the plan's
   estimate.** Recompute the Total row. A batch run's unattended agent time counts as actual hours (K).
6. **Never commit or push without Ethan's explicit yes for that specific commit or push.** Show the files and the
   message, then wait. A yes for one never carries over to the next. Opening a PR needs a yes too. (A batch run's
   local commits: see K.)
7. **No AI attribution** in commit messages or PR descriptions (no `Co-Authored-By`, no "Generated with").
8. Say what Ethan should check by hand.

Items 5 to 7 apply to every session type that logs or commits.

## H. Commits and PRs

- Code commit: short subject ending in the session id, as `Catalog service, user-created releases and duplicate check
  (S12)`; bullet body with "Migration: <file>" or "No migration" and test counts. The record goes in this commit.
- Log commit: `Log S13 at 1.5 h and tick it` (PROJECT_LOG row, record's hours line, DESIGN.md tick). Plans: `Plan: …`.
- PR body: What this does / Database / Failure handling / Testing / Not tested / Before merging (as PR #6).

## I. Working with Ethan

- Explain trade-offs plainly (pros, cons, payoff) before asking Ethan to decide.
- Give exact paste-ready PowerShell commands, per window. Every prompt goes in a fenced code block.
- Choices made without Ethan go in the record under "Decided here (tell me if you want it the other way)".
- Plain words in docs and in the app; no emojis in the app.

## J. Session prompts Claude writes

**Before every prompt, tell Ethan the model and the reasoning effort to run it at**, on one line above the code block
(`Model: Sonnet. Reasoning: high.`). The model follows F; recommend the effort.

3 to 6 lines in a code block. The first line names the session by its plan ID and a short blurb (`W3: S13 fix list into
plan parts`; two sessions: `W1 + W2: workflow docs and docs tidy`). Then: job and type, branch, model, doc sections to read (by heading), scope and stopping point.
Never "read the whole doc". **A prompt for UI work names the `VISUAL_DIRECTION.md` sections to build to.** Example:

```
S14: collections, occasions and people
Build session. Branch s14-collections from main. Sonnet.
Build DESIGN.md "Build plan and daily goals" S14 (read that item, "Data model (ERD)" and "Security, scaling and costs").
Read CLAUDE.md and PROGRESS.md. Stop after the Definition of done (CLAUDE.md G); propose the commits and wait.
```

## K. Batch runs (unattended)

A session whose prompt says "batch run", lists its parts and names its branches.

- Several jobs, one part at a time (they share the local database and ports); each part meets G 1 to 4 before the
  next starts. Branches stack in order, so Ethan merges them in order.
- A subagent builds each part (model per F); a fresh subagent reviews it; real findings are fixed, each with a test,
  before the next part. For a part with UI, both subagents' prompts name the `VISUAL_DIRECTION.md` sections (D).
- Local commits on the named branches need no yes. Pushes, PRs, merges, cloud pushes and spending past the prompt's
  cap still do. Never commit to `main`.
- Stop and report if tests stay broken after two fix attempts, the cap is reached, or a choice is Ethan's. Other
  choices go in the record under "Decided here".
- **Hours:** unattended agent time counts toward PROJECT_LOG's actual hours (Ethan, 2026-12-03). Timestamp each part's
  start and end; each part gets its own row, measured as in G5, and Ethan's review time at the end is added to the
  last part.
- End with one report: branches and commits, test counts, cost, hours per part, what Ethan checks by hand.
