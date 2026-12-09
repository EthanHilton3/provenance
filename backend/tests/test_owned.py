"""AO's route, with Supabase replaced by a mock transport: one owned_matches() call per candidate through the user's
own token (RLS), the provisional threshold from config, barcodes canonical, nothing called for a candidate with nothing
to compare, and the answers back in the candidates' order. Each surface's call shape is checked too: the barcode card
(release and barcode), the photo card (name, category, barcode, a picked film), the group grid (one candidate per row)
and add by hand (name and category)."""
import json

import httpx
import pytest

from app.config import get_settings
from test_api import AUTH, CAT, ITEM, USER_A, FakeSupabase, client, use  # noqa: F401 (fixture)

REL = '44444444-4444-4444-8444-444444444444'
URL = '/api/items/owned'


class ByName(FakeSupabase):
    """Answers each owned_matches() call by the candidate's name, so concurrent calls can come in any order."""

    def __init__(self, answers):
        super().__init__()
        self.answers = answers

    def client(self) -> httpx.AsyncClient:
        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == '/auth/v1/user':
                return httpx.Response(200, json={'id': USER_A, 'email': 'a@example.com'})
            self.calls.append(request)
            args = json.loads(request.content)
            return httpx.Response(200, json=self.answers.get(args.get('p_name'), []))
        return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def match(name, how='release', **kw):
    return {'item_id': ITEM, 'name': name, 'category_id': CAT, 'release_id': REL, 'match': how, 'similarity': None,
            'work_title': None, 'work_kind': None, 'release_format': 'DVD', 'release_edition': None,
            'created_at': 't', 'owner_id': 'never-sent-on', **kw}


def args(call):
    return json.loads(call.content)


def test_the_barcode_card_sends_its_release_and_barcode(client):
    fake = use(client, FakeSupabase([(200, [match('Spirited Away')])]))
    r = client.post(URL, headers=AUTH, json={'candidates': [{'release_id': REL, 'barcode': '786936224276'}]})
    assert r.status_code == 200
    out = r.json()['matches']
    assert out[0][0]['name'] == 'Spirited Away' and out[0][0]['match'] == 'release'
    assert 'owner_id' not in out[0][0] and 'created_at' not in out[0][0]
    call = fake.calls[0]
    assert call.url.path == '/rest/v1/rpc/owned_matches' and call.method == 'POST'
    assert call.headers['authorization'] == 'Bearer good'   # the user's own token: RLS applies
    a = args(call)
    assert a['p_release_id'] == REL and a['p_barcode'] == '0786936224276'   # UPC-A as stored (EAN-13)
    assert a['p_limit'] == 5 and a['p_name'] is None and a['p_work_refs'] is None and a['p_exclude_job'] is None


def test_the_threshold_comes_from_config(client, monkeypatch):
    fake = use(client, FakeSupabase([(200, [])]))
    assert get_settings().owned_name_threshold == 0.45   # the provisional placeholder
    monkeypatch.setattr(get_settings(), 'owned_name_threshold', 0.6)
    client.post(URL, headers=AUTH, json={'candidates': [{'name': 'Scarecrow', 'category_id': CAT}]})
    assert args(fake.calls[0])['p_threshold'] == 0.6


def test_the_photo_card_sends_name_category_barcode_and_picked_films(client):
    fake = use(client, FakeSupabase([(200, [match('Spirited Away', 'work', work_title='Spirited Away')])]))
    r = client.post(URL, headers=AUTH, json={'candidates': [{
        'name': '  Spirited Away  ', 'category_id': CAT, 'barcode': '0786936224276',
        'work_refs': ['tmdb_movie:129', 'tmdb_movie:129']}]})
    assert r.json()['matches'][0][0]['work_title'] == 'Spirited Away'
    a = args(fake.calls[0])
    assert a['p_name'] == 'Spirited Away' and a['p_category_id'] == CAT and a['p_work_refs'] == ['tmdb_movie:129']


def test_add_by_hand_sends_name_and_category(client):
    fake = use(client, FakeSupabase([(200, [match('Scarecrow', 'name', similarity=0.6, release_id=None)])]))
    out = client.post(URL, headers=AUTH, json={'candidates': [{'name': 'Scarecrow', 'category_id': CAT}]}).json()
    assert out['matches'][0][0]['similarity'] == 0.6
    assert args(fake.calls[0])['p_release_id'] is None


def test_the_group_grid_checks_each_row_in_order(client):
    fake = use(client, ByName({'Row one': [match('Mine one')], 'Row three': [match('Mine three', 'name')]}))
    rows = [{'name': f'Row {n}', 'category_id': CAT} for n in ('one', 'two', 'three')]
    out = client.post(URL, headers=AUTH, json={'candidates': rows + [{'name': 'No category'}]}).json()['matches']
    assert [[m['name'] for m in ms] for ms in out] == [['Mine one'], [], ['Mine three'], []]
    assert len(fake.calls) == 3   # a name with no category compares nothing, so it is not sent


def test_nothing_to_compare_calls_nothing(client):
    fake = use(client, FakeSupabase())
    out = client.post(URL, headers=AUTH, json={'candidates': [{}, {'name': 'x'}, {'category_id': CAT}]}).json()
    assert out == {'matches': [[], [], []]} and fake.calls == []


@pytest.mark.parametrize('bad', [
    {'candidates': []},
    {'candidates': [{}] * 101},
    {'candidates': [{'barcode': '786936224277'}]},           # fails its check digit
    {'candidates': [{'work_refs': ['tmdb_collection:1']}]},   # a set is not one film
    {'candidates': [{'work_refs': ['x']}]},
    {'candidates': [{'owner_id': 'someone'}]},              # unknown fields are refused
    {'candidates': [{'name': 'x' * 301}]},
])
def test_bad_requests_are_422(client, bad):
    use(client, FakeSupabase())
    assert client.post(URL, headers=AUTH, json=bad).status_code == 422


def test_needs_a_signed_in_user(client):
    use(client, FakeSupabase(auth=(401, {'msg': 'invalid JWT'})))
    assert client.post(URL, json={'candidates': [{'release_id': REL}]}).status_code == 401


def test_a_review_card_leaves_out_its_own_job(client):
    """Review 6: the photo card and the group grid send their job; the function leaves its items out."""
    fake = use(client, FakeSupabase([(200, [])]))
    job = '55555555-5555-4555-8555-555555555555'
    client.post(URL, headers=AUTH, json={'candidates': [{'name': 'Trigun', 'category_id': CAT, 'exclude_job': job}]})
    assert args(fake.calls[0])['p_exclude_job'] == job
    assert client.post(URL, headers=AUTH, json={'candidates': [{'exclude_job': 'x'}]}).status_code == 422
    # A job alone compares nothing.
    out = client.post(URL, headers=AUTH, json={'candidates': [{'exclude_job': job}]}).json()
    assert out == {'matches': [[]]} and len(fake.calls) == 1
