"""scripts/load_test_queue.py (S15b): it must never run against anything but a local Supabase, and its workers must never
be able to reach OpenAI, TMDB or UPCitemdb. The run itself needs the local stack (docs/LOAD_TEST.md); these two checks
need no network."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts' / 'load_test_queue.py'


def test_it_refuses_a_database_that_is_not_local():
    env = {**os.environ, 'SUPABASE_URL': 'https://example.supabase.co', 'SUPABASE_ANON_KEY': 'anon',
           'SUPABASE_SERVICE_ROLE_KEY': 'service'}
    r = subprocess.run([sys.executable, str(SCRIPT)], env=env, capture_output=True, text=True, timeout=60, cwd=ROOT)
    assert r.returncode != 0
    assert 'not a local Supabase' in (r.stderr + r.stdout)


def test_its_workers_are_fake_and_cannot_reach_a_paid_or_outside_service():
    src = SCRIPT.read_text(encoding='utf-8')
    assert "'--fake'" in src and "'app.worker'" in src
    for var in ("'OPENAI_API_KEY': ''", "'TMDB_API_KEY': ''", "'TMDB_URL': f'{NOTHING}/3'", "'UPCITEMDB_URL': f'{NOTHING}/prod/trial/lookup'"):
        assert var in src
    assert "NOTHING = 'http://127.0.0.1:9'" in src
    # and it checks the queue is empty first, since a worker claims any job
    assert "in.(queued,processing)" in src and "Refusing: the local queue already holds" in src


def _script():
    import importlib.util
    spec = importlib.util.spec_from_file_location('load_test_queue_under_test', SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


JOB = '11111111-1111-4111-8111-111111111111'


def test_the_checks_with_no_job_rows_report_fail_instead_of_crashing():
    """If every read came back empty (the jobs lost), the timing step must not crash on no rows: the checks just fail."""
    checks, extra = _script().evaluate([], [JOB], ['', ''], 2, 0.0)
    assert not all(checks.values()) and checks['all_jobs_present'] is False and checks['all_needs_review'] is False
    assert 'finished_after_seconds' not in extra and extra['claimed_per_worker'] == [0, 0]


def test_the_checks_pass_for_one_job_claimed_once_and_fail_for_one_claimed_twice():
    mod = _script()
    row = {'id': JOB, 'status': 'needs_review', 'attempts': 1, 'error': None, 'card': {'name': 'X'}, 'locked_by': None,
           'updated_at': '2026-12-04T10:00:01+00:00'}
    log = f'job {JOB}: claimed\nrunning with the FAKE model\n'
    checks, extra = mod.evaluate([row], [JOB], [log, 'running with the FAKE model\n'], 2, mod.when(row['updated_at']) - 1)
    assert all(checks.values()), checks
    assert extra['finished_after_seconds']['last'] == 1.0
    twice, _ = mod.evaluate([row], [JOB], [log, log], 2, 0.0)
    assert twice['no_job_claimed_by_two_workers'] is False and twice['every_job_claimed_once_in_the_logs'] is False


def test_a_failed_read_stops_the_run_with_its_error():
    import httpx
    import pytest
    mod = _script()
    http = httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(500, json={'message': 'boom'})))
    with pytest.raises(httpx.HTTPStatusError):
        mod.get_rows(http, 'http://x', {}, {'select': 'id'})
    src = SCRIPT.read_text(encoding='utf-8')
    assert "'limit': args.photos" in src and "'limit': 1000" not in src
