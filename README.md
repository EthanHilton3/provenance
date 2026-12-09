# Provenance

A web app for cataloging the specific things you own, down to the exact edition and release, with AI photo intake doing most of the typing. Photograph an item and the app proposes a card (what it is, which edition, format, condition, details worth keeping) for you to confirm or fix.

It tracks **releases, not titles**: not "I own A New Hope" but "the 4K steelbook, opened, bought on Prime Day 2021."

CS 452 final project. Design, ERD, system diagram and daily goals: [docs/DESIGN.md](docs/DESIGN.md). Work log: [PROJECT_LOG.md](PROJECT_LOG.md).

How we work: [CLAUDE.md](CLAUDE.md), [PROGRESS.md](PROGRESS.md).

## Stack

- Frontend: Vue 3 + Vite, installable web app
- Backend: FastAPI (Python)
- Database, photo storage and sign-in: Supabase (Postgres with row-level security, Storage, Auth)
- AI: OpenAI GPT-6 Luna for photo intake
- Catalogs: UPC lookup, TMDB, Open Library, IGDB

## How to run

Setup and tests are below. For daily running (one terminal each, the phone tunnel, the worker), see [RUNNING.md](RUNNING.md).

### Database (local)

The schema lives in [supabase/migrations/](supabase/migrations/): 15 tables with row-level security, the built-in category tree, and the `claim_intake_job()` queue function. Needs Docker Desktop running.

The category tree (names, descriptions, fields) is edited in [supabase/category_tree.json](supabase/category_tree.json), never in SQL: `.venv/Scripts/python scripts/build_category_migration.py --new` writes a new migration for the change (the cloud runs each migration once, so a committed one is never rewritten; without `--new` the script rewrites only a newest one git does not track yet), `--check` says whether the newest is up to date, and a DB test fails if the two disagree.

```sh
npx supabase start          # first run pulls images; applies the migrations
npx supabase db reset       # rebuild from the migrations at any time

py -3.13 -m venv .venv
.venv/Scripts/python -m pip install -r tests/requirements.txt
cd tests/db && ../../.venv/Scripts/python -m pytest -v
```

The tests cover: one user can't read or write another's items, concurrent workers never claim the same intake job, simultaneous scans of a new barcode make one release (`ON CONFLICT`), optimistic locking, the share link hiding price and location, and the category tree (it matches the tree file, and the redesign migration moves every old category's items to the right new one).

### Backend

```sh
cp .env.example .env        # fill in the Supabase keys (never commit .env)
.venv/Scripts/python -m pip install -r backend/requirements.txt
cd backend && ../.venv/Scripts/python -m pytest -q                       # unit tests, no network
PROVENANCE_LIVE=1 ../.venv/Scripts/python -m pytest tests/test_live_cloud.py   # real cloud project, throwaway users
../.venv/Scripts/python -m uvicorn app.main:app --reload --port 8001     # http://localhost:8001/docs
../.venv/Scripts/python -m app.worker                                    # intake worker (needs OPENAI_API_KEY); --once drains and exits
../.venv/Scripts/python -m app.cutouts                                   # cutout worker (requirements-cutouts.txt and the BiRefNet model; no OpenAI); --once, --fake
```

The cutout worker takes the background off photos whose Cut out switch is on, on your own computer, with the open
BiRefNet model through rembg (`pip install -r backend/requirements-cutouts.txt`; the model file is not downloaded by the
worker, see [RUNNING.md](RUNNING.md#5-cutout-worker-takes-the-background-off-photos)). It writes only the cutout file
and its status. `--fake` uses a simple colour rule instead (local Supabase only).

`tests/test_live_photos.py` runs the photo flow against a real Storage service. Against the local stack (no cloud needed), set `PROVENANCE_LIVE=1` and export `SUPABASE_URL`, `SUPABASE_ANON_KEY` and `SUPABASE_SERVICE_ROLE_KEY` from `npx supabase status -o env` (`API_URL`, `ANON_KEY`, `SERVICE_ROLE_KEY`). Against the cloud project it needs the photos migration pushed first.

`tests/test_live_intake.py` runs the intake queue and worker against the local stack only (same exports), with a fake model: two users, racing workers, a crashed worker's lease, retries and max attempts, and (S10) confirming a group photo with real Storage copies, confirming twice, discarding, retrying and adding by hand. To click through intake without OpenAI, run the worker with `python -m app.worker --fake` (local Supabase only; see [docs/DEMO.md](docs/DEMO.md)). `tests/test_live_ai.py` sends one real photo to Luna and one group photo to Sol (about $0.03); it also needs `PROVENANCE_LIVE_AI=1`.

Known limit of signed URLs on the hosted project: its CDN caches a photo once a signed URL has been fetched, and can keep serving that same URL after the photo is deleted (observed for a few seconds up to the cache lifetime, which is up to an hour; local Supabase has no CDN). A URL nobody fetched before the delete stops working at once, and the database row and file are gone either way. `Cache-Control: max-age=0` on upload did not fix this reliably, so it is not used.

API so far: `/api/health`, `/api/me`, `/api/categories`, `/api/categories/{id}/fields`, `/api/items` (list with keyset paging, get, create, patch with `version`, delete) and photos: `POST /api/items/{id}/photos` and `POST /api/photos` (multipart `file`: JPEG, PNG or HEIC up to 15 MB; stored as an upright, metadata-free JPEG of at most 2048 px in a private bucket, date taken kept in the row), `GET /api/items/{id}/photos` (signed URLs, valid 1 hour), `DELETE /api/photos/{id}`, and `DELETE /api/photos/{id}/unattached` (only while the photo is on no item and in no job, else 409; for photos added on a review card). Intake: `POST /api/intake/jobs` (`{"photo_ids": [...], "mode": "single" | "group"}`, one job per photo; or `{"stacks": [[...], ...], "mode": "single"}`, one job per stack of 1 to 4 photos of one item, read together; 200 photos a day; `stack_barcodes`, one code or null per stack, read off the photos on the device and looked up by the worker first), `GET /api/intake/jobs` and `GET /api/intake/jobs/{id}` (status, the job's `photos` in order with signed URLs, the proposed `card` once the worker has one, and `barcode_hit`, the release a photo's barcode found), `GET /api/limits/today` (your photos read and barcode lookups in the last day, each against its limit), and `POST /api/intake/jobs/{id}/confirm` (`items`, and for one item `main_photo_id` and `extra_photo_ids`, photos added on the card).

### Frontend

A phone-first Vue 3 + Vite app in [frontend/](frontend/): sign in or sign up, items grouped by category, item detail with edit (and the "changed since you loaded it" 409), delete, and adding an item by hand with photos.

```sh
cd frontend
cp .env.example .env.local  # the Supabase URL and publishable (anon) key; never the secret key
npm install
npm run dev                 # http://localhost:5174; /api is forwarded to the backend on :8001
npm run dev -- --host       # also reachable from a phone on the same Wi-Fi (use the Network URL it prints)
npm test                    # the API wrapper, edit/409 rules, conditional fields and category search (Node's test runner, no browser)
```

`API_TARGET` in `.env.local` points the `/api` forwarding at a backend somewhere else; the default is `http://127.0.0.1:8001`. Ports 8000 and 5173 are left to the sister project Continuity. The category fields on the item screens all come from one component, [CategoryFields.vue](frontend/src/components/CategoryFields.vue); the rules for conditional fields are in [fields.js](frontend/src/lib/fields.js), and the category picker's search is in [categorySearch.js](frontend/src/lib/categorySearch.js).
