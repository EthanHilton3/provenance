"""P1: several photos of one item. create_intake_jobs() with stacks, the job's photos in order, confirm copying every
photo onto the item (main first), "Add photo" extras, and the daily limit counting photos. Called as the API calls
them: role authenticated with the user's JWT claims (docs/MULTI_PHOTO_PLAN.md section 3).
"""
import json
import uuid

import psycopg
import pytest

from conftest import as_role, connect
from test_intake_jobs import photo


def call(user, sql, params=()):
    with connect() as conn, as_role(conn, 'authenticated', user):
        return conn.execute(sql, params).fetchall()


def sqlstate(user, sql, params=()) -> str:
    with pytest.raises(psycopg.Error) as e:
        call(user, sql, params)
    return e.value.sqlstate


def stacks(user, groups, mode='single', barcode=None):
    """create_intake_jobs with p_stacks, named the way PostgREST calls it."""
    return call(user, 'select id, mode, photo_count from create_intake_jobs(p_photo_ids => null, p_mode => %s, '
                      'p_barcode => %s, p_stacks => %s)',
                (mode, barcode, json.dumps([[str(p) for p in g] for g in groups])))


def stacks_state(user, groups, mode='single', barcode=None) -> str:
    with pytest.raises(psycopg.Error) as e:
        stacks(user, groups, mode, barcode)
    return e.value.sqlstate


def job_photos(admin, job) -> list:
    """The worker's read: every photo of the job, in order (worker.py `_photos`)."""
    return [r[0] for r in admin.execute('select id from photos where intake_job_id = %s order by position, created_at',
                                        (job,)).fetchall()]


def ready(admin, job):
    admin.execute("update intake_jobs set status = 'needs_review', card = '{\"name\": \"x\"}' where id = %s", (job,))


def confirm(user, job, items, main=None, extras=None):
    return call(user, 'select id from confirm_intake_job(p_job_id => %s, p_items => %s, p_main_photo => %s, '
                      'p_extra_photos => %s)',
                (job, json.dumps(items), main, extras))


def item_photos(admin, item_id) -> list:
    return [r[0] for r in admin.execute('select id from photos where item_id = %s order by position', (item_id,)).fetchall()]


@pytest.fixture
def two_users(make_user):
    return make_user('a'), make_user('b')


def it(category_id, name='Spirited Away'):
    return {'name': name, 'category_id': str(category_id)}


# --- create ---------------------------------------------------------------------------------------------------

def test_each_stack_is_one_job_and_its_order_is_kept(admin, two_users):
    a, _ = two_users
    p1, p2, p3, p4 = (photo(admin, a) for _ in range(4))
    jobs = stacks(a, [[p3, p1, p2], [p4]])
    assert [(j[1], j[2]) for j in jobs] == [('single', 3), ('single', 1)]
    assert job_photos(admin, jobs[0][0]) == [p3, p1, p2]     # the order given, the first is the main one
    assert job_photos(admin, jobs[1][0]) == [p4]
    positions = dict(admin.execute('select id, position from photos where id = any(%s)', ([p1, p2, p3],)).fetchall())
    assert [positions[p] for p in (p3, p1, p2)] == [0, 1, 2]


def test_the_owner_reads_the_jobs_photos_in_order_through_rls(admin, two_users):
    a, b = two_users
    p1, p2 = photo(admin, a), photo(admin, a)
    job = stacks(a, [[p2, p1]])[0][0]
    with connect() as conn, as_role(conn, 'authenticated', a):
        got = conn.execute('select id from photos where intake_job_id = %s order by position, created_at', (job,)).fetchall()
    assert [r[0] for r in got] == [p2, p1]
    with connect() as conn, as_role(conn, 'authenticated', b):
        assert conn.execute('select count(*) from photos where intake_job_id = %s', (job,)).fetchone()[0] == 0


def test_a_stack_holds_at_most_four(admin, two_users):
    a, _ = two_users
    five = [photo(admin, a) for _ in range(5)]
    assert stacks_state(a, [five]) == '22023'
    assert stacks_state(a, [[]]) == '22023'
    assert stacks_state(a, []) == '22023'
    assert admin.execute('select count(*) from intake_jobs where owner_id = %s', (a,)).fetchone()[0] == 0
    assert stacks(a, [five[:4]])[0][2] == 4


def test_a_stack_is_refused_in_group_mode(admin, two_users):
    a, _ = two_users
    p1, p2 = photo(admin, a), photo(admin, a)
    assert stacks_state(a, [[p1, p2]], 'group') == '22023'
    assert [j[2] for j in stacks(a, [[p1], [p2]], 'group')] == [1, 1]   # shelf photos one per job still work


def test_another_owners_photo_in_a_stack_is_not_found(admin, two_users):
    a, b = two_users
    mine, theirs = photo(admin, a), photo(admin, b)
    assert stacks_state(a, [[mine, theirs]]) == 'PT404'
    assert admin.execute('select count(*) from intake_jobs where owner_id in (%s, %s)', (a, b)).fetchone()[0] == 0
    assert admin.execute('select count(*) from photos where id = any(%s) and intake_job_id is not null',
                         ([mine, theirs],)).fetchone()[0] == 0


def test_bad_stacks(admin, two_users):
    a, _ = two_users
    p1, p2 = photo(admin, a), photo(admin, a)
    assert stacks_state(a, [[p1, p2], [p2]]) == '22023'                 # one photo, two stacks
    assert stacks_state(a, [[p1, p1]]) == '22023'
    assert sqlstate(a, 'select create_intake_jobs(%s, %s, p_stacks => %s)',
                    ([p1], 'single', json.dumps([[str(p2)]]))) == '22023'   # photo_ids and stacks both
    assert sqlstate(a, 'select create_intake_jobs(null, %s, p_stacks => %s)', ('single', '{"a": 1}')) == '22023'
    assert sqlstate(a, 'select create_intake_jobs(null, %s, p_stacks => %s)', ('single', '[[1]]')) == '22023'
    on_item = admin.execute('insert into items (owner_id, category_id, name) select %s, id, %s from categories '
                            'where owner_id is null limit 1 returning id', (a, 'x')).fetchone()[0]
    attached = photo(admin, a, item_id=on_item)
    assert stacks_state(a, [[p1, attached]]) == 'PT409'


def test_the_daily_limit_counts_photos_not_jobs(admin, two_users):
    a, _ = two_users
    admin.execute('insert into intake_jobs (owner_id) select %s from generate_series(1, 197)', (a,))
    four = [photo(admin, a) for _ in range(4)]
    assert stacks_state(a, [four]) == 'PT429'
    job = stacks(a, [four[:3]])[0][0]                                   # exactly at the limit
    with connect() as conn:
        assert conn.execute('select intake_photos_today(%s)', (a,)).fetchone()[0] == 200
    # A retried stack counts its photos again.
    admin.execute('delete from intake_jobs where owner_id = %s and id <> %s', (a, job))
    admin.execute("update intake_jobs set status = 'failed' where id = %s", (job,))
    call(a, 'select retry_intake_job(%s)', (job,))
    with connect() as conn:
        assert conn.execute('select intake_photos_today(%s)', (a,)).fetchone()[0] == 6


def test_a_barcode_goes_with_one_stack(admin, two_users):
    a, _ = two_users
    p1, p2, p3 = photo(admin, a), photo(admin, a), photo(admin, a)
    assert stacks_state(a, [[p1], [p2]], barcode='0036000291452') == '22023'
    job = stacks(a, [[p1, p2]], barcode='0036000291452')
    assert len(job) == 1 and job[0][2] == 2
    assert admin.execute('select barcode from intake_jobs where id = %s', (job[0][0],)).fetchone()[0] == '0036000291452'
    assert len(call(a, 'select id from create_intake_jobs(%s, %s)', ([p3], 'single'))) == 1   # photo_ids still work


# --- confirm --------------------------------------------------------------------------------------------------

def test_confirm_copies_every_photo_onto_the_item_first_as_main(admin, two_users, category_id):
    a, _ = two_users
    p1, p2, p3 = photo(admin, a), photo(admin, a), photo(admin, a)
    job = stacks(a, [[p2, p3, p1]])[0][0]
    ready(admin, job)
    [(iid,)] = confirm(a, job, [it(category_id)])
    assert item_photos(admin, iid) == [p2, p3, p1]
    assert admin.execute('select status, item_id from intake_jobs where id = %s', (job,)).fetchone() == ('done', iid)


def test_confirm_moves_the_chosen_main_photo_first(admin, two_users, category_id):
    a, _ = two_users
    p1, p2, p3 = photo(admin, a), photo(admin, a), photo(admin, a)
    job = stacks(a, [[p1, p2, p3]])[0][0]
    ready(admin, job)
    [(iid,)] = confirm(a, job, [it(category_id)], main=p3)
    assert item_photos(admin, iid) == [p3, p1, p2]


def test_added_photos_go_after_the_jobs_and_can_be_main(admin, two_users, category_id):
    a, _ = two_users
    p1, extra1, extra2 = photo(admin, a), photo(admin, a), photo(admin, a)
    job = stacks(a, [[p1]])[0][0]
    ready(admin, job)
    [(iid,)] = confirm(a, job, [it(category_id)], main=extra2, extras=[extra1, extra2])
    assert item_photos(admin, iid) == [extra2, p1, extra1]
    # The extras were never in the job: the AI did not read them.
    assert admin.execute('select count(*) from photos where id = any(%s) and intake_job_id is not null',
                         ([extra1, extra2],)).fetchone()[0] == 0


def test_a_card_takes_fifteen_added_photos(admin, two_users, category_id):
    # Ethan, 2026-12-04: 15 added photos on a card (was 10); the 16th is refused in test_added_photos_are_checked.
    a, _ = two_users
    p1 = photo(admin, a)
    job = stacks(a, [[p1]])[0][0]
    ready(admin, job)
    extras = [photo(admin, a) for _ in range(15)]
    [(iid,)] = confirm(a, job, [it(category_id)], extras=extras)
    assert item_photos(admin, iid) == [p1, *extras]


def test_added_photos_are_checked(admin, two_users, category_id):
    a, b = two_users
    p1, p2 = photo(admin, a), photo(admin, a)
    job = stacks(a, [[p1]])[0][0]
    ready(admin, job)
    theirs = photo(admin, b)
    queued = photo(admin, a)
    stacks(a, [[queued]])
    one = [it(category_id)]
    assert sqlstate(a, 'select confirm_intake_job(p_job_id => %s, p_items => %s, p_extra_photos => %s)',
                    (job, json.dumps(one), [theirs])) == 'PT404'
    assert sqlstate(a, 'select confirm_intake_job(p_job_id => %s, p_items => %s, p_extra_photos => %s)',
                    (job, json.dumps(one), [queued])) == 'PT409'
    assert sqlstate(a, 'select confirm_intake_job(p_job_id => %s, p_items => %s, p_main_photo => %s)',
                    (job, json.dumps(one), p2)) == '22023'                 # not one of the card's photos
    assert sqlstate(a, 'select confirm_intake_job(p_job_id => %s, p_items => %s, p_extra_photos => %s)',
                    (job, json.dumps(one), [photo(admin, a) for _ in range(16)])) == '22023'   # 15 at most (Ethan, 2026-12-04)
    assert admin.execute('select status from intake_jobs where id = %s', (job,)).fetchone()[0] == 'needs_review'
    assert admin.execute('select item_id from photos where id = %s', (theirs,)).fetchone()[0] is None


def test_added_photos_and_main_go_with_one_item_only(admin, two_users, category_id):
    a, _ = two_users
    shelf, extra = photo(admin, a), photo(admin, a)
    job = stacks(a, [[shelf]], 'group')[0][0]
    ready(admin, job)
    cid = uuid.uuid4()
    copy = [{'id': str(cid), 'storage_path': f'{a}/{cid}.jpg'}]
    two = json.dumps([it(category_id, 'One'), it(category_id, 'Two')])
    assert sqlstate(a, 'select confirm_intake_job(%s, %s, %s, null, %s)', (job, two, json.dumps(copy), [extra])) == '22023'
    assert sqlstate(a, 'select confirm_intake_job(%s, %s, %s, %s)', (job, two, json.dumps(copy), shelf)) == '22023'


def test_discarding_a_stack_returns_every_photo(admin, two_users):
    a, _ = two_users
    p1, p2, p3 = photo(admin, a), photo(admin, a), photo(admin, a)
    job = stacks(a, [[p1, p2, p3]])[0][0]
    ready(admin, job)
    assert sorted(r[0] for r in call(a, 'select photo_id from discard_intake_job(%s)', (job,))) == sorted([p1, p2, p3])
