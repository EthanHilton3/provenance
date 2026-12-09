"""S14a's routes, with Supabase replaced by a mock transport: each route's calls, the refusals' plain words, and the
share page (no sign-in, the same answer for every bad link, photos signed only for the things the token listed)."""
import io
import json
import re

import httpx
import pytest
from PIL import Image

import photo_images as P

from test_api import AUTH, USER_A, FakeSupabase, client, use  # noqa: F401 (fixture)

COL = '44444444-4444-4444-8444-444444444444'
KID = '55555555-5555-4555-8555-555555555555'
ITEM = '33333333-3333-4333-8333-333333333333'
ITEM2 = '66666666-6666-4666-8666-666666666666'
TOKEN = 'AbCdEfGhIjKlMnOpQrStUvWx'
TOP = '77777777-7777-4777-8777-777777777777'


def own_thing(id_, name, path=None):
    return {'item_id': id_, 'added_at': 't', 'name': name, 'category_id': 'c', 'release_id': None,
            'condition_grade': None, 'sealed': None, 'created_at': 't', 'storage_path': path}


def summary(id_, name, parent=None, depth=0, paths=(), ids=(), names=()):
    return {'id': id_, 'name': name, 'parent_id': parent, 'depth': depth, 'created_at': 't', 'updated_at': 't',
            'shared': False, 'subcollections': 1, 'things': 3, 'own_things': 1, 'sets': 2,
            'mosaic_item_ids': list(ids), 'mosaic_names': list(names), 'mosaic_paths': list(paths)}


def signed(*paths):
    return (200, [{'path': p, 'signedURL': f'/object/sign/photos/{p}?token=t'} for p in paths])


def body(call):
    return json.loads(call.content) if call.content else None


def test_list_top_level_signs_mosaics_and_never_returns_paths(client):
    path = f'{USER_A}/a.jpg'
    fake = use(client, FakeSupabase([
        (200, [summary(COL, 'Anime and manga', paths=[path, None], ids=[ITEM, ITEM2], names=['Trigun 1', 'Poster']),
               summary(KID, 'Manga', parent=COL, depth=1)]),
        signed(path),
    ]))
    r = client.get('/api/collections', headers=AUTH)
    assert r.status_code == 200
    out = r.json()
    assert [c['name'] for c in out] == ['Anime and manga']          # top level only
    assert out[0]['mosaic'][0]['url'].endswith(f'{path}?token=t') and out[0]['mosaic'][1]['url'] is None
    assert 'mosaic_paths' not in out[0] and path not in json.dumps({k: v for k, v in out[0].items() if k != 'mosaic'})
    assert fake.calls[0].url.path == '/rest/v1/rpc/collection_summaries'
    assert fake.calls[0].headers['authorization'] == 'Bearer good'   # RLS applies
    assert body(fake.calls[1]) == {'expiresIn': 3600, 'paths': [path]}


def test_list_all_is_for_the_pickers_and_signs_nothing(client):
    fake = use(client, FakeSupabase([(200, [summary(COL, 'A'), summary(KID, 'B', parent=COL, depth=1)])]))
    out = client.get('/api/collections?scope=all', headers=AUTH).json()
    assert [(c['name'], c['depth']) for c in out] == [('A', 0), ('B', 1)] and 'mosaic' not in out[0]
    assert len(fake.calls) == 1
    assert client.get('/api/collections?scope=nope', headers=AUTH).status_code == 422


def test_one_collection_with_its_path_children_things_and_link(client):
    p_thing, p_kid = f'{USER_A}/t.jpg', f'{USER_A}/k.jpg'
    rows = [summary('top', 'Anime and manga'), summary(COL, 'Manga', parent='top', depth=1),
            summary(KID, 'Trigun', parent=COL, depth=2, paths=[p_kid], ids=[ITEM], names=['Trigun 1'])]
    fake = use(client, FakeSupabase([
        (200, rows), (200, [own_thing(ITEM, 'Trigun 1', p_thing)]), (200, [{'share_token': TOKEN}]),
        signed(p_kid, p_thing),
    ]))
    out = client.get(f'/api/collections/{COL}', headers=AUTH).json()
    assert out['path'] == [{'id': 'top', 'name': 'Anime and manga'}]
    assert [c['name'] for c in out['children']] == ['Trigun'] and out['children'][0]['mosaic'][0]['url']
    assert out['things'][0]['name'] == 'Trigun 1' and out['things'][0]['photo_url'].endswith(f'{p_thing}?token=t')
    assert out['share'] == {'token': TOKEN}
    assert fake.calls[1].url.path == '/rest/v1/rpc/collection_things' and body(fake.calls[1]) == {'p_collection_id': COL}
    assert 'storage_path' not in json.dumps(out['things'])


class ShortUrls(FakeSupabase):
    """A PostgREST in front of a proxy that refuses a GET whose URL is over 8 KB (414), as real ones do."""

    def client(self):
        inner = super().client()
        handler = inner._transport.handler

        def limited(request):
            if request.method == 'GET' and len(str(request.url)) > 8192:
                return httpx.Response(414, text='URI Too Long')
            return handler(request)
        return httpx.AsyncClient(transport=httpx.MockTransport(limited))


def test_a_collection_with_300_things_opens(client):
    """Review fix 1: the things and their photos come from one RPC with a body, so no URL grows with the count."""
    ids = [f'{n:08d}-0000-4000-8000-000000000000' for n in range(300)]
    paths = [f'{USER_A}/{i}.jpg' for i in ids]
    fake = use(client, ShortUrls([
        (200, [summary(COL, 'Cards')]), (200, [own_thing(i, f'Card {n}', p) for n, (i, p) in enumerate(zip(ids, paths))]),
        (200, [{'share_token': None}]), signed(*paths),
    ]))
    r = client.get(f'/api/collections/{COL}', headers=AUTH)
    assert r.status_code == 200 and len(r.json()['things']) == 300
    assert all(t['photo_url'] for t in r.json()['things'])
    assert all(len(str(c.url)) < 8192 for c in fake.calls)
    # Removing 300 at once goes in a body too.
    fake.rest_replies = [(200, 300)]
    r = client.post(f'/api/collections/{COL}/items/remove', headers=AUTH, json={'item_ids': ids})
    assert r.status_code == 200 and r.json() == {'removed': 300}


def test_a_collection_that_isnt_mine_is_404(client):
    use(client, FakeSupabase([(200, [summary(KID, 'Mine')])]))
    r = client.get(f'/api/collections/{COL}', headers=AUTH)
    assert r.status_code == 404 and "isn't there" in r.json()['detail']['message']


def test_create_is_one_call_and_never_sends_an_owner(client):
    fake = use(client, FakeSupabase([(200, COL)]))
    r = client.post('/api/collections', headers=AUTH, json={'name': '  Manga ', 'parent_id': KID, 'item_ids': [ITEM, ITEM2]})
    assert r.status_code == 201 and r.json() == {'id': COL}
    assert fake.calls[0].url.path == '/rest/v1/rpc/create_collection'
    assert body(fake.calls[0]) == {'p_name': 'Manga', 'p_parent_id': KID, 'p_item_ids': [ITEM, ITEM2]}
    for bad in ({'name': ''}, {'name': 'x' * 121}, {'name': 'x', 'owner_id': USER_A}, {'name': 'x', 'item_ids': ['nope']}):
        assert client.post('/api/collections', headers=AUTH, json=bad).status_code == 422


@pytest.mark.parametrize('detail, words', [
    ('too_deep', 'Collections nest at most two deep, so this one can\'t go there.'),
    ('loop', 'A collection can\'t go inside itself, or inside a collection that is inside it.'),
])
def test_nesting_refusals_come_back_in_plain_words(client, detail, words):
    refusal = (422, {'code': 'PT422', 'details': detail, 'message': words, 'hint': None})
    use(client, FakeSupabase([refusal, refusal]))
    r = client.post('/api/collections', headers=AUTH, json={'name': 'Volume 1', 'parent_id': KID})
    assert r.status_code == 422 and r.json()['detail'] == {'message': words, 'reason': detail}
    r = client.patch(f'/api/collections/{COL}', headers=AUTH, json={'parent_id': KID})
    assert r.status_code == 422 and r.json()['detail']['message'] == words


def test_a_refusal_without_its_own_words_gets_ours(client):
    use(client, FakeSupabase([(422, {'code': 'PT422', 'details': 'too_deep', 'message': ''})]))
    r = client.patch(f'/api/collections/{COL}', headers=AUTH, json={'parent_id': KID})
    assert r.json()['detail']['message'] == 'Collections nest at most two deep, so this one can\'t go there.'


def test_another_owners_parent_or_thing_is_a_plain_404(client):
    use(client, FakeSupabase([(409, {'code': '23503', 'message': 'insert or update violates foreign key constraint'})]))
    r = client.post('/api/collections', headers=AUTH, json={'name': 'x', 'parent_id': KID})
    assert r.status_code == 404 and r.json()['detail']['message'] == "That collection or thing isn't there any more."


def test_rename_and_move_send_only_what_changed(client):
    fake = use(client, FakeSupabase([(200, [{'id': COL}]), (200, None), (200, []),
                                     (400, {'code': 'PT404', 'message': 'No such collection'})]))
    assert client.patch(f'/api/collections/{COL}', headers=AUTH, json={'name': 'Comics'}).status_code == 200
    assert body(fake.calls[0]) == {'name': 'Comics'} and fake.calls[0].method == 'PATCH'
    # A move goes through move_collection() (the owner's lock first), never a plain update of parent_id.
    assert client.patch(f'/api/collections/{COL}', headers=AUTH, json={'parent_id': None}).status_code == 200
    assert fake.calls[1].url.path == '/rest/v1/rpc/move_collection'
    assert body(fake.calls[1]) == {'p_collection_id': COL, 'p_parent_id': None}   # the top level
    assert client.patch(f'/api/collections/{COL}', headers=AUTH, json={'name': 'x'}).status_code == 404
    assert client.patch(f'/api/collections/{COL}', headers=AUTH, json={'parent_id': KID}).status_code == 404
    for bad in ({}, {'name': None}, {'share_token': 'x'}, {'owner_id': USER_A}, {'name': 'x', 'parent_id': KID}):
        assert client.patch(f'/api/collections/{COL}', headers=AUTH, json=bad).status_code == 422


def test_delete(client):
    fake = use(client, FakeSupabase([(200, []), (400, {'code': 'PT404', 'message': 'No such collection'})]))
    assert client.delete(f'/api/collections/{COL}', headers=AUTH).status_code == 204
    assert fake.calls[0].url.path == '/rest/v1/rpc/delete_collection' and body(fake.calls[0]) == {'p_collection_id': COL}
    assert len(fake.calls) == 1                                   # no covers: nothing to delete in storage
    assert client.delete(f'/api/collections/{COL}', headers=AUTH).status_code == 404
    assert len(fake.calls) == 2


def test_add_and_remove_things(client):
    fake = use(client, FakeSupabase([(200, 2), (200, 1), (400, {'code': 'PT404', 'message': 'No such collection'})]))
    assert client.post(f'/api/collections/{COL}/items', headers=AUTH, json={'item_ids': [ITEM, ITEM2]}).json() == {'added': 2}
    assert body(fake.calls[0]) == {'p_collection_id': COL, 'p_item_ids': [ITEM, ITEM2]}
    r = client.post(f'/api/collections/{COL}/items/remove', headers=AUTH, json={'item_ids': [ITEM]})
    assert r.json() == {'removed': 1} and fake.calls[1].url.path == '/rest/v1/rpc/remove_collection_items'
    assert body(fake.calls[1]) == {'p_collection_id': COL, 'p_item_ids': [ITEM]}
    # No such collection: 404.
    assert client.post(f'/api/collections/{COL}/items/remove', headers=AUTH, json={'item_ids': [ITEM]}).status_code == 404
    assert client.post(f'/api/collections/{COL}/items', headers=AUTH, json={'item_ids': []}).status_code == 422


def test_covers(client):
    fake = use(client, FakeSupabase([(200, None), (422, {'code': 'PT422', 'details': 'not_inside', 'message': ''})]))
    assert client.put(f'/api/collections/{COL}/covers', headers=AUTH, json={'item_ids': [ITEM]}).status_code == 204
    assert body(fake.calls[0]) == {'p_collection_id': COL, 'p_item_ids': [ITEM]}
    r = client.put(f'/api/collections/{COL}/covers', headers=AUTH, json={'item_ids': [ITEM2]})
    assert r.status_code == 422 and 'a collection inside it' in r.json()['detail']['message']
    # Up to four (CK1); a fifth is refused before the database.
    assert client.put(f'/api/collections/{COL}/covers', headers=AUTH, json={'item_ids': [ITEM] * 5}).status_code == 422
    assert len(fake.calls) == 2


def inside_row(item, coll, name, path=None, rank=None, added='2026-12-04T10:00:00Z'):
    return {'item_id': item, 'collection_id': coll, 'name': name, 'category_id': 'c', 'added_at': added,
            'storage_path': path, 'cover_rank': rank}


def test_everything_inside_for_the_cover_sheet_says_where_each_thing_is(client):
    """The cover sheet's tick list: every thing from the collection and below, once each, with where it is said from
    this collection ([] is the collection itself) and its cover rank; photos signed, never paths."""
    p = f'{USER_A}/t.jpg'
    tree = [{'id': TOP, 'name': 'Anime and manga', 'parent_id': None}, {'id': COL, 'name': 'Manga', 'parent_id': TOP},
            {'id': KID, 'name': 'Trigun', 'parent_id': COL}]
    fake = use(client, FakeSupabase([
        (200, tree),
        (200, [inside_row(ITEM, KID, 'Trigun 1', p, rank=1), inside_row(ITEM, TOP, 'Trigun 1', p, rank=1),
               inside_row(ITEM2, COL, 'Akira 1')]),
        signed(p),
    ]))
    out = client.get(f'/api/collections/{TOP}/inside', headers=AUTH)
    assert out.status_code == 200, out.text
    things = out.json()['things']
    assert [(t['id'], t['cover_rank'], t['places']) for t in things] == [
        (ITEM, 1, [[], ['Manga', 'Trigun']]), (ITEM2, None, [['Manga']])]
    assert things[0]['photo_url'].endswith(f'{p}?token=t') and 'storage_path' not in json.dumps(things)
    assert fake.calls[1].url.path == '/rest/v1/rpc/collection_inside' and body(fake.calls[1]) == {'p_collection_id': TOP}
    assert fake.calls[0].headers['authorization'] == 'Bearer good'   # as the user: RLS applies


def test_everything_inside_a_collection_that_isnt_mine_is_404(client):
    fake = use(client, FakeSupabase([(200, [])]))
    assert client.get(f'/api/collections/{COL}/inside', headers=AUTH).status_code == 404
    assert len(fake.calls) == 1


def test_share_and_stop_sharing(client):
    fake = use(client, FakeSupabase([(200, TOKEN), (200, [{'id': COL}]), (200, [])]))
    assert client.post(f'/api/collections/{COL}/share', headers=AUTH).json() == {'token': TOKEN}
    assert fake.calls[0].url.path == '/rest/v1/rpc/share_collection'
    assert client.delete(f'/api/collections/{COL}/share', headers=AUTH).status_code == 204
    assert body(fake.calls[1]) == {'share_token': None}
    assert client.delete(f'/api/collections/{COL}/share', headers=AUTH).status_code == 404


def test_every_private_route_needs_a_sign_in(client):
    use(client, FakeSupabase(auth=(401, {'msg': 'no'})))
    for method, path in (('get', '/api/collections'), ('get', f'/api/collections/{COL}'), ('post', f'/api/collections/{COL}/share'),
                         ('delete', f'/api/collections/{COL}'), ('get', f'/api/collections/{COL}/inside'),
                         ('delete', f'/api/collections/{COL}/cover-photo')):
        assert getattr(client, method)(path, headers=AUTH).status_code == 401


# ---- an uploaded cover (CK3) ---------------------------------------------------------------------------------------

def storage_calls(fake, part):
    return [c for c in fake.calls if '/storage/v1/' in c.url.path and part in c.url.path]


def test_an_uploaded_cover_is_cleaned_kept_in_my_covers_folder_and_replaces_the_old_one(client):
    """Cleaned as an item photo is (no EXIF or GPS, upright, JPEG), stored at <me>/covers/<uuid>.jpg, set through the
    function, and the old cover's file is deleted after; the reply is a signed URL, never the path."""
    original = P.make('JPEG')
    old = f'{USER_A}/covers/{ITEM}.jpg'
    fake = use(client, FakeSupabase([(200, {'Key': 'x'}), (200, old), (200, []), (200, [])]))
    r = client.post(f'/api/collections/{COL}/cover-photo', headers=AUTH, files={'file': ('shelf.jpg', original, 'image/jpeg')})
    assert r.status_code == 201, r.text
    up, rpc, remove, sign = fake.calls
    path = up.url.path.split('/storage/v1/object/photos/')[1]
    assert re.fullmatch(rf'{USER_A}/covers/[0-9a-f-]{{36}}\.jpg', path)
    assert up.headers['authorization'] == 'Bearer good'           # as me: the bucket's own-folder policy applies
    assert not any(secret in up.content for secret in P.SECRETS)
    assert dict(Image.open(io.BytesIO(up.content)).getexif()) == {}
    assert rpc.url.path == '/rest/v1/rpc/set_collection_cover_photo' and body(rpc) == {'p_collection_id': COL, 'p_path': path}
    assert remove.method == 'DELETE' and body(remove) == {'prefixes': [old]}
    assert body(sign) == {'expiresIn': 3600, 'paths': [path]}
    assert path not in r.text


def test_a_refused_cover_upload_leaves_no_file_behind(client):
    fake = use(client, FakeSupabase([(200, {'Key': 'x'}), (400, {'code': 'PT404', 'message': 'No such collection'}), (200, [])]))
    r = client.post(f'/api/collections/{COL}/cover-photo', headers=AUTH, files={'file': ('a.jpg', P.make('JPEG'), 'image/jpeg')})
    assert r.status_code == 404
    up, _, remove = fake.calls
    assert body(remove) == {'prefixes': [up.url.path.split('/storage/v1/object/photos/')[1]]}


def test_a_cover_that_isnt_a_photo_never_reaches_storage(client):
    fake = use(client, FakeSupabase())
    r = client.post(f'/api/collections/{COL}/cover-photo', headers=AUTH, files={'file': ('a.txt', b'not a photo', 'text/plain')})
    assert r.status_code == 415 and fake.calls == []
    assert client.post(f'/api/collections/{COL}/cover-photo', files={'file': ('a.jpg', P.make('JPEG'), 'image/jpeg')}).status_code == 401


def test_removing_the_cover_deletes_its_file_and_brings_the_things_back(client):
    old = f'{USER_A}/covers/{ITEM}.jpg'
    fake = use(client, FakeSupabase([(200, old), (200, []), (200, None)]))
    assert client.delete(f'/api/collections/{COL}/cover-photo', headers=AUTH).status_code == 204
    assert body(fake.calls[0]) == {'p_collection_id': COL, 'p_path': None} and body(fake.calls[1]) == {'prefixes': [old]}
    assert client.delete(f'/api/collections/{COL}/cover-photo', headers=AUTH).status_code == 204   # none: nothing to delete
    assert len(fake.calls) == 3


def test_deleting_a_collection_deletes_exactly_the_covers_the_function_returns(client):
    """Review 2: the function reads its deleted rows' covers under the owner's lock; the route reads nothing itself
    and removes exactly those (a child moved out meanwhile isn't in the list, so its file stays)."""
    gone = [f'{USER_A}/covers/a.jpg', f'{USER_A}/covers/b.jpg']
    fake = use(client, FakeSupabase([(200, gone), (200, [])]))
    assert client.delete(f'/api/collections/{COL}', headers=AUTH).status_code == 204
    rpc, remove = fake.calls
    assert rpc.url.path == '/rest/v1/rpc/delete_collection'
    assert remove.method == 'DELETE' and body(remove) == {'prefixes': gone}


def test_a_cover_file_that_wont_store_is_a_plain_502_and_sets_nothing(client):
    """Review 8: storage refusing the upload says so in plain words; the collection is never touched."""
    fake = use(client, FakeSupabase([(500, {'message': 'storage down'})]))
    r = client.post(f'/api/collections/{COL}/cover-photo', headers=AUTH, files={'file': ('a.jpg', P.make('JPEG'), 'image/jpeg')})
    assert r.status_code == 502 and r.json()['detail']['message'] == 'Could not save the photo, try again.'
    assert len(fake.calls) == 1 and 'storage down' not in r.text


def test_a_cover_shows_on_the_tile_as_a_signed_url(client):
    cover = f'{USER_A}/covers/a.jpg'
    row = {**summary(COL, 'Anime and manga', paths=[f'{USER_A}/t.jpg'], ids=[ITEM], names=['Trigun 1']), 'cover_path': cover}
    fake = use(client, FakeSupabase([(200, [row]), signed(cover, f'{USER_A}/t.jpg')]))
    out = client.get('/api/collections', headers=AUTH).json()[0]
    assert out['cover_url'].endswith(f'{cover}?token=t') and out['has_cover'] is True
    assert 'cover_path' not in out and set(body(fake.calls[1])['paths']) == {cover, f'{USER_A}/t.jpg'}


# ---- the share page -----------------------------------------------------------------------------------------------

def shared_row(cid, name, depth, parent, item=None, item_name=None, sets=0, mosaic=(), cover=False, rank=1):
    return {'collection_id': cid, 'collection_name': name, 'parent_id': parent, 'depth': depth, 'has_cover': cover,
            'sets': sets, 'mosaic_item_ids': list(mosaic), 'item_id': item, 'item_name': item_name,
            'category': 'Manga' if item else None, 'release_title': None, 'edition': None, 'format': None,
            'condition_grade': None, 'sealed': None, 'newest_rank': rank if item else None}


DEEP = '88888888-8888-4888-8888-888888888888'
EMPTY = '99999999-9999-4999-8999-999999999999'
ITEM3 = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'


def shared_tree():
    """Manga (shared) > Trigun > Deep, and Manga > Empty. Akira 1 in Manga; Trigun 1 in Trigun and Deep; Trigun 2 in Deep."""
    return [shared_row(COL, 'Manga', 0, None, ITEM, 'Akira 1', sets=2, mosaic=[ITEM2, ITEM], rank=3),
            shared_row(EMPTY, 'Empty', 1, COL),
            shared_row(KID, 'Trigun', 1, COL, ITEM2, 'Trigun 1', sets=1, mosaic=[ITEM2, ITEM3], cover=True, rank=2),
            shared_row(DEEP, 'Deep', 2, KID, ITEM3, 'Trigun 2', mosaic=[ITEM3, ITEM2], rank=1),
            shared_row(DEEP, 'Deep', 2, KID, ITEM2, 'Trigun 1', mosaic=[ITEM3, ITEM2], rank=2)]


def test_share_page_needs_no_sign_in_and_is_laid_out_like_a_collection(client):
    p1, p2, cover = f'{USER_A}/one.jpg', f'{USER_A}/two.jpg', f'{USER_A}/covers/k.jpg'
    fake = use(client, FakeSupabase([
        (200, shared_tree()),
        # The paths functions answering for something not returned (they can't, but if they did) are never signed.
        (200, [{'item_id': ITEM, 'storage_path': p1}, {'item_id': ITEM2, 'storage_path': p2},
               {'item_id': 'not-listed', 'storage_path': f'{USER_A}/secret.jpg'}]),
        (200, [{'collection_id': KID, 'storage_path': cover}, {'collection_id': 'not-listed', 'storage_path': f'{USER_A}/covers/x.jpg'}]),
        signed(p1, p2, cover),
        (200, [{'storage_path': p2, 'turn': 270}]),                  # U3: the turns of the shared things' photos
    ]))
    r = client.get(f'/api/shared/{TOKEN}')                       # no Authorization header at all
    assert r.status_code == 200 and r.headers['cache-control'] == 'no-store'
    out = r.json()
    assert out['root_id'] == COL and out['path'] == []
    assert out['collection'] == {'id': COL, 'name': 'Manga', 'subcollections': 3, 'things': 3, 'sets': 2}
    assert [(k['name'], k['subcollections'], k['things']) for k in out['children']] == [('Empty', 0, 0), ('Trigun', 1, 2)]
    trigun = out['children'][1]
    assert trigun['cover_url'].endswith(f'{cover}?token=t') and out['children'][0]['cover_url'] is None
    assert [m['name'] for m in trigun['mosaic']] == ['Trigun 1', 'Trigun 2']
    assert trigun['mosaic'][0]['url'].endswith(f'{p2}?token=t') and trigun['mosaic'][1]['url'] is None
    assert [t['name'] for t in out['things']] == ['Akira 1'] and out['things'][0]['photo_url'].endswith(f'{p1}?token=t')
    # Everything inside: each thing once, with every place it is in, said from here ([] is Manga itself).
    assert {t['name']: t['places'] for t in out['inside']} == {
        'Akira 1': [[]], 'Trigun 1': [['Trigun'], ['Trigun', 'Deep']], 'Trigun 2': [['Trigun', 'Deep']]}
    anon, photos, covers, sign, turns = fake.calls
    assert anon.url.path == '/rest/v1/rpc/shared_collection_tree' and anon.headers['authorization'] == 'Bearer anon-test'
    assert body(anon) == {'p_token': TOKEN, 'p_collection_id': None}
    assert photos.url.path == '/rest/v1/rpc/shared_collection_photos' and photos.headers['authorization'] == 'Bearer service-test'
    assert covers.url.path == '/rest/v1/rpc/shared_collection_covers' and covers.headers['authorization'] == 'Bearer service-test'
    assert body(sign) == {'expiresIn': 600, 'paths': sorted([p1, p2, cover])}
    # U3: the turns are asked for with the service key, for the shared things' photos only (never the uploaded cover),
    # and each goes out beside its URL.
    assert turns.url.path == '/rest/v1/rpc/photo_turns' and turns.headers['authorization'] == 'Bearer service-test'
    assert body(turns) == {'p_paths': sorted([p1, p2])}
    assert [m['turn'] for m in trigun['mosaic']] == [270, 0] and out['things'][0]['photo_turn'] == 0
    assert {t['name']: t['photo_turn'] for t in out['inside']} == {'Akira 1': 0, 'Trigun 1': 270, 'Trigun 2': 0}
    for field in ('price_paid', 'location', 'notes', 'giver', 'occasion', 'owner_id', 'storage_path', 'cover_path', 'secret'):
        assert field not in r.text
    # Review 1: no time goes out, anywhere in the reply; an order-only rank instead.
    assert 'added_at' not in r.text and 'created_at' not in r.text
    assert {t['name']: t['newest_rank'] for t in out['inside']} == {'Akira 1': 3, 'Trigun 1': 2, 'Trigun 2': 1}


def test_a_collection_inside_the_link_opens_with_its_way_back_and_signs_only_what_it_shows(client):
    p1, p2 = f'{USER_A}/one.jpg', f'{USER_A}/two.jpg'
    fake = use(client, FakeSupabase([
        (200, shared_tree()),
        (200, [{'item_id': ITEM, 'storage_path': p1}, {'item_id': ITEM2, 'storage_path': p2}]),
        signed(p2),
    ]))
    r = client.get(f'/api/shared/{TOKEN}/{DEEP}')
    assert r.status_code == 200, r.text
    out = r.json()
    assert out['root_id'] == COL and out['path'] == [{'id': COL, 'name': 'Manga'}, {'id': KID, 'name': 'Trigun'}]
    assert out['collection']['name'] == 'Deep' and out['children'] == []
    assert [t['name'] for t in out['things']] == ['Trigun 2', 'Trigun 1']
    assert body(fake.calls[0]) == {'p_token': TOKEN, 'p_collection_id': DEEP}
    # Akira 1 (in Manga, above Deep) is never signed for this page, and no covers are asked for (none inside Deep).
    assert body(fake.calls[2]) == {'expiresIn': 600, 'paths': [p2]} and len(fake.calls) == 4
    assert body(fake.calls[3]) == {'p_paths': [p2]}                     # U3: the turns of what it shows only


def test_a_collection_outside_the_link_is_the_same_as_a_wrong_link(client):
    fake = use(client, FakeSupabase([(200, [])]))
    r = client.get(f'/api/shared/{TOKEN}/{TOP}')
    assert r.status_code == 404 and r.json() == {'detail': {'message': "This link doesn't work any more"}}
    assert body(fake.calls[0]) == {'p_token': TOKEN, 'p_collection_id': TOP} and len(fake.calls) == 1
    # Not an id at all: never reaches the database.
    r = client.get(f'/api/shared/{TOKEN}/not-an-id')
    assert r.status_code == 404 and r.json()['detail']['message'] == "This link doesn't work any more"
    assert len(fake.calls) == 1
    # If the function ever answered without the asked-for collection, the page still refuses.
    use(client, FakeSupabase([(200, shared_tree())]))
    assert client.get(f'/api/shared/{TOKEN}/{TOP}').status_code == 404


@pytest.mark.parametrize('token', ['short', 'x' * 23 + '!', 'A' * 65])
def test_a_malformed_token_never_reaches_the_database(client, token):
    fake = use(client, FakeSupabase())
    r = client.get(f'/api/shared/{token}')
    assert r.status_code == 404 and r.json()['detail']['message'] == "This link doesn't work any more"
    assert client.get(f'/api/shared/{token}/{COL}').status_code == 404
    assert fake.calls == []


def test_a_wrong_or_cleared_token_gets_the_same_answer(client):
    fake = use(client, FakeSupabase([(200, [])]))
    r = client.get(f'/api/shared/{TOKEN}')
    assert r.status_code == 404 and r.json() == {'detail': {'message': "This link doesn't work any more"}}
    assert len(fake.calls) == 1                                   # nothing signed


def test_share_page_still_opens_when_photos_cant_be_read(client):
    use(client, FakeSupabase([(200, [shared_row(COL, 'Manga', 0, None, ITEM, 'Akira 1')]), (500, {'message': 'down'})]))
    out = client.get(f'/api/shared/{TOKEN}').json()
    assert out['things'][0]['photo_url'] is None
