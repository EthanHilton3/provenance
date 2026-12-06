"""R1: full price (MSRP) on the shared release, with no network. A create, an edit or a confirm may send `full_price`
for the item's release: it never goes on the item, it fills the release's price through set_release_msrp() as the
service role (only when the release has none: the database decides, tests/db/test_release_msrp.py), and the reply
says whether it was set or kept. Release replies carry msrp and msrp_currency. Prices here are made up.
"""
import json

import pytest

from app import items as items_module
from app.barcodes import RELEASE_COLUMNS, _public_release
from app.releases import RELEASE_FIELDS
from test_api import AUTH, CAT, ITEM, FakeSupabase, client, use  # noqa: F401 (client is a fixture)
from test_catalog import create, embedding_reply, world
from test_intake import JOB
from test_intake_confirm import SIGNED, calls_to, item, job_row

REL = '44444444-4444-4444-8444-444444444444'
SET = {'msrp': 59.99, 'msrp_currency': 'USD', 'set': True}
KEPT = {'msrp': 59.99, 'msrp_currency': 'USD', 'set': False}


def rpc_body(fake, name):
    return [json.loads(c.content) for c in calls_to(fake, f'/rpc/{name}')]


# --- create and edit -------------------------------------------------------------------------------------------------

def test_create_fills_the_release_price_and_never_stores_it_on_the_item(client):
    fake = use(client, FakeSupabase([(201, [{'id': ITEM, 'release_id': REL, 'price_paid': 39.99}]), (200, SET)]))
    r = client.post('/api/items', headers=AUTH, json={'name': 'Steelbook', 'category_id': CAT, 'release_id': REL,
                                                      'price_paid': '39.99',
                                                      'full_price': {'amount': '59.99', 'currency': 'USD'}})
    assert r.status_code == 201, r.text
    inserted = json.loads(fake.calls[0].content)
    assert 'full_price' not in inserted and inserted['price_paid'] == '39.99'
    assert fake.calls[0].headers['authorization'] == 'Bearer good'        # the item: as the user
    rpc = calls_to(fake, '/rpc/set_release_msrp')[0]
    assert rpc.headers['authorization'] == 'Bearer service-test'           # the shared release: the service role
    # Only the release, the amount and the currency go to the shared catalog: never the price paid or anything else.
    assert json.loads(rpc.content) == {'p_release_id': REL, 'p_amount': '59.99', 'p_currency': 'USD'}
    assert r.json()['full_price'] == {'status': 'set', 'msrp': 59.99, 'msrp_currency': 'USD'}


def test_the_currency_defaults_to_usd(client):
    fake = use(client, FakeSupabase([(201, [{'id': ITEM, 'release_id': REL}]), (200, SET)]))
    client.post('/api/items', headers=AUTH, json={'name': 'x', 'category_id': CAT, 'release_id': REL,
                                                  'full_price': {'amount': 20}})
    assert rpc_body(fake, 'set_release_msrp')[0]['p_currency'] == 'USD'


def test_a_full_price_without_a_release_is_ignored(client):
    fake = use(client, FakeSupabase([(201, [{'id': ITEM, 'release_id': None}])]))
    r = client.post('/api/items', headers=AUTH, json={'name': 'x', 'category_id': CAT, 'full_price': {'amount': 20}})
    assert r.status_code == 201 and 'full_price' not in r.json()
    assert len(fake.calls) == 1 and calls_to(fake, '/rpc/') == []


@pytest.mark.parametrize('price', [
    {'amount': -1}, {'amount': '1.234'}, {'amount': '123456789.00'}, {'amount': 5, 'currency': 'usd'},
    {'amount': 5, 'currency': 'US'}, {'amount': 5, 'currency': 'EURO'},
    {'amount': 5, 'extra': 1}, {'currency': 'USD'},
    {'amount': 5, 'currency': 'CAD'}, {'amount': 5, 'currency': 'GBP'},   # USD only for now (Ethan, 2026-12-04)
    {'amount': 0}, {'amount': '0.00'}, {'amount': '1000000.01'},     # R1 review: more than 0, at most 1,000,000
])
def test_bad_full_prices_are_refused_before_anything_is_saved(client, price):
    fake = use(client, FakeSupabase())
    r = client.post('/api/items', headers=AUTH, json={'name': 'x', 'category_id': CAT, 'release_id': REL, 'full_price': price})
    assert r.status_code == 422
    r = client.patch(f'/api/items/{ITEM}', headers=AUTH, json={'version': 1, 'full_price': price})
    assert r.status_code == 422
    assert fake.calls == []


def test_an_edit_with_only_a_full_price_changes_nothing_on_the_item(client):
    row = {'id': ITEM, 'version': 3, 'release_id': REL}
    fake = use(client, FakeSupabase([(200, [row]), (200, KEPT)]))
    r = client.patch(f'/api/items/{ITEM}', headers=AUTH, json={'version': 2, 'full_price': {'amount': '49.99'}})
    assert r.status_code == 200, r.text
    assert [c.method for c in fake.calls] == ['GET', 'POST']               # read the item, then the release's price
    assert fake.calls[0].headers['authorization'] == 'Bearer good'
    assert r.json() == {**row, 'full_price': {'status': 'kept', 'msrp': 59.99, 'msrp_currency': 'USD'}}


def test_an_edit_with_only_a_full_price_of_someone_elses_item_is_404(client):
    fake = use(client, FakeSupabase([(200, [])]))
    r = client.patch(f'/api/items/{ITEM}', headers=AUTH, json={'version': 2, 'full_price': {'amount': '49.99'}})
    assert r.status_code == 404 and calls_to(fake, '/rpc/') == []


def test_an_edit_saves_the_item_then_fills_the_price(client):
    fake = use(client, FakeSupabase([(200, [{'id': ITEM, 'version': 4, 'release_id': REL, 'price_paid': 39.99}]), (200, SET)]))
    r = client.patch(f'/api/items/{ITEM}', headers=AUTH,
                     json={'version': 3, 'price_paid': '39.99', 'full_price': {'amount': '59.99'}})
    assert r.status_code == 200
    assert json.loads(fake.calls[0].content) == {'price_paid': '39.99'}
    assert r.json()['full_price']['status'] == 'set'


def test_a_stale_edit_is_409_and_fills_nothing(client):
    fake = use(client, FakeSupabase([(200, []), (200, [{'id': ITEM, 'version': 5, 'release_id': REL}])]))
    r = client.patch(f'/api/items/{ITEM}', headers=AUTH, json={'version': 3, 'name': 'Mine', 'full_price': {'amount': 5}})
    assert r.status_code == 409 and calls_to(fake, '/rpc/set_release_msrp') == []


def test_the_item_is_saved_even_when_the_price_cannot_be(client):
    use(client, FakeSupabase([(201, [{'id': ITEM, 'release_id': REL}]), (503, {'message': 'down'})]))
    r = client.post('/api/items', headers=AUTH, json={'name': 'x', 'category_id': CAT, 'release_id': REL,
                                                      'full_price': {'amount': 5}})
    assert r.status_code == 201
    fp = r.json()['full_price']
    assert fp['status'] == 'failed' and fp['msrp'] is None and 'Edit' in fp['message']


@pytest.mark.parametrize('broken', [RuntimeError('SUPABASE_SERVICE_ROLE_KEY is not set'), KeyError('set')])
def test_any_failure_filling_the_price_still_answers_201(client, monkeypatch, broken):
    """R1 review: the item is saved before the price, so no failure after it may become a 500 (a retry saves twice)."""
    use(client, FakeSupabase([(201, [{'id': ITEM, 'release_id': REL}])]))

    class Broken:
        async def rpc(self, *a, **k):
            raise broken

    def service(http):
        if isinstance(broken, RuntimeError):
            raise broken
        return Broken()

    monkeypatch.setattr(items_module, 'service_db', service)
    r = client.post('/api/items', headers=AUTH, json={'name': 'x', 'category_id': CAT, 'release_id': REL,
                                                      'full_price': {'amount': 5}})
    assert r.status_code == 201, r.text
    assert r.json()['full_price']['status'] == 'failed'


def test_get_item_reads_the_names_for_the_from_line(client):
    givers = [{'person': 'p1', 'name': 'Aunt Sue', 'group': None, 'group_name': None, 'sent': False, 'sent_on': None,
               'to_send': False}]
    fake = use(client, FakeSupabase([(200, [{'id': ITEM, 'occasion': {'name': 'A birthday'}}]), (200, givers)]))
    r = client.get(f'/api/items/{ITEM}', headers=AUTH)
    assert r.status_code == 200 and r.json()['occasion'] == {'name': 'A birthday'}
    assert fake.calls[0].url.params['select'] == '*,occasion:occasions(name,thank_yous)'   # CK2: the switch
    # G1: the givers, in order, each with their own thank-you.
    assert r.json()['givers'] == givers and fake.calls[1].url.path == '/rest/v1/rpc/givers_of'
    assert json.loads(fake.calls[1].content) == {'p_item_id': ITEM}
    assert all(c.headers['authorization'] == 'Bearer good' for c in fake.calls)   # the owner's own rows, through RLS


# --- confirm ---------------------------------------------------------------------------------------------------------

def test_confirm_with_a_full_price_fills_the_release_after_the_save(client):
    done = job_row('done', items=[{'id': 'i1', 'name': 'Zelda'}])
    fake = use(client, FakeSupabase([(200, [job_row()]), (200, [{'id': 'i1', 'release_id': REL}]), (200, KEPT),
                                     (200, [done]), SIGNED]))
    r = client.post(f'/api/intake/jobs/{JOB}/confirm', headers=AUTH,
                    json={'items': [item(release_id=REL, price_paid='39.99', full_price={'amount': '19.99', 'currency': 'USD'})]})
    assert r.status_code == 200, r.text
    sent = rpc_body(fake, 'confirm_intake_job')[0]['p_items'][0]
    assert 'full_price' not in sent and sent['price_paid'] == '39.99'
    paths = [c.url.path.rsplit('/', 1)[-1] for c in fake.calls]
    assert paths.index('confirm_intake_job') < paths.index('set_release_msrp')
    assert rpc_body(fake, 'set_release_msrp') == [{'p_release_id': REL, 'p_amount': '19.99', 'p_currency': 'USD'}]
    # The release had one already: kept, and the reply says which.
    assert r.json()['items'][0]['full_price'] == {'status': 'kept', 'msrp': 59.99, 'msrp_currency': 'USD'}


def test_confirm_without_a_full_price_asks_nothing_more(client):
    done = job_row('done', items=[{'id': 'i1', 'name': 'Zelda'}])
    fake = use(client, FakeSupabase([(200, [job_row()]), (200, [{'id': 'i1', 'release_id': REL}]), (200, [done]), SIGNED]))
    r = client.post(f'/api/intake/jobs/{JOB}/confirm', headers=AUTH, json={'items': [item(release_id=REL)]})
    assert r.status_code == 200 and 'full_price' not in r.json()['items'][0]
    assert calls_to(fake, '/rpc/set_release_msrp') == []


def test_a_refused_confirm_fills_no_price(client):
    fake = use(client, FakeSupabase([(200, [job_row()]), (400, {'code': '23503', 'message': 'fk'})]))
    r = client.post(f'/api/intake/jobs/{JOB}/confirm', headers=AUTH,
                    json={'items': [item(release_id=REL, full_price={'amount': 5})]})
    assert r.status_code == 422 and calls_to(fake, '/rpc/set_release_msrp') == []


# --- release replies -------------------------------------------------------------------------------------------------

def test_release_replies_carry_the_full_price():
    assert {'msrp', 'msrp_currency'} <= set(RELEASE_FIELDS) and {'msrp', 'msrp_currency'} <= set(RELEASE_COLUMNS.split(','))
    out = _public_release({'id': REL, 'title': 'x', 'msrp': 59.99, 'msrp_currency': 'USD', 'created_by': 'hidden'})
    assert out['msrp'] == 59.99 and out['msrp_currency'] == 'USD' and 'created_by' not in out


def test_a_new_shared_release_can_start_with_its_full_price(client):
    made = {'status': 'created', 'similar': [],
            'release': {'id': REL, 'title': 'Spirited Away', 'barcode': None, 'msrp': 24.99, 'msrp_currency': 'USD'}}
    w = world(openai=[embedding_reply()], create=made)
    r = create(client, title='Spirited Away', format='Blu-ray', work={'new': {'title': 'Spirited Away', 'kind': 'movie'}},
               full_price={'amount': '24.99', 'currency': 'USD'})
    assert r.status_code == 200, r.text
    sent = w.rpc_args['create_user_release'][0]
    assert sent['p_msrp'] == '24.99' and sent['p_msrp_currency'] == 'USD'
    assert r.json()['release']['msrp'] == 24.99 and r.json()['release']['msrp_currency'] == 'USD'
    assert create(client, title='x', full_price={'amount': -2}).status_code == 422


def test_get_release_reads_the_full_price_as_the_user(client):
    fake = use(client, FakeSupabase([(200, [{'id': REL, 'title': 'x', 'msrp': 59.99, 'msrp_currency': 'USD',
                                              'release_works': []}])]))
    r = client.get(f'/api/releases/{REL}', headers=AUTH)
    assert r.json()['msrp'] == 59.99 and r.json()['msrp_currency'] == 'USD'
    assert 'msrp,msrp_currency' in fake.calls[0].url.params['select']
    assert fake.calls[0].headers['authorization'] == 'Bearer good'

