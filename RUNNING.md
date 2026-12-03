# Running Provenance

The daily run guide. Database setup and the test commands are in [README.md](README.md#how-to-run).

Windows PowerShell. Each block goes in its **own terminal** and keeps running. Start each one from the repo root.
Stop any of them with `Ctrl+C`.

## 1. Backend (port 8001)

```powershell
cd backend
..\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8001
```

API docs: http://localhost:8001/docs

## 2. Frontend (port 5174)

On this computer only:

```powershell
cd frontend
npm run dev
```

With the Cloudflare tunnel (for your phone), use this **instead**:

```powershell
cd frontend
$env:TUNNEL = '1'
npm run dev
```

App: http://localhost:5174

## 3. Cloudflare URL (phone, camera needs https)

```powershell
cloudflared tunnel --url http://localhost:5174
```

It prints an `https://<random-words>.trycloudflare.com` address. Open that on your phone.

- The address is **new every time** you run the command.
- The frontend must have been started with `TUNNEL=1`, or Vite refuses the address.
- No second tunnel is needed for the backend: the frontend forwards `/api` to it.
- While it runs, anyone with the address can reach your dev app. Stop it when you're done.

## 4. Intake worker (only for AI photo intake)

```powershell
cd backend
..\.venv\Scripts\python -m app.worker
```

Uses `OPENAI_API_KEY` and costs money per photo. Without a worker, uploaded photos stay waiting. Stop it when you're done.
`--fake` uses no model (local Supabase only); `--once` drains the queue and exits.

Adding the demo collection to an account is a separate tool, not the worker: `scripts\demo\import_demo.py --dry-run`
([docs/DEMO.md](docs/DEMO.md#demo-account-d1)).

## First-time setup

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r backend\requirements.txt
Copy-Item .env.example .env                              # only if .env doesn't exist; fill in the keys
cd frontend
npm install
Copy-Item .env.example .env.local                        # only if .env.local doesn't exist; fill in the values
```

The frontend forwards `/api` to port 8001 unless `API_TARGET` in `frontend\.env.local` says otherwise.

## Which database

`.env` and `frontend\.env.local` decide this. To run against local Supabase or the fake services (no cost), see
[docs/DEMO.md](docs/DEMO.md).
