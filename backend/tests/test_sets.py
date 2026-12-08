"""S15a's routes with no network: the Sets tab's list (one query as the user, signed mosaics, no storage paths), find
(catalog sets by name as the user; TMDB collections through the catalog service with its cache and budget, from the
F5 fixtures; one already made offered as that set; TMDB down still gives the catalog sets), add (a catalog set; a TMDB
collection made into a catalog set once from the catalog's facts, its films as F5 makes them; the same one twice is
one set), and make your own (names only, the user's token, refusals in plain words). The database side (RLS, one set
when two people add at once, progress counts) is tests/db/test_sets.py."""
import json
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

import httpx
import pytest

from app import catalog as catalog_module
from app.main import app
from test_api import AUTH, USER_A, client  # noqa: F401 (client is a fixture)

FIXTURES = json.loads((Path(__file__).parent / 'fixtures' / 'tmdb_collections.json').read_text(encoding='utf-8'))
SET_ID = '77777777-7777-4777-8777-777777777777'
ITEM = '33333333-3333-4333-8333-333333333333'
LOTR = 'tmdb_collection:119'


class SetsWorld:
    """Fake Supabase (auth, PostgREST, storage) and fake TMDB, recording who asked what with which key."""

    def __init__(self, *, catalog_sets=(), made_sets=(), existing=(), progress=(), tmdb_down=False,
                 created=True, added=True, create_error=None, turns=None):
        self.catalog_sets = list(catalog_sets)   # find_catalog_sets by query
        self.made_sets = list(made_sets)         # find_catalog_sets by external ids
        self.existing = list(existing)           # GET sets?source=...&external_id=... (service role)
        self.progress = list(progress)
        self.turns = dict(turns or {})             # U3: photo_turns by storage path
        self.tmdb_down, self.created, self.added, self.create_error = tmdb_down, created, added, create_error
        self.cache: dict[str, dict] = {}
        self.calls: list[tuple[str, str, dict | None, str]] = []   # (method, path, body, key)
        self.tmdb: list[httpx.Request] = []
        self.works: dict[str, dict] = {}

    def rpcs(self, name):
        return [(b, k) for m, p, b, k in self.calls if p == f'rpc/{name}']

    def handler(self, req: httpx.Request) -> httpx.Response:
        if req.url.host == 'api.themoviedb.org':
            self.tmdb.append(req)
            if self.tmdb_down:
                return httpx.Response(500, json={})
            path, query = req.url.path, unquote(req.url.params.get('query', ''))
            if path == '/3/search/collection':
                return httpx.Response(200, json=FIXTURES['search_collection'].get(query, {'page': 1, 'results': []}))
            if path.startswith('/3/collection/'):
                body = FIXTURES['collection'].get(path.rsplit('/', 1)[1])
                return httpx.Response(200, json=body) if body else httpx.Response(404, json={})
            raise AssertionError(f'unexpected TMDB call {req.url}')
        if req.url.path == '/auth/v1/user':
            return httpx.Response(200, json={'id': USER_A, 'email': 'a@example.com'})
        key = 'service' if req.headers['apikey'] == 'service-test' and req.headers['authorization'] == 'Bearer service-test' else 'user'
        body = json.loads(req.content) if req.content else None
        if req.url.path.startswith('/storage/v1/object/sign/'):
            self.calls.append((req.method, 'sign', body, key))
            return httpx.Response(200, json=[{'path': p, 'signedURL': f'/object/sign/photos/{p}?token=t'} for p in body['paths']])
        path, q = req.url.path.removeprefix('/rest/v1/'), req.url.params
        self.calls.append((req.method, path, body, key))
        if path == 'catalog_cache' and req.method == 'GET':
            row = self.cache.get(q['key'].removeprefix('eq.'))
            now = datetime.fromisoformat(q['expires_at'].removeprefix('gt.'))
            return httpx.Response(200, json=[row] if row and datetime.fromisoformat(row['expires_at']) > now else [])
        if path == 'catalog_cache' and req.method == 'POST':
            self.cache[body['key']] = body
            return httpx.Response(201)
        if path == 'catalog_calls':
            return httpx.Response(200, json=[])
        if path == 'sets' and req.method == 'GET':
            return httpx.Response(200, json=self.existing)
        name = path.removeprefix('rpc/')
        if name == 'begin_catalog_call':
            return httpx.Response(200, json=1)
        if name == 'find_catalog_sets':
            return httpx.Response(200, json=self.made_sets if body['p_external_ids'] else self.catalog_sets)
        if name == 'work_from_catalog':
            w = self.works.setdefault(body['p_ref'], {'id': f'work-{len(self.works) + 1}', 'title': body['p_title'],
                                                      'year': body['p_year'], 'kind': body['p_kind'], 'catalog_ref': body['p_ref']})
            return httpx.Response(200, json=w)
        if name == 'catalog_set_from_collection':
            return httpx.Response(200, json={'set_id': SET_ID, 'created': self.created})
        if name == 'add_to_my_sets':
            return httpx.Response(200, json=self.added)
        if name == 'create_private_set':
            if self.create_error:
                return httpx.Response(400, json=self.create_error)
            return httpx.Response(200, json=SET_ID)
        if name == 'set_progress':
            return httpx.Response(200, json=self.progress)
        if name == 'photo_turns':
            return httpx.Response(200, json=[{'storage_path': p, 'turn': t} for p, t in self.turns.items() if p in body['p_paths']])
        raise AssertionError(f'unexpected call {req.method} {req.url}')


def world(**kw) -> SetsWorld:
    w = SetsWorld(**kw)
    app.state.http = httpx.AsyncClient(transport=httpx.MockTransport(w.handler))
    return w


@pytest.fixture(autouse=True)
def no_backoff(monkeypatch):
    monkeypatch.setattr(catalog_module, 'BACKOFF_SECONDS', 0)


def catalog_row(name='The Lord of the Rings Collection', pieces=3, on_tab=False, source='tmdb_collection', ext='119', id_=SET_ID):
    return {'id': id_, 'name': name, 'source': source if ext else None, 'external_id': ext, 'pieces': pieces, 'on_tab': on_tab}


# --- the tab --------------------------------------------------------------------------------------------------------

def test_the_tab_lists_progress_with_signed_mosaics_as_the_user(client):
    path = f'{USER_A}/a.jpg'
    w = world(progress=[{'id': SET_ID, 'name': 'Trigun manga', 'mine': True, 'source': None, 'external_id': None,
                         'added_at': 't', 'total': 13, 'have': 8, 'need': 5, 'done': 62,
                         'mosaic_item_ids': [ITEM, ITEM], 'mosaic_names': ['Vol 1', 'Vol 2'], 'mosaic_paths': [path, None]}],
              turns={path: 90, f'{USER_A}/not-asked.jpg': 180})
    r = client.get('/api/sets', headers=AUTH)
    assert r.status_code == 200
    got = r.json()[0]
    assert (got['name'], got['have'], got['total'], got['need'], got['done'], got['mine']) == ('Trigun manga', 8, 13, 5, 62, True)
    assert got['mosaic'][0]['url'].endswith(f'{path}?token=t') and got['mosaic'][1]['url'] is None
    assert 'mosaic_paths' not in got and path not in json.dumps({k: v for k, v in got.items() if k != 'mosaic'})
    assert w.rpcs('set_progress') == [({'p_set_ids': None}, 'user')]   # one query, under RLS
    # U3: each mosaic photo with its turn, asked once after signing, as the user (RLS: only my photos' turns).
    assert [m['turn'] for m in got['mosaic']] == [90, 0]
    assert w.rpcs('photo_turns') == [({'p_paths': [path]}, 'user')]


# --- find -----------------------------------------------------------------------------------------------------------

def test_find_offers_catalog_sets_then_tmdb_collections_with_their_pieces(client):
    w = world(catalog_sets=[catalog_row('Lord of the Flies box', 2, ext=None, id_='s2')])
    r = client.post('/api/sets/find', headers=AUTH, json={'query': 'The Lord of the Rings'})
    assert r.status_code == 200, r.text
    out = r.json()
    assert out['status'] == 'ok'
    assert [(x['kind'], x['name'], x['pieces']) for x in out['results']] == [
        ('set', 'Lord of the Flies box', 2), ('collection', 'The Lord of the Rings Collection', 3)]   # announced film left out
    assert out['results'][1]['ref'] == LOTR and out['results'][1]['source'] == 'tmdb'
    assert w.rpcs('find_catalog_sets')[0] == ({'p_query': 'The Lord of the Rings', 'p_limit': 10, 'p_external_ids': None}, 'user')
    assert w.rpcs('find_catalog_sets')[1][0]['p_external_ids'] == ['119']
    assert len(w.rpcs('begin_catalog_call')) == 2                          # the budget, for each TMDB call
    assert all(k == 'service' for _, k in w.rpcs('begin_catalog_call'))
    # The same search again is answered from the cache: no TMDB call.
    before = len(w.tmdb)
    assert client.post('/api/sets/find', headers=AUTH, json={'query': 'The Lord of the Rings'}).json()['results'] == out['results']
    assert len(w.tmdb) == before


def test_find_offers_a_collection_already_made_as_that_set(client):
    world(made_sets=[catalog_row(on_tab=True)])
    out = client.post('/api/sets/find', headers=AUTH, json={'query': 'The Lord of the Rings'}).json()
    assert [(x['kind'], x['id'], x['on_tab'], x['pieces']) for x in out['results']] == [('set', SET_ID, True, 3)]


def test_find_still_gives_catalog_sets_when_tmdb_is_down(client):
    world(catalog_sets=[catalog_row('Lord set', 4, ext=None)], tmdb_down=True)
    out = client.post('/api/sets/find', headers=AUTH, json={'query': 'The Lord of the Rings'}).json()
    assert out['status'] == 'unavailable' and "can't be reached" in out['message']
    assert [x['name'] for x in out['results']] == ['Lord set']


def test_a_short_search_asks_only_the_database(client):
    w = world()
    assert client.post('/api/sets/find', headers=AUTH, json={'query': 'Lo'}).json() == {'results': [], 'status': 'ok', 'message': None}
    assert w.tmdb == [] and not w.rpcs('begin_catalog_call')


# --- add --------------------------------------------------------------------------------------------------------------

def test_adding_a_tmdb_collection_makes_the_catalog_set_from_the_catalogs_facts(client):
    w = world()
    r = client.post('/api/sets/add', headers=AUTH, json={'ref': LOTR})
    assert r.status_code == 200, r.text
    assert r.json() == {'set_id': SET_ID, 'added': True, 'created': True}
    made = w.rpcs('catalog_set_from_collection')
    assert len(made) == 1 and made[0][1] == 'service'
    assert made[0][0] == {'p_source': 'tmdb_collection', 'p_external_id': '119', 'p_name': 'The Lord of the Rings Collection',
                          'p_work_ids': ['work-1', 'work-2', 'work-3']}
    assert [b['p_ref'] for b, _ in w.rpcs('work_from_catalog')] == ['tmdb_movie:120', 'tmdb_movie:121', 'tmdb_movie:122']
    assert w.rpcs('add_to_my_sets') == [({'p_set_id': SET_ID}, 'user')]


def test_adding_a_collection_finds_the_films_a_box_already_made_by_their_tmdb_ids(client):
    """CK1: own a box linked to the trilogy's films (made by F5, keyed by tmdb_movie id); adding the collection uses
    those very works (found by ref, not by title), so no new work is made and the set counts the box's films."""
    w = world()
    for n, ref in enumerate(('tmdb_movie:120', 'tmdb_movie:121', 'tmdb_movie:122'), 1):
        w.works[ref] = {'id': f'box-film-{n}', 'title': 'from the box', 'year': None, 'kind': 'movie', 'catalog_ref': ref}
    assert client.post('/api/sets/add', headers=AUTH, json={'ref': LOTR}).status_code == 200
    assert len(w.works) == 3
    made = w.rpcs('catalog_set_from_collection')
    assert made[0][0]['p_work_ids'] == ['box-film-1', 'box-film-2', 'box-film-3']
    assert all(b['p_ref'].startswith('tmdb_movie:') and b['p_external_ids'] == {'tmdb_movie': int(b['p_ref'].split(':')[1])}
               for b, _ in w.rpcs('work_from_catalog'))


def test_a_collections_films_are_made_the_way_a_boxs_are():
    """One helper makes a box's films (F5) and a collection set's pieces (S15a), so they can't drift apart again."""
    from app import releases, sets
    assert sets.works_of_facts is releases.works_of_facts


def test_adding_the_same_collection_twice_is_one_set(client):
    w = world(existing=[{'id': SET_ID}], added=False)
    r = client.post('/api/sets/add', headers=AUTH, json={'ref': LOTR})
    assert r.json() == {'set_id': SET_ID, 'added': False, 'created': False}
    assert not w.rpcs('catalog_set_from_collection') and w.tmdb == []
    # And if another person made it between our look and our call, the database answers with theirs.
    w = world(created=False)
    assert client.post('/api/sets/add', headers=AUTH, json={'ref': LOTR}).json() == {'set_id': SET_ID, 'added': True, 'created': False}


def test_adding_a_catalog_set_by_id_goes_through_the_users_token(client):
    w = world()
    assert client.post('/api/sets/add', headers=AUTH, json={'set_id': SET_ID}).json() == \
        {'set_id': SET_ID, 'added': True, 'created': False}
    assert w.rpcs('add_to_my_sets') == [({'p_set_id': SET_ID}, 'user')] and w.tmdb == []


@pytest.mark.parametrize('body', [{}, {'ref': 'tmdb_movie:120'}, {'ref': LOTR, 'set_id': SET_ID}, {'ref': 'tmdb_collection:abc'}])
def test_add_takes_one_set_or_one_collection(client, body):
    w = world()
    assert client.post('/api/sets/add', headers=AUTH, json=body).status_code == 422
    assert w.calls == []


# --- make your own --------------------------------------------------------------------------------------------------

def test_make_your_own_sends_names_in_order_and_fills(client):
    w = world()
    pieces = [{'name': f'Volume {n}'} for n in range(1, 14)]
    pieces[2]['item_id'] = ITEM
    r = client.post('/api/sets', headers=AUTH, json={'name': ' Trigun manga ', 'pieces': pieces})
    assert r.status_code == 201 and r.json() == {'id': SET_ID}
    (sent, key), = w.rpcs('create_private_set')
    assert key == 'user' and sent['p_name'] == 'Trigun manga'
    assert [p['name'] for p in sent['p_pieces']] == [f'Volume {n}' for n in range(1, 14)]
    assert sent['p_pieces'][2] == {'name': 'Volume 3', 'item_id': ITEM} and 'item_id' not in sent['p_pieces'][0]
    assert not w.rpcs('work_from_catalog')   # a typed piece never makes a work


@pytest.mark.parametrize('body', [
    {'name': '', 'pieces': [{'name': 'A'}]},
    {'name': 'X', 'pieces': []},
    {'name': 'X', 'pieces': [{'name': '  '}]},
    {'name': 'X', 'pieces': [{'name': 'A', 'work_id': SET_ID}]},
    {'name': 'X', 'pieces': [{'name': 'A'}] * 501},
])
def test_make_your_own_refuses_bad_sets_before_the_database(client, body):
    w = world()
    assert client.post('/api/sets', headers=AUTH, json=body).status_code == 422
    assert w.calls == []


def test_another_users_thing_is_refused_in_plain_words(client):
    world(create_error={'code': '23503', 'message': 'insert or update violates foreign key', 'details': None})
    r = client.post('/api/sets', headers=AUTH, json={'name': 'X', 'pieces': [{'name': 'A', 'item_id': ITEM}]})
    assert r.status_code == 404 and r.json()['detail']['message'] == "One of those things isn't there any more."
