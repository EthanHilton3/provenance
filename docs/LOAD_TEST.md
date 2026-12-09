# Load test: the intake job queue

Run 2026-12-04 (S15b, batch run C). **Cost: $0.** Local Supabase only; every worker was the fake worker.

## What it tests

DESIGN.md's S15 asked for the job queue to be tried with **2 workers and 100 photos**. The claim in
`claim_intake_job()` (`FOR UPDATE SKIP LOCKED`) is meant to hand each job to one worker only, and a worker's write is
scoped to its own claim, so a job's result is written once. This puts 100 jobs in the queue, starts two workers at the
same moment and checks it held.

## How to run it

```powershell
npx supabase start                      # the local stack
.venv\Scripts\python scripts\load_test_queue.py                    # 100 photos, 2 workers
.venv\Scripts\python scripts\load_test_queue.py --workers 4        # other sizes: --photos N --workers N
```

The script makes a throwaway local user, uploads generated JPEGs in five colours (so the fake model gives different
cards), makes one single-mode job per photo with `create_intake_jobs()` as that user (50 at a time, the most it takes),
then starts the workers (`python -m app.worker --fake --once`) together and times the queue until it is empty. It
deletes the user and files at the end (`--keep` leaves them), and exits 0 only if every check passes.

**Nothing can reach OpenAI, TMDB or UPCitemdb.** The workers run `--fake` (canned answers; the worker also refuses any
database that isn't local), with `OPENAI_API_KEY` and `TMDB_API_KEY` empty and the catalog and UPC URLs pointed at a
port nothing listens on. The script refuses unless `SUPABASE_URL` is local, and refuses if the queue already holds other
jobs (a worker claims *any* queued job). Backend tests check both.

## Checks (each must hold)

| Check | How |
|---|---|
| None lost | the job count out equals the count in (100 of 100 present) |
| Each done once | every job is `needs_review` with a card and no error |
| None claimed twice | every job has `attempts` = 1; each job id is claimed exactly once across both workers' logs and never by both |
| No late write overwrote another | no worker logged "claim lost"; no error or traceback in either log |
| Nothing left locked | every job's `locked_by` is empty |

## Results (100 photos)

| Workers | Time for the 100 jobs | Jobs a second | Claimed per worker | Result |
|---|---|---|---|---|
| 2 | 4.66 s | 21.5 | 50 / 50 | all checks passed |
| 2 | 4.38 s | 22.8 | | all checks passed |
| 2 | 4.12 s | 24.3 | | all checks passed |
| 2 | 4.13 s | 24.2 | | all checks passed |
| 1 | 6.94 s | 14.4 | 100 | all checks passed |
| 4 | 3.11 s | 32.2 | | all checks passed |

The time counts from starting the workers, which takes about 1.5 s to load (the first job finishes at about 2 s), so
the steady rate is higher than the table says. The first and last job finished at 2.0 s and 4.6 s in the first run.
Uploading the 100 photos and making the jobs took about 2 s. The whole script ran in about 9 s.

## What this does not show

- **The real model.** The fake answers instantly; the real one takes seconds a photo, so real throughput is the model's
  speed times the number of workers, and the daily photo limit (200 a user) is hit well before the queue is.
- **A worker that crashes mid-job** (the lease, `fail_stale_intake_jobs()`): covered by `tests/db/test_intake_queue.py`,
  not by this run.
- **The cloud database**, which has its own connection limits.
- **A bigger crowd:** one user, 100 jobs, at most 4 workers.
