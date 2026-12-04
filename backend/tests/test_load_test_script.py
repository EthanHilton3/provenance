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
