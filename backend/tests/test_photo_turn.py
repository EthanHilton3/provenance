"""U3: a photo's stored turn, with no network. Setting it (the owner's own, a whole quarter), "Make main", the turn in
every reply that gives a photo's address, and the worker turning a photo before the AI reads it again.

That RLS keeps the turn to the owner, the check, and photo_turns() / make_main_photo() themselves are proven against the
real database in tests/db/test_photo_turn.py."""
import asyncio
import base64
import io
import json

import pytest
from PIL import Image

from app.images import Unreadable, turned_jpeg
from app.worker import Worker
from test_api import AUTH, ITEM, USER_A, FakeSupabase, client, use  # noqa: F401 (client is a fixture)
from test_intake import CATEGORIES, FakeDb, FakeOpenAI, job

PHOTO = '44444444-4444-4444-8444-444444444444'
PATH = f'{USER_A}/{PHOTO}.jpg'
COLLECTION = '55555555-5555-4555-8555-555555555555'


def body(call):
    return json.loads(call.content) if call.content else None


def signed(*paths):
    return (200, [{'path': p, 'signedURL': f'/object/sign/photos/{p}?token=t'} for p in paths])


# --- setting it -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize('turn', [0, 90, 180, 270])
def test_a_turn_is_saved_on_the_row_as_the_user(client, turn):
    row = {'id': PHOTO, 'item_id': ITEM, 'position': 0, 'turn': turn}
    fake = use(client, FakeSupabase([(200, [row])]))
    r = client.patch(f'/api/photos/{PHOTO}', headers=AUTH, json={'turn': turn})
    assert r.status_code == 200 and r.json() == row
    (call,) = fake.calls
    assert call.method == 'PATCH' and call.url.path == '/rest/v1/photos'
    assert call.url.params['id'] == f'eq.{PHOTO}' and 'storage_path' not in call.url.params['select']
    assert 'turn' in call.url.params['select'].split(',')
    assert body(call) == {'turn': turn}                                    # only the turn: the file is never touched
    assert call.headers['authorization'] == 'Bearer good'                   # as the user, so RLS decides whose it is


@pytest.mark.parametrize('bad', [{'turn': 45}, {'turn': 360}, {'turn': -90}, {'turn': '90deg'}, {}, {'turn': 90, 'position': 0}])
def test_anything_but_a_quarter_is_refused_before_the_database(client, bad):
    fake = use(client, FakeSupabase())
    assert client.patch(f'/api/photos/{PHOTO}', headers=AUTH, json=bad).status_code == 422
    assert fake.calls == []


def test_another_owners_photo_or_a_missing_one_is_404(client):
    use(client, FakeSupabase([(200, [])]))                                  # RLS: no row was updated
    r = client.patch(f'/api/photos/{PHOTO}', headers=AUTH, json={'turn': 90})
    assert r.status_code == 404 and r.json()['detail']['message'] == "That photo isn't there any more."


def test_turning_needs_a_sign_in(client):
    use(client, FakeSupabase(auth=(401, {'msg': 'bad'})))
    assert client.patch(f'/api/photos/{PHOTO}', json={'turn': 90}).status_code == 401


# --- Make main ------------------------------------------------------------------------------------------------------

def test_make_main_is_one_call_to_the_database_as_the_user(client):
    fake = use(client, FakeSupabase([(200, None)]))
    r = client.post(f'/api/photos/{PHOTO}/main', headers=AUTH)
    assert r.status_code == 204
    (call,) = fake.calls
    assert call.url.path == '/rest/v1/rpc/make_main_photo' and body(call) == {'p_photo_id': PHOTO}
    assert call.headers['authorization'] == 'Bearer good'


def test_make_main_on_a_photo_not_mine_is_404(client):
    use(client, FakeSupabase([(400, {'code': 'PT404', 'message': 'No such photo'})]))
    r = client.post(f'/api/photos/{PHOTO}/main', headers=AUTH)
    assert r.status_code == 404 and r.json()['detail']['message'] == "That photo isn't there any more."


# --- the turn in every reply ----------------------------------------------------------------------------------------

def test_an_items_photos_carry_their_turn(client):
    rows = [{'id': PHOTO, 'item_id': ITEM, 'position': 0, 'turn': 90, 'storage_path': PATH}]
    fake = use(client, FakeSupabase([(200, rows), signed(PATH)]))
    r = client.get(f'/api/items/{ITEM}/photos', headers=AUTH)
    assert r.status_code == 200
    (got,) = r.json()
    assert got['turn'] == 90 and got['url'].endswith(f'{PATH}?token=t') and 'storage_path' not in got
    assert 'turn' in fake.calls[0].url.params['select'].split(',')


def test_a_collections_tiles_and_things_carry_their_turns(client):
    """Its mosaic (and its children's), its own things: the turns are asked once, after signing, as the user."""
    p1, p2 = f'{USER_A}/one.jpg', f'{USER_A}/two.jpg'
    summary = {'id': COLLECTION, 'name': 'Films', 'parent_id': None, 'depth': 0, 'created_at': 't', 'updated_at': 't',
               'shared': False, 'subcollections': 0, 'things': 2, 'own_things': 2, 'sets': 0,
               'mosaic_item_ids': [ITEM, ITEM], 'mosaic_names': ['Totoro', 'Kiki'], 'mosaic_paths': [p1, p2], 'cover_path': None}
    thing = {'item_id': ITEM, 'name': 'Totoro', 'category_id': 'c', 'release_id': None, 'condition_grade': None, 'sealed': None,
             'created_at': 't', 'added_at': 't', 'storage_path': p1}
    fake = use(client, FakeSupabase([(200, [summary]), (200, [thing]), (200, [{'share_token': None}]), signed(p1, p2),
                                     (200, [{'storage_path': p1, 'turn': 180}])]))
    r = client.get(f'/api/collections/{COLLECTION}', headers=AUTH)
    assert r.status_code == 200, r.text
    out = r.json()
    assert [m['turn'] for m in out['collection']['mosaic']] == [180, 0]
    assert out['things'][0]['photo_turn'] == 180
    turns = fake.calls[-1]
    assert turns.url.path == '/rest/v1/rpc/photo_turns' and body(turns) == {'p_paths': [p1, p2]}
    assert turns.headers['authorization'] == 'Bearer good'


def test_the_collections_page_and_everything_inside_carry_turns(client):
    p1 = f'{USER_A}/one.jpg'
    summary = {'id': COLLECTION, 'name': 'Films', 'parent_id': None, 'depth': 0, 'created_at': 't', 'updated_at': 't',
               'shared': False, 'subcollections': 0, 'things': 1, 'own_things': 1, 'sets': 0,
               'mosaic_item_ids': [ITEM], 'mosaic_names': ['Totoro'], 'mosaic_paths': [p1], 'cover_path': None}
    use(client, FakeSupabase([(200, [summary]), signed(p1), (200, [{'storage_path': p1, 'turn': 270}])]))
    (top,) = client.get('/api/collections', headers=AUTH).json()
    assert top['mosaic'][0]['turn'] == 270

    inside = {'item_id': ITEM, 'name': 'Totoro', 'category_id': 'c', 'added_at': 't', 'storage_path': p1,
              'cover_rank': None, 'collection_id': COLLECTION}
    use(client, FakeSupabase([(200, [{'id': COLLECTION, 'name': 'Films', 'parent_id': None}]), (200, [inside]), signed(p1),
                              (200, [{'storage_path': p1, 'turn': 90}])]))
    out = client.get(f'/api/collections/{COLLECTION}/inside', headers=AUTH).json()
    assert out['things'][0]['photo_turn'] == 90 and out['things'][0]['photo_url'].endswith(f'{p1}?token=t')


def test_an_occasions_things_carry_their_turns(client):
    p1 = f'{USER_A}/one.jpg'
    occasion = {'id': ITEM, 'name': 'Birthday'}
    thing = {'item_id': ITEM, 'name': 'Totoro', 'storage_path': p1}
    fake = use(client, FakeSupabase([(200, [occasion]), (200, [thing]), signed(p1), (200, [{'storage_path': p1, 'turn': 90}])]))
    r = client.get(f'/api/occasions/{ITEM}', headers=AUTH)
    assert r.status_code == 200, r.text
    assert r.json()['things'][0]['photo_turn'] == 90
    assert fake.calls[-1].url.path == '/rest/v1/rpc/photo_turns'


def test_turns_fail_soft_the_photos_still_show(client):
    p1 = f'{USER_A}/one.jpg'
    summary = {'id': COLLECTION, 'name': 'Films', 'parent_id': None, 'depth': 0, 'created_at': 't', 'updated_at': 't',
               'shared': False, 'subcollections': 0, 'things': 1, 'own_things': 1, 'sets': 0,
               'mosaic_item_ids': [ITEM], 'mosaic_names': ['Totoro'], 'mosaic_paths': [p1], 'cover_path': None}
    use(client, FakeSupabase([(200, [summary]), signed(p1), (500, {'message': 'down'})]))
    r = client.get('/api/collections', headers=AUTH)
    assert r.status_code == 200
    assert r.json()[0]['mosaic'][0] == {'item_id': ITEM, 'name': 'Totoro', 'url': r.json()[0]['mosaic'][0]['url'], 'turn': 0}


def test_an_intake_jobs_photos_carry_their_turn(client):
    row = {'id': ITEM, 'mode': 'single', 'status': 'needs_review', 'card': None, 'photos': [
        {'id': PHOTO, 'storage_path': PATH, 'item_id': None, 'width': 10, 'height': 20, 'position': 0, 'turn': 90,
         'created_at': 't'}], 'items': []}
    fake = use(client, FakeSupabase([(200, [row]), signed(PATH)]))
    r = client.get(f'/api/intake/jobs/{ITEM}', headers=AUTH)
    assert r.status_code == 200, r.text
    assert r.json()['photos'][0]['turn'] == 90
    assert 'turn' in fake.calls[0].url.params['select']


# --- the worker turns the pixels before the AI reads them -------------------------------------------------------------

def marked(size=(400, 300)) -> bytes:
    """A photo with a red block at the top left, the rest blue: where the red goes says which way it turned."""
    img = Image.new('RGB', size, (20, 40, 220))
    img.paste((230, 20, 20), (0, 0, 60, 60))
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=95)
    return buf.getvalue()


def red_at(img: Image.Image, xy) -> bool:
    r, _, b = img.getpixel(xy)
    return r > 180 and b < 90


@pytest.mark.parametrize('turn, size, corner', [
    (0, (400, 300), (10, 10)),      # as stored
    (90, (300, 400), (289, 10)),    # a quarter clockwise: the top left goes to the top right
    (180, (400, 300), (389, 289)),  # half: to the bottom right
    (270, (300, 400), (10, 389)),   # three quarters: to the bottom left
])
def test_turned_jpeg_turns_clockwise(turn, size, corner):
    out = Image.open(io.BytesIO(turned_jpeg(marked(), turn)))
    assert out.size == size and red_at(out, corner)


def test_turned_jpeg_leaves_an_unturned_photo_alone_and_refuses_nonsense():
    data = marked()
    assert turned_jpeg(data, 0) is data and turned_jpeg(data, None) is data
    with pytest.raises(ValueError):
        turned_jpeg(data, 45)
    with pytest.raises(Unreadable):
        turned_jpeg(b'not a jpeg', 90)


class MarkedStorage:
    def __init__(self):
        self.downloads = []

    async def download(self, path):
        self.downloads.append(path)
        return marked()


def sent_images(request: dict) -> list[Image.Image]:
    parts = [c for c in request['input'][1]['content'] if c['type'] == 'input_image']
    return [Image.open(io.BytesIO(base64.b64decode(p['image_url'].split(',', 1)[1]))) for p in parts]


def test_the_worker_turns_a_turned_photo_before_the_ai_reads_it():
    rows = [{'id': 'p0', 'owner_id': USER_A, 'storage_path': f'{USER_A}/p0.jpg', 'turn': 90},
            {'id': 'p1', 'owner_id': USER_A, 'storage_path': f'{USER_A}/p1.jpg', 'turn': 0}]
    db, storage, fake = FakeDb(rows), MarkedStorage(), FakeOpenAI()
    w = Worker(db, storage, fake.client(), CATEGORIES, name='w1')
    asyncio.run(w.handle(job(photo_count=2)))
    assert db.writes[0][1]['status'] == 'needs_review'
    turned, flat = sent_images(fake.requests[0])
    assert turned.size == (300, 400) and red_at(turned, (289, 10))   # read the way its owner sees it
    assert flat.size == (400, 300) and red_at(flat, (10, 10))         # an unturned one goes as stored
    assert storage.downloads == [f'{USER_A}/p0.jpg', f'{USER_A}/p1.jpg']   # the files themselves are only read


def test_the_worker_asks_for_the_turn_with_the_photos():
    captured = {}

    class Db(FakeDb):
        async def select(self, table, params):
            captured.update(params)
            return await super().select(table, params)

    db = Db([{'id': 'p0', 'owner_id': USER_A, 'storage_path': f'{USER_A}/p0.jpg'}])   # an old row with no turn: as stored
    w = Worker(db, MarkedStorage(), FakeOpenAI().client(), CATEGORIES, name='w1')
    asyncio.run(w.handle(job()))
    assert 'turn' in captured['select'].split(',') and db.writes[0][1]['status'] == 'needs_review'
