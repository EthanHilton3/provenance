"""Catalog service, user-created releases and the duplicate check (S12), with no network: Supabase, TMDB, Open Library
and OpenAI's embeddings are one stateful fake, so the tests check what happens (which catalog was asked in which order,
what got cached, what was shared), not the exact HTTP.

What the database itself does (one work per catalog entry and one release when two people create at once, the lock
and re-check, hidden created_by, users unable to write) is proven against the real database in tests/db/test_catalog.py.
"""
import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest

from app import catalog as catalog_module
from app.catalog import loosen, norm_title, split_year, work_title
from app.config import get_settings
from app.embeddings import canonical_text, fake_vector, norm_format
from app.main import app
from app.upc import COMBOS
from test_api import AUTH, USER_A, client  # noqa: F401 (client is a fixture)

TMDB_KEY = 'tmdbtestkey0000000000000000000000'
MONONOKE = {'id': 128, 'title': 'Princess Mononoke', 'original_title': 'もののけ姫', 'release_date': '1997-07-12', 'popularity': 23.1}
AVATAR_2005 = {'id': 246, 'name': 'Avatar: The Last Airbender', 'original_name': 'Avatar: The Last Airbender',
               'first_air_date': '2005-02-21', 'popularity': 34.9}
AVATAR_2024 = {**AVATAR_2005, 'id': 82452, 'first_air_date': '2024-02-22', 'popularity': 38.9}
HOBBIT = {'key': '/works/OL27482W', 'title': 'The Hobbit', 'author_name': ['J.R.R. Tolkien'], 'first_publish_year': 1937,
          'edition_count': 482}


def tmdb(*results, status=200, headers=None):
    return status, {'page': 1, 'results': list(results)}, headers or {}


def ol(*docs):
    return 200, {'numFound': len(docs), 'docs': list(docs)}, {}


class World:
    """Fake Supabase (auth, catalog_cache, catalog_calls, the S12 functions) and fake TMDB, Open Library, OpenAI."""

    def __init__(self, tmdb=(), ol=(), openai=(), budget_error=None, create=None):
        self.tmdb, self.ol, self.openai = list(tmdb), list(ol), list(openai)
        self.requests: list[httpx.Request] = []          # to the outside catalogs, in order
        self.cache: dict[str, dict] = {}
        self.calls: list[dict] = []
        self.rpc_args: dict[str, list] = {}
        self.budget_error = budget_error
        self.create = create or {'status': 'created', 'release': {'id': 'rel-new', 'title': 'x', 'barcode': None},
                                 'similar': []}
        self.works: dict[str, dict] = {}

    def _outside(self, queue, req):
        self.requests.append(req)
        assert queue, f'unexpected call {req.url}'
        r = queue.pop(0)
        if isinstance(r, Exception):
            raise r
        return httpx.Response(r[0], json=r[1], headers=r[2])

    def handler(self, req: httpx.Request) -> httpx.Response:
        host = req.url.host
        if host == 'api.themoviedb.org':
            return self._outside(self.tmdb, req)
        if host == 'openlibrary.org':
            return self._outside(self.ol, req)
        if host == 'api.openai.com':
            return self._outside(self.openai, req)
        if req.url.path == '/auth/v1/user':
            return httpx.Response(200, json={'id': USER_A, 'email': 'a@example.com'})
        path, q = req.url.path.removeprefix('/rest/v1/'), req.url.params
        body = json.loads(req.content) if req.content else None
        assert req.headers['apikey'] == 'service-test', 'catalog work uses the service role'
        if path == 'catalog_cache' and req.method == 'GET':
            row = self.cache.get(q['key'].removeprefix('eq.'))
            now = datetime.fromisoformat(q['expires_at'].removeprefix('gt.'))
            return httpx.Response(200, json=[row] if row and datetime.fromisoformat(row['expires_at']) > now else [])
        if path == 'catalog_cache' and req.method == 'POST':
            self.cache[body['key']] = body
            return httpx.Response(201)
        if path == 'catalog_calls' and req.method == 'PATCH':
            self.calls[int(q['id'].removeprefix('eq.')) - 1].update(body)
            return httpx.Response(200, json=[])
        if path == 'release_works' and req.method == 'GET':   # a release's works with their position (F5)
            return httpx.Response(200, json=getattr(self, 'release_links', []))
        if path == 'works' and req.method == 'GET':
            wid = q['id'].removeprefix('eq.')
            return httpx.Response(200, json=[w for w in self.works.values() if w['id'] == wid])
        name = path.removeprefix('rpc/')
        self.rpc_args.setdefault(name, []).append(body)
        if name == 'begin_catalog_call':
            if self.budget_error:
                code, details = self.budget_error
                return httpx.Response(400, json={'code': code, 'details': details, 'message': 'Used up', 'hint': None})
            self.calls.append({'provider': body['p_provider'], 'user': body['p_user'], 'outcome': 'pending'})
            return httpx.Response(200, json=len(self.calls))
        if name == 'work_from_catalog':
            w = self.works.setdefault(body['p_ref'], {'id': f'work-{len(self.works) + 1}', 'title': body['p_title'],
                                                      'year': body['p_year'], 'kind': body['p_kind'], 'catalog_ref': body['p_ref']})
            return httpx.Response(200, json=w)
        if name == 'create_user_release':
            return httpx.Response(200, json=self.create)
        if name == 'link_release_work':
            return httpx.Response(200, json=self.link)
        raise AssertionError(f'unexpected call {req.method} {req.url}')

    def asked(self, host=None):
        return [r for r in self.requests if host is None or r.url.host == host]


@pytest.fixture(autouse=True)
def no_backoff(monkeypatch):
    monkeypatch.setattr(catalog_module, 'BACKOFF_SECONDS', 0)


def world(**kw) -> World:
    w = World(**kw)
    app.state.http = httpx.AsyncClient(transport=httpx.MockTransport(w.handler))
    return w


def search(client, **body):
    r = client.post('/api/catalog/search', headers=AUTH, json=body)
    assert r.status_code == 200, r.text
    return r.json()


# --- titles -------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize('raw, title, year', [
    ('Princess Mononoke (1997)', 'Princess Mononoke', 1997),     # what the feasibility test's model wrote
    ('Spirited Away', 'Spirited Away', None),
    ('Blade Runner 2049', 'Blade Runner 2049', None),             # a year in the name is part of the name
])
def test_split_year(raw, title, year):
    assert split_year(raw) == (title, year)


@pytest.mark.parametrize('raw, loose', [
    ('Nausicaa Of The Valley Of The Wind (Limited Edition Steelbook) (Blu-ray + DVD)', 'Nausicaa Of The Valley Of The Wind'),
    ('Spirited Away Steelbook Blu-ray', 'Spirited Away'),
    ('Star Trek: Stardate Collection (Blu-ray + Digital Copy) [Blu-ray]', 'Star Trek: Stardate Collection'),
    ("The Legend of Zelda: Tears of the Kingdom Collector's Edition - Nintendo Switch", 'The Legend of Zelda: Tears of the Kingdom'),
])
def test_loosen_strips_edition_and_format_words(raw, loose):
    assert loosen(raw) == loose


def test_norm_title():
    assert norm_title('Nausicaä of the Valley') == norm_title('nausicaa of the valley')
    assert norm_title('The Hobbit') == norm_title('hobbit') and norm_title('Tom & Jerry') == 'tom and jerry'


# --- ranking and strength: never link silently on a weak match ----------------------------------------------------

def test_exact_title_and_year_is_strong(client):
    w = world(tmdb=[tmdb(MONONOKE)])
    r = search(client, title='Princess Mononoke (1997)', kind='movie')
    assert r['status'] == 'ok' and r['step'] == 'exact' and r['strength'] == 'strong'
    assert r['candidates'][0] == {'ref': 'tmdb_movie:128', 'title': 'Princess Mononoke', 'year': 1997, 'kind': 'movie',
                                  'source': 'tmdb', 'detail': 'もののけ姫', 'score': 1.0, 'exact': True}
    sent = w.asked()[0]
    assert sent.url.path == '/3/search/movie'
    assert sent.url.params['query'] == 'Princess Mononoke' and sent.url.params['year'] == '1997'
    assert sent.url.params['api_key'] == TMDB_KEY and 'authorization' not in sent.headers
    assert sent.headers['user-agent'] == 'provenance-catalog/0.1'


def test_two_shows_with_one_title_are_weak_without_a_year(client):
    world(tmdb=[tmdb(AVATAR_2024, AVATAR_2005)])
    r = search(client, title='Avatar: The Last Airbender', kind='tv')
    assert r['strength'] == 'weak' and len(r['candidates']) == 2


def test_the_year_picks_between_them(client):
    world(tmdb=[tmdb(AVATAR_2005)])
    r = search(client, title='Avatar: The Last Airbender', kind='tv', year=2005)
    assert r['strength'] == 'strong' and r['candidates'][0]['ref'] == 'tmdb_tv:246'


def test_a_different_title_is_weak(client):
    world(tmdb=[tmdb({**MONONOKE, 'id': 9, 'title': 'Princess Mononoke: The Making Of', 'original_title': ''})])
    r = search(client, title='Princess Mononoke', kind='movie')
    assert r['strength'] == 'weak'


def test_film_or_show_asks_both(client):
    w = world(tmdb=[tmdb(), tmdb(AVATAR_2005)])
    r = search(client, title='Avatar: The Last Airbender', kind='screen')
    assert [q.url.path for q in w.asked()] == ['/3/search/movie', '/3/search/tv']
    assert r['candidates'][0]['kind'] == 'tv'


# --- fallback order -----------------------------------------------------------------------------------------------

def test_isbn_first_and_nothing_else_when_it_answers(client):
    w = world(ol=[ol(HOBBIT)])
    r = search(client, title='The Hobbit', kind='book', isbn='9780547928227')
    assert r['step'] == 'isbn' and r['strength'] == 'strong' and r['candidates'][0]['ref'] == 'ol_work:OL27482W'
    assert [dict(q.url.params) for q in w.asked()] == [{'q': 'isbn:9780547928227', 'fields': 'key,title,author_name,first_publish_year,edition_count', 'limit': '3'}]
    assert r['sources'] == ['open_library']


def test_isbn_miss_then_exact_title_then_loose_then_nothing(client):
    w = world(ol=[ol(), ol(), ol()])
    r = search(client, title='The Hobbit (Deluxe Edition) Hardcover', kind='book', isbn='9780547928227')
    asked = [q.url.params.get('q') or q.url.params.get('title') for q in w.asked()]
    assert asked == ['isbn:9780547928227', 'The Hobbit (Deluxe Edition) Hardcover', 'The Hobbit']
    assert r['status'] == 'ok' and r['step'] == 'none' and r['candidates'] == []


def test_loose_title_answers_when_the_exact_one_does_not(client):
    w = world(tmdb=[tmdb(), tmdb(MONONOKE)])
    r = search(client, title='Princess Mononoke [Blu-ray] Steelbook (1997)', kind='movie')
    first, second = w.asked()
    assert first.url.params['query'] == 'Princess Mononoke [Blu-ray] Steelbook' and first.url.params['year'] == '1997'
    assert second.url.params['query'] == 'Princess Mononoke' and 'year' not in second.url.params
    assert r['step'] == 'loose' and r['strength'] == 'strong'


def test_a_wrong_year_falls_back_to_no_year(client):
    w = world(tmdb=[tmdb(), tmdb(MONONOKE)])
    r = search(client, title='Princess Mononoke', kind='movie', year=2018)   # the disc's year, not the film's
    assert 'year' not in w.asked()[1].url.params
    assert r['step'] == 'loose' and r['strength'] == 'weak'                  # the year disagrees: not preselected


@pytest.mark.parametrize('kind', ['game', 'other', None])
def test_other_kinds_skip_the_catalog(client, kind):
    w = world()
    r = search(client, title='The Legend of Zelda: Tears of the Kingdom', kind=kind)
    assert r == {'status': 'skipped', 'step': 'none', 'strength': None, 'sets': False, 'candidates': [], 'sources': [],
                 'message': None}
    assert w.requests == [] and w.calls == []


# --- cache --------------------------------------------------------------------------------------------------------

def test_answers_are_cached_and_reused(client):
    w = world(tmdb=[tmdb(MONONOKE)])
    first = search(client, title='Princess Mononoke', kind='movie', year=1997)
    again = search(client, title='Princess Mononoke', kind='movie', year=1997)
    assert first == again and len(w.asked()) == 1 and len(w.calls) == 1
    row = w.cache['tmdb:movie:search:princess mononoke:1997']
    ttl = datetime.fromisoformat(row['expires_at']) - datetime.fromisoformat(row['fetched_at'])
    assert ttl == timedelta(days=30)
    assert w.cache['work:tmdb_movie:128']['response']['title'] == 'Princess Mononoke'   # each candidate, by its ref
    assert TMDB_KEY not in json.dumps(w.cache)


def test_empty_answers_are_cached_for_a_week(client):
    w = world(tmdb=[tmdb(), tmdb()])
    search(client, title='Nothing Like This', kind='movie')
    row = w.cache['tmdb:movie:search:nothing like this:']
    assert datetime.fromisoformat(row['expires_at']) - datetime.fromisoformat(row['fetched_at']) == timedelta(days=7)


# --- catalog down or rate limited: intake still works -------------------------------------------------------------

def test_429_is_unavailable_not_cached_and_pauses(client):
    w = world(tmdb=[tmdb(status=429, headers={'Retry-After': '30'})])
    r = search(client, title='Princess Mononoke', kind='movie')
    assert r['status'] == 'unavailable' and r['message'] and r['candidates'] == []
    assert not w.cache and len(w.asked()) == 1          # one 429 stops the search: the loose step doesn't hammer it
    call = w.calls[0]
    assert call['outcome'] == 'rate_limited' and call['http_status'] == 429 and call['provider'] == 'tmdb'
    wait = datetime.fromisoformat(call['retry_after']) - datetime.now(timezone.utc)
    assert timedelta(seconds=25) < wait <= timedelta(seconds=30)


def test_one_timeout_is_retried(client):
    w = world(tmdb=[httpx.ReadTimeout('slow'), tmdb(MONONOKE)])
    r = search(client, title='Princess Mononoke', kind='movie', year=1997)
    assert r['strength'] == 'strong' and len(w.asked()) == 2 and w.calls[0]['outcome'] == 'hit'


@pytest.mark.parametrize('replies', [
    [(500, {}, {}), (503, {}, {})],
    [httpx.ConnectError('down'), httpx.ConnectError('down')],
    [(200, ['not the shape'], {})],
])
def test_errors_are_unavailable_and_never_cached(client, replies, caplog):
    w = world(tmdb=replies)
    caplog.set_level(logging.DEBUG)
    r = search(client, title='Princess Mononoke', kind='movie')
    assert r['status'] == 'unavailable' and not w.cache and w.calls[0]['outcome'] == 'error'
    assert TMDB_KEY not in caplog.text and 'api_key' not in caplog.text


@pytest.mark.parametrize('code, details', [('PT429', 'user'), ('PT503', 'cooldown')])
def test_spent_budget_is_unavailable_without_asking(client, code, details):
    w = world(budget_error=(code, details))
    r = search(client, title='Princess Mononoke', kind='movie')
    assert r['status'] == 'unavailable' and w.requests == []


def test_open_library_down_is_unavailable(client):
    world(ol=[(502, {}, {}), (502, {}, {})])
    assert search(client, title='The Hobbit', kind='book')['status'] == 'unavailable'


def test_search_takes_only_its_fields(client):
    world()
    assert client.post('/api/catalog/search', headers=AUTH, json={'title': 'x', 'kind': 'movie', 'user_id': 'b'}).status_code == 422
    assert client.post('/api/catalog/search', headers=AUTH, json={'title': 'x', 'kind': 'book', 'isbn': '123'}).status_code == 422
    assert client.post('/api/catalog/search', json={'title': 'x'}).status_code == 401


# --- user-created releases ----------------------------------------------------------------------------------------

def embedding_reply(n=1):
    return 200, {'data': [{'index': i, 'embedding': [0.01] * 512} for i in range(n)], 'usage': {'total_tokens': 17}}, {}


def create(client, **body):
    return client.post('/api/releases', headers=AUTH, json=body)


def test_the_work_comes_from_the_catalog_not_the_client(client):
    w = world(tmdb=[tmdb(MONONOKE)], openai=[embedding_reply()])
    search(client, title='Princess Mononoke', kind='movie', year=1997)          # caches the candidate by its ref
    r = create(client, title='Princess Mononoke', format='bluray', edition='Steelbook', work={'ref': 'tmdb_movie:128'})
    assert r.status_code == 200, r.text
    made = w.rpc_args['work_from_catalog'][0]
    assert made['p_title'] == 'Princess Mononoke' and made['p_year'] == 1997 and made['p_kind'] == 'movie'
    assert made['p_external_ids'] == {'tmdb_movie': 128} and made['p_created_by'] == USER_A
    assert create(client, title='x', work={'ref': 'tmdb_movie:128', 'title': 'Spam'}).status_code == 422


def test_a_ref_not_seen_before_is_fetched_from_the_catalog(client):
    w = world(tmdb=[(200, MONONOKE, {})], openai=[embedding_reply()])
    assert create(client, title='Princess Mononoke', work={'ref': 'tmdb_movie:128'}).status_code == 200
    assert w.asked()[0].url.path == '/3/movie/128'
    assert w.rpc_args['work_from_catalog'][0]['p_title'] == 'Princess Mononoke'


def test_only_catalog_facts_are_shared(client):
    w = world(openai=[embedding_reply()])
    for private in ({'notes': 'birthday gift'}, {'price_paid': 20}, {'occasion_id': USER_A}, {'giver_id': USER_A},
                    {'givers': [{'person': USER_A}]},
                    {'photo_ids': [USER_A]}, {'location': 'shelf'}, {'condition_grade': 'good'}, {'created_by': USER_A}):
        assert create(client, title='Spirited Away', **private).status_code == 422
    assert w.rpc_args == {}
    r = create(client, title='Spirited Away', format='Blu-ray', edition='Steelbook',
               work={'new': {'title': 'Spirited Away', 'year': 2001, 'kind': 'movie'}})
    assert r.status_code == 200, r.text
    sent = w.rpc_args['create_user_release'][0]
    assert set(sent) == {'p_title', 'p_format', 'p_edition', 'p_barcode', 'p_embedding', 'p_work_id', 'p_new_work',
                         'p_created_by', 'p_max_distance', 'p_declined', 'p_work_ids', 'p_msrp', 'p_msrp_currency'}
    assert sent['p_work_ids'] is None and sent['p_msrp'] is None   # R1: full price only when sent
    assert sent['p_new_work'] == {'title': 'Spirited Away', 'year': 2001, 'kind': 'movie'}
    assert sent['p_created_by'] == USER_A and sent['p_max_distance'] == get_settings().duplicate_max_distance
    embedded = json.loads(w.asked('api.openai.com')[0].content)
    assert embedded == {'model': 'text-embedding-3-small', 'dimensions': 512, 'encoding_format': 'float',
                        'input': ['title: Spirited Away | format: Blu-ray | edition: Steelbook | year: 2001']}
    assert 'sk-test-not-a-real-key' in w.asked('api.openai.com')[0].headers['authorization']


def test_similar_release_is_offered_and_nothing_is_made(client):
    similar = [{'id': 'rel-old', 'barcode': None, 'title': 'Spirited Away', 'edition': 'Steelbook', 'format': 'Blu-ray',
                'release_year': None, 'work_title': 'Spirited Away', 'work_year': 2001, 'distance': 0.0123456}]
    w = world(openai=[embedding_reply()], create={'status': 'similar', 'release': None, 'similar': similar})
    r = create(client, title='spirited away', format='Blu-ray', edition='steel book').json()
    assert r['status'] == 'similar' and r['release'] is None
    assert r['similar'][0]['id'] == 'rel-old' and r['similar'][0]['distance'] == 0.0123
    # "No, mine is different": the same request with it declined; the vector comes from the cache this time
    w.create = {'status': 'created', 'release': {'id': 'rel-new', 'title': 'spirited away'}, 'similar': []}
    r = create(client, title='spirited away', format='Blu-ray', edition='steel book', declined=[USER_A]).json()
    assert r['status'] == 'created' and w.rpc_args['create_user_release'][1]['p_declined'] == [USER_A]
    assert len(w.asked('api.openai.com')) == 1


def test_duplicate_check_down_means_no_shared_release(client):
    w = world(openai=[(500, {'error': {'message': 'Incorrect API key sk-test-xxxx'}}, {})])
    r = create(client, title='Spirited Away', format='Blu-ray').json()
    assert r['status'] == 'unavailable' and r['release'] is None and 'still be saved' in r['message']
    assert 'create_user_release' not in w.rpc_args


def test_with_a_barcode_the_index_guards_even_without_the_check(client):
    w = world(openai=[httpx.ConnectError('down')], create={'status': 'existing', 'release': {'id': 'rel-1'}, 'similar': []})
    r = create(client, title='Code Geass', barcode='704400025105').json()
    assert r['status'] == 'existing'
    sent = w.rpc_args['create_user_release'][0]
    assert sent['p_barcode'] == '0704400025105' and sent['p_embedding'] is None
    assert create(client, title='x', barcode='045496600397').status_code == 422     # check digit


def test_embedding_cap_is_unavailable(client):
    w = world(budget_error=('PT429', 'user'))
    r = create(client, title='Spirited Away').json()
    assert r['status'] == 'unavailable' and w.requests == []


def test_fake_embeddings_only_against_local_supabase(client, monkeypatch):
    world()
    monkeypatch.setattr(get_settings(), 'embeddings_fake', True)
    with pytest.raises(RuntimeError):
        create(client, title='Spirited Away')


# --- linking a work to a barcode release --------------------------------------------------------------------------

def test_link_work_to_a_release_without_one(client):
    w = world(tmdb=[(200, MONONOKE, {})])
    w.link = {'work_id': 'work-1', 'linked': True}
    r = client.post('/api/releases/44444444-4444-4444-8444-444444444444/work', headers=AUTH, json={'ref': 'tmdb_movie:128'}).json()
    mononoke = {'id': 'work-1', 'title': 'Princess Mononoke', 'year': 1997, 'kind': 'movie', 'catalog_ref': 'tmdb_movie:128'}
    assert r == {'linked': True, 'work': mononoke, 'works': [mononoke]}


def test_a_release_keeps_the_work_it_has(client):
    w = world(tmdb=[(200, MONONOKE, {})])
    w.works['tmdb_movie:81'] = {'id': 'work-9', 'title': 'Nausicaä', 'year': 1984, 'kind': 'movie', 'catalog_ref': 'tmdb_movie:81'}
    w.link = {'work_id': 'work-9', 'linked': False}
    r = client.post('/api/releases/44444444-4444-4444-8444-444444444444/work', headers=AUTH, json={'ref': 'tmdb_movie:128'}).json()
    assert r['linked'] is False and r['work']['id'] == 'work-9'


def test_link_with_the_catalog_down_is_503(client):
    world(tmdb=[(500, {}, {}), (500, {}, {})])
    r = client.post('/api/releases/44444444-4444-4444-8444-444444444444/work', headers=AUTH, json={'ref': 'tmdb_movie:128'})
    assert r.status_code == 503 and 'without linking' in r.json()['detail']['message']


# --- canonical text and the fake vectors --------------------------------------------------------------------------

def test_canonical_text():
    assert canonical_text('Dune', 'paperback', None, 1990) == canonical_text('Dune', 'Paperback', 'standard', 1990)
    assert canonical_text('Zelda', 'Nintendo Switch', '', None) == 'title: Zelda | format: Switch | edition: Standard | year: unknown'
    assert norm_format('4K Ultra HD + Blu-ray') == '4K UHD + Blu-ray' and norm_format('hardback') == 'Hardcover'
    # F6: a combo pack is its own release, so its text differs from the plain disc's (the format rule keeps them apart).
    assert canonical_text('Dune', 'Blu-ray + DVD') == 'title: Dune | format: Blu-ray + DVD | edition: Standard | year: unknown'
    assert canonical_text('Dune', 'Blu-ray + DVD') != canonical_text('Dune', 'Blu-ray')


def test_fake_vectors_put_shared_words_close():
    def dist(a, b):
        return 1 - sum(x * y for x, y in zip(fake_vector(a), fake_vector(b)))
    same = dist(canonical_text('Spirited Away', 'Blu-ray'), canonical_text('spirited away', 'Blu-ray'))
    other = dist(canonical_text('Spirited Away', 'Blu-ray'), canonical_text('Princess Mononoke', 'DVD'))
    assert same < 1e-9 and other > 0.3


# --- the title a new shared work takes (F2) -------------------------------------------------------------------------

# The shapes of S13's five search strings that became shared works, with other titles.
@pytest.mark.parametrize('raw, kind, title', [
    ('The Legend of Zelda: Breath of the Wild Nintendo Switch 2', 'game', 'The Legend of Zelda: Breath of the Wild'),
    ('Metroid Prime: Remastered!! Nintendo GameCube', 'game', 'Metroid Prime: Remastered!!'),
    ('The Hobbit film trilogy', 'movie', 'The Hobbit'),
    ('Digimon Adventure tri 4-Movie Collection Blu-ray', 'movie', 'Digimon Adventure tri'),
    ('Digimon Collector’s Set 4 Films DVD Miramax', 'movie', 'Digimon'),
])
def test_s13_shaped_search_strings_give_clean_titles(raw, kind, title):
    assert work_title(raw, kind) == title


@pytest.mark.parametrize('raw, kind, title', [
    ('Pikmin 3 GameCube', 'game', 'Pikmin 3'),
    ('Pikmin 3 - Nintendo Switch', 'game', 'Pikmin 3'),
    ("Pikmin 3 Collector's Edition (Nintendo Switch)", 'game', 'Pikmin 3'),
    ('Spirited Away (Blu-ray + DVD) GKIDS', 'movie', 'Spirited Away'),
    ('Spirited Away (2001)', 'movie', 'Spirited Away'),
    ('Avatar: The Last Airbender The Complete Series', 'tv', 'Avatar: The Last Airbender'),
    ('The Lord of the Rings: The Motion Picture Trilogy 4K Ultra HD', 'movie', 'The Lord of the Rings'),
    ('The Hobbit Deluxe Edition Hardcover', 'book', 'The Hobbit'),
    ('Pikmin 3 Nintendo GameCube game disc', 'game', 'Pikmin 3'),
    ('Pikmin 3 Nintendo Switch game card', 'game', 'Pikmin 3'),
    ('Pikmin 3 - Switch', 'game', 'Pikmin 3'),
    ('Pikmin 3 (Switch)', 'game', 'Pikmin 3'),
    ('Harry Potter The Complete 8-Film Collection', 'movie', 'Harry Potter'),
    ('Spirited Away DVD and Blu-ray', 'movie', 'Spirited Away'),
    ('Spirited Away Blu-ray + DVD + Digital', 'movie', 'Spirited Away'),
])
def test_copy_words_come_off_the_end(raw, kind, title):
    assert work_title(raw, kind) == title


@pytest.mark.parametrize('title, kind', [
    ('Mario Kart Wii', 'game'), ('Mario Kart 8 Deluxe', 'game'), ('Super Smash Bros. Ultimate', 'game'),
    ('Super Smash Bros. for Nintendo 3DS', 'game'), ('Sonic CD', 'game'), ('1-2-Switch', 'game'),
    ('Halo: The Master Chief Collection', 'game'), ('Spyro Reignited Trilogy', 'game'),
    ('Grimm: Complete Collection', 'book'), ('The Switch', 'movie'), ('The Lego Movie', 'movie'),
    ('Ultimate Avengers', 'movie'), ('(500) Days of Summer', 'movie'),
    ('Birdman or (The Unexpected Virtue of Ignorance)', 'movie'), ('Blade Runner 2049', 'movie'),
    ('Kill Switch', 'game'), ('1 2 Switch', 'game'), ('Guns and Roses', 'movie'), ('Fear and Hunger Digital', 'movie'),
])
def test_names_that_look_like_copy_words_stay_whole(title, kind):
    assert work_title(title, kind) == title


@pytest.mark.parametrize('raw, kind', [('Blu-ray', 'movie'), ('[Blu-ray] Box Set', 'movie'), ('Nintendo Switch', 'game'), ('', None)])
def test_nothing_but_copy_words_is_no_title(raw, kind):
    assert work_title(raw, kind) == ''


def test_the_loose_search_drops_set_words_for_screens_only(client):
    assert loosen('The Hobbit film trilogy', 'movie') == 'The Hobbit'
    assert loosen('Digimon Collector’s Set 4 Films DVD Miramax', 'screen') == 'Digimon'
    assert loosen('The Hobbit Trilogy', 'book') == 'The Hobbit Trilogy'
    w = world(tmdb=[tmdb(), tmdb(MONONOKE), tmdb()])   # then TMDB's collections (F5): none here, and no fallback
    r = search(client, title='Princess Mononoke 2-Movie Collection', kind='movie')
    assert w.asked()[1].url.params['query'] == 'Princess Mononoke' and r['step'] == 'loose'
    assert [q.url.params['query'] for q in w.asked()[2:]] == ['Princess Mononoke']


LOTR_1978 = {'id': 123, 'title': 'The Lord of the Rings', 'original_title': 'The Lord of the Rings', 'release_date': '1978-11-15',
             'popularity': 9.0}
LOTR_FILMS = [{'id': i, 'title': f'The Lord of the Rings: {name}', 'original_title': '', 'release_date': f'{y}-12-19',
               'popularity': 80.0} for i, name, y in ((120, 'The Fellowship of the Ring', 2001), (121, 'The Two Towers', 2002),
                                                        (122, 'The Return of the King', 2003))]


@pytest.mark.parametrize('title', ['The Lord of the Rings film trilogy',
                                   'The Lord of the Rings: The Motion Picture Trilogy 4K Ultra HD'])
def test_a_set_matching_one_film_by_its_franchise_name_is_weak(client, title):
    """EVALUATION fix 9 (F3): both search texts the model wrote for the trilogy loosened to "The Lord of the Rings",
    which is exactly the 1978 film's title. That film is shown, but never preselected for the set."""
    w = world(tmdb=[tmdb(), tmdb(LOTR_1978, *LOTR_FILMS), tmdb()])   # no collection found here (F5's tests have one)
    r = search(client, title=title, kind='movie')
    assert w.asked()[1].url.params['query'] == 'The Lord of the Rings'
    assert r['step'] == 'loose' and r['candidates'][0]['ref'] == 'tmdb_movie:123' and r['candidates'][0]['exact']
    assert r['strength'] == 'weak'


def test_packaging_words_alone_still_allow_a_strong_loose_match(client):
    w = world(tmdb=[tmdb(), tmdb(MONONOKE)])
    r = search(client, title='Princess Mononoke Steelbook', kind='movie')
    assert w.asked()[1].url.params['query'] == 'Princess Mononoke'
    assert r['step'] == 'loose' and r['strength'] == 'strong'


@pytest.mark.parametrize('title, kind, a_set', [
    ('The Lord of the Rings film trilogy', 'movie', True),
    ('Pokémon Diamond and Pearl 4-Movie Collection Blu-ray', 'movie', True),
    ('Pokémon Collector’s Set 4 Films DVD Miramax', 'screen', True),
    ('Toy Story (3-Movie Collection) [Blu-ray]', 'movie', True),
    ('Princess Mononoke [Blu-ray] Steelbook', 'movie', False),
    ('Spirited Away (Limited Edition) DVD GKIDS', 'movie', False),
    ('Dragon Ball Z', 'tv', False),
    ('The Hobbit Trilogy', 'book', False),
])
def test_names_a_set(title, kind, a_set):
    assert catalog_module.names_a_set(title, kind) is a_set


def test_a_new_work_takes_the_cleaned_title(client):
    w = world(openai=[embedding_reply()])
    r = create(client, title='Pikmin 3', format='Switch', work={'new': {'title': 'Pikmin 3 Nintendo Switch', 'kind': 'game'}})
    assert r.status_code == 200, r.text
    sent = w.rpc_args['create_user_release'][0]
    assert sent['p_new_work'] == {'title': 'Pikmin 3', 'year': None, 'kind': 'game'}
    assert sent['p_title'] == 'Pikmin 3' and sent['p_work_id'] is None


def test_a_title_of_copy_words_makes_a_release_with_no_work(client):
    w = world(openai=[embedding_reply()])
    r = create(client, title='Mystery disc', work={'new': {'title': 'Blu-ray Box Set', 'year': 2001, 'kind': 'movie'}})
    assert r.status_code == 200, r.text
    sent = w.rpc_args['create_user_release'][0]
    assert sent['p_new_work'] is None and sent['p_work_id'] is None
    assert 'year: 2001' in json.loads(w.asked('api.openai.com')[0].content)['input'][0]


def test_the_work_title_preview_matches_what_is_saved_and_touches_nothing(client):
    w = world()
    ask = lambda **body: client.post('/api/releases/work-title', headers=AUTH, json=body)
    assert ask(title='Pikmin 3 Nintendo Switch', kind='game').json() == {'title': 'Pikmin 3'}
    assert ask(title='Blu-ray', kind='movie').json() == {'title': None}
    assert ask(title='x', kind='screen').status_code == 422
    assert client.post('/api/releases/work-title', json={'title': 'x'}).status_code == 401
    assert w.requests == [] and w.rpc_args == {}


# --- format spellings (the shared release's format) -------------------------------------------------------------------

def listed_options():
    tree = json.loads((Path(__file__).parents[2] / 'supabase' / 'category_tree.json').read_text(encoding='utf-8'))
    found = list(tree['fields']['platform']['options'])

    def walk(node):
        if isinstance(node, dict):
            if node.get('key') == 'format':
                found.extend(node.get('options') or [])
            node = list(node.values())
        if isinstance(node, list):
            for child in node:
                walk(child)
    walk(tree['categories'])
    assert {'HD DVD', 'Mass market', 'Sega CD', 'Game Boy Color', '4K UHD'} <= set(found)
    return found


@pytest.mark.parametrize('option', listed_options())
def test_a_listed_format_or_platform_comes_out_unchanged(option):
    assert norm_format(option) == option
    if option != 'Other':
        assert norm_format(option.lower()) == option


@pytest.mark.parametrize('written, ours', [
    ('4K Ultra HD Blu-ray', '4K UHD'), ('bluray', 'Blu-ray'), ('Blu-ray Disc', 'Blu-ray'), ('hardback', 'Hardcover'),
    ('softcover', 'Paperback'), ('Mass market paperback', 'Mass market'), ('Nintendo Switch 2 game', 'Switch 2'),
    ('Nintendo GameCube game disc', 'GameCube'), ('PlayStation 2', 'PS2'), ('PlayStation Vita', 'PS Vita'),
    ('Super NES', 'Super Nintendo'), ('DVDs', 'DVD'), ('2xLP', 'Vinyl'), ('2CD', 'CD'), ('4KUHD', '4K UHD'),
    ('Nintendo Switch2', 'Switch 2'), ('Alpine', 'Alpine'), ('Steelbook; disc format not visible', 'Steelbook; disc format not visible'),
])
def test_other_spellings_become_ours_by_whole_words(written, ours):
    assert norm_format(written) == ours


# --- two formats on one disc (F6) ------------------------------------------------------------------------------------

@pytest.mark.parametrize('written, ours', [
    ('4K UHD + Blu-ray', '4K UHD + Blu-ray'), ('4K Ultra HD + Blu-ray', '4K UHD + Blu-ray'),
    ('Blu-ray & 4K UHD', '4K UHD + Blu-ray'), ('blu-ray + dvd', 'Blu-ray + DVD'), ('Blu-ray/DVD', 'Blu-ray + DVD'),
    ('Blu-ray + DVD + Digital', 'Blu-ray + DVD'), ('Blu-ray with DVD', 'Blu-ray + DVD'), ('DVDs + Blu-ray', 'Blu-ray + DVD'),
    ('4K UHD + Blu-ray + DVD', '4K UHD + Blu-ray'),        # no option for three: the first combo that fits
    # One name, one format; formats that are no combo option; a guess between two is not both.
    ('4K Ultra HD Blu-ray', '4K UHD'), ('UHD Blu-ray', '4K UHD'), ('Blu-ray + Digital', 'Blu-ray'),
    ('4K UHD + DVD', '4K UHD'), ('HD DVD + DVD', 'HD DVD'), ('4K UHD or Blu-ray', '4K UHD'),
    # Joins elsewhere are left alone.
    ('PlayStation 4/5', 'PS4'), ('Xbox Series X/S', 'Xbox Series X|S'), ('Vinyl + CD', 'Vinyl'),
])
def test_two_formats_joined_are_the_combo(written, ours):
    assert norm_format(written) == ours


def test_the_combos_are_the_discs_options():
    """The server's combos are exactly the tree's joined options, and each one's parts are options too."""
    tree = json.loads((Path(__file__).parents[2] / 'supabase' / 'category_tree.json').read_text(encoding='utf-8'))
    discs = next(c for t in tree['categories'] for c in t.get('children', []) if c['name'] == 'Discs')
    options = next(f['options'] for f in discs['fields'] if isinstance(f, dict) and f['key'] == 'format')
    joined = {o for o in options if '+' in o}
    assert joined == set(COMBOS.values()) == {'4K UHD + Blu-ray', 'Blu-ray + DVD'}
    for parts, combo in COMBOS.items():
        assert parts <= set(options) and combo == ' + '.join(sorted(parts, key=options.index))
