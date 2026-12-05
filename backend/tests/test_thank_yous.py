"""CK2's routes, with Supabase replaced by a mock transport: several thank-yous marked sent (or undone) in one call with
the ids in the body, the conflict on one of several naming them and saving none, a thing not mine, the occasion's
switch and the new kinds, and an item's own "Needs a thank-you" and date sent."""
import json
from datetime import date, timedelta

import pytest

from test_api import AUTH, FakeSupabase, client, use  # noqa: F401 (fixture)

OCC = '77777777-7777-4777-8777-777777777777'
A = '33333333-3333-4333-8333-333333333333'
B = '44444444-4444-4444-8444-444444444444'
C = '55555555-5555-4555-8555-555555555555'


def body(call):
    return json.loads(call.content) if call.content else None


def refusal(code, detail, message='x'):
    return {'code': code, 'message': message, 'details': json.dumps(detail) if not isinstance(detail, str) else detail,
            'hint': None}


# --- several at once ------------------------------------------------------------------------------------------

def test_several_are_one_call_with_the_ids_in_the_body(client):
    saved = [{'id': A, 'version': 4, 'thank_you_sent': True, 'thank_you_sent_on': '2026-12-01'},
             {'id': B, 'version': 2, 'thank_you_sent': True, 'thank_you_sent_on': '2026-12-01'}]
    fake = use(client, FakeSupabase([(200, saved)]))
    r = client.post('/api/thank-yous', headers=AUTH, json={
        'items': [{'id': A, 'version': 3}, {'id': B, 'version': 1}], 'sent': True, 'sent_on': '2026-12-01'})
    assert r.status_code == 200 and r.json() == {'items': saved}
    assert len(fake.calls) == 1 and fake.calls[0].url.path == '/rest/v1/rpc/mark_thank_yous'
    assert body(fake.calls[0]) == {'p_items': [{'id': A, 'version': 3}, {'id': B, 'version': 1}], 'p_sent': True,
                                   'p_on': '2026-12-01'}
    assert fake.calls[0].headers['authorization'] == 'Bearer good'           # RLS applies
    assert A not in str(fake.calls[0].url)                                    # never ids in a URL


def test_undo_sends_no_date(client):
    fake = use(client, FakeSupabase([(200, [{'id': A, 'version': 5, 'thank_you_sent': False, 'thank_you_sent_on': None}])]))
    r = client.post('/api/thank-yous', headers=AUTH, json={'items': [{'id': A, 'version': 4}], 'sent': False})
    assert r.status_code == 200 and r.json()['items'][0]['thank_you_sent_on'] is None
    assert body(fake.calls[0])['p_on'] is None and body(fake.calls[0])['p_sent'] is False


def test_a_conflict_on_one_of_several_names_it_and_saves_none(client):
    use(client, FakeSupabase([
        (409, refusal('PT409', [{'id': B, 'name': 'Mixer', 'version': 3}])),
        (409, refusal('PT409', [{'id': B, 'name': 'Mixer', 'version': 3}, {'id': C, 'name': 'Quilt', 'version': 9}])),
    ]))
    items = [{'id': A, 'version': 3}, {'id': B, 'version': 2}, {'id': C, 'version': 8}]
    r = client.post('/api/thank-yous', headers=AUTH, json={'items': items, 'sent': True, 'sent_on': '2026-12-01'})
    assert r.status_code == 409
    d = r.json()['detail']
    assert d['message'] == ('“Mixer” was changed somewhere else since this page opened, so nothing was saved. '
                            'It shows as it is now: try again if it still needs it.')
    assert d['conflicts'] == [{'id': B, 'name': 'Mixer'}]
    r = client.post('/api/thank-yous', headers=AUTH, json={'items': items, 'sent': True, 'sent_on': '2026-12-01'})
    assert r.json()['detail']['message'].startswith('“Mixer” and “Quilt” were changed')
    assert r.json()['detail']['message'].endswith('They show as they are now: try again if they still need it.')


def test_a_thing_not_mine_or_gone_saves_none(client):
    use(client, FakeSupabase([(404, refusal('PT404', [B])), (404, refusal('PT404', [A, B]))]))
    one = {'items': [{'id': A, 'version': 1}, {'id': B, 'version': 1}], 'sent': True, 'sent_on': '2026-12-01'}
    r = client.post('/api/thank-yous', headers=AUTH, json=one)
    assert r.status_code == 404 and r.json()['detail'] == {
        'message': "One of these isn't there any more, so nothing was saved.", 'missing': [B]}
    r = client.post('/api/thank-yous', headers=AUTH, json=one)
    assert r.json()['detail']['message'] == "2 of these aren't there any more, so nothing was saved."


@pytest.mark.parametrize('bad', [
    {'items': [], 'sent': True, 'sent_on': '2026-12-01'},
    {'items': [{'id': A, 'version': 1}] * 2, 'sent': True, 'sent_on': '2026-12-01'},
    {'items': [{'id': A}], 'sent': True, 'sent_on': '2026-12-01'},
    {'items': [{'id': A, 'version': 0}], 'sent': True, 'sent_on': '2026-12-01'},
    {'items': [{'id': 'nope', 'version': 1}], 'sent': True, 'sent_on': '2026-12-01'},
    {'items': [{'id': A, 'version': 1}], 'sent': True},                                    # sent needs its date
    {'items': [{'id': A, 'version': 1}], 'sent': False, 'sent_on': '2026-12-01'},          # undo takes none
    {'items': [{'id': A, 'version': 1}], 'sent': True, 'sent_on': (date.today() + timedelta(days=3)).isoformat()},
    {'items': [{'id': A, 'version': 1}], 'sent': True, 'sent_on': '1850-01-01'},
    {'items': [{'id': A, 'version': 1}], 'sent': True, 'sent_on': '2026-12-01', 'owner_id': A},
    {'items': [{'id': A, 'version': 1}], 'sent': None, 'sent_on': '2026-12-01'},
])
def test_bad_bodies_are_refused_before_the_database(client, bad):
    fake = use(client, FakeSupabase([]))
    assert client.post('/api/thank-yous', headers=AUTH, json=bad).status_code == 422
    assert fake.calls == []


def test_at_most_500_at_once(client):
    use(client, FakeSupabase([]))
    many = [{'id': f'{n:08x}-0000-4000-8000-000000000000', 'version': 1} for n in range(501)]
    assert client.post('/api/thank-yous', headers=AUTH, json={'items': many, 'sent': True, 'sent_on': '2026-12-01'}).status_code == 422


def test_needs_a_token(client):
    use(client, FakeSupabase([]))
    assert client.post('/api/thank-yous', json={'items': [{'id': A, 'version': 1}], 'sent': False}).status_code == 401


# --- the occasion's switch and kinds ----------------------------------------------------------------------------

def test_the_switch_is_turned_on_and_off(client):
    fake = use(client, FakeSupabase([(200, [{'id': OCC, 'name': 'Birthday', 'thank_yous': True}])]))
    r = client.patch(f'/api/occasions/{OCC}', headers=AUTH, json={'thank_yous': True})
    assert r.status_code == 200 and r.json()['thank_yous'] is True
    assert body(fake.calls[0]) == {'thank_yous': True} and 'thank_yous' in fake.calls[0].url.params['select']
    for bad in ({'thank_yous': None}, {'thank_yous': 'maybe'}, {}):
        assert client.patch(f'/api/occasions/{OCC}', headers=AUTH, json=bad).status_code == 422


@pytest.mark.parametrize('kind', ['graduation', 'shower'])
def test_the_new_kinds_and_the_switch_left_to_the_kind(client, kind):
    fake = use(client, FakeSupabase([(201, [{'id': OCC, 'name': 'X', 'kind': kind, 'thank_yous': True}])]))
    r = client.post('/api/occasions', headers=AUTH, json={'name': 'X', 'kind': kind})
    assert r.status_code == 201 and r.json()['thank_yous'] is True
    assert body(fake.calls[0]) == {'name': 'X', 'kind': kind, 'date_is_approximate': False}   # the database picks
    use(client, FakeSupabase([(201, [{'id': OCC}])]))
    assert client.post('/api/occasions', headers=AUTH, json={'name': 'X', 'kind': 'prom'}).status_code == 422


def test_a_switch_chosen_when_made_is_sent(client):
    fake = use(client, FakeSupabase([(201, [{'id': OCC}])]))
    client.post('/api/occasions', headers=AUTH, json={'name': 'Birthday', 'kind': 'birthday', 'thank_yous': True})
    assert body(fake.calls[0])['thank_yous'] is True


# --- the item's own choice and date ------------------------------------------------------------------------------

def test_an_item_follows_its_occasion_or_chooses(client):
    fake = use(client, FakeSupabase([(200, [{'id': A, 'version': 2, 'thank_you_needed': False}]),
                                     (200, [{'id': A, 'version': 3, 'thank_you_needed': None}])]))
    r = client.patch(f'/api/items/{A}', headers=AUTH, json={'version': 1, 'thank_you_needed': False})
    assert r.status_code == 200 and body(fake.calls[0]) == {'thank_you_needed': False}
    r = client.patch(f'/api/items/{A}', headers=AUTH, json={'version': 2, 'thank_you_needed': None})
    assert r.status_code == 200 and body(fake.calls[1]) == {'thank_you_needed': None}    # back to following


def test_the_item_page_reads_the_occasions_switch(client):
    fake = use(client, FakeSupabase([(200, [{'id': A, 'occasion': {'name': 'Our wedding', 'thank_yous': True}}])]))
    out = client.get(f'/api/items/{A}', headers=AUTH).json()
    assert out['occasion']['thank_yous'] is True
    assert 'occasion:occasions(name,thank_yous)' in fake.calls[0].url.params['select']


def test_a_sent_date_is_never_dropped_silently(client):
    """Review: a date for a thing that isn't marked sent was cleared by the database without a word. Now a 422."""
    fake = use(client, FakeSupabase([]))
    assert client.post('/api/items', headers=AUTH, json={'name': 'Quilt', 'category_id': OCC,
                                                         'thank_you_sent_on': '2026-12-01'}).status_code == 422
    assert client.patch(f'/api/items/{A}', headers=AUTH, json={'version': 1, 'thank_you_sent': False,
                                                                'thank_you_sent_on': '2026-12-01'}).status_code == 422
    assert fake.calls == []
    # Only the date, on a thing not sent: refused after reading it, and nothing is written.
    fake = use(client, FakeSupabase([(200, [{'thank_you_sent': False}])]))
    r = client.patch(f'/api/items/{A}', headers=AUTH, json={'version': 1, 'thank_you_sent_on': '2026-12-01'})
    assert r.status_code == 422 and 'marked sent' in r.json()['detail']['message']
    assert [c.method for c in fake.calls] == ['GET']
    # On a sent one it is a new date; with the tick in the same body it needs no read.
    fake = use(client, FakeSupabase([(200, [{'thank_you_sent': True}]), (200, [{'id': A, 'version': 2}])]))
    assert client.patch(f'/api/items/{A}', headers=AUTH, json={'version': 1, 'thank_you_sent_on': '2026-12-01'}).status_code == 200
    assert [c.method for c in fake.calls] == ['GET', 'PATCH']
    fake = use(client, FakeSupabase([(200, [{'id': A, 'version': 2}])]))
    assert client.patch(f'/api/items/{A}', headers=AUTH, json={'version': 1, 'thank_you_sent': True,
                                                                'thank_you_sent_on': '2026-12-01'}).status_code == 200
    assert [c.method for c in fake.calls] == ['PATCH']
    fake = use(client, FakeSupabase([(201, [{'id': A}])]))
    assert client.post('/api/items', headers=AUTH, json={'name': 'Quilt', 'category_id': OCC, 'thank_you_sent': True,
                                                         'thank_you_sent_on': '2026-12-01'}).status_code == 201


def test_an_items_date_sent_cant_be_ahead(client):
    use(client, FakeSupabase([]))
    ahead = (date.today() + timedelta(days=3)).isoformat()
    assert client.patch(f'/api/items/{A}', headers=AUTH, json={'version': 1, 'thank_you_sent_on': ahead}).status_code == 422
