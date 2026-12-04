"""P2: barcodes read off photos, and the daily counters. create_intake_jobs() with p_stack_barcodes (one code per
stack, one stack per code, never on a "Many items" photo), where a job's barcode came from (photo or scan_miss),
the worker-only lookup columns, and intake_limits_today(): the caller's own photos and barcode lookups today.
Called as the API calls them: role authenticated with the user's JWT claims.
"""
import json
import uuid

import psycopg
import pytest

from conftest import as_role, connect, random_upc
from test_intake_jobs import photo


def call(user, sql, params=()):
    with connect() as conn, as_role(conn, 'authenticated', user):
        return conn.execute(sql, params).fetchall()


def ean() -> str:
    """A made-up code in the stored EAN-13 form (a 2xx UPC-A with a leading 0)."""
    return '0' + random_upc()


def stacks(user, groups, codes=None, mode='single', barcode=None):
    return call(user, 'select id, barcode, barcode_source, barcode_lookup, barcode_release_id from create_intake_jobs('
                      'p_photo_ids => null, p_mode => %s, p_barcode => %s, p_stacks => %s, p_stack_barcodes => %s)',
                (mode, barcode, json.dumps([[str(p) for p in g] for g in groups]),
                 None if codes is None else json.dumps(codes)))


def refused(user, groups, codes=None, mode='single', barcode=None) -> str:
    with pytest.raises(psycopg.Error) as e:
        stacks(user, groups, codes, mode, barcode)
    return e.value.sqlstate


@pytest.fixture
def two_users(make_user):
    return make_user('a'), make_user('b')


# --- create_intake_jobs() with codes read off photos -----------------------------------------------------------

def test_each_stack_keeps_its_own_code_marked_as_read_off_a_photo(admin, two_users):
    a, _ = two_users
    p1, p2, p3 = (photo(admin, a) for _ in range(3))
    c1 = ean()
    jobs = stacks(a, [[p1, p2], [p3]], [c1, None])
    assert [(j[1], j[2], j[3], j[4]) for j in jobs] == [(c1, 'photo', None, None), (None, None, None, None)]


def test_a_scan_miss_is_marked_scan_miss(admin, two_users):
    a, _ = two_users
    code = ean()
    [job] = stacks(a, [[photo(admin, a), photo(admin, a)]], barcode=code)
    assert (job[1], job[2]) == (code, 'scan_miss')


def test_old_barcodes_count_as_scan_misses_and_a_code_always_has_a_source(admin, two_users):
    a, _ = two_users
    [job] = stacks(a, [[photo(admin, a)]], [ean()])
    with pytest.raises(psycopg.errors.CheckViolation):
        admin.execute('update intake_jobs set barcode_source = null where id = %s', (job[0],))
    with pytest.raises(psycopg.errors.CheckViolation):
        admin.execute("update intake_jobs set barcode = null where id = %s", (job[0],))


def test_one_stack_per_code(admin, two_users):
    a, _ = two_users
    code = ean()
    assert refused(a, [[photo(admin, a)], [photo(admin, a)]], [code, code]) == '22023'


def test_a_code_on_a_many_items_photo_is_refused(admin, two_users):
    a, _ = two_users
    assert refused(a, [[photo(admin, a)]], [ean()], mode='group') == '22023'
    # A group upload with no codes at all is fine.
    assert len(stacks(a, [[photo(admin, a)]], [None], mode='group')) == 1


@pytest.mark.parametrize('bad', ['0200000004568', '20000000456', 'abc', '200000004569'])
def test_a_code_that_fails_its_check_digit_or_form_is_refused(admin, two_users, bad):
    a, _ = two_users
    # '200000004569' is a valid UPC-A but not in the stored EAN-13 form (the API adds the 0).
    assert refused(a, [[photo(admin, a)]], [bad]) == '22023'


def test_codes_must_match_the_stacks_and_not_come_with_a_scan_miss(admin, two_users):
    a, _ = two_users
    p1, p2 = photo(admin, a), photo(admin, a)
    assert refused(a, [[p1], [p2]], [ean()]) == '22023'                       # one too few
    assert refused(a, [[p1]], [ean()], barcode=ean()) == '22023'              # both kinds at once
    assert refused(a, [[p1]], [5]) == '22023'                                 # not a string
    with pytest.raises(psycopg.Error) as e:                                    # photo_ids form takes none
        call(a, 'select id from create_intake_jobs(p_photo_ids => %s, p_mode => %s, p_stack_barcodes => %s)',
             ([p1], 'single', json.dumps([ean()])))
    assert e.value.sqlstate == '22023'
    # Nothing was created by any of them.
    assert admin.execute('select count(*) from intake_jobs where owner_id = %s', (a,)).fetchone()[0] == 0


def test_users_cannot_set_the_lookup_columns(admin, two_users):
    a, _ = two_users
    [job] = stacks(a, [[photo(admin, a)]], [ean()])
    with connect() as conn, pytest.raises(psycopg.errors.InsufficientPrivilege):
        with as_role(conn, 'authenticated', a):
            conn.execute("update intake_jobs set barcode_lookup = 'not_found' where id = %s", (job[0],))


def test_only_a_photo_code_is_looked_up_and_only_a_hit_has_a_release(admin, two_users):
    a, _ = two_users
    [miss] = stacks(a, [[photo(admin, a)]], barcode=ean())
    with pytest.raises(psycopg.errors.CheckViolation):    # a scan miss is never looked up again
        admin.execute("update intake_jobs set barcode_lookup = 'not_found' where id = %s", (miss[0],))
    [job] = stacks(a, [[photo(admin, a)]], [ean()])
    rel = admin.execute("insert into releases (barcode, title) values (%s, 'Made-up film') returning id",
                        (ean(),)).fetchone()[0]
    try:
        with pytest.raises(psycopg.errors.CheckViolation):
            admin.execute("update intake_jobs set barcode_lookup = 'not_found', barcode_release_id = %s where id = %s",
                          (rel, job[0]))
        admin.execute("update intake_jobs set barcode_lookup = 'found', barcode_release_id = %s where id = %s",
                      (rel, job[0]))
    finally:
        admin.execute('update intake_jobs set barcode_release_id = null where id = %s', (job[0],))
        admin.execute('delete from releases where id = %s', (rel,))


# --- intake_limits_today() --------------------------------------------------------------------------------------

def limits(user):
    [row] = call(user, 'select photos_used, photos_limit, photos_next_at, lookups_used, lookups_next_at '
                       'from intake_limits_today()')
    return row


def test_counters_start_at_zero(two_users):
    a, _ = two_users
    assert limits(a) == (0, 200, None, 0, None)


def test_counters_count_my_photos_and_my_lookups_only(admin, two_users):
    a, b = two_users
    stacks(a, [[photo(admin, a), photo(admin, a), photo(admin, a)], [photo(admin, a)]])
    stacks(b, [[photo(admin, b)]])
    admin.execute("insert into catalog_calls (provider, user_id, outcome) values "
                  "('upcitemdb', %s, 'hit'), ('upcitemdb', %s, 'miss'), ('upcitemdb', %s, 'hit'), "
                  "('openlibrary', %s, 'hit')", (a, a, b, a))
    try:
        used, cap, photos_next, lookups, lookups_next = limits(a)
        assert (used, cap, lookups) == (4, 200, 2)      # a stack of 3 is 3; another provider's calls are not lookups
        assert photos_next is not None and lookups_next is not None
        assert limits(b)[0] == 1 and limits(b)[3] == 1
    finally:
        admin.execute('delete from catalog_calls where user_id = any(%s)', ([a, b],))


def test_counters_leave_out_what_is_older_than_a_day_and_say_when_the_oldest_frees_up(admin, two_users):
    a, _ = two_users
    [old] = stacks(a, [[photo(admin, a), photo(admin, a)]])
    [new] = stacks(a, [[photo(admin, a)]])
    admin.execute("update intake_jobs set created_at = now() - interval '25 hours' where id = %s", (old[0],))
    admin.execute("update intake_jobs set created_at = now() - interval '2 hours' where id = %s", (new[0],))
    admin.execute("insert into catalog_calls (provider, user_id, called_at) values "
                  "('upcitemdb', %s, now() - interval '30 hours'), ('upcitemdb', %s, now() - interval '3 hours')", (a, a))
    try:
        used, _, photos_next, lookups, lookups_next = limits(a)
        assert (used, lookups) == (1, 1)
        hours = admin.execute("select extract(epoch from %s::timestamptz - now()) / 3600, "
                              "extract(epoch from %s::timestamptz - now()) / 3600", (photos_next, lookups_next)).fetchone()
        assert 21.9 < hours[0] < 22.1 and 20.9 < hours[1] < 21.1
    finally:
        admin.execute('delete from catalog_calls where user_id = %s', (a,))


def test_a_retry_counts_again_in_the_counter(admin, two_users):
    a, _ = two_users
    [job] = stacks(a, [[photo(admin, a), photo(admin, a)]])
    admin.execute("update intake_jobs set status = 'failed' where id = %s", (job[0],))
    call(a, 'select id from retry_intake_job(%s)', (job[0],))
    assert limits(a)[0] == 4


def test_counters_need_a_signed_in_user(admin):
    with connect() as conn, pytest.raises(psycopg.errors.InsufficientPrivilege):
        with as_role(conn, 'anon'):
            conn.execute('select * from intake_limits_today()')
    with connect() as conn, pytest.raises(psycopg.Error) as e:
        with as_role(conn, 'authenticated'):        # a token with no user
            conn.execute('select * from intake_limits_today()')
    assert e.value.sqlstate == '42501'


def test_users_still_cannot_read_catalog_calls_directly(two_users):
    a, _ = two_users
    with connect() as conn, pytest.raises(psycopg.errors.InsufficientPrivilege):
        with as_role(conn, 'authenticated', a):
            conn.execute('select * from catalog_calls')


# --- review finding 8: a non-list p_stack_barcodes gets this function's own message ------------------------------

@pytest.mark.parametrize('raw', ['"0200000001230"', '{"a": 1}', '7'])
def test_codes_that_are_not_a_list_get_the_functions_own_refusal(admin, two_users, raw):
    a, _ = two_users
    with pytest.raises(psycopg.Error) as e:
        call(a, 'select id from create_intake_jobs(p_photo_ids => null, p_mode => %s, p_stacks => %s, '
                'p_stack_barcodes => %s::jsonb)', ('single', json.dumps([[str(photo(admin, a))]]), raw))
    assert e.value.sqlstate == '22023'
    assert 'Send one barcode or null for each stack' in str(e.value)
