"""sizes.py measures only the local database (RDB4 review: the first check was a substring match).

  ..\..\.venv\Scripts\python -m pytest -q scripts\rdb4_coverage   (from the repo root; no network, no database)
"""
import pytest

from sizes import is_local


@pytest.mark.parametrize('db', [
    'postgresql://postgres:postgres@127.0.0.1:54322/postgres',
    'postgresql://postgres:postgres@localhost:54322/postgres',
    'host=127.0.0.1 port=54322 dbname=postgres user=postgres',
])
def test_local_urls_are_accepted(db):
    assert is_local(db)


@pytest.mark.parametrize('db', [
    'postgresql://postgres:pw@db.example.supabase.co:5432/postgres?note=127.0.0.1',  # unparseable: refused
    'postgresql://postgres:pw@db.example.supabase.co:5432/postgres?application_name=127.0.0.1',
    'postgresql://postgres:pw@127.0.0.1.example.com:5432/postgres',
    'postgresql://postgres:pw@127.0.0.1,db.example.com:5432/postgres',
    'host=db.example.com hostaddr=127.0.0.1 dbname=postgres',
    'dbname=postgres user=postgres',
])
def test_anything_else_is_refused(db):
    assert not is_local(db)
