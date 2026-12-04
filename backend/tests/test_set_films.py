"""F7: a box set's films from what is printed on the box, and "None of these" on a set making no work. No network.

The card (frontend lib/catalog.js) matches the box's list to a collection's films and looks each listed film up alone;
the backend's part is small: the search says when it looked for sets (`sets`), a set's title never becomes a new work,
and a release can be shared with no work at all. What the database does with a release that has no work is
tests/db/test_set_films.py.
"""
import asyncio
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app import fake_catalog
from app.ai import MODES
from app.fake_ai import BOX_SET, FILM_BOX, FakeAIClient
from app.main import app
from test_api import AUTH, client  # noqa: F401 (client is a fixture)
from test_catalog import World, embedding_reply, search, world
from test_intake_confirm import CATEGORIES, image_content
from test_release_sets import tworld


def create(client, **body):
    return client.post('/api/releases', headers=AUTH, json=body)


# --- the search says when it looked for sets -----------------------------------------------------------------------

def test_a_set_search_says_so_and_a_single_film_does_not(client):
    tworld()
    assert search(client, title='The Lord of the Rings film trilogy', kind='movie')['sets'] is True
    assert search(client, title='Princess Mononoke', kind='movie')['sets'] is False
    assert search(client, title='The Lord of the Rings', kind='movie', collection=True)['sets'] is True   # the card's hint


def test_a_set_with_no_collection_and_no_films_still_says_it_is_a_set(client):
    tworld()
    r = search(client, title='Studio Ghibli 4-Film Collection', kind='movie', collection=True)
    assert r['status'] == 'ok' and r['candidates'] == [] and r['sets'] is True


def test_a_set_search_with_tmdb_down_still_says_it_is_a_set(client):
    tworld(down=['/3/'])
    r = search(client, title='The Lord of the Rings film trilogy', kind='movie')
    assert r['status'] == 'unavailable' and r['sets'] is True


# --- "None of these" on a set makes no work; a single film keeps F2's ---------------------------------------------

@pytest.mark.parametrize('title, kind', [('The Lord of the Rings film trilogy', 'movie'),
                                         ('Studio Ghibli 4-Film Collection', 'movie'),
                                         ('Pokémon 4-Movie Collection', 'movie')])
def test_none_of_these_on_a_set_shares_the_release_and_no_work(client, title, kind):
    w = world(openai=[embedding_reply()])
    r = create(client, title=title, format='Blu-ray', work={'new': {'title': title, 'kind': kind}})
    assert r.status_code == 200, r.text
    sent = w.rpc_args['create_user_release'][0]
    assert sent['p_new_work'] is None and sent['p_work_id'] is None and sent['p_work_ids'] is None
    assert sent['p_title'] == title                                   # the release itself is still shared
    assert 'work_from_catalog' not in w.rpc_args
    assert r.json()['status'] == 'created' and r.json()['works'] == []


def test_a_shows_complete_series_still_makes_the_shows_work(client):
    w = world(openai=[embedding_reply()])
    r = create(client, title='DBZ box', work={'new': {'title': 'Dragon Ball Z The Complete Series', 'kind': 'tv'}})
    assert r.status_code == 200, r.text
    assert w.rpc_args['create_user_release'][0]['p_new_work'] == {'title': 'Dragon Ball Z', 'year': None, 'kind': 'tv'}


@pytest.mark.parametrize('title, work', [('Breaking Bad Complete Series Box Set', 'Breaking Bad'),
                                         ('Planet Earth The Complete Series', 'Planet Earth')])
def test_review_2_a_complete_series_sent_as_a_film_keeps_the_shows_work(client, title, work):
    w = world(openai=[embedding_reply()])
    r = create(client, title=title, work={'new': {'title': title, 'kind': 'movie'}})   # the card sends 'screen' as 'movie'
    assert r.status_code == 200, r.text
    assert w.rpc_args['create_user_release'][0]['p_new_work'] == {'title': work, 'year': None, 'kind': 'movie'}
    preview = client.post('/api/releases/work-title', headers=AUTH, json={'title': title, 'kind': 'movie'}).json()
    assert preview == {'title': work}


def test_a_single_film_none_of_these_still_makes_its_cleaned_work(client):
    w = world(openai=[embedding_reply()])
    r = create(client, title='Totoro', work={'new': {'title': 'My Neighbor Totoro Steelbook', 'year': 1988, 'kind': 'movie'}})
    assert r.status_code == 200, r.text
    assert w.rpc_args['create_user_release'][0]['p_new_work'] == {'title': 'My Neighbor Totoro', 'year': 1988, 'kind': 'movie'}


def test_a_release_with_no_work_at_all_is_shared(client):
    w = world(openai=[embedding_reply()])
    r = create(client, title='Studio Ghibli 4-Film Collection', format='Blu-ray', work=None)
    assert r.status_code == 200, r.text
    sent = w.rpc_args['create_user_release'][0]
    assert sent['p_new_work'] is None and sent['p_work_id'] is None and sent['p_work_ids'] is None


def test_the_work_title_preview_says_a_set_gets_no_work(client):
    world()
    ask = lambda **body: client.post('/api/releases/work-title', headers=AUTH, json=body).json()
    assert ask(title='The Lord of the Rings film trilogy', kind='movie') == {'title': None}
    assert ask(title='Spirited Away Steelbook', kind='movie') == {'title': 'Spirited Away'}
    assert ask(title='The Hobbit Trilogy', kind='book') == {'title': 'The Hobbit Trilogy'}   # sets are films only
    assert ask(title='Dragon Ball Z The Complete Series', kind='tv') == {'title': 'Dragon Ball Z'}   # a show is a work


# --- the fakes for the walk ----------------------------------------------------------------------------------------

def test_the_yellow_box_lists_its_three_films():
    card, _ = asyncio.run(FakeAIClient().parse(MODES['single'], '', image_content((230, 200, 40)), CATEGORIES.card))
    assert card.bundle_contents == BOX_SET['bundle_contents'] and len(card.bundle_contents) == 3


def test_the_purple_box_has_four_films_one_misread_and_its_extras():
    card, usage = asyncio.run(FakeAIClient().parse(MODES['single'], '', image_content((170, 40, 200)), CATEGORIES.card))
    assert card.name == FILM_BOX['name'] and card.catalog == 'tmdb_collection' and usage['cost_usd'] == 0
    assert card.bundle_contents[:4] == ['Spirited Away', 'Princess Mononoki', 'My Neighbor Totoro',
                                        'Nausicaä of the Valley of the Wind']
    assert card.category in CATEGORIES.ids


@pytest.mark.parametrize('colour, name', [((220, 30, 30), 'Zelda'), ((30, 200, 30), 'Spirited'), ((30, 30, 220), 'mug')])
def test_the_other_fake_colours_are_unchanged(colour, name):
    card, _ = asyncio.run(FakeAIClient().parse(MODES['single'], '', image_content(colour), CATEGORIES.card))
    assert name in card.name


class FakeTmdbWorld(World):
    """TMDB answered by the fake catalog app itself, as in a local walk."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.fake = TestClient(fake_catalog.app)

    def _outside(self, queue, req):
        if req.url.host != 'api.themoviedb.org':
            return super()._outside(queue, req)
        self.requests.append(req)
        r = self.fake.get(req.url.path, params=dict(req.url.params))
        return httpx.Response(r.status_code, json=r.json())


@pytest.fixture
def fake_tmdb():
    w = FakeTmdbWorld()
    app.state.http = httpx.AsyncClient(transport=httpx.MockTransport(w.handler))
    return w


def test_the_purple_box_finds_no_collection_in_the_fake_catalog(client, fake_tmdb):
    r = search(client, title='Studio Ghibli 4-Film Collection', kind='movie', collection=True)
    assert r['sets'] is True and not [c for c in r['candidates'] if c['kind'] == 'collection']


@pytest.mark.parametrize('title, strength, first', [
    ('Spirited Away', 'strong', 'tmdb_movie:129'),
    ('My Neighbor Totoro', 'strong', 'tmdb_movie:8392'),
    ('Nausicaä of the Valley of the Wind', 'strong', 'tmdb_movie:81'),
    ('Princess Mononoki', 'weak', 'tmdb_movie:128'),          # the misread title: a question, never chosen
])
def test_each_film_the_purple_box_lists_is_looked_up_alone(client, fake_tmdb, title, strength, first):
    r = search(client, title=title, kind='movie')
    assert r['strength'] == strength and r['candidates'][0]['ref'] == first and r['sets'] is False


def test_the_yellow_boxs_collection_lists_the_films_the_box_names(client, fake_tmdb):
    r = search(client, title='The Lord of the Rings film trilogy', kind='movie', collection=True)
    lotr = r['candidates'][0]
    assert lotr['kind'] == 'collection' and r['strength'] == 'weak'
    assert [p['title'].split(': ', 1)[1] for p in lotr['parts']] == BOX_SET['bundle_contents']
    assert json.dumps(r)   # plain JSON for the card
