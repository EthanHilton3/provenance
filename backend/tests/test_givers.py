"""G1's routes, with Supabase replaced by a mock transport: groups (list, make, rename, change who's in it, delete with
the count the confirm needs, a group's page), an item's givers on create, edit and read, Items' list carrying each
thing's givers, a person's groups, and a review card's givers through confirm. What the database does with them (the
rows, the locks, RLS) is in tests/db/test_givers.py."""
import json

import pytest

from test_api import AUTH, CAT, USER_A, FakeSupabase, client, use  # noqa: F401 (fixture)
from test_intake import JOB
from test_intake_confirm import SIGNED, calls_to, job_row

GROUP = '12121212-1212-4121-8121-121212121212'
SUE = '13131313-1313-4131-8131-131313131313'
BOB = '14141414-1414-4141-8141-141414141414'
ITEM = '33333333-3333-4333-8333-333333333333'

GIVERS = [{'person': SUE, 'name': 'Aunt Sue', 'group': GROUP, 'group_name': 'Aunts and Uncles', 'sent': False,
           'sent_on': None, 'to_send': True},
          {'person': BOB, 'name': 'Uncle Bob', 'group': GROUP, 'group_name': 'Aunts and Uncles', 'sent': True,
           'sent_on': '2026-12-01', 'to_send': False}]


def body(call):
    return json.loads(call.content) if call.content else None


def refusal(code, detail, message='x'):
    return {'code': code, 'message': message, 'details': detail, 'hint': None}


# --- groups ------------------------------------------------------------------------------------------------------

def test_groups_list_with_members_and_counts(client):
    listed = [{'id': GROUP, 'name': 'Aunts and Uncles', 'members': [{'person': SUE, 'name': 'Aunt Sue'}], 'people': 1,
               'things': 4, 'thanks_to_send': 2}]
    fake = use(client, FakeSupabase([(200, listed)]))
    assert client.get('/api/groups', headers=AUTH).json() == listed
    assert fake.calls[0].url.path == '/rest/v1/rpc/group_summaries'
    assert fake.calls[0].headers['authorization'] == 'Bearer good'          # RLS applies


def test_make_a_group(client):
    made = {'id': GROUP, 'name': 'Aunts and Uncles', 'members': [{'person': SUE, 'name': 'Aunt Sue'}]}
    fake = use(client, FakeSupabase([(200, made)]))
    r = client.post('/api/groups', headers=AUTH, json={'name': ' Aunts and Uncles ', 'members': [SUE, BOB]})
    assert r.status_code == 201 and r.json() == made
    assert fake.calls[0].url.path == '/rest/v1/rpc/save_group'
    assert body(fake.calls[0]) == {'p_group_id': None, 'p_name': 'Aunts and Uncles', 'p_members': [SUE, BOB]}


@pytest.mark.parametrize('bad', [
    {'name': '', 'members': [SUE]}, {'name': 'x' * 61, 'members': [SUE]}, {'name': 'A', 'members': []},
    {'name': 'A', 'members': [SUE, SUE]}, {'name': 'A'}, {'members': [SUE]},
    {'name': 'A', 'members': [f'{n:08x}-0000-4000-8000-000000000000' for n in range(31)]},
    {'name': 'A', 'members': [SUE], 'owner_id': USER_A},
])
def test_bad_groups_are_refused_before_the_database(client, bad):
    fake = use(client, FakeSupabase([]))
    assert client.post('/api/groups', headers=AUTH, json=bad).status_code == 422
    assert fake.calls == []


def test_rename_or_change_whos_in_it(client):
    fake = use(client, FakeSupabase([(200, {'id': GROUP}), (200, {'id': GROUP})]))
    assert client.patch(f'/api/groups/{GROUP}', headers=AUTH, json={'name': 'The aunts'}).status_code == 200
    assert body(fake.calls[0]) == {'p_group_id': GROUP, 'p_name': 'The aunts', 'p_members': None}
    assert client.patch(f'/api/groups/{GROUP}', headers=AUTH, json={'members': [BOB]}).status_code == 200
    assert body(fake.calls[1]) == {'p_group_id': GROUP, 'p_name': None, 'p_members': [BOB]}
    assert client.patch(f'/api/groups/{GROUP}', headers=AUTH, json={}).status_code == 422


@pytest.mark.parametrize('code,detail,status,words', [
    ('PT422', 'taken', 422, 'already a group'), ('PT404', 'person', 422, "isn't there any more"),
    ('PT404', 'group', 404, "That group isn't there any more."),
])
def test_save_group_refusals_in_plain_words(client, code, detail, status, words):
    use(client, FakeSupabase([(int(code[2:]), refusal(code, detail, 'There is already a group called that.'))]))
    r = client.patch(f'/api/groups/{GROUP}', headers=AUTH, json={'name': 'Book club'})
    assert r.status_code == status and words in r.json()['detail']['message']


def test_a_groups_page_has_its_things_with_their_givers(client):
    path = f'{USER_A}/m.jpg'
    group = {'id': GROUP, 'name': 'Aunts and Uncles', 'members': [], 'people': 2, 'things': 1, 'thanks_to_send': 1}
    thing = {'item_id': ITEM, 'name': 'Mixer', 'category_id': CAT, 'release_id': None, 'created_at': 't', 'version': 2,
             'occasion_id': None, 'occasion_name': None, 'occasion_kind': None, 'thank_you_needed': True,
             'needs_thank_you': True, 'givers': GIVERS, 'storage_path': path}
    fake = use(client, FakeSupabase([(200, [{'id': 'other'}, group]), (200, [thing]),
                                     (200, [{'path': path, 'signedURL': '/object/sign/photos/m?token=t'}])]))
    out = client.get(f'/api/groups/{GROUP}', headers=AUTH).json()
    assert out['group'] == group and out['things'][0]['givers'] == GIVERS
    assert out['things'][0]['photo_url'].endswith('token=t') and 'storage_path' not in json.dumps(out)
    assert fake.calls[1].url.path == '/rest/v1/rpc/group_things' and body(fake.calls[1]) == {'p_group_id': GROUP}
    use(client, FakeSupabase([(200, [])]))
    assert client.get(f'/api/groups/{GROUP}', headers=AUTH).status_code == 404


def test_delete_says_how_many_gifts_it_keeps(client):
    fake = use(client, FakeSupabase([(200, 4), (404, refusal('PT404', 'group'))]))
    r = client.delete(f'/api/groups/{GROUP}', headers=AUTH)
    assert r.status_code == 200 and r.json() == {'things': 4}
    assert fake.calls[0].url.path == '/rest/v1/rpc/delete_group' and body(fake.calls[0]) == {'p_group_id': GROUP}
    r = client.delete(f'/api/groups/{GROUP}', headers=AUTH)
    assert r.status_code == 404 and r.json()['detail']['message'] == "That group isn't there any more."


# --- an item's givers --------------------------------------------------------------------------------------------

def test_create_with_givers_saves_the_item_and_them_in_one_call(client):
    fake = use(client, FakeSupabase([(200, {'id': ITEM, 'version': 2, 'name': 'Mixer', 'givers': GIVERS})]))
    r = client.post('/api/items', headers=AUTH, json={'name': 'Mixer', 'category_id': CAT,
                                                      'givers': [{'group': GROUP}, {'person': SUE}]})
    assert r.status_code == 201 and r.json()['version'] == 2 and r.json()['givers'] == GIVERS
    assert len(fake.calls) == 1 and fake.calls[0].url.path == '/rest/v1/rpc/save_item'
    sent = body(fake.calls[0])
    assert sent['p_item_id'] is None and sent['p_version'] is None
    assert sent['p_values']['name'] == 'Mixer' and 'givers' not in sent['p_values']   # not an item column
    assert sent['p_givers'] == [{'group': GROUP}, {'person': SUE}]


def test_create_whose_givers_are_refused_makes_nothing_and_says_so(client):
    """G1 review: one transaction, so there is no item to take back (it used to insert, then delete)."""
    fake = use(client, FakeSupabase([(404, refusal('PT404', 'person'))]))
    r = client.post('/api/items', headers=AUTH, json={'name': 'Mixer', 'category_id': CAT, 'givers': [{'person': SUE}]})
    assert r.status_code == 422 and "isn't there any more" in r.json()['detail']['message']
    assert [c.method for c in fake.calls] == ['POST']


def test_create_without_givers_is_a_plain_insert(client):
    fake = use(client, FakeSupabase([(201, [{'id': ITEM, 'version': 1}])]))
    assert client.post('/api/items', headers=AUTH, json={'name': 'Mixer', 'category_id': CAT}).status_code == 201
    assert fake.calls[0].url.path == '/rest/v1/items'


def test_edit_only_the_givers_checks_the_version_in_the_database(client):
    fake = use(client, FakeSupabase([(200, {'id': ITEM, 'version': 6, 'name': 'Mixer', 'givers': GIVERS})]))
    r = client.patch(f'/api/items/{ITEM}', headers=AUTH,
                     json={'version': 5, 'givers': [{'group': GROUP, 'people': [SUE, BOB]}]})
    assert r.status_code == 200 and r.json()['version'] == 6 and r.json()['givers'] == GIVERS
    assert body(fake.calls[0]) == {'p_item_id': ITEM, 'p_version': 5, 'p_values': {},
                                   'p_givers': [{'group': GROUP, 'people': [SUE, BOB]}]}


def test_edit_fields_and_givers_is_one_call(client):
    fake = use(client, FakeSupabase([(200, {'id': ITEM, 'version': 6, 'name': 'Stand mixer', 'givers': []})]))
    r = client.patch(f'/api/items/{ITEM}', headers=AUTH, json={'version': 5, 'name': 'Stand mixer', 'givers': []})
    assert r.status_code == 200 and r.json()['version'] == 6 and r.json()['name'] == 'Stand mixer'
    assert len(fake.calls) == 1 and fake.calls[0].url.path == '/rest/v1/rpc/save_item'
    assert body(fake.calls[0]) == {'p_item_id': ITEM, 'p_version': 5, 'p_values': {'name': 'Stand mixer'},
                                   'p_givers': []}


@pytest.mark.parametrize('detail,words', [
    ('person', "isn't there any more"), ('group', "isn't there any more"),
    ('empty-group', 'has no one in it yet'), ('not-in-group', "isn't in it any more"),
])
def test_an_edit_whose_givers_are_refused_saves_nothing_and_says_why(client, detail, words):
    """G1 review: the fields and the givers are one call, so a refusal leaves both as they were (no `saved`); the page
    keeps its version and the retry goes through."""
    code = 'PT404' if detail in ('person', 'group') else 'PT422'
    fake = use(client, FakeSupabase([(int(code[2:]), refusal(code, detail))]))
    r = client.patch(f'/api/items/{ITEM}', headers=AUTH, json={'version': 5, 'name': 'Stand mixer',
                                                               'givers': [{'group': GROUP}]})
    assert r.status_code == 422 and words in r.json()['detail']['message']
    assert r.json()['detail']['reason'] == detail and 'saved' not in r.json()['detail']
    assert len(fake.calls) == 1


def test_a_stale_edit_of_the_givers_is_a_conflict_with_the_item_and_its_givers_as_they_are(client):
    now = {'id': ITEM, 'version': 9, 'name': 'Mixer'}
    use(client, FakeSupabase([(409, refusal('PT409', json.dumps({'id': ITEM, 'name': 'Mixer', 'version': 9}))),
                              (200, [now]), (200, GIVERS)]))
    r = client.patch(f'/api/items/{ITEM}', headers=AUTH, json={'version': 5, 'givers': [{'person': SUE}]})
    assert r.status_code == 409 and r.json()['detail']['current'] == {**now, 'givers': GIVERS}


def test_an_edit_of_an_item_thats_gone_is_404(client):
    use(client, FakeSupabase([(404, refusal('PT404', 'item'))]))
    assert client.patch(f'/api/items/{ITEM}', headers=AUTH, json={'version': 5, 'givers': []}).status_code == 404


@pytest.mark.parametrize('bad', [
    [{'person': SUE, 'group': GROUP}], [{}], [{'person': SUE, 'people': [BOB]}], [{'group': GROUP, 'people': []}],
    [{'group': GROUP, 'people': [SUE, SUE]}], [{'person': 'nope'}], [{'person': SUE, 'why': 'x'}],
    [{'person': SUE}] * 51, None,
])
def test_bad_givers_are_refused_before_the_database(client, bad):
    fake = use(client, FakeSupabase([]))
    assert client.patch(f'/api/items/{ITEM}', headers=AUTH, json={'version': 1, 'givers': bad}).status_code == 422
    if bad is not None:      # an edit's null givers are refused ([] clears them); a new item may leave them out
        assert client.post('/api/items', headers=AUTH, json={'name': 'X', 'category_id': CAT, 'givers': bad}).status_code == 422
    assert fake.calls == []


def test_items_list_carries_each_things_givers_for_the_person_grouping(client):
    fake = use(client, FakeSupabase([(200, [])]))
    client.get('/api/items', headers=AUTH)
    assert fake.calls[0].url.params['select'] == '*,givers:item_givers(person_id,via_group_id,position)'


def test_a_persons_page_says_which_groups_they_are_in(client):
    fake = use(client, FakeSupabase([(200, [{'id': SUE, 'name': 'Aunt Sue'}]), (200, []),
                                     (200, [{'group': {'id': 'g2', 'name': 'book club'}},
                                            {'group': {'id': GROUP, 'name': 'Aunts and Uncles'}}])]))
    out = client.get(f'/api/people/{SUE}', headers=AUTH).json()
    assert [g['name'] for g in out['groups']] == ['Aunts and Uncles', 'book club']
    assert fake.calls[-1].url.path == '/rest/v1/people_group_members'
    assert fake.calls[-1].url.params['person_id'] == f'eq.{SUE}'


# --- a review card's givers --------------------------------------------------------------------------------------

def test_confirm_sends_each_items_givers_from_the_card(client):
    done = job_row('done', items=[{'id': 'i1', 'name': 'Mixer'}])
    fake = use(client, FakeSupabase([(200, [job_row()]), (200, [{'id': 'i1'}]), (200, [done]), SIGNED]))
    r = client.post(f'/api/intake/jobs/{JOB}/confirm', headers=AUTH,
                    json={'items': [{'name': 'Mixer', 'category_id': CAT, 'givers': [{'group': GROUP}]}]})
    assert r.status_code == 200, r.text
    sent = json.loads(calls_to(fake, '/rpc/confirm_intake_job')[0].content)
    assert sent['p_items'][0]['givers'] == [{'group': GROUP}]


def test_confirm_with_a_giver_thats_gone_is_plain_words(client):
    use(client, FakeSupabase([(200, [job_row()]), (404, refusal('PT404', 'group'))]))
    r = client.post(f'/api/intake/jobs/{JOB}/confirm', headers=AUTH,
                    json={'items': [{'name': 'Mixer', 'category_id': CAT, 'givers': [{'group': GROUP}]}]})
    assert r.status_code == 422 and 'group' in r.json()['detail']['message']
