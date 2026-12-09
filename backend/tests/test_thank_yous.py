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


# --- several at once (G1: one row per giver, keyed by item and person) ------------------------------------------

P = '66666666-6666-4666-8666-666666666666'
Q = '99999999-9999-4999-8999-999999999999'


def rows(*pairs):
    """(item, person, version) -> the body's rows."""
    return [{'item': i, 'person': p, 'version': v} for i, p, v in pairs]


def test_several_are_one_call_with_the_ids_in_the_body(client):
    saved = [{'item': A, 'person': P, 'version': 4, 'sent': True, 'sent_on': '2026-12-01'},
             {'item': B, 'person': P, 'version': 2, 'sent': True, 'sent_on': '2026-12-01'},
             {'item': B, 'person': Q, 'version': 2, 'sent': True, 'sent_on': '2026-12-01'}]
    fake = use(client, FakeSupabase([(200, saved)]))
    sent = rows((A, P, 3), (B, P, 1), (B, Q, 1))
    r = client.post('/api/thank-yous', headers=AUTH, json={'rows': sent, 'sent': True, 'sent_on': '2026-12-01'})
    assert r.status_code == 200 and r.json() == {'rows': saved}
    assert len(fake.calls) == 1 and fake.calls[0].url.path == '/rest/v1/rpc/mark_thank_yous'
    assert body(fake.calls[0]) == {'p_rows': sent, 'p_sent': True, 'p_on': '2026-12-01'}
    assert fake.calls[0].headers['authorization'] == 'Bearer good'           # RLS applies
    assert A not in str(fake.calls[0].url)                                    # never ids in a URL


def test_undo_sends_no_date(client):
    fake = use(client, FakeSupabase([(200, [{'item': A, 'person': P, 'version': 5, 'sent': False, 'sent_on': None}])]))
    r = client.post('/api/thank-yous', headers=AUTH, json={'rows': rows((A, P, 4)), 'sent': False})
    assert r.status_code == 200 and r.json()['rows'][0]['sent_on'] is None
    assert body(fake.calls[0])['p_on'] is None and body(fake.calls[0])['p_sent'] is False


def test_a_conflict_on_one_of_several_names_it_and_saves_none(client):
    use(client, FakeSupabase([
        (409, refusal('PT409', [{'id': B, 'name': 'Mixer', 'version': 3}])),
        (409, refusal('PT409', [{'id': B, 'name': 'Mixer', 'version': 3}, {'id': C, 'name': 'Quilt', 'version': 9}])),
    ]))
    sent = rows((A, P, 3), (B, P, 2), (C, P, 8))
    r = client.post('/api/thank-yous', headers=AUTH, json={'rows': sent, 'sent': True, 'sent_on': '2026-12-01'})
    assert r.status_code == 409
    d = r.json()['detail']
    assert d['message'] == ('“Mixer” was changed somewhere else since this page opened, so nothing was saved. '
                            'It shows as it is now: try again if it still needs it.')
    assert d['conflicts'] == [{'id': B, 'name': 'Mixer'}]
    r = client.post('/api/thank-yous', headers=AUTH, json={'rows': sent, 'sent': True, 'sent_on': '2026-12-01'})
    assert r.json()['detail']['message'].startswith('“Mixer” and “Quilt” were changed')
    assert r.json()['detail']['message'].endswith('They show as they are now: try again if they still need it.')


def test_a_thank_you_not_mine_or_gone_saves_none(client):
    one_gone = [{'item': B, 'person': P}]
    use(client, FakeSupabase([(404, refusal('PT404', one_gone)), (404, refusal('PT404', [{'item': A, 'person': P}, *one_gone]))]))
    sent = {'rows': rows((A, P, 1), (B, P, 1)), 'sent': True, 'sent_on': '2026-12-01'}
    r = client.post('/api/thank-yous', headers=AUTH, json=sent)
    assert r.status_code == 404 and r.json()['detail'] == {
        'message': "One of these isn't there any more, so nothing was saved.", 'missing': one_gone}
    r = client.post('/api/thank-yous', headers=AUTH, json=sent)
    assert r.json()['detail']['message'] == "2 of these aren't there any more, so nothing was saved."


@pytest.mark.parametrize('bad', [
    {'rows': [], 'sent': True, 'sent_on': '2026-12-01'},
    {'rows': rows((A, P, 1)) * 2, 'sent': True, 'sent_on': '2026-12-01'},                 # each thank-you once
    {'rows': rows((A, P, 1), (A, Q, 2)), 'sent': True, 'sent_on': '2026-12-01'},          # one thing, two versions
    {'rows': [{'item': A, 'person': P}], 'sent': True, 'sent_on': '2026-12-01'},
    {'rows': [{'item': A, 'version': 1}], 'sent': True, 'sent_on': '2026-12-01'},
    {'rows': rows((A, P, 0)), 'sent': True, 'sent_on': '2026-12-01'},
    {'rows': rows(('nope', P, 1)), 'sent': True, 'sent_on': '2026-12-01'},
    {'rows': rows((A, P, 1)), 'sent': True},                                              # sent needs its date
    {'rows': rows((A, P, 1)), 'sent': False, 'sent_on': '2026-12-01'},                    # undo takes none
    {'rows': rows((A, P, 1)), 'sent': True, 'sent_on': (date.today() + timedelta(days=3)).isoformat()},
    {'rows': rows((A, P, 1)), 'sent': True, 'sent_on': '1850-01-01'},
    {'rows': rows((A, P, 1)), 'sent': True, 'sent_on': '2026-12-01', 'owner_id': A},
    {'rows': rows((A, P, 1)), 'sent': None, 'sent_on': '2026-12-01'},
    {'items': [{'id': A, 'version': 1}], 'sent': True, 'sent_on': '2026-12-01'},           # CK2's shape is gone
])
def test_bad_bodies_are_refused_before_the_database(client, bad):
    fake = use(client, FakeSupabase([]))
    assert client.post('/api/thank-yous', headers=AUTH, json=bad).status_code == 422
    assert fake.calls == []


def test_at_most_500_at_once(client):
    use(client, FakeSupabase([]))
    many = [{'item': f'{n:08x}-0000-4000-8000-000000000000', 'person': P, 'version': 1} for n in range(501)]
    assert client.post('/api/thank-yous', headers=AUTH, json={'rows': many, 'sent': True, 'sent_on': '2026-12-01'}).status_code == 422


def test_needs_a_token(client):
    use(client, FakeSupabase([]))
    assert client.post('/api/thank-yous', json={'rows': rows((A, P, 1)), 'sent': False}).status_code == 401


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


def test_the_item_has_no_thank_you_tick_of_its_own_any_more(client):
    """G1: each giver's thank-you is their own row; the item keeps only "Needs a thank-you". The old fields are refused."""
    fake = use(client, FakeSupabase([]))
    for extra in ({'thank_you_sent': True}, {'thank_you_sent_on': '2026-12-01'}, {'giver_id': A}):
        assert client.post('/api/items', headers=AUTH, json={'name': 'Quilt', 'category_id': OCC, **extra}).status_code == 422
        assert client.patch(f'/api/items/{A}', headers=AUTH, json={'version': 1, **extra}).status_code == 422
    assert fake.calls == []
