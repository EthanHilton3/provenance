"""F5: a box set finds its TMDB collection and links all its films, with no network.

TMDB answers from tests/fixtures/tmdb_collections.json: replies shaped like TMDB's real /search/collection and
/collection/{id} answers, for the three S13 sets (EVALUATION.md fix 3): the Lord of the Rings trilogy and the two
Pokémon 4-film sets, with the search texts the model wrote for them in S13, F3 and P1. Every other TMDB search answers
nothing. What the database does with a set (order, the lock, two people at once, RLS) is tests/db/test_release_sets.py.
"""
import json
from pathlib import Path
from urllib.parse import unquote

import httpx
import pytest
from fastapi.testclient import TestClient

from app import catalog as catalog_module
from app import fake_catalog
from app.barcodes import _public_release
from app.catalog import _collection_full, set_queries
from app.main import app
from test_api import AUTH, FakeSupabase, client, use  # noqa: F401 (client is a fixture)
from test_catalog import World, embedding_reply, search

FIXTURES = json.loads((Path(__file__).parent / 'fixtures' / 'tmdb_collections.json').read_text(encoding='utf-8'))
LOTR = ['tmdb_movie:120', 'tmdb_movie:121', 'tmdb_movie:122']
DIAMOND_PEARL = ['Pokémon: The Rise of Darkrai', 'Pokémon: Giratina and the Sky Warrior',
                 'Pokémon: Arceus and the Jewel of Life', 'Pokémon: Zoroark: Master of Illusions']
FIRST_FOUR = ['Pokémon: The First Movie', 'Pokémon: The Movie 2000', 'Pokémon 3: The Movie', 'Pokémon 4Ever']


class TmdbWorld(World):
    """The test_catalog World, with TMDB answered by path from the fixtures (and films by `films`)."""

    def __init__(self, films=None, down=(), **kw):
        super().__init__(**kw)
        self.films = films or {}      # query -> a /search/movie reply
        self.down = set(down)         # paths that answer 500

    def _outside(self, queue, req):
        if req.url.host != 'api.themoviedb.org':
            return super()._outside(queue, req)
        self.requests.append(req)
        path, query = req.url.path, unquote(req.url.params.get('query', ''))
        if any(path.startswith(d) for d in self.down):
            return httpx.Response(500, json={})
        if path == '/3/search/collection':
            return httpx.Response(200, json=FIXTURES['search_collection'].get(query, {'page': 1, 'results': []}))
        if path.startswith('/3/collection/'):
            body = FIXTURES['collection'].get(path.rsplit('/', 1)[1])
            return httpx.Response(200, json=body) if body else httpx.Response(404, json={'status_code': 34})
        if path == '/3/search/movie':
            return httpx.Response(200, json=self.films.get(query, {'page': 1, 'results': []}))
        if path == '/3/search/tv':
            return httpx.Response(200, json={'page': 1, 'results': []})
        raise AssertionError(f'unexpected TMDB call {req.url}')

    def handler(self, req):
        if req.url.host == 'api.themoviedb.org':
            return self._outside(None, req)
        if req.url.path.endswith('/link_release_works'):
            body = json.loads(req.content)
            self.rpc_args.setdefault('link_release_works', []).append(body)
            return httpx.Response(200, json=self.link)
        return super().handler(req)

    def collection_queries(self):
        return [unquote(r.url.params['query']) for r in self.requests if r.url.path == '/3/search/collection']


def tworld(**kw) -> TmdbWorld:
    w = TmdbWorld(**kw)
    app.state.http = httpx.AsyncClient(transport=httpx.MockTransport(w.handler))
    return w


@pytest.fixture(autouse=True)
def no_backoff(monkeypatch):
    monkeypatch.setattr(catalog_module, 'BACKOFF_SECONDS', 0)


def films_of(cand):
    return [p['title'] for p in cand['parts']]


# --- the three S13 sets find their collection ---------------------------------------------------------------------

@pytest.mark.parametrize('title, kind', [
    ('The Lord of the Rings film trilogy', 'movie'),                              # S13 and F3 at 1,024 px
    ('The Lord of the Rings: The Motion Picture Trilogy 4K Ultra HD', 'movie'),   # F3 and P1 at 768 px
])
def test_the_lord_of_the_rings_trilogy_finds_its_collection(client, title, kind):
    w = tworld()
    r = search(client, title=title, kind=kind)
    top = r['candidates'][0]
    assert r['status'] == 'ok' and r['strength'] == 'weak'                      # a set is never preselected
    assert top['ref'] == 'tmdb_collection:119' and top['kind'] == 'collection'
    assert top['title'] == 'The Lord of the Rings Collection' and top['detail'] == '3 films, 2001 to 2003'
    assert [p['ref'] for p in top['parts']] == LOTR                               # oldest first; the 2027 film is out
    assert top['parts'][0] == {'ref': 'tmdb_movie:120', 'title': 'The Lord of the Rings: The Fellowship of the Ring',
                               'year': 2001, 'kind': 'movie', 'source': 'tmdb', 'detail': None, 'popularity': 120.4}
    assert w.collection_queries() == ['The Lord of the Rings']


@pytest.mark.parametrize('title, kind, films', [
    ('Pokémon Diamond and Pearl 4-Movie Collection Blu-ray', 'movie', DIAMOND_PEARL),   # S13, F3, P1
    ('Pokémon Collector’s Set 4 Films DVD Miramax', 'screen', FIRST_FOUR),              # S13
    ("Pokémon Collector's Set 4 Films", 'movie', FIRST_FOUR),                           # F3
])
def test_the_pokemon_sets_find_the_pokemon_collection(client, title, kind, films):
    """TMDB has one Pokémon collection of every film, so the 4-film boxes find it (by the franchise word when their
    own name finds nothing) and the owner unticks the films that are not in his box."""
    w = tworld()
    r = search(client, title=title, kind=kind)
    sets = [c for c in r['candidates'] if c['kind'] == 'collection']
    assert r['strength'] == 'weak' and sets[0]['ref'] == 'tmdb_collection:34055'
    assert set(films) <= set(films_of(sets[0]))
    assert 'Pokémon: an announced film' not in films_of(sets[0])                # no date: not out, not in a box
    assert films_of(sets[0])[0] == 'Pokémon: The First Movie'                   # in release order, whatever TMDB's
    assert len(sets) <= 2 and r['candidates'][:len(sets)] == sets              # at most two, and first
    assert w.collection_queries()[-1] == 'Pokémon'


def test_a_collection_with_films_is_offered_next_to_the_single_films(client):
    lotr = {'page': 1, 'results': [
        {'id': 123, 'title': 'The Lord of the Rings', 'original_title': 'The Lord of the Rings', 'release_date': '1978-11-15'},
        {'id': 120, 'title': 'The Lord of the Rings: The Fellowship of the Ring', 'release_date': '2001-12-18'}]}
    tworld(films={'The Lord of the Rings': lotr})
    r = search(client, title='The Lord of the Rings film trilogy', kind='movie')
    assert [c['ref'] for c in r['candidates']] == ['tmdb_collection:119', 'tmdb_movie:123', 'tmdb_movie:120']
    assert r['strength'] == 'weak' and r['step'] == 'loose'                    # fix 9 stays: the 1978 film is not chosen
    assert 'parts' not in r['candidates'][1]


def test_the_cards_set_hint_searches_collections_for_a_plain_title(client):
    w = tworld()
    r = search(client, title='The Lord of the Rings', kind='movie', collection=True)
    assert r['candidates'][0]['ref'] == 'tmdb_collection:119' and r['strength'] == 'weak' and r['step'] == 'set'
    assert w.collection_queries() == ['The Lord of the Rings']


@pytest.mark.parametrize('title, kind', [('Princess Mononoke Steelbook', 'movie'), ('Dragon Ball Z complete series', 'tv'),
                                         ('The Hobbit Trilogy', 'book')])
def test_no_collection_search_for_a_single_film_a_show_or_a_book(client, title, kind):
    w = tworld()
    w.ol = [(200, {'numFound': 0, 'docs': []}, {})] * 2
    search(client, title=title, kind=kind)
    assert w.collection_queries() == []


def test_collections_are_cached_with_their_films(client):
    w = tworld()
    first = search(client, title='The Lord of the Rings film trilogy', kind='movie')
    asked = len(w.requests)
    assert search(client, title='The Lord of the Rings film trilogy', kind='movie') == first
    assert len(w.requests) == asked                                              # all from the cache the second time
    assert w.cache['work:tmdb_collection:119']['response']['parts'][2]['ref'] == 'tmdb_movie:122'
    assert w.cache['work:tmdb_movie:121']['response']['title'] == 'The Lord of the Rings: The Two Towers'
    assert 'tmdb_collection:119' in json.dumps(w.cache['tmdb:collection:search:the lord of the rings'])


def test_collections_down_still_offers_the_films(client):
    lotr = {'page': 1, 'results': [{'id': 120, 'title': 'The Lord of the Rings: The Fellowship of the Ring',
                                    'release_date': '2001-12-18'}]}
    tworld(films={'The Lord of the Rings': lotr}, down=('/3/search/collection',))
    r = search(client, title='The Lord of the Rings film trilogy', kind='movie')
    assert r['status'] == 'ok' and [c['ref'] for c in r['candidates']] == ['tmdb_movie:120']


def test_collections_down_and_no_films_is_unavailable(client):
    tworld(down=('/3/search/collection',))
    r = search(client, title='The Lord of the Rings film trilogy', kind='movie')
    assert r['status'] == 'unavailable' and r['candidates'] == []


@pytest.mark.parametrize('title, queries', [
    ('The Lord of the Rings film trilogy', ['The Lord of the Rings']),
    ('Pokémon Diamond and Pearl 4-Movie Collection Blu-ray', ['Pokémon Diamond and Pearl', 'Pokémon']),
    ('Star Wars: The Original Trilogy', ['Star Wars: The Original', 'Star Wars']),
    ('Toy Story (3-Movie Collection) [Blu-ray]', ['Toy Story']),                  # two words: no first-word fallback
    ('Princess Mononoke 2-Movie Collection', ['Princess Mononoke']),
    ('Harry Potter 8-Film Collection', ['Harry Potter']),
])
def test_set_queries(title, queries):
    assert set_queries(title, 'movie') == queries


# --- review findings (F5 review) ----------------------------------------------------------------------------------

DIARIES = {'page': 1, 'results': [{'id': 900400, 'name': 'The Princess Diaries Collection', 'original_name': 'The Princess Diaries Collection'}]}
AVATAR_FILMS = {'page': 1, 'results': [{'id': 87096, 'name': 'Avatar Collection', 'original_name': 'Avatar Collection'}]}


def test_a_fallback_finds_only_collections_named_inside_the_title(client, monkeypatch):
    """Finding 2: "Princess" (a fallback word) must never offer The Princess Diaries for a Ghibli set; a fallback's
    answer counts only if the collection's name is inside the title. The Pokémon fallback still works."""
    fixtures = {**FIXTURES['search_collection'], 'Princess': DIARIES, 'Princess Mononoke and Spirited': DIARIES}
    monkeypatch.setitem(FIXTURES, 'search_collection', fixtures)
    w = tworld()
    r = search(client, title='Princess Mononoke and Spirited Away Double Feature', kind='movie')
    assert w.collection_queries() == ['Princess Mononoke and Spirited Away', 'Princess']
    assert not [c for c in r['candidates'] if c['kind'] == 'collection']
    w2 = tworld()
    r = search(client, title='Princess Mononoke 2-Movie Collection', kind='movie')
    assert w2.collection_queries() == ['Princess Mononoke']                     # two words: no fallback call at all
    r = search(client, title='Pokémon Diamond and Pearl 4-Movie Collection Blu-ray', kind='movie')
    assert [c['ref'] for c in r['candidates'] if c['kind'] == 'collection'] == ['tmdb_collection:34055']


def test_a_complete_series_is_not_offered_a_film_collection(client, monkeypatch):
    """Finding 3: a film-or-show title whose set words are a show's ("The Complete Series") never searches TMDB's
    collections, which are films only."""
    monkeypatch.setitem(FIXTURES, 'search_collection', {**FIXTURES['search_collection'],
                                                        'Avatar: The Last Airbender': AVATAR_FILMS, 'Avatar': AVATAR_FILMS})
    w = tworld()
    r = search(client, title='Avatar: The Last Airbender The Complete Series', kind='screen')
    assert w.collection_queries() == [] and not [c for c in r['candidates'] if c['kind'] == 'collection']
    assert catalog_module.wants_sets('Pokémon Collector’s Set 4 Films DVD Miramax', 'screen')   # film words: yes
    assert not catalog_module.wants_sets('Dragon Ball Z complete seasons 1-9 box set', 'screen')
    assert catalog_module.wants_sets('Spirited Away', 'movie', hint=True)       # the card says it is a set


def test_filler_words_do_not_make_a_collection_match():
    """Finding 5: "of" and "the" are not a shared name."""
    pirates = catalog_module.Candidate(ref='tmdb_collection:295', title='Pirates of the Caribbean Collection', year=None,
                                       kind='collection', source='tmdb')
    lotr = catalog_module.Candidate(ref='tmdb_collection:119', title='The Lord of the Rings Collection', year=None,
                                    kind='collection', source='tmdb')
    ranked = catalog_module.rank_sets([pirates, lotr], 'The Lord of the Rings')
    assert [c.ref for c in ranked] == ['tmdb_collection:119'] and ranked[0].exact
    assert catalog_module.keep_fallback('Pokémon Collection', 'Pokémon Diamond and Pearl')
    assert not catalog_module.keep_fallback('The Princess Diaries Collection', 'Princess Mononoke')


def test_linking_one_film_to_a_release_that_holds_a_set_returns_the_whole_set(client):
    """Finding 6: the release keeps its set, and the answer lists every film of it in order."""
    w = tworld()
    search(client, title='The Lord of the Rings film trilogy', kind='movie')
    w.link = {'work_id': 'w1', 'linked': False}
    films = [{'id': f'w{n}', 'title': t, 'year': 2000 + n, 'kind': 'movie', 'catalog_ref': ref}
             for n, (t, ref) in enumerate(zip(('A', 'B', 'C'), LOTR), 1)]
    w.release_links = [{'position': 3, 'works': films[2]}, {'position': 1, 'works': films[0]}, {'position': 2, 'works': films[1]}]
    r = client.post('/api/releases/44444444-4444-4444-8444-444444444444/work', headers=AUTH,
                    json={'ref': 'tmdb_movie:120'}).json()
    assert r['linked'] is False and [x['id'] for x in r['works']] == ['w1', 'w2', 'w3'] and r['work']['id'] == 'w1'


def test_the_unused_single_work_helper_is_gone():
    """Finding 7: catalog_work() was dead code after catalog_works()."""
    from app import releases
    assert not hasattr(releases, 'catalog_work') and hasattr(releases, 'catalog_works')


def test_announced_films_and_other_media_are_left_out():
    body = {'id': 1, 'name': 'X Collection', 'parts': [
        {'id': 2, 'title': 'Out', 'release_date': '2001-01-01', 'media_type': 'movie'},
        {'id': 3, 'title': 'Later', 'release_date': '2999-01-01', 'media_type': 'movie'},
        {'id': 4, 'title': 'No date', 'release_date': '', 'media_type': 'movie'},
        {'id': 5, 'name': 'A show', 'first_air_date': '2001-01-01', 'media_type': 'tv'}]}
    full = _collection_full(body, today='2026-12-03')
    assert [p['ref'] for p in full['parts']] == ['tmdb_movie:2'] and full['detail'] == '1 film, 2001'
    assert _collection_full({**body, 'parts': body['parts'][1:3]}, today='2026-12-03') is None


# --- saving a set: one release, every film, from the catalog's own facts ------------------------------------------

def create(client, **body):
    return client.post('/api/releases', headers=AUTH, json=body)


def test_a_set_release_links_the_ticked_films_in_order(client):
    w = tworld(openai=[embedding_reply()])
    search(client, title='The Lord of the Rings film trilogy', kind='movie')     # caches the collection and its films
    asked = len(w.requests)
    r = create(client, title='The Lord of the Rings: The Motion Picture Trilogy', format='4K UHD',
               work={'refs': LOTR})
    assert r.status_code == 200, r.text
    assert len(w.requests) == asked + 1                                          # only the embedding: facts from the cache
    made = w.rpc_args['work_from_catalog']
    assert [m['p_ref'] for m in made] == LOTR and made[1]['p_title'] == 'The Lord of the Rings: The Two Towers'
    assert made[1]['p_year'] == 2002 and made[1]['p_external_ids'] == {'tmdb_movie': 121}
    sent = w.rpc_args['create_user_release'][0]
    assert sent['p_work_ids'] == ['work-1', 'work-2', 'work-3'] and sent['p_work_id'] is None and sent['p_new_work'] is None
    embedded = json.loads(w.asked('api.openai.com')[0].content)['input'][0]
    assert embedded.endswith('year: unknown')                                    # a set has no one year
    out = r.json()
    assert out['work']['catalog_ref'] == 'tmdb_movie:120' and [x['catalog_ref'] for x in out['works']] == LOTR


def test_a_collections_ref_links_all_its_films(client):
    w = tworld(openai=[embedding_reply()])
    r = create(client, title='LOTR box', work={'ref': 'tmdb_collection:119'})   # not seen before: fetched
    assert r.status_code == 200, r.text
    assert [m['p_ref'] for m in w.rpc_args['work_from_catalog']] == LOTR
    assert any(q.url.path == '/3/collection/119' for q in w.requests)


def test_one_film_still_links_one_work(client):
    w = tworld(openai=[embedding_reply()])
    search(client, title='The Lord of the Rings film trilogy', kind='movie')
    r = create(client, title='Fellowship', work={'ref': 'tmdb_movie:120'})
    assert r.status_code == 200, r.text
    sent = w.rpc_args['create_user_release'][0]
    assert sent['p_work_id'] == 'work-1' and sent['p_work_ids'] is None and len(r.json()['works']) == 1


@pytest.mark.parametrize('work', [
    {'refs': ['tmdb_movie:120']},                                      # a set of one: send `ref`
    {'refs': ['tmdb_movie:120', 'tmdb_movie:120']},                    # the same film twice
    {'refs': ['tmdb_collection:119', 'tmdb_movie:120']},               # a set inside a set
    {'refs': ['tmdb_movie:120', 'not a ref']},
    {'ref': 'tmdb_movie:120', 'refs': LOTR},                           # both
    {'refs': LOTR, 'new': {'title': 'x'}},
    {'refs': [f'tmdb_movie:{i}' for i in range(51)]},                  # more than a release takes
])
def test_bad_sets_are_refused_before_anything_is_asked(client, work):
    w = tworld()
    assert create(client, title='x', work=work).status_code == 422
    assert w.requests == [] and w.rpc_args == {}


def test_link_a_set_to_a_barcode_release(client):
    w = tworld()
    search(client, title='The Lord of the Rings film trilogy', kind='movie')     # the scan page's search, then its pick
    w.link = {'work_ids': ['work-1', 'work-2', 'work-3'], 'linked': True}
    r = client.post('/api/releases/44444444-4444-4444-8444-444444444444/work', headers=AUTH,
                    json={'refs': LOTR}).json()
    assert w.rpc_args['link_release_works'][0] == {'p_release_id': '44444444-4444-4444-8444-444444444444',
                                                   'p_work_ids': ['work-1', 'work-2', 'work-3']}
    assert r['linked'] and [x['catalog_ref'] for x in r['works']] == LOTR


def test_a_barcode_release_with_works_keeps_them(client):
    w = tworld()
    w.works['tmdb_movie:81'] = {'id': 'work-9', 'title': 'Nausicaä', 'year': 1984, 'kind': 'movie', 'catalog_ref': 'tmdb_movie:81'}
    w.link = {'work_ids': ['work-9'], 'linked': False}
    r = client.post('/api/releases/44444444-4444-4444-8444-444444444444/work', headers=AUTH,
                    json={'ref': 'tmdb_collection:119'}).json()
    assert r['linked'] is False and [x['id'] for x in r['works']] == ['work-9'] and r['work']['id'] == 'work-9'


# --- reading a release: every film -------------------------------------------------------------------------------

def test_get_release_lists_its_works_in_order_as_the_user(client):
    links = [{'position': 2, 'works': {'id': 'w2', 'title': 'B', 'year': 2002, 'kind': 'movie', 'catalog_ref': 'tmdb_movie:121'}},
             {'position': 1, 'works': {'id': 'w1', 'title': 'A', 'year': 2001, 'kind': 'movie', 'catalog_ref': 'tmdb_movie:120'}}]
    fake = use(client, FakeSupabase([(200, [{'id': 'r1', 'title': 'Box', 'format': '4K UHD', 'edition': None, 'barcode': None,
                                             'publisher': None, 'release_year': None, 'verified': False,
                                             'release_works': links}])]))
    r = client.get('/api/releases/44444444-4444-4444-8444-444444444444', headers=AUTH)
    assert r.status_code == 200, r.text
    assert [w['id'] for w in r.json()['works']] == ['w1', 'w2'] and 'release_works' not in r.json()
    sent = fake.calls[-1]
    assert sent.headers['apikey'] == 'anon-test' and 'created_by' not in str(sent.url)
    use(client, FakeSupabase([(200, [])]))
    assert client.get('/api/releases/44444444-4444-4444-8444-444444444444', headers=AUTH).status_code == 404


def test_barcode_lookup_shows_every_film_of_a_set():
    rel = {'id': 'r', 'title': 'Box', 'release_works': [
        {'position': 2, 'works': {'id': 'w2', 'title': 'B'}}, {'position': 1, 'works': {'id': 'w1', 'title': 'A'}}]}
    out = _public_release(rel)
    assert out['work'] == {'id': 'w1', 'title': 'A'} and [w['id'] for w in out['works']] == ['w1', 'w2']
    assert _public_release({'id': 'r'})['works'] == [] and _public_release({'id': 'r'})['work'] is None


# --- the fake catalog for local walks has collections too ---------------------------------------------------------

def test_the_fake_catalog_answers_collections_like_tmdb():
    with TestClient(fake_catalog.app) as c:
        found = c.get('/3/search/collection', params={'query': 'The Lord of the Rings'}).json()
        assert found['results'][0]['id'] == 119 and 'name' in found['results'][0]
        full = c.get('/3/collection/119').json()
        assert c.get('/3/collection/1').status_code == 404
        assert c.get('/3/movie/121').json()['title'] == 'The Lord of the Rings: The Two Towers'
    assert [p['ref'] for p in _collection_full(full)['parts']] == LOTR


def test_the_card_hint_is_the_only_new_search_field(client):
    tworld()
    assert client.post('/api/catalog/search', headers=AUTH, json={'title': 'x', 'kind': 'movie', 'collection': 'maybe'}).status_code == 422
    assert client.post('/api/catalog/search', headers=AUTH, json={'title': 'x', 'kind': 'movie', 'parts': []}).status_code == 422
