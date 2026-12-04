"""Load test of the intake job queue (S15b): N photos, W fake workers at once, local Supabase only, $0.

    .venv\\Scripts\\python scripts\\load_test_queue.py                 (100 photos, 2 workers)
    .venv\\Scripts\\python scripts\\load_test_queue.py --photos 100 --workers 2 --keep

What it does: makes a throwaway local user, uploads PHOTOS small generated JPEGs (five colours, so the fake model
gives different cards), makes one single-mode intake job per photo through create_intake_jobs() (as the user, 50 at a
time, the most it takes), then starts WORKERS fake workers (`python -m app.worker --fake --once`) at the same moment
and times the queue until it is empty. It then checks, from the database and from each worker's own log:

  * every job ended needs_review with a card, no error, and was claimed exactly once (attempts = 1);
  * no job was claimed by two workers (each job id appears in exactly one worker's log, once);
  * none was lost (the job count out equals the count in) and no write lost its claim ("claim lost" never logged);
  * how long it took and how the work was shared.

Nothing can reach OpenAI, TMDB or UPCitemdb: the workers run with --fake (canned answers, which also refuses any
database that is not local), OPENAI_API_KEY and TMDB_API_KEY empty, and the catalog and UPC URLs pointed at a port
nothing listens on. The script itself refuses to run unless SUPABASE_URL is local, and refuses if the queue already
holds other jobs (a worker claims ANY queued job). The throwaway user, its jobs, photos and files are deleted at the
end (--keep leaves them). Exit code 0 only if every check passes.
"""
import argparse
import colorsys
import io
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import httpx
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / 'backend'
sys.path.insert(0, str(BACKEND))
from app.config import get_settings  # noqa: E402

NOTHING = 'http://127.0.0.1:9'   # the discard port: nothing listens, so nothing leaves the machine
HUES = [0.0, 0.33, 0.16, 0.78, 0.6]   # red, green, yellow, purple, blue: what the fake model tells apart


def jpeg(hue: float, n: int) -> bytes:
    rgb = tuple(int(255 * c) for c in colorsys.hsv_to_rgb(hue, 0.7, 0.4 + (n % 5) * 0.1))
    buf = io.BytesIO()
    Image.new('RGB', (120, 160), rgb).save(buf, 'JPEG', quality=70)
    return buf.getvalue()


def when(text: str) -> float:
    return datetime.fromisoformat(text.replace('Z', '+00:00')).timestamp()


def get_rows(http: httpx.Client, base: str, svc: dict, params: dict) -> list[dict]:
    """A read of the jobs table; an HTTP error stops the run with its message (never a crash on an error body)."""
    r = http.get(f'{base}/rest/v1/intake_jobs', headers=svc, params=params)
    r.raise_for_status()
    return r.json()


def evaluate(rows: list[dict], job_ids: list[str], logs: list[str], workers: int, wall0: float) -> tuple[dict, dict]:
    """The checks over what the database and the workers' own logs say: (checks, extra report fields). With no rows
    (every read came back empty, the jobs lost) it reports FAIL rather than crashing on the timing."""
    by_id = {r['id']: r for r in rows}
    checks = {}
    checks['all_jobs_present'] = bool(rows) and set(by_id) == set(job_ids)
    checks['all_needs_review'] = bool(rows) and all(r['status'] == 'needs_review' for r in rows)
    checks['all_have_a_card_and_no_error'] = bool(rows) and all(r['card'] and not r['error'] for r in rows)
    checks['each_claimed_once_attempts_is_1'] = bool(rows) and all(r['attempts'] == 1 for r in rows)
    checks['none_left_locked'] = bool(rows) and all(r['locked_by'] is None for r in rows)
    claimed = [re.findall(r'job ([0-9a-f-]{36}): claimed', text) for text in logs]
    flat = [j for w in claimed for j in w]
    checks['every_job_claimed_once_in_the_logs'] = sorted(flat) == sorted(job_ids)
    checks['no_job_claimed_by_two_workers'] = len(flat) == len(set(flat)) and all(not (set(a) & set(b)) for i, a in enumerate(claimed) for b in claimed[i + 1:])
    text = '\n'.join(logs)
    checks['no_claim_lost'] = 'claim lost' not in text
    checks['no_errors_or_tracebacks'] = not re.search(r'Traceback|ERROR', text)
    checks['workers_were_fake'] = text.count('with the FAKE model') == workers
    extra: dict = {'claimed_per_worker': [len(w) for w in claimed],
                   'cards': sorted({(r['card'] or {}).get('name', '?') for r in rows})}
    finished = sorted(when(r['updated_at']) - wall0 for r in rows if r.get('updated_at'))
    if finished:
        extra['finished_after_seconds'] = {'first': round(finished[0], 2), 'median': round(statistics.median(finished), 2), 'last': round(finished[-1], 2)}
    return checks, extra


def cleanup(http: httpx.Client, base: str, svc: dict, uid: str, paths: list[str], email: str) -> None:
    """Deletes the throwaway user (its jobs, photos and rows go with it) and its files. The local auth API's own delete
    answered 500 on this stack even for a bare user, so the database is asked directly when psycopg is there (it is in
    tests/requirements.txt); else the SQL to run is printed."""
    try:
        http.request('DELETE', f'{base}/storage/v1/object/photos', headers=svc, json={'prefixes': paths})
        if http.delete(f'{base}/auth/v1/admin/users/{uid}', headers=svc).status_code < 300:
            return
    except httpx.HTTPError as e:
        print('cleanup (API) failed:', e, file=sys.stderr)
    try:
        import psycopg
        with psycopg.connect(os.environ.get('PROVENANCE_DB_URL', 'postgresql://postgres:postgres@127.0.0.1:54322/postgres'), autocommit=True) as db:
            db.execute('delete from auth.users where id = %s and email = %s', (uid, email))
    except Exception as e:  # noqa: BLE001 - the local stack is all that is at stake
        print(f"cleanup failed ({type(e).__name__}); run in the local database: delete from auth.users where email like 'load-%@example.test';", file=sys.stderr)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--photos', type=int, default=100)
    ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--keep', action='store_true', help='leave the throwaway user and its data in the local database')
    ap.add_argument('--timeout', type=float, default=300, help='seconds to wait for the queue to empty')
    args = ap.parse_args()

    s = get_settings()
    if not s.supabase_is_local:
        raise SystemExit('Refusing: SUPABASE_URL is not a local Supabase. This test runs against the local stack only.')
    if not s.supabase_service_role_key.get_secret_value():
        raise SystemExit('SUPABASE_SERVICE_ROLE_KEY is not set (local stack key).')
    base = s.supabase_url.rstrip('/')
    anon, service = s.supabase_anon_key.get_secret_value(), s.supabase_service_role_key.get_secret_value()
    svc = {'apikey': service, 'Authorization': f'Bearer {service}'}

    http = httpx.Client(timeout=60)
    queue = http.get(f'{base}/rest/v1/intake_jobs', headers=svc, params={'select': 'id', 'status': 'in.(queued,processing)', 'limit': 1})
    queue.raise_for_status()
    if queue.json():
        raise SystemExit('Refusing: the local queue already holds queued or running jobs, and a worker claims any job. Let them finish first.')

    email, password = f'load-{uuid.uuid4().hex[:8]}@example.test', uuid.uuid4().hex
    user = http.post(f'{base}/auth/v1/admin/users', headers=svc, json={'email': email, 'password': password, 'email_confirm': True})
    user.raise_for_status()
    uid = user.json()['id']
    tok = http.post(f'{base}/auth/v1/token', params={'grant_type': 'password'}, headers={'apikey': anon},
                    json={'email': email, 'password': password})
    tok.raise_for_status()
    mine = {'apikey': anon, 'Authorization': f'Bearer {tok.json()["access_token"]}'}
    paths = [f'{uid}/{uuid.uuid4()}.jpg' for _ in range(args.photos)]
    report: dict = {'photos': args.photos, 'workers': args.workers}
    ok = False
    try:
        # 1. photos: files in storage and rows, as the user (the way the app does it)
        t = time.monotonic()

        def upload(i: int) -> str:
            r = http.post(f'{base}/storage/v1/object/photos/{paths[i]}', headers={**mine, 'Content-Type': 'image/jpeg'},
                          content=jpeg(HUES[i % len(HUES)], i))
            r.raise_for_status()
            r = http.post(f'{base}/rest/v1/photos', headers={**mine, 'Prefer': 'return=representation'},
                          json={'storage_path': paths[i], 'width': 120, 'height': 160})
            r.raise_for_status()
            return r.json()[0]['id']
        with ThreadPoolExecutor(8) as pool:
            photo_ids = list(pool.map(upload, range(args.photos)))
        report['upload_seconds'] = round(time.monotonic() - t, 1)

        # 2. the jobs, 50 photos a call (create_intake_jobs' limit), one single-mode job per photo
        job_ids: list[str] = []
        for i in range(0, len(photo_ids), 50):
            r = http.post(f'{base}/rest/v1/rpc/create_intake_jobs', headers=mine, json={'p_photo_ids': photo_ids[i:i + 50], 'p_mode': 'single'})
            r.raise_for_status()
            job_ids += [j['id'] for j in r.json()]
        report['jobs_made'] = len(job_ids)
        if len(set(job_ids)) != args.photos:
            raise SystemExit(f'Expected {args.photos} distinct jobs, got {len(set(job_ids))}')

        # 3. the workers, started together; nothing can leave the machine
        env = {**os.environ, 'OPENAI_API_KEY': '', 'TMDB_API_KEY': '', 'TMDB_URL': f'{NOTHING}/3', 'OPENLIBRARY_URL': NOTHING,
               'UPCITEMDB_URL': f'{NOTHING}/prod/trial/lookup', 'PYTHONUNBUFFERED': '1'}
        logs = [Path(tempfile.mkdtemp(prefix='loadtest-')) / f'worker{n + 1}.log' for n in range(args.workers)]
        t0, wall0 = time.monotonic(), time.time()
        procs = [subprocess.Popen([sys.executable, '-m', 'app.worker', '--fake', '--once', '--poll', '0.2'], cwd=BACKEND, env=env,
                                  stdout=open(p, 'w', encoding='utf-8'), stderr=subprocess.STDOUT) for p in logs]
        deadline = t0 + args.timeout
        done_at = None
        while time.monotonic() < deadline:
            rows = get_rows(http, base, svc, {'select': 'status', 'owner_id': f'eq.{uid}', 'limit': args.photos})
            left = sum(1 for r in rows if r['status'] in ('queued', 'processing'))
            if not left:
                done_at = time.monotonic()
                break
            time.sleep(0.25)
        for p in procs:
            try:
                p.wait(timeout=30)
            except subprocess.TimeoutExpired:
                p.terminate()
        report['seconds'] = round((done_at or time.monotonic()) - t0, 2)
        report['jobs_per_second'] = round(args.photos / report['seconds'], 1) if report['seconds'] else None

        # 4. the checks
        rows = get_rows(http, base, svc, {'select': 'id,status,attempts,error,card,locked_by,updated_at', 'owner_id': f'eq.{uid}',
                                          'limit': args.photos})
        checks, extra = evaluate(rows, job_ids, [p.read_text(encoding='utf-8') for p in logs], args.workers, wall0)
        report.update(extra)
        report['checks'] = checks
        ok = all(checks.values())
        report['result'] = 'PASS' if ok else 'FAIL'
        report['worker_logs'] = [str(p) for p in logs]
    finally:
        if not args.keep:
            cleanup(http, base, svc, uid, paths, email)
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
