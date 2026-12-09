"""S15b's routes with no network: a set's page (its pieces in number order, my things in their place, the missing ones
marked, collections with their paths), rename, delete, Remove from my sets, filling a piece by hand, and the item page's
In sets and In collections. Supabase is a mock that answers by path and records every request, so these also check what
is NOT sent: no id list ever goes in a URL (`in.(...)` in a GET is a 414 past ~210 ids), everything private goes with the
user's own token, and a photo's storage path never leaves the server. The database side (RLS, the keys, cascades) is
tests/db/test_sets.py and test_set_page.py; the real nested selects are checked in the walk."""
import json

import httpx
import pytest

from app.main import app
from app.sets import piece_things, strip_cells
from test_api import AUTH, USER_A, client  # noqa: F401 (client is a fixture)

SET_ID = '77777777-7777-4777-8777-777777777777'
OTHER_SET = '88888888-8888-4888-8888-888888888888'
ITEM = '33333333-3333-4333-8333-333333333333'
ITEM_B = '44444444-4444-4444-8444-444444444444'
ITEM_C = '55555555-5555-4555-8555-555555555555'
COLL_TOP, COLL_MID, COLL_LEAF = ('c0000000-0000-4000-8000-00000000000%d' % i for i in (1, 2, 3))
RELEASE = 'e0000000-0000-4000-8000-000000000001'


def progress_row(**kw):
    return {'id': SET_ID, 'name': 'Trigun manga', 'mine': True, 'source': None, 'external_id': None,
            'added_at': '2026-12-04T10:00:00+00:00', 'total': 4, 'have': 2, 'need': 2, 'done': 50,
            'mosaic_item_ids': [], 'mosaic_names': [], 'mosaic_paths': [], **kw}


def item_row(id_, name, created='2026-01-01T00:00:00+00:00', photos=(), collections=()):
    return {'id': id_, 'name': name, 'category_id': 'cat', 'created_at': created,
            'photos': [{'storage_path': p, 'position': i, 'created_at': created} for i, p in enumerate(photos)],
            'collection_items': [{'collection_id': c} for c in collections]}


def film(*items):
    return {'release_works': [{'releases': {'items': list(items)}}]}


def collection_row(id_, name, parent=None):
    return {'id': id_, 'name': name, 'parent_id': parent}


class World:
    """Fake Supabase for these routes: canned answers by path, every request recorded as (method, url, body, key)."""

    def __init__(self, *, progress=(), members=(), fills=(), collections=(), item=None, release_films=(), hand=(),
                 collection_items=(), write_rows=None, write_errors=()):
        self.progress, self.members, self.fills, self.collections = list(progress), list(members), list(fills), list(collections)
        self.item, self.release_films, self.hand, self.collection_items = item, list(release_films), list(hand), list(collection_items)
        self.write_rows = write_rows            # what an update or delete answers (None: one row)
        self.write_errors = list(write_errors)  # (status, body) for the next writes
        self.set_progress_calls: list[dict] = []
        self.signed: list[str] = []             # every storage path asked to be signed
        self.calls: list[tuple[str, str, dict | None, str]] = []

    def handler(self, req: httpx.Request) -> httpx.Response:
        if req.url.path == '/auth/v1/user':
            return httpx.Response(200, json={'id': USER_A, 'email': 'a@example.com'})
        body = json.loads(req.content) if req.content else None
        key = 'service' if req.headers['apikey'] == 'service-test' else 'user'
        if req.url.path.startswith('/storage/v1/object/sign/'):
            self.signed += body['paths']
            return httpx.Response(200, json=[{'path': p, 'signedURL': f'/object/sign/photos/{p}?token=t'} for p in body['paths']])
        path, q = req.url.path.removeprefix('/rest/v1/'), req.url.params
        self.calls.append((req.method, str(req.url), body, key))
        if path == 'rpc/set_progress':
            self.set_progress_calls.append(body)
            ids = body['p_set_ids']
            return httpx.Response(200, json=[r for r in self.progress if ids is None or r['id'] in ids])
        if path == 'rpc/collection_summaries':
            raise AssertionError('a path needs only id, name and parent: select the collections table, not the summaries function')
        if req.method == 'GET' and path == 'collections':
            return httpx.Response(200, json=self.collections)
        if req.method == 'GET' and path == 'set_members':
            return httpx.Response(200, json=self.members)
        if req.method == 'GET' and path == 'set_piece_items':
            if 'item_id' in q:
                return httpx.Response(200, json=self.hand)
            return httpx.Response(200, json=self.fills)
        if req.method == 'GET' and path == 'items':
            return httpx.Response(200, json=[self.item] if self.item else [])
        if req.method == 'GET' and path == 'release_works':
            return httpx.Response(200, json=self.release_films)
        if req.method == 'GET' and path == 'collection_items':
            return httpx.Response(200, json=self.collection_items)
        if req.method in ('PATCH', 'DELETE', 'POST') and self.write_errors:
            status, err = self.write_errors.pop(0)
            return httpx.Response(status, json=err)
        if req.method in ('PATCH', 'DELETE'):
            return httpx.Response(200, json=[{'id': SET_ID, 'name': (body or {}).get('name', 'x'), 'item_id': ITEM}]
                                  if self.write_rows is None else self.write_rows)
        if req.method == 'POST':
            return httpx.Response(201, json=[body])
        raise AssertionError(f'unexpected call {req.method} {req.url}')

    def calls_to(self, method, table):
        return [(u, b, k) for m, u, b, k in self.calls if m == method and f'/rest/v1/{table}' in u.split('?')[0]]


def world(**kw) -> World:
    w = World(**kw)
    app.state.http = httpx.AsyncClient(transport=httpx.MockTransport(w.handler))
    return w


def no_id_lists(w: World):
    """No request puts a list of ids in its URL."""
    assert not [u for _, u, _, _ in w.calls if 'in.(' in u or 'in.%28' in u.lower()], [u for _, u, _, _ in w.calls]


PATH = f'{USER_A}/vol2.jpg'
TRIGUN_MEMBERS = [   # numbered out of order on purpose; names, no works
    {'position': 3, 'name': 'Volume 3', 'work_id': None, 'works': None},
    {'position': 1, 'name': 'Volume 1', 'work_id': None, 'works': None},
    {'position': 2, 'name': 'Volume 2', 'work_id': None, 'works': None},
    {'position': 4, 'name': 'Volume 4', 'work_id': None, 'works': None},
]


# --- a set's page ---------------------------------------------------------------------------------------------------

def test_a_set_page_has_its_pieces_in_number_order_with_my_things_in_place(client):
    w = world(progress=[progress_row()], members=TRIGUN_MEMBERS,
              fills=[{'position': 2, 'item_id': ITEM, 'items': item_row(ITEM, 'Trigun, Volume 2', photos=[PATH], collections=[COLL_LEAF])},
                     {'position': 4, 'item_id': ITEM_B, 'items': item_row(ITEM_B, 'Trigun, Volume 4')}],
              collections=[collection_row(COLL_TOP, 'Anime and manga'), collection_row(COLL_MID, 'Manga', COLL_TOP),
                           collection_row(COLL_LEAF, 'Trigun', COLL_MID)])
    r = client.get(f'/api/sets/{SET_ID}', headers=AUTH)
    assert r.status_code == 200, r.text
    out = r.json()
    assert (out['set']['name'], out['set']['have'], out['set']['need'], out['set']['done']) == ('Trigun manga', 2, 2, 50)
    assert [(p['position'], p['name'], p['state'], p['filled']) for p in out['pieces']] == [
        (1, 'Volume 1', 'missing', False), (2, 'Volume 2', 'have', True), (3, 'Volume 3', 'missing', False),
        (4, 'Volume 4', 'have', True)]
    assert out['pieces'][0]['thing'] is None and out['pieces'][1]['thing']['name'] == 'Trigun, Volume 2'
    assert out['pieces'][1]['thing']['photo_url'].endswith(f'{PATH}?token=t')
    assert out['pieces'][3]['thing']['photo_url'] is None                        # no photo: the tile's tint
    # In your collections: the collection with its way back up
    assert out['collections'] == [{'id': COLL_LEAF, 'name': 'Trigun', 'path': [
        {'id': COLL_TOP, 'name': 'Anime and manga'}, {'id': COLL_MID, 'name': 'Manga'}]}]
    assert PATH not in json.dumps({**out, 'pieces': [{k: v for k, v in p.items() if k != 'thing'} for p in out['pieces']]})
    assert 'storage_path' not in json.dumps(out)
    # every call as the user, keyed by the one set id; the progress for just this set
    assert {k for _, _, _, k in w.calls} == {'user'}
    assert w.set_progress_calls == [{'p_set_ids': [SET_ID]}]
    no_id_lists(w)


def test_a_piece_with_a_film_i_own_shows_my_earliest_copy_and_a_box_holds_several_pieces(client):
    box = item_row(ITEM, 'The Trilogy box', created='2026-02-01T00:00:00+00:00', photos=[PATH])
    later = item_row(ITEM_B, 'Fellowship, second copy', created='2026-03-01T00:00:00+00:00')
    members = [
        {'position': 1, 'name': None, 'work_id': 'w1', 'works': {'title': 'The Fellowship of the Ring', **film(later, box)}},
        {'position': 2, 'name': None, 'work_id': 'w2', 'works': {'title': 'The Two Towers', **film(box)}},
        {'position': 3, 'name': None, 'work_id': 'w3', 'works': {'title': 'The Return of the King', **film()}},
    ]
    world(progress=[progress_row(total=3, have=2, need=1, done=67)], members=members)
    out = client.get(f'/api/sets/{SET_ID}', headers=AUTH).json()
    assert [(p['name'], p['state'], p['filled']) for p in out['pieces']] == [
        ('The Fellowship of the Ring', 'have', False), ('The Two Towers', 'have', False), ('The Return of the King', 'missing', False)]
    assert [p['thing']['id'] if p['thing'] else None for p in out['pieces']] == [ITEM, ITEM, None]   # earliest copy; a box twice


def test_a_hand_fill_wins_over_the_film_and_both_things_count_for_collections(client):
    by_film = item_row(ITEM, 'Disc', created='2026-01-01T00:00:00+00:00', collections=[COLL_TOP])
    by_hand = item_row(ITEM_B, 'Special', collections=[COLL_LEAF])
    members = [{'position': 1, 'name': None, 'work_id': 'w1', 'works': {'title': 'Film', **film(by_film)}}]
    world(progress=[progress_row(total=1, have=1, need=0, done=100)], members=members,
          fills=[{'position': 1, 'item_id': ITEM_B, 'items': by_hand}],
          collections=[collection_row(COLL_TOP, 'Films'), collection_row(COLL_LEAF, 'Specials')])
    out = client.get(f'/api/sets/{SET_ID}', headers=AUTH).json()
    assert out['pieces'][0]['thing']['id'] == ITEM_B and out['pieces'][0]['filled'] is True
    assert [c['name'] for c in out['collections']] == ['Films', 'Specials']   # by name; a thing the fill replaced is still in its place


def test_a_set_that_is_not_on_my_tab_is_a_404_and_asks_nothing_more(client):
    w = world(progress=[])
    r = client.get(f'/api/sets/{SET_ID}', headers=AUTH)
    assert r.status_code == 404 and "isn't on your Sets tab" in r.json()['detail']['message']
    assert [m for m, u, _, _ in w.calls if 'set_members' in u] == []


def test_a_set_id_that_is_not_a_uuid_is_refused_before_the_database(client):
    w = world()
    assert client.get('/api/sets/not-a-set', headers=AUTH).status_code == 422
    assert w.calls == []


def test_the_pieces_helper_numbers_a_piece_with_nothing_and_never_mixes_sets():
    out = piece_things([{'position': 2, 'name': None, 'work_id': None, 'works': None}], [])
    assert out[0]['name'] == 'Piece 2' and out[0]['things'] == []


# --- rename, delete, remove from my sets ----------------------------------------------------------------------------

def test_rename_my_set_is_an_owner_scoped_update(client):
    w = world()
    r = client.patch(f'/api/sets/{SET_ID}', headers=AUTH, json={'name': '  Trigun, all of it  '})
    assert r.status_code == 200 and r.json()['name'] == 'Trigun, all of it'
    (url, body, key), = w.calls_to('PATCH', 'sets')
    assert body == {'name': 'Trigun, all of it'} and key == 'user' and f'id=eq.{SET_ID}' in url


@pytest.mark.parametrize('body', [{'name': ''}, {'name': '   '}, {'name': 'x' * 121}, {}, {'name': 'a', 'owner_id': USER_A}])
def test_rename_refuses_a_bad_name_before_the_database(client, body):
    w = world()
    assert client.patch(f'/api/sets/{SET_ID}', headers=AUTH, json=body).status_code == 422
    assert w.calls == []


def test_renaming_a_catalog_set_or_someone_elses_is_404(client):
    world(write_rows=[])   # RLS: an update that matches no row of mine
    r = client.patch(f'/api/sets/{SET_ID}', headers=AUTH, json={'name': 'Mine now'})
    assert r.status_code == 404 and "isn't yours to rename" in r.json()['detail']['message']


def test_delete_my_set_and_a_set_that_isnt_mine(client):
    w = world()
    assert client.delete(f'/api/sets/{SET_ID}', headers=AUTH).status_code == 204
    (url, _, key), = w.calls_to('DELETE', 'sets')
    assert key == 'user' and f'id=eq.{SET_ID}' in url
    world(write_rows=[])
    r = client.delete(f'/api/sets/{SET_ID}', headers=AUTH)
    assert r.status_code == 404 and "isn't yours to delete" in r.json()['detail']['message']


def test_remove_a_catalog_set_from_my_sets_takes_only_my_tab_row(client):
    w = world()
    assert client.delete(f'/api/sets/{SET_ID}/tab', headers=AUTH).status_code == 204
    (url, _, key), = w.calls_to('DELETE', 'user_sets')
    assert key == 'user' and f'set_id=eq.{SET_ID}' in url
    assert w.calls_to('DELETE', 'sets') == []
    world(write_rows=[])   # my own set: RLS lets only a catalog set come off the tab
    assert client.delete(f'/api/sets/{SET_ID}/tab', headers=AUTH).status_code == 404


# --- fill a piece ---------------------------------------------------------------------------------------------------

def test_filling_a_piece_updates_the_fill_there_or_inserts_one(client):
    w = world()   # an update that finds a row
    r = client.put(f'/api/sets/{SET_ID}/pieces/5', headers=AUTH, json={'item_id': ITEM})
    assert r.status_code == 200 and r.json() == {'filled': True}
    assert [m for m, *_ in w.calls] == ['PATCH']
    (url, body, key), = w.calls_to('PATCH', 'set_piece_items')
    assert body == {'item_id': ITEM} and key == 'user' and f'set_id=eq.{SET_ID}' in url and 'position=eq.5' in url

    w = world(write_rows=[])   # nothing there yet: insert
    assert client.put(f'/api/sets/{SET_ID}/pieces/5', headers=AUTH, json={'item_id': ITEM}).status_code == 200
    assert [m for m, *_ in w.calls] == ['PATCH', 'POST']
    assert w.calls_to('POST', 'set_piece_items')[0][1] == {'set_id': SET_ID, 'position': 5, 'item_id': ITEM}   # never an owner_id


def test_filling_with_a_thing_that_is_not_mine_or_a_set_not_on_my_tab_is_a_plain_404(client):
    world(write_rows=[], write_errors=[(409, {'code': '23503', 'message': 'violates foreign key'})])
    r = client.put(f'/api/sets/{SET_ID}/pieces/5', headers=AUTH, json={'item_id': ITEM})
    assert r.status_code == 404 and "That piece or that thing isn't there" in r.json()['detail']['message']


def test_two_taps_racing_the_second_updates_the_first_ones_row(client):
    w = world(write_rows=[], write_errors=[(409, {'code': '23505', 'message': 'duplicate key'})])
    # the update found nothing, the insert met the other tap's row (23505), so the second round updates it (the world's
    # next update answers one row because write_rows is reset)
    calls = {'n': 0}
    orig = w.handler

    def handler(req):
        if req.method == 'PATCH':
            calls['n'] += 1
            return httpx.Response(200, json=[] if calls['n'] == 1 else [{'item_id': ITEM}])
        return orig(req)
    app.state.http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    r = client.put(f'/api/sets/{SET_ID}/pieces/5', headers=AUTH, json={'item_id': ITEM})
    assert r.status_code == 200 and calls['n'] == 2


def test_emptying_a_piece_deletes_my_fill_and_nothing_else(client):
    w = world()
    r = client.put(f'/api/sets/{SET_ID}/pieces/5', headers=AUTH, json={'item_id': None})
    assert r.status_code == 200 and r.json() == {'filled': False, 'cleared': True}
    (url, _, key), = w.calls_to('DELETE', 'set_piece_items')
    assert key == 'user' and 'position=eq.5' in url


@pytest.mark.parametrize('position,body,status', [(0, {'item_id': ITEM}, 404), (501, {'item_id': ITEM}, 404),
                                                   (1, {'item_id': 'nope'}, 422), (1, {}, 422),
                                                   (1, {'item_id': ITEM, 'owner_id': USER_A}, 422)])
def test_a_bad_fill_is_refused_before_the_database(client, position, body, status):
    w = world()
    assert client.put(f'/api/sets/{SET_ID}/pieces/{position}', headers=AUTH, json=body).status_code == status
    assert w.calls == []


# --- the item page: In sets -----------------------------------------------------------------------------------------

def box_members():
    held = {'id': ITEM}
    other = {'id': ITEM_B}
    return [
        {'position': 1, 'name': 'Film 1', 'work_id': 'a', 'works': {'title': 'Film 1', **film()}},
        {'position': 2, 'name': None, 'work_id': 'b', 'works': {'title': 'Film 2', **film(other)}},
        {'position': 3, 'name': None, 'work_id': 'c', 'works': {'title': 'Film 3', **film(held)}},
        {'position': 4, 'name': None, 'work_id': 'd', 'works': {'title': 'Film 4', **film(held, other)}},
        {'position': 5, 'name': 'Extra', 'work_id': None, 'works': None},
    ]


def test_in_sets_has_the_strip_with_this_things_pieces_other_owned_ones_and_gaps(client):
    w = world(item={'id': ITEM, 'release_id': RELEASE},
              release_films=[{'works': {'set_members': [{'set_id': SET_ID}]}}, {'works': {'set_members': [{'set_id': SET_ID}]}}],
              hand=[{'set_id': SET_ID}], progress=[progress_row(name='Ghibli', total=5, have=3, need=2, done=60)],
              members=box_members(), fills=[{'position': 5, 'item_id': ITEM}])
    r = client.get(f'/api/items/{ITEM}/sets', headers=AUTH)
    assert r.status_code == 200, r.text
    assert r.json()['more'] == 0
    (s,) = r.json()['sets']
    assert s['hand'] == [5]    # this thing fills piece 5 by hand: the page can offer to take it out
    assert (s['name'], s['have'], s['total'], s['need'], s['done']) == ('Ghibli', 3, 5, 2, 60)
    assert [(c['position'], c['state']) for c in s['cells']] == [
        (1, 'gap'), (2, 'owned'), (3, 'this'), (4, 'this'), (5, 'this')]
    # one set once, however many ways the thing belongs to it; progress asked for just those, as the user
    assert w.set_progress_calls == [{'p_set_ids': [SET_ID]}]
    assert {k for _, _, _, k in w.calls} == {'user'}
    no_id_lists(w)


def test_in_sets_counts_only_sets_on_my_tab(client):
    # the set holds this thing's film but set_progress (my tab only) says nothing about it
    world(item={'id': ITEM, 'release_id': RELEASE}, release_films=[{'works': {'set_members': [{'set_id': OTHER_SET}]}}], progress=[])
    assert client.get(f'/api/items/{ITEM}/sets', headers=AUTH).json() == {'sets': [], 'more': 0}


def test_in_sets_for_a_thing_in_no_set_asks_nothing_about_progress(client):
    w = world(item={'id': ITEM, 'release_id': None})
    assert client.get(f'/api/items/{ITEM}/sets', headers=AUTH).json() == {'sets': [], 'more': 0}
    assert w.set_progress_calls == []


def test_in_sets_for_a_thing_that_is_not_mine_is_404(client):
    world(item=None)
    assert client.get(f'/api/items/{ITEM}/sets', headers=AUTH).status_code == 404


def test_in_sets_is_by_name_and_a_thing_filled_by_hand_is_in_a_set_with_no_film(client):
    world(item={'id': ITEM, 'release_id': None}, hand=[{'set_id': SET_ID}, {'set_id': OTHER_SET}],
          progress=[progress_row(name='Zeta'), progress_row(id=OTHER_SET, name='alpha')],
          members=[{'position': 1, 'name': 'One', 'work_id': None, 'works': None}], fills=[{'position': 1, 'item_id': ITEM}])
    out = client.get(f'/api/items/{ITEM}/sets', headers=AUTH).json()['sets']
    assert [s['name'] for s in out] == ['alpha', 'Zeta'] and out[0]['cells'] == [{'position': 1, 'name': 'One', 'state': 'this'}]


def test_the_strip_helper_marks_this_owned_and_gap():
    cells = strip_cells(box_members(), [{'position': 1, 'item_id': ITEM_C}], ITEM)
    assert [c['state'] for c in cells] == ['owned', 'owned', 'this', 'this', 'gap']
    assert cells[4]['name'] == 'Extra' and cells[1]['name'] == 'Film 2'


# --- the item page: In collections ----------------------------------------------------------------------------------

def test_in_collections_gives_each_collection_with_its_full_path_by_path(client):
    w = world(item={'id': ITEM, 'release_id': None},
              collection_items=[{'collection_id': COLL_LEAF}, {'collection_id': COLL_TOP}, {'collection_id': 'gone'}],
              collections=[collection_row(COLL_TOP, 'Anime and manga'), collection_row(COLL_MID, 'Manga', COLL_TOP),
                           collection_row(COLL_LEAF, 'Trigun', COLL_MID)])
    r = client.get(f'/api/items/{ITEM}/collections', headers=AUTH)
    assert r.status_code == 200, r.text
    assert [(c['name'], [p['name'] for p in c['path']]) for c in r.json()] == [
        ('Anime and manga', []), ('Trigun', ['Anime and manga', 'Manga'])]
    assert {k for _, _, _, k in w.calls} == {'user'}
    no_id_lists(w)


def test_in_collections_for_a_thing_that_is_not_mine_is_404(client):
    world(item=None)
    assert client.get(f'/api/items/{ITEM}/collections', headers=AUTH).status_code == 404


# --- the review's fixes (S15b, code-review medium) ---------------------------------------------------------------------

def test_a_cell_filled_by_hand_is_held_by_that_thing_alone_not_by_the_film():
    """A piece I filled by hand is held by that thing only (piece_things' rule): a film-only item is `owned`, not `this`,
    and the thing filling it by hand is `this`."""
    film_only = {'id': ITEM}
    members = [{'position': 1, 'name': 'Film', 'work_id': 'a', 'works': {'title': 'Film', **film(film_only)}}]
    assert strip_cells(members, [{'position': 1, 'item_id': ITEM_B}], ITEM)[0]['state'] == 'owned'
    assert strip_cells(members, [{'position': 1, 'item_id': ITEM_B}], ITEM_B)[0]['state'] == 'this'
    assert strip_cells(members, [], ITEM)[0]['state'] == 'this'


def test_in_sets_cuts_to_twenty_by_name_and_says_how_many_more(client):
    ids = [f'90000000-0000-4000-8000-{n:012d}' for n in range(21)]
    names = [f'Set {n:02d}' for n in range(21)]
    rows = [progress_row(id=i, name=n) for i, n in zip(reversed(ids), reversed(names))]   # not in name order
    w = world(item={'id': ITEM, 'release_id': None}, hand=[{'set_id': i} for i in ids], progress=rows,
              members=[{'position': 1, 'name': 'One', 'work_id': None, 'works': None}], fills=[])
    out = client.get(f'/api/items/{ITEM}/sets', headers=AUTH).json()
    assert [s['name'] for s in out['sets']] == names[:20]      # the first twenty by name, the same ones every time
    assert out['more'] == 1
    assert len([1 for m, u, _, _ in w.calls if m == 'GET' and '/set_members' in u]) == 20   # cells for the shown only


def test_a_set_page_signs_only_the_photo_of_the_copy_it_shows(client):
    first = item_row(ITEM, 'First copy', created='2026-01-01T00:00:00+00:00', photos=[PATH])
    second = item_row(ITEM_B, 'Second copy', created='2026-02-01T00:00:00+00:00', photos=[f'{USER_A}/other.jpg'])
    members = [{'position': 1, 'name': None, 'work_id': 'w1', 'works': {'title': 'Film', **film(second, first)}}]
    w = world(progress=[progress_row(total=1, have=1, need=0, done=100)], members=members)
    out = client.get(f'/api/sets/{SET_ID}', headers=AUTH).json()
    assert out['pieces'][0]['thing']['id'] == ITEM
    assert w.signed == [PATH]     # one path signed, not both copies'


def test_deleting_a_set_or_emptying_a_piece_maps_a_database_refusal_to_plain_words(client):
    w = world(write_errors=[(409, {'code': '23503', 'message': 'violates foreign key'})])
    r = client.delete(f'/api/sets/{SET_ID}', headers=AUTH)
    assert r.status_code == 404 and "isn't there any more" in r.json()['detail']['message']
    assert 'foreign key' not in r.text
    world(write_errors=[(409, {'code': '23503', 'message': 'violates foreign key'})])
    r = client.put(f'/api/sets/{SET_ID}/pieces/2', headers=AUTH, json={'item_id': None})
    assert r.status_code == 404 and 'foreign key' not in r.text
    world(write_errors=[(409, {'code': '23503', 'message': 'violates foreign key'})])
    r = client.delete(f'/api/sets/{SET_ID}/tab', headers=AUTH)
    assert r.status_code == 404 and 'foreign key' not in r.text


def test_collection_paths_reads_the_collections_table_not_the_summaries_function(client):
    """The mock refuses rpc/collection_summaries, so this passing means id, name and parent came from one light select."""
    w = world(item={'id': ITEM, 'release_id': None}, collection_items=[{'collection_id': COLL_LEAF}],
              collections=[collection_row(COLL_TOP, 'Anime and manga'), collection_row(COLL_LEAF, 'Trigun', COLL_TOP)])
    assert client.get(f'/api/items/{ITEM}/collections', headers=AUTH).status_code == 200
    (url, _, _), = w.calls_to('GET', 'collections')
    assert 'select=id%2Cname%2Cparent_id' in url or 'select=id,name,parent_id' in url
    assert not [1 for _, u, _, _ in w.calls if 'collection_summaries' in u]


def test_a_hand_filled_piece_can_be_emptied_from_the_item_pages_route(client):
    """The item page's 'Take it out of this set' is this same PUT with a null item (the film-held pieces stay held)."""
    w = world()
    assert client.put(f'/api/sets/{SET_ID}/pieces/2', headers=AUTH, json={'item_id': None}).json() == {'filled': False, 'cleared': True}
    assert w.calls_to('DELETE', 'set_piece_items') and not w.calls_to('PATCH', 'set_piece_items')


def test_a_set_pages_tile_carries_its_main_photos_turn(client):
    """U3: the turn comes with the photo in the same nested select (no extra call); an old row without one is 0."""
    turned = item_row(ITEM, 'Trigun, Volume 2', photos=[PATH, f'{USER_A}/back.jpg'])
    turned['photos'][0]['turn'] = 90
    turned['photos'][1]['turn'] = 180
    world(progress=[progress_row()], members=TRIGUN_MEMBERS,
          fills=[{'position': 2, 'item_id': ITEM, 'items': turned},
                 {'position': 4, 'item_id': ITEM_B, 'items': item_row(ITEM_B, 'Trigun, Volume 4', photos=[f'{USER_A}/v4.jpg'])}])
    out = client.get(f'/api/sets/{SET_ID}', headers=AUTH).json()
    assert out['pieces'][1]['thing']['photo_turn'] == 90       # the main (first) photo's turn, not the back's
    assert out['pieces'][3]['thing']['photo_turn'] == 0
    from app.sets import FILLS_SELECT, PIECES_SELECT
    assert 'photos(storage_path,position,turn,created_at,' in FILLS_SELECT and 'turn' in PIECES_SELECT
