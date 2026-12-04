"""P2: barcodes read off photos, and the daily counters, with no network.

* The API takes one code (or null) per stack, in canonical form; a "Many items" photo never takes one, and one code
  goes with one stack. A job's reply offers the release its barcode found, in the scan page's shape.
* The worker looks a photo's code up before the model, through the scan page's own lookup (barcodes.find(): the shared
  catalog, the cache, then UPCitemdb within the budgets), as the job's owner, once per job. A miss, a spent budget or a
  failed lookup changes nothing; a scan miss is never looked up a second time.
* GET /api/limits/today: the caller's own counters, from the database as the user.

What the database itself does with them (the rules again, RLS, the counters' windows) is in tests/db/test_barcode_photos.py.
"""
import asyncio
import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from app import gtin
from app.db import service_db
from app.main import app
from app.worker import Worker, barcode_lookup
from test_api import AUTH, USER_A, FakeSupabase, client, use  # noqa: F401 (client is a fixture)
from test_barcodes import ITEM, LOTR, LOTR_EAN, World, upc_ok
from test_intake import CARD, CATEGORIES, JOB, P2, PHOTO, ROW, FakeDb, FakeOpenAI, FakeStorage, job, reply

MADE_UP = '200000004569'          # a made-up UPC-A (2xx: never a real product) with a valid check digit
MADE_UP_EAN = '0' + MADE_UP


# --- the API takes one code per stack ---------------------------------------------------------------------------

def test_codes_read_off_photos_go_to_the_database_one_per_stack_in_canonical_form(client):
    fake = use(client, FakeSupabase([(200, [{'id': JOB}, {'id': 'j2'}]), (200, [ROW])]))
    r = client.post('/api/intake/jobs', headers=AUTH, json={'stacks': [[PHOTO, P2], ['77777777-7777-4777-8777-000000000009']],
                                                           'mode': 'single', 'stack_barcodes': [None, MADE_UP]})
    assert r.status_code == 201, r.text
    sent = json.loads(fake.calls[0].content)
    assert sent['p_stack_barcodes'] == [None, MADE_UP_EAN] and 'p_barcode' not in sent


def test_no_code_read_sends_none(client):
    fake = use(client, FakeSupabase([(200, [{'id': JOB}]), (200, [ROW])]))
    r = client.post('/api/intake/jobs', headers=AUTH, json={'stacks': [[PHOTO]], 'mode': 'group', 'stack_barcodes': [None]})
    assert r.status_code == 201, r.text
    assert 'p_stack_barcodes' not in json.loads(fake.calls[0].content)


@pytest.mark.parametrize('body', [
    {'stacks': [[PHOTO]], 'mode': 'group', 'stack_barcodes': [MADE_UP]},                 # never on a Many-items photo
    {'stacks': [[PHOTO], [P2]], 'mode': 'single', 'stack_barcodes': [MADE_UP, MADE_UP_EAN]},  # one stack per code
    {'stacks': [[PHOTO], [P2]], 'mode': 'single', 'stack_barcodes': [MADE_UP]},           # one per stack
    {'stacks': [[PHOTO]], 'mode': 'single', 'stack_barcodes': ['200000004568']},          # check digit
    {'stacks': [[PHOTO]], 'mode': 'single', 'stack_barcodes': [MADE_UP], 'barcode': LOTR},  # not with a scan miss
    {'photo_ids': [PHOTO], 'mode': 'single', 'stack_barcodes': [MADE_UP]},                # stacks only
    {'stacks': [[PHOTO]], 'mode': 'single', 'stack_barcodes': ['1' * 41]},
])
def test_codes_read_off_photos_are_checked_before_the_database(client, body):
    fake = use(client, FakeSupabase())
    assert client.post('/api/intake/jobs', headers=AUTH, json=body).status_code == 422
    assert fake.calls == []


# --- the job's reply offers the release -------------------------------------------------------------------------

RELEASE = {'id': 'rel-1', 'barcode': LOTR_EAN, 'title': ITEM['title'], 'edition': None, 'format': None,
           'publisher': 'Warner', 'release_year': None, 'verified': False,
           'attributes': {'catalog': {'source': 'upcitemdb', 'category': 'Media > DVDs & Videos'}}, 'release_works': []}


def test_a_job_with_a_found_release_offers_it_in_the_scan_pages_shape(client):
    row = {**ROW, 'status': 'needs_review', 'barcode': LOTR_EAN, 'barcode_source': 'photo', 'barcode_lookup': 'found',
           'barcode_release': RELEASE}
    fake = use(client, FakeSupabase([(200, [row])]))
    got = client.get(f'/api/intake/jobs/{JOB}', headers=AUTH).json()
    hit = got['barcode_hit']
    assert hit['barcode'] == LOTR_EAN and hit['release']['id'] == 'rel-1' and hit['release']['works'] == []
    assert hit['hints']['kind'] == 'movie' and hit['hints']['format'] == '4K UHD'
    assert 'barcode_release' not in got and got['barcode_source'] == 'photo' and got['barcode_lookup'] == 'found'
    select = fake.calls[0].url.params['select']
    assert 'barcode_release:releases!intake_jobs_barcode_release_id_fkey(' in select and 'created_by' not in select


def test_a_job_without_a_found_release_offers_nothing(client):
    rows = [{**ROW, 'barcode': LOTR_EAN, 'barcode_source': 'scan_miss', 'barcode_release': None},
            {**ROW, 'barcode': LOTR_EAN, 'barcode_source': 'photo', 'barcode_lookup': 'not_found'},
            ROW]
    use(client, FakeSupabase([(200, rows)]))
    assert [j['barcode_hit'] for j in client.get('/api/intake/jobs', headers=AUTH).json()] == [None, None, None]


# --- the counters -----------------------------------------------------------------------------------------------

def test_limits_today_reads_the_callers_own_counters_as_the_user(client):
    row = {'photos_used': 150, 'photos_limit': 200, 'photos_next_at': '2026-12-04T15:00:00+00:00',
           'lookups_used': 10, 'lookups_next_at': None}
    fake = use(client, FakeSupabase([(200, [row])]))
    got = client.get('/api/limits/today', headers=AUTH).json()
    assert got == {'photos': {'used': 150, 'limit': 200, 'next_at': '2026-12-04T15:00:00+00:00'},
                   'barcode_lookups': {'used': 10, 'limit': 20, 'next_at': None, 'paused_until': None}}
    call = fake.calls[0]
    assert call.url.path.endswith('/rpc/intake_limits_today') and json.loads(call.content) == {}
    assert call.headers['authorization'] == 'Bearer good' and call.headers['apikey'] == 'anon-test'   # RLS applies


def test_limits_today_needs_a_signed_in_user(client):
    use(client, FakeSupabase())
    assert client.get('/api/limits/today').status_code == 401


# --- the worker's lookup: the scan page's order and budget, as the owner -----------------------------------------

def lookup_in(w: World, code=LOTR, *, fake=False, owner='owner-1'):
    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(w.handler)) as http:
            return await barcode_lookup(http, service_db(http), fake=fake)(gtin.parse(code), owner)
    return asyncio.run(go())


def test_the_shared_catalog_answers_first_with_no_outside_call():
    w = World()
    w.releases[LOTR_EAN] = {**RELEASE}
    got = lookup_in(w)
    assert (got['status'], got['source'], got['release']['id']) == ('found', 'releases', 'rel-1')
    assert w.upc_requests == [] and w.calls == [] and 'begin_catalog_call' not in w.rpc_args


def test_then_the_cache_then_the_provider_spending_the_owners_share():
    w = World()
    w.cache[f'upc:{LOTR_EAN}'] = {'key': f'upc:{LOTR_EAN}', 'response': {'found': True, 'product': {'title': 'Cached'}},
                                  'expires_at': '2999-01-01T00:00:00+00:00'}
    got = lookup_in(w)
    assert (got['status'], got['source']) == ('found', 'cache') and w.upc_requests == [] and w.calls == []

    w = World(upc=[upc_ok(ITEM)])
    got = lookup_in(w, owner='owner-2')
    assert (got['status'], got['source']) == ('found', 'upcitemdb')
    assert len(w.upc_requests) == 1 and w.calls == [{'user': 'owner-2', 'outcome': 'hit', 'http_status': 200,
                                                     'retry_after': None}]
    assert w.releases[LOTR_EAN]['created_by'] == 'owner-2'


def test_a_spent_budget_is_unavailable_with_no_outside_call():
    w = World(budget_error=('PT429', 'user', 'You have used your 20 barcode lookups for today'))
    got = lookup_in(w)
    assert got['status'] == 'unavailable' and w.upc_requests == []


def test_the_fake_worker_never_asks_the_real_catalog():
    w = World(upc=[upc_ok(ITEM)])
    got = lookup_in(w, fake=True)         # the default UPCITEMDB_URL is the real one
    assert got['status'] == 'unavailable' and w.upc_requests == [] and 'begin_catalog_call' not in w.rpc_args
    w = World()
    w.releases[LOTR_EAN] = {**RELEASE}
    assert lookup_in(w, fake=True)['status'] == 'found'       # the shared catalog still answers


# --- the worker's decisions -------------------------------------------------------------------------------------

class Lookups:
    def __init__(self, answer=None, error=None):
        self.answer, self.error, self.asked = answer, error, []

    async def __call__(self, bc, owner):
        self.asked.append((bc.code, owner))
        if self.error:
            raise self.error
        if isinstance(self.answer, list):   # one answer per call, in order
            return self.answer.pop(0)
        return self.answer


PHOTOS = [{'id': PHOTO, 'owner_id': USER_A, 'storage_path': f'{USER_A}/{PHOTO}.jpg'}]
FOUND = {'status': 'found', 'source': 'releases', 'release': {'id': 'rel-1'}}


def handle(lookups, j, fake=None, db=None, wait=0):
    db = db or FakeDb(PHOTOS)
    fake = fake or FakeOpenAI((200, reply(CARD)))
    asyncio.run(Worker(db, FakeStorage(), fake.client(), CATEGORIES, name='w1', barcodes=lookups,
                       lookup_wait_seconds=wait).handle(j))
    return db, fake


def photo_job(**over):
    return job(**{'barcode': MADE_UP_EAN, 'barcode_source': 'photo', 'barcode_lookup': None, **over})


def test_a_hit_is_written_with_the_card_and_the_model_still_reads_the_photos():
    lookups = Lookups(FOUND)
    db, fake = handle(lookups, photo_job())
    assert lookups.asked == [(MADE_UP_EAN, USER_A)]          # as the job's owner
    values = db.writes[0][1]
    assert values['status'] == 'needs_review' and values['card']['name'] == CARD['name']
    assert (values['barcode_lookup'], values['barcode_release_id']) == ('found', 'rel-1')
    assert len(fake.requests) == 1


@pytest.mark.parametrize('answer, error, outcome', [
    ({'status': 'not_found', 'source': 'upcitemdb'}, None, 'not_found'),
    ({'status': 'unavailable', 'reason': 'user'}, None, 'unavailable'),        # a spent budget
    (None, RuntimeError('database down'), 'unavailable'),                       # the lookup itself failed
])
def test_a_miss_a_spent_budget_or_a_failed_lookup_changes_nothing_but_the_outcome(answer, error, outcome):
    db, fake = handle(Lookups(answer, error), photo_job())
    values = db.writes[0][1]
    assert values['status'] == 'needs_review' and values['card']['name'] == CARD['name']
    assert values['barcode_lookup'] == outcome and 'barcode_release_id' not in values
    assert len(fake.requests) == 1


def test_a_scan_miss_is_never_looked_up_a_second_time():
    lookups = Lookups(FOUND)
    db, _ = handle(lookups, job(barcode=MADE_UP_EAN, barcode_source='scan_miss'))
    assert lookups.asked == [] and 'barcode_lookup' not in db.writes[0][1]


@pytest.mark.parametrize('j', [
    job(),                                                                       # no code
    photo_job(mode='group'),                                                     # never on a shelf photo
    photo_job(barcode_lookup='not_found'),                                       # an earlier attempt's final answer
    photo_job(barcode_lookup='found'),
])
def test_no_lookup_without_a_photo_code_or_after_one_already_ran(j):
    lookups = Lookups(FOUND)
    db, _ = handle(lookups, j, fake=FakeOpenAI((200, reply(CARD)), (200, reply({'items': [], 'visible_but_unidentifiable': 0, 'notes': None}))))
    assert lookups.asked == [] and 'barcode_lookup' not in db.writes[0][1]


def test_a_retry_after_a_model_error_keeps_the_lookup_so_it_is_not_spent_again():
    db, _ = handle(Lookups(FOUND), photo_job(attempts=1), fake=FakeOpenAI((200, reply('not json'))))
    values = db.writes[0][1]
    assert values['status'] == 'queued' and values['barcode_lookup'] == 'found' and values['barcode_release_id'] == 'rel-1'


def test_no_lookup_for_a_job_whose_photos_are_wrong():
    lookups = Lookups(FOUND)
    db, _ = handle(lookups, photo_job(), db=FakeDb([]))
    assert lookups.asked == [] and db.writes[0][1]['status'] == 'failed'


def test_the_worker_without_a_lookup_makes_the_card_as_before():
    db, _ = handle(None, photo_job())
    assert db.writes[0][1]['status'] == 'needs_review' and 'barcode_lookup' not in db.writes[0][1]


def test_the_api_lookup_still_answers_the_scan_page(client):
    w = World(upc=[upc_ok(ITEM)])
    app.state.http = httpx.AsyncClient(transport=httpx.MockTransport(w.handler))
    r = client.post('/api/barcodes/lookup', headers=AUTH, json={'code': LOTR})
    assert r.json()['status'] == 'found' and w.calls[0]['user'] == USER_A


# --- review finding 1: a busy minute or a spent budget is not the job's final answer -------------------------------

MINUTE = {'status': 'unavailable', 'reason': 'minute', 'message': 'Too many barcode lookups this minute'}


def test_at_the_per_minute_cap_the_worker_waits_and_asks_again():
    lookups = Lookups([MINUTE, MINUTE, FOUND])
    db, _ = handle(lookups, photo_job(), wait=0.01)
    assert len(lookups.asked) == 3
    values = db.writes[0][1]
    assert values['status'] == 'needs_review' and values['barcode_lookup'] == 'found'


def test_it_waits_only_so_long_then_makes_the_card_without_it(monkeypatch):
    import app.worker as worker
    monkeypatch.setattr(worker, 'LOOKUP_WAIT_LIMIT', 0.015)
    lookups = Lookups(MINUTE)
    db, _ = handle(lookups, photo_job(), wait=0.01)    # one wait fits in the limit, a second does not
    assert len(lookups.asked) == 2
    assert db.writes[0][1]['barcode_lookup'] == 'unavailable' and db.writes[0][1]['status'] == 'needs_review'


def test_unavailable_once_then_found_after_a_retry(monkeypatch):
    import app.worker as worker
    monkeypatch.setattr(worker, 'LOOKUP_WAIT_LIMIT', 0)   # no waiting: the next attempt is what asks again
    lookups = Lookups([MINUTE, FOUND])
    db, _ = handle(lookups, photo_job(attempts=1), fake=FakeOpenAI((200, reply('not json'))), wait=1)
    first = db.writes[0][1]
    assert first['status'] == 'queued' and first['barcode_lookup'] == 'unavailable'
    db, _ = handle(lookups, photo_job(attempts=2, barcode_lookup='unavailable'))
    assert db.writes[0][1]['barcode_lookup'] == 'found' and db.writes[0][1]['barcode_release_id'] == 'rel-1'
    assert len(lookups.asked) == 2


@pytest.mark.parametrize('reason', ['daily', 'user', 'cooldown', 'rate_limited', 'catalog_error'])
def test_a_spent_budget_or_a_busy_catalog_is_asked_again_on_the_next_attempt(reason):
    lookups = Lookups({'status': 'unavailable', 'reason': reason})
    db, _ = handle(lookups, photo_job(barcode_lookup='unavailable'), wait=0.01)
    assert len(lookups.asked) == 1 and db.writes[0][1]['barcode_lookup'] == 'unavailable'


# --- review finding 7: say when lookups are paused for everyone ---------------------------------------------------

def _calls(n, *, retry_after=None, start_hours_ago=20):
    now = datetime.now(timezone.utc)
    rows = [{'called_at': (now - timedelta(hours=start_hours_ago) + timedelta(minutes=i)).isoformat(), 'retry_after': None}
            for i in range(n)]
    if retry_after is not None:
        rows[-1]['retry_after'] = (now + retry_after).isoformat()
    return rows


def _paused(client, calls):
    row = {'photos_used': 0, 'photos_limit': 200, 'photos_next_at': None, 'lookups_used': 3, 'lookups_next_at': None}
    fake = use(client, FakeSupabase([(200, [row]), (200, calls)]))
    got = client.get('/api/limits/today', headers=AUTH).json()['barcode_lookups']
    budget = fake.calls[1]
    assert budget.url.path.endswith('/catalog_calls') and budget.headers['apikey'] == 'service-test'
    assert budget.url.params['provider'] == 'eq.upcitemdb' and 'user_id' not in budget.url.params['select']
    return got['paused_until']


def test_lookups_are_not_paused_while_the_app_has_budget(client):
    assert _paused(client, _calls(5)) is None


def test_lookups_are_paused_for_everyone_once_the_app_budget_is_spent_until_the_oldest_leaves(client):
    calls = _calls(90, start_hours_ago=20)
    until = datetime.fromisoformat(_paused(client, calls))
    assert until == datetime.fromisoformat(calls[0]['called_at']) + timedelta(days=1)


def test_lookups_are_paused_for_everyone_during_a_cool_down(client):
    until = datetime.fromisoformat(_paused(client, _calls(3, retry_after=timedelta(seconds=30))))
    assert timedelta(seconds=20) < until - datetime.now(timezone.utc) <= timedelta(seconds=30)
    assert _paused(client, _calls(3, retry_after=timedelta(seconds=-30))) is None    # a cool-down that is over
