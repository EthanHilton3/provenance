"""S14b's routes, with Supabase replaced by a mock transport: people (list with counts, create, rename, delete), an
occasion's and a person's page (signed photos, never storage paths), merge and its refusals in plain words, and the
thank-you tick through the item's version check."""
import json

import pytest

from test_api import AUTH, USER_A, FakeSupabase, client, use  # noqa: F401 (fixture)

OCC = '77777777-7777-4777-8777-777777777777'
OCC2 = '88888888-8888-4888-8888-888888888888'
PER = '99999999-9999-4999-8999-999999999999'
PER2 = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'
ITEM = '33333333-3333-4333-8333-333333333333'


def body(call):
    return json.loads(call.content) if call.content else None


def row(name, path=None, **kw):
    return {'item_id': ITEM, 'name': name, 'category_id': 'c', 'release_id': None, 'created_at': 't', 'version': 3,
            'occasion_id': OCC, 'occasion_name': 'Our wedding', 'occasion_kind': 'wedding', 'giver_id': PER,
            'giver_name': 'Sam', 'thank_you_needed': None, 'needs_thank_you': True, 'thank_you_sent': False,
            'thank_you_sent_on': None, 'storage_path': path, **kw}


def signed(*paths):
    return (200, [{'path': p, 'signedURL': f'/object/sign/photos/{p}?token=t'} for p in paths])


# --- people ---------------------------------------------------------------------------------------------------

def test_people_list_comes_with_counts(client):
    fake = use(client, FakeSupabase([(200, [{'id': PER, 'name': 'Sam', 'things': 4, 'thanks_to_send': 2}])]))
    out = client.get('/api/people', headers=AUTH).json()
    assert out[0]['thanks_to_send'] == 2
    assert fake.calls[0].url.path == '/rest/v1/rpc/people_summaries'
    assert fake.calls[0].headers['authorization'] == 'Bearer good'   # RLS applies


def test_create_a_person(client):
    fake = use(client, FakeSupabase([(201, [{'id': PER, 'name': 'Sam', 'relationship': None, 'owner_id': USER_A, 'created_at': 't'}])]))
    r = client.post('/api/people', headers=AUTH, json={'name': '  Sam '})
    assert r.status_code == 201 and 'owner_id' not in r.json()
    assert body(fake.calls[0]) == {'name': 'Sam'}
    for bad in ({'name': ''}, {'name': ' '}, {'name': 'x', 'owner_id': USER_A}, {'name': 'x' * 121}):
        assert client.post('/api/people', headers=AUTH, json=bad).status_code == 422


@pytest.mark.parametrize('kind', ['people', 'occasions'])
def test_rename(client, kind):
    one = PER if kind == 'people' else OCC
    fake = use(client, FakeSupabase([(200, [{'id': one, 'name': 'New'}]), (200, [])]))
    r = client.patch(f'/api/{kind}/{one}', headers=AUTH, json={'name': ' New '})
    assert r.status_code == 200 and r.json()['name'] == 'New'
    assert body(fake.calls[0]) == {'name': 'New'} and fake.calls[0].url.params['id'] == f'eq.{one}'
    # Not mine (RLS shows nothing) or gone: a plain 404.
    r = client.patch(f'/api/{kind}/{one}', headers=AUTH, json={'name': 'New'})
    assert r.status_code == 404 and "isn't there any more" in r.json()['detail']['message']
    for bad in ({'name': ''}, {'name': 'x', 'kind': 'birthday'}, {}):
        assert client.patch(f'/api/{kind}/{one}', headers=AUTH, json=bad).status_code == 422


@pytest.mark.parametrize('kind', ['people', 'occasions'])
def test_delete_keeps_the_things(client, kind):
    """A plain delete: the database's same-owner key clears the things' link, so no item is touched here."""
    one = PER if kind == 'people' else OCC
    fake = use(client, FakeSupabase([(200, [{'id': one}]), (200, [])]))
    assert client.delete(f'/api/{kind}/{one}', headers=AUTH).status_code == 204
    assert fake.calls[0].method == 'DELETE' and fake.calls[0].url.path == f'/rest/v1/{kind}'
    assert len(fake.calls) == 1
    assert client.delete(f'/api/{kind}/{one}', headers=AUTH).status_code == 404


# --- the pages ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize('kind,one,fn,arg,key', [
    ('occasions', OCC, 'occasion_things', 'p_occasion_id', 'occasion'),
    ('people', PER, 'person_things', 'p_person_id', 'person'),
])
def test_a_page_has_its_things_with_signed_photos(client, kind, one, fn, arg, key):
    path = f'{USER_A}/q.jpg'
    fake = use(client, FakeSupabase([
        (200, [{'id': one, 'name': 'Our wedding'}]),
        (200, [row('Quilt', path), row('Mixer', None, giver_id=None, giver_name=None, needs_thank_you=False)]),
        signed(path),
    ]))
    out = client.get(f'/api/{kind}/{one}', headers=AUTH).json()
    assert out[key]['name'] == 'Our wedding'
    quilt, mixer = out['things']
    assert quilt['id'] == ITEM and quilt['version'] == 3 and quilt['needs_thank_you'] is True
    assert quilt['photo_url'].endswith(f'{path}?token=t') and mixer['photo_url'] is None
    assert 'storage_path' not in json.dumps(out)
    assert fake.calls[1].url.path == f'/rest/v1/rpc/{fn}' and body(fake.calls[1]) == {arg: one}


@pytest.mark.parametrize('kind', ['people', 'occasions'])
def test_a_page_that_isnt_there_is_404(client, kind):
    use(client, FakeSupabase([(200, [])]))
    r = client.get(f'/api/{kind}/{OCC}', headers=AUTH)
    assert r.status_code == 404 and "isn't there any more" in r.json()['detail']['message']


# --- merge ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize('kind,one,other,fn', [
    ('occasions', OCC, OCC2, 'merge_occasions'), ('people', PER, PER2, 'merge_people')])
def test_merge_keeps_the_one_picked(client, kind, one, other, fn):
    fake = use(client, FakeSupabase([(200, 5)]))
    r = client.post(f'/api/{kind}/{one}/merge', headers=AUTH, json={'into': other})
    assert r.status_code == 200 and r.json() == {'moved': 5, 'into': other}
    assert fake.calls[0].url.path == f'/rest/v1/rpc/{fn}'
    assert body(fake.calls[0]) == {'p_keep': other, 'p_merged': one}       # the one in the URL goes
    assert fake.calls[0].headers['authorization'] == 'Bearer good'


@pytest.mark.parametrize('kind,one', [('occasions', OCC), ('people', PER)])
def test_merge_refusals_in_plain_words(client, kind, one):
    use(client, FakeSupabase([
        (422, {'code': 'PT422', 'message': 'same', 'details': 'same'}),
        (404, {'code': 'PT404', 'message': 'No such'}),
    ]))
    r = client.post(f'/api/{kind}/{one}/merge', headers=AUTH, json={'into': one})
    assert r.status_code == 422 and "can't be merged into" in r.json()['detail']['message']
    r = client.post(f'/api/{kind}/{one}/merge', headers=AUTH, json={'into': OCC2})
    assert r.status_code == 404 and "isn't there any more" in r.json()['detail']['message']
    for bad in ({}, {'into': 'nope'}, {'into': OCC2, 'extra': 1}):
        assert client.post(f'/api/{kind}/{one}/merge', headers=AUTH, json=bad).status_code == 422


# --- the thank-you tick ---------------------------------------------------------------------------------------

def test_the_thank_you_tick_goes_through_the_version_check(client):
    fake = use(client, FakeSupabase([(200, [{'id': ITEM, 'version': 4, 'thank_you_sent': True}])]))
    r = client.patch(f'/api/items/{ITEM}', headers=AUTH, json={'version': 3, 'thank_you_sent': True})
    assert r.status_code == 200 and r.json()['thank_you_sent'] is True
    assert fake.calls[0].url.params['version'] == 'eq.3' and body(fake.calls[0]) == {'thank_you_sent': True}


def test_a_stale_thank_you_tick_is_a_conflict_with_the_item_as_it_is(client):
    current = {'id': ITEM, 'version': 5, 'thank_you_sent': False, 'name': 'Quilt'}
    use(client, FakeSupabase([(200, []), (200, [current])]))
    r = client.patch(f'/api/items/{ITEM}', headers=AUTH, json={'version': 3, 'thank_you_sent': True})
    assert r.status_code == 409 and r.json()['detail']['current'] == current
    assert client.patch(f'/api/items/{ITEM}', headers=AUTH, json={'version': 3, 'thank_you_sent': None}).status_code == 422


def test_every_occasion_is_listed_a_page_at_a_time(client):
    """Review: the list stopped at 500, so Items' groups past that showed "An occasion". Now it reads every page."""
    full = [{'id': f'o{n}', 'name': f'O{n}'} for n in range(1000)]
    fake = use(client, FakeSupabase([(200, full), (200, full), (200, [{'id': 'last', 'name': 'Last'}])]))
    out = client.get('/api/occasions', headers=AUTH).json()
    assert len(out) == 2001 and out[-1]['name'] == 'Last'
    assert [c.url.params['offset'] for c in fake.calls] == ['0', '1000', '2000']
    assert all(c.url.params['limit'] == '1000' for c in fake.calls)
