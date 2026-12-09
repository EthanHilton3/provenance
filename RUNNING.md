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

## 5. Cutout worker (takes the background off photos)

Once, in the repo root (rembg with the CPU onnxruntime; the model itself is not downloaded by the worker):

```powershell
.venv\Scripts\python -m pip install -r backend\requirements-cutouts.txt
```

The model file, `birefnet-general.onnx` (973 MB), goes in `.rembg\models\birefnet-general\` in your home folder, or set
`REMBG_HOME` to the folder that holds `models\birefnet-general\`. The worker refuses to start without it, saying where
it looked. Then:

```powershell
cd backend
..\.venv\Scripts\python -m app.cutouts
```

Free (no OpenAI, no per-photo cost) but heavy: about 30 to 45 s a photo on a laptop CPU, one at a time, main photos
first. Without it, photos whose Cut out is on wait ("Waiting for the cutout worker" on the item page). `--once` drains
the queue and exits; `--fake` cuts with a simple colour rule instead of the model (local Supabase only, for walks and
demos). Stop it when you're done.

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
