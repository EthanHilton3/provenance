"""S13: every feasibility photo through the app's real intake path on LOCAL Supabase.

    .venv/Scripts/python scripts/intake_eval/run.py --fake     # dry run: fake model and catalogs, no cost
    .venv/Scripts/python scripts/intake_eval/run.py            # real: Luna, TMDB, Open Library, embeddings

Per photo, as a dedicated test user: upload the HEIC original to the API, queue a single-mode job, let the real worker
(worker_cached.py) read it, then do what the confirmation card does for an UNTOUCHED card (ui.mjs, the frontend's own
code): search the catalog, create the shared release (the duplicate check), confirm into an item. Afterwards check the
database and storage. Photos are sent one at a time, so the latency is not queueing behind other photos.

The only choices the harness makes are the ones the UI forces on you, and each is recorded:
* a catalog result that is not preselected blocks Save: it taps "None of these";
* "this looks like an existing release": no two of the 26 are the same release, so "No, mine is different".
Nothing on a card is edited.

Needs `npx supabase start`. Refuses anything but a local Supabase. Writes exports/s13/{real,dry}/results.json (or <tag>/ with --tag or --edge).
"""
import argparse
import io
import json
import os
import re
import secrets
import socket
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import common

import httpx
import pillow_heif
from PIL import Image

pillow_heif.register_heif_opener()
PY = sys.executable
HERE = common.HERE
JOB_TIMEOUT = 420        # three 120 s attempts and their backoff
OWN_CACHE = ('tmdb:', 'ol:', 'work:', 'embed:')
WALK_USER = 's13-walk@example.com'   # the second harness user, for walking cards in the browser by hand


def local_env() -> dict:
    out = subprocess.run('npx --no-install supabase status -o env', shell=True, cwd=common.ROOT, capture_output=True,
                         text=True, encoding='utf-8', errors='replace').stdout
    got = dict(re.findall(r'^(\w+)="?([^"\r\n]*)"?\s*$', out, re.M))
    url = got.get('API_URL', '')
    if not url.startswith(('http://127.0.0.1', 'http://localhost')):
        raise SystemExit('Local Supabase is not running (npx supabase start). Nothing was done.')
    return {'SUPABASE_URL': url, 'SUPABASE_ANON_KEY': got['ANON_KEY'], 'SUPABASE_SERVICE_ROLE_KEY': got['SERVICE_ROLE_KEY']}


class Local:
    """Service-role access to the local stack: for setup, cleanup of this user's rows, and verification."""

    def __init__(self, env: dict):
        self.url = env['SUPABASE_URL'].rstrip('/')
        self.anon = env['SUPABASE_ANON_KEY']
        key = env['SUPABASE_SERVICE_ROLE_KEY']
        self.http = httpx.Client(base_url=self.url, timeout=30,
                                 headers={'apikey': key, 'Authorization': f'Bearer {key}'})

    def select(self, table: str, **params) -> list[dict]:
        return self.http.get(f'/rest/v1/{table}', params=params).raise_for_status().json()

    def delete(self, table: str, **params) -> list[dict]:
        r = self.http.delete(f'/rest/v1/{table}', params=params, headers={'Prefer': 'return=representation'})
        return r.raise_for_status().json()

    def user(self, email: str, secret_path: Path) -> tuple[str, str]:
        """(user id, access token) of the dedicated test user, made on first use."""
        saved = common.read_json(secret_path) or {}
        password = saved.get(email) or secrets.token_urlsafe(18)

        def sign_in():
            return httpx.post(f'{self.url}/auth/v1/token', params={'grant_type': 'password'}, timeout=30,
                              headers={'apikey': self.anon}, json={'email': email, 'password': password})
        r = sign_in()
        if r.status_code != 200:
            users = self.http.get('/auth/v1/admin/users', params={'per_page': 200}).raise_for_status().json()['users']
            for u in users:
                if u['email'] == email:   # this harness's own user with a lost password
                    self.http.put(f'/auth/v1/admin/users/{u["id"]}', json={'password': password}).raise_for_status()
                    break
            else:
                self.http.post('/auth/v1/admin/users', json={'email': email, 'password': password,
                                                             'email_confirm': True}).raise_for_status()
            r = sign_in()
        r.raise_for_status()
        common.write_json(secret_path, {**saved, email: password})
        return r.json()['user']['id'], r.json()['access_token']


def free_port(port: int) -> None:
    with socket.socket() as s:
        if s.connect_ex(('127.0.0.1', port)) == 0:
            raise SystemExit(f'Port {port} is in use; stop what is on it or pass another port')


def other_workers() -> list[str]:
    """Another worker on this machine would claim our jobs (a worker claims any queued job)."""
    cmd = ("Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*' -and "
           "($_.CommandLine -match 'app\\.worker' -or $_.CommandLine -match 'worker_cached') } | "
           'ForEach-Object { $_.ProcessId }')
    out = subprocess.run(['powershell', '-NoProfile', '-Command', cmd], capture_output=True, text=True).stdout
    return out.split()


def embedding_cost(log_text: str) -> float:
    """The embedding cost the API logged in this text."""
    return sum(float(m) for m in re.findall(r'embedding: \d+ tokens, \$([0-9.]+)', log_text))


def clean_own(db: Local, api: httpx.Client, uid: str) -> None:
    """Removes what an earlier run made for this test user (and nothing else)."""
    for job in api.get('/intake/jobs', params={'open': 'true', 'limit': 200}).raise_for_status().json():
        api.post(f'/intake/jobs/{job["id"]}/discard').raise_for_status()
    while items := api.get('/items', params={'limit': 200}).raise_for_status().json():
        for it in items:
            api.delete(f'/items/{it["id"]}').raise_for_status()
    for p in db.select('photos', select='id', owner_id=f'eq.{uid}', item_id='is.null'):
        api.delete(f'/photos/{p["id"]}').raise_for_status()
    db.delete('releases', created_by=f'eq.{uid}')
    db.delete('works', created_by=f'eq.{uid}')


def ui(op: str, **req) -> dict:
    p = subprocess.run(['node', str(HERE / 'ui.mjs')], input=json.dumps({'op': op, **req}), capture_output=True,
                       text=True, encoding='utf-8')
    if p.returncode:
        raise RuntimeError(f'ui.mjs {op}: {p.stderr[-600:]}')
    return json.loads(p.stdout)


def reply(r: httpx.Response) -> dict:
    try:
        body = r.json()
    except ValueError:
        body = r.text[:500]
    return {'status': r.status_code, 'body': body}


def run_photo(name: str, original: Path, api: httpx.Client, db: Local, uid: str, run_dir: Path,
              categories: list[dict]) -> dict:
    res: dict = {'photo': name, 'errors': []}
    data = original.read_bytes()
    with Image.open(io.BytesIO(data)) as im:
        res['original_had_gps'] = bool(im.getexif().get_ifd(0x8825))
    events_before = len(common.lines(run_dir / 'ai_events.jsonl'))

    # --- upload and queue --------------------------------------------------------------------------------------
    t0 = time.perf_counter()
    up = api.post('/photos', files={'file': (original.name, data, 'image/heic')})
    if up.status_code != 201:
        res['errors'].append({'step': 'upload', **reply(up)})
        return res
    t_up = time.perf_counter()
    photo = up.json()
    made = api.post('/intake/jobs', json={'photo_ids': [photo['id']], 'mode': 'single'})
    if made.status_code != 201:
        res['errors'].append({'step': 'queue', **reply(made)})
        return res
    job_id = made.json()[0]['id']
    res['job_id'] = job_id

    # --- wait for the worker -----------------------------------------------------------------------------------
    seen: list[str] = []
    while True:
        job = api.get(f'/intake/jobs/{job_id}').raise_for_status().json()
        if job.get('error') and job['error'] not in seen:
            seen.append(job['error'])
        if job['status'] in ('needs_review', 'failed') or time.perf_counter() - t0 > JOB_TIMEOUT:
            break
        time.sleep(0.25)
    t_ready = time.perf_counter()
    row = db.select('intake_jobs', select='*', id=f'eq.{job_id}')[0]
    events = common.lines(run_dir / 'ai_events.jsonl')[events_before:]
    res.update(status=job['status'], attempts=row['attempts'], job_errors=seen, usage=row['usage'], card=job['card'],
               replay=bool(events) and all(e['replay'] for e in events),
               timing={'upload_s': round(t_up - t0, 3), 'upload_to_review_s': round(t_ready - t0, 3),
                       'model_ms': (row['usage'] or {}).get('latency_ms')})
    if job['status'] != 'needs_review':
        res['errors'].append({'step': 'worker', 'status': job['status'], 'body': job.get('error')})
        return res

    # --- the card, untouched -----------------------------------------------------------------------------------
    card = job['card']
    fields = api.get(f'/categories/{card["category_id"]}/fields').raise_for_status().json()
    plan = ui('plan', card=card, fields=fields, categories=categories, job=job)
    res['ui'] = {k: plan[k] for k in ('draft', 'flags', 'question', 'questions', 'kind', 'query', 'shareable', 'search')}

    release_id, chosen = None, None
    if plan['shareable']:
        result, choice = None, None
        if plan['search']:
            q = {k: v for k, v in plan['query'].items() if v not in (None, '')}
            t = time.perf_counter()
            r = api.post('/catalog/search', json={'title': '', **q})
            res['catalog'] = {'query': q, 'ms': round((time.perf_counter() - t) * 1000), **reply(r)}
            if r.status_code == 200:
                result = r.json()
                if result.get('strength') == 'strong':
                    choice = result['candidates'][0]['ref']
            else:
                result = {'status': 'unavailable', 'candidates': []}
        res['preselected'] = choice
        draft = {**plan['draft']}
        declined: list[str] = []
        rel = ui('release', draft=draft, choice=choice, query=plan['query'], kind=plan['kind'], barcode=job.get('barcode'),
                 declined=declined, result=result)
        if rel['needsChoice']:
            choice = 'none'
            res['blocked_until_choice'] = True
        chosen = choice
        res['release_calls'] = []
        for _ in range(3):
            rel = ui('release', draft=draft, choice=choice, query=plan['query'], kind=plan['kind'],
                     barcode=job.get('barcode'), declined=declined, result=result)
            r = api.post('/releases', json=rel['body'])
            res['release_calls'].append({'request': rel['body'], **reply(r)})
            if r.status_code != 200:
                res['errors'].append({'step': 'release', **reply(r)})
                break
            out = r.json()
            if out['status'] == 'similar':
                declined += [s['id'] for s in out['similar']]
                continue
            if out['status'] != 'unavailable':
                release_id = out['release']['id']
            break

    # --- confirm -----------------------------------------------------------------------------------------------
    item = ui('item', draft=plan['draft'], releaseId=release_id, fields=fields)['item']
    r = api.post(f'/intake/jobs/{job_id}/confirm', json={'items': [item]})
    res['sent_item'] = item
    if r.status_code != 200:
        res['errors'].append({'step': 'confirm', **reply(r)})
        return res
    res['item_id'] = r.json()['items'][0]['id']
    res['checks'] = verify(db, uid, res, card, item, photo['id'], release_id, chosen)
    return res


def verify(db: Local, uid: str, res: dict, card: dict, sent: dict, photo_id: str, release_id: str | None,
           chosen: str | None) -> dict:
    """Reads the database and storage back. Every value must be true."""
    items = db.select('items', select='*', intake_job_id=f'eq.{res["job_id"]}')
    job = db.select('intake_jobs', select='status,item_id,owner_id', id=f'eq.{res["job_id"]}')[0]
    photos = db.select('photos', select='*', intake_job_id=f'eq.{res["job_id"]}')
    it = items[0] if items else {}
    ph = photos[0] if photos else {}
    checks = {
        'one_item': len(items) == 1,
        'item_owner': it.get('owner_id') == uid,
        'job_done_and_linked': job['status'] == 'done' and job['item_id'] == it.get('id') == res['item_id'],
        'category_from_card': it.get('category_id') == card['category_id'],
        'name_from_card': it.get('name') == card['name'].strip(),
        'values_saved_as_sent': all(it.get(k) == sent[k] for k in sent if k not in ('acquired_on', 'price_paid')),
        'release_link': it.get('release_id') == release_id,
        'one_photo_on_item': len(photos) == 1 and ph.get('id') == photo_id and ph.get('item_id') == it.get('id'),
        'photo_path_owned': str(ph.get('storage_path', '')).startswith(f'{uid}/'),
        'date_taken_kept': bool(ph.get('taken_at')),   # every one of the originals has one
    }
    f = db.http.get(f'/storage/v1/object/photos/{ph.get("storage_path")}')
    checks['photo_file_exists'] = f.status_code == 200
    if f.status_code == 200:
        with Image.open(io.BytesIO(f.content)) as im:
            checks['photo_no_metadata'] = not dict(im.getexif()) and not im.info.get('xmp')
            checks['photo_at_most_2048'] = max(im.size) <= 2048 and im.size == (ph['width'], ph['height'])
    if release_id and chosen:
        works = db.select('release_works', select='works(catalog_ref,title)', release_id=f'eq.{release_id}')
        checks['release_has_work'] = len(works) == 1
        if chosen != 'none':
            checks['work_is_the_chosen_one'] = bool(works) and works[0]['works']['catalog_ref'] == chosen
    return checks


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--fake', action='store_true', help='fake model, catalogs and embeddings: no cost, then removed')
    ap.add_argument('--test-dir', type=Path, default=common.DEFAULT_TEST_DIR, help='the feasibility test folder')
    ap.add_argument('--only', nargs='*', help='photo names, e.g. IMG_9269')
    ap.add_argument('--api-port', type=int, default=8011)
    ap.add_argument('--catalog-port', type=int, default=8013)
    ap.add_argument('--retry-failed', action='store_true', help='pay again for photos that failed in an earlier run')
    ap.add_argument('--edge', type=int, help="long edge in px sent to the model, instead of MODES['single'].edge "
                    '(768 at the time of writing); results go to their own folder, exports/s13/edge<N>/')
    ap.add_argument('--tag', help='results folder name under exports/s13/ (default: real, dry, or edge<N> with --edge)')
    ap.add_argument('--allow-dirty', action='store_true', help='run although others left rows in the shared catalog')
    args = ap.parse_args()
    tag = args.tag or (f'edge{args.edge}' if args.edge else 'real')
    run_dir = common.OUT / (f'dry-{tag}' if args.fake and tag != 'real' else 'dry' if args.fake else tag)
    run_dir.mkdir(parents=True, exist_ok=True)

    originals = sorted((args.test_dir / 'photos' / 'originals').glob('*.HEIC'))
    if args.only:
        originals = [p for p in originals if p.stem in args.only]
    if not originals:
        raise SystemExit('No photos found')

    local = local_env()
    env = {**os.environ, **local, 'PYTHONUTF8': '1', 'EMBEDDINGS_FAKE': 'false',
           'TMDB_URL': 'https://api.themoviedb.org/3', 'OPENLIBRARY_URL': 'https://openlibrary.org'}
    if args.fake:   # dummy keys: a dry run cannot spend anything even by mistake
        env.update(EMBEDDINGS_FAKE='true', OPENAI_API_KEY='sk-dry-run', TMDB_API_KEY='dry-run',
                   TMDB_URL=f'http://127.0.0.1:{args.catalog_port}/3',
                   OPENLIBRARY_URL=f'http://127.0.0.1:{args.catalog_port}/ol')
    db = Local(local)

    free_port(args.api_port)
    if args.fake:
        free_port(args.catalog_port)
    if running := other_workers():
        raise SystemExit(f'An intake worker is already running (process {", ".join(running)}); stop it first')
    if db.select('intake_jobs', select='id', status='in.(queued,processing)'):
        raise SystemExit('The local queue is not empty; this worker would process (and pay for) those jobs too')

    email = 's13-dry@example.com' if args.fake else 's13-eval@example.com'
    uid, token = db.user(email, common.OUT / 'test_users.json')
    ours = {uid}
    if WALK_USER in (common.read_json(common.OUT / 'test_users.json') or {}):
        ours.add(db.user(WALK_USER, common.OUT / 'test_users.json')[0])
    others = [r for r in db.select('releases', select='id,created_by') if r['created_by'] not in ours]
    cached = [r for r in db.select('catalog_cache', select='key') if r['key'].startswith(('tmdb:', 'ol:', 'work:'))]
    first_real = not (run_dir / 'results.json').exists()
    if not args.fake and not args.allow_dirty and (others or (first_real and cached)):
        raise SystemExit(f'The local shared catalog is not clean: {len(others)} releases by other users, {len(cached)} '
                         'cached catalog answers. They would change matches and duplicate suggestions.')

    previous = {r['photo']: r for r in (common.read_json(run_dir / 'results.json') or {}).get('photos', [])}
    started = datetime.now(timezone.utc).isoformat()
    api_log_start = (run_dir / 'api.log').stat().st_size if (run_dir / 'api.log').exists() else 0   # this run's lines follow
    logs = {n: (run_dir / f'{n}.log').open('a', encoding='utf-8') for n in ('api', 'worker', 'catalog')}
    procs: list[subprocess.Popen] = []

    def start(name: str, cmd: list[str], cwd: Path) -> subprocess.Popen:
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=logs[name], stderr=subprocess.STDOUT)
        procs.append(p)
        return p

    results: dict[str, dict] = dict(previous)
    try:
        if args.fake:
            start('catalog', [PY, '-m', 'uvicorn', 'app.fake_catalog:app', '--port', str(args.catalog_port)],
                  common.ROOT / 'backend')
        start('api', [PY, str(HERE / 'api_server.py'), '--port', str(args.api_port)], HERE)
        api = httpx.Client(base_url=f'http://127.0.0.1:{args.api_port}/api', timeout=60,
                           headers={'Authorization': f'Bearer {token}'})
        for _ in range(100):
            try:
                if api.get('/health').status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(0.2)
        else:
            raise SystemExit(f'The API did not start; see {run_dir / "api.log"}')
        walked = common.read_json(common.OUT / 'test_users.json') or {}
        if not args.fake and WALK_USER in walked:   # a browser walk's items point at this run's releases: clear it first
            walk_uid, walk_token = db.user(WALK_USER, common.OUT / 'test_users.json')
            with httpx.Client(base_url=api.base_url, timeout=60, headers={'Authorization': f'Bearer {walk_token}'}) as w:
                clean_own(db, w, walk_uid)
        clean_own(db, api, uid)
        categories = api.get('/categories').raise_for_status().json()
        worker = start('worker', [PY, str(HERE / 'worker_cached.py'), '--run-dir', str(run_dir)]
                       + (['--fake'] if args.fake else []) + (['--edge', str(args.edge)] if args.edge else []), HERE)

        for p in originals:
            before = previous.get(p.stem)
            if before and before.get('status') == 'failed' and not args.retry_failed and not args.fake:
                print(f'{p.stem}: failed in an earlier run, not retried (--retry-failed pays for it again)')
                continue
            if worker.poll() is not None:
                raise SystemExit(f'The worker stopped; see {run_dir / "worker.log"}')
            res = run_photo(p.stem, p, api, db, uid, run_dir, categories)
            # A replayed answer says nothing about speed: keep the timing of the run that really called the model.
            if res.get('replay') and before and not before.get('replay_timing_unknown'):
                res['timing'] = before.get('timing', res['timing'])
            elif res.get('replay'):
                res['replay_timing_unknown'] = True
            results[p.stem] = res
            common.write_json(run_dir / 'results.json', {'started': started, 'fake': args.fake, 'user_id': uid,
                                                         'photos': [results[k] for k in sorted(results)]})
            bad = [k for k, v in res.get('checks', {}).items() if not v]
            print(f'{p.stem}: {res.get("status")} attempts={res.get("attempts")} '
                  f'{(res.get("timing") or {}).get("upload_to_review_s")}s{" replay" if res.get("replay") else ""} '
                  f'item={"yes" if res.get("item_id") else "NO"} bad_checks={bad} '
                  f'errors={[e["step"] for e in res["errors"]]}', flush=True)
            reasons = ' '.join(res.get('job_errors', []))
            if 'HTTP 401' in reasons or 'HTTP 403' in reasons or 'HTTP 429' in reasons:
                raise SystemExit('OpenAI refused the key or the quota: stopped rather than keep trying')

        others_cache = db.select('catalog_calls', select='provider,outcome,http_status', user_id=f'eq.{uid}',
                                 called_at=f'gte.{started}')
        common.write_json(run_dir / 'catalog_calls.json', others_cache)
        if args.fake:   # leave the database as it was found
            clean_own(db, api, uid)
            db.delete('catalog_calls', user_id=f'eq.{uid}')
    finally:
        for p in reversed(procs):
            p.terminate()
        for p in procs:
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()
        for f in logs.values():
            f.close()
        if args.fake:
            for prefix in OWN_CACHE:
                db.delete('catalog_cache', key=f'like.{prefix}*', fetched_at=f'gte.{started}')
        if not args.fake:   # embedding costs are logged by the API: this run's lines only (F3 review: comparing the
            # whole log with the ledger's total, across every run folder, dropped the costs of a new folder's run)
            with (run_dir / 'api.log').open('rb') as f:
                f.seek(api_log_start)
                text = f.read().decode('utf-8', errors='replace')
            total = embedding_cost(text)
            if total > 0:
                common.record('embeddings', round(total, 8), run=run_dir.name)

    rows = [results[p.stem] for p in originals if p.stem in results]
    ok = [r for r in rows if r.get('item_id') and all(r.get('checks', {}).values())]
    times = [r['timing']['upload_to_review_s'] for r in rows if r.get('timing')]
    print(f'\n{len(ok)}/{len(originals)} saved with every check passing; median upload to review '
          f'{statistics.median(times) if times else "-"} s; spent so far ${common.spent():.4f}')


if __name__ == '__main__':
    main()
