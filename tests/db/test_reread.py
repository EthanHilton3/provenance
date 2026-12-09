"""Ethan's check of batch U (2026-12-09): "Add a photo and read again" on a review card. reread_intake_job() adds the
owner's new photos to a waiting single job (up to 4 in all), counts the read toward the daily limit, and puts the job
back in the queue with its card cleared. Called as the API calls it: role authenticated with the user's JWT claims.
"""
import pytest

from conftest import connect
from test_multi_photo import call, job_photos, ready, sqlstate, stacks, two_users  # noqa: F401 (two_users is a fixture)
from test_intake_jobs import photo


def reread(user, job, photos):
    return call(user, 'select id, status, photo_count, card, attempts, error from reread_intake_job(%s, %s)', (job, photos))


def today(a) -> int:
    with connect() as conn:
        return conn.execute('select intake_photos_today(%s)', (a,)).fetchone()[0]


def test_new_photos_join_after_the_jobs_own_and_the_job_is_queued_again(admin, two_users):
    a, _ = two_users
    p1, p2, n1, n2 = (photo(admin, a) for _ in range(4))
    job = stacks(a, [[p1, p2]])[0][0]
    ready(admin, job)
    admin.execute("update intake_jobs set attempts = 1, error = 'old', barcode = '0012345678905', barcode_source = 'photo', barcode_lookup = 'not_found' "
                  'where id = %s', (job,))
    [(jid, status, count, card, attempts, error)] = reread(a, job, [n2, n1])
    assert (jid, status, count, card, attempts, error) == (job, 'queued', 4, None, 0, None)
    assert job_photos(admin, job) == [p1, p2, n2, n1]   # the main photo stays first; the new ones in the order sent
    row = admin.execute('select run_after <= now(), barcode, barcode_lookup, locked_by '
                        'from intake_jobs where id = %s', (job,)).fetchone()
    assert row == (True, '0012345678905', 'not_found', None)   # a lookup already made is final (P2)
    # The read is logged with every photo it sends.
    assert admin.execute('select owner_id, photos from intake_reads where job_id = %s', (job,)).fetchall() == [(a, 4)]


def test_a_failed_job_can_be_read_again_too(admin, two_users):
    a, _ = two_users
    p1, n1 = photo(admin, a), photo(admin, a)
    job = stacks(a, [[p1]])[0][0]
    admin.execute("update intake_jobs set status = 'failed' where id = %s", (job,))
    assert reread(a, job, [n1])[0][1:3] == ('queued', 2)


@pytest.mark.parametrize('status', ['queued', 'processing', 'done'])
def test_only_a_card_waiting_for_its_owner_is_read_again(admin, two_users, status):
    a, _ = two_users
    p1, n1 = photo(admin, a), photo(admin, a)
    job = stacks(a, [[p1]])[0][0]
    admin.execute('update intake_jobs set status = %s where id = %s', (status, job))
    assert sqlstate(a, 'select reread_intake_job(%s, %s)', (job, [n1])) == 'PT409'
    assert job_photos(admin, job) == [p1]


def test_a_shelf_photo_is_never_read_again_with_more(admin, two_users):
    a, _ = two_users
    p1, n1 = photo(admin, a), photo(admin, a)
    job = stacks(a, [[p1]], mode='group')[0][0]
    ready(admin, job)
    assert sqlstate(a, 'select reread_intake_job(%s, %s)', (job, [n1])) == 'PT409'


def test_four_photos_at_most(admin, two_users):
    a, _ = two_users
    own = [photo(admin, a) for _ in range(3)]
    job = stacks(a, [own])[0][0]
    ready(admin, job)
    n1, n2 = photo(admin, a), photo(admin, a)
    assert sqlstate(a, 'select reread_intake_job(%s, %s)', (job, [n1, n2])) == '22023'
    assert reread(a, job, [n1])[0][2] == 4
    ready(admin, job)
    assert sqlstate(a, 'select reread_intake_job(%s, %s)', (job, [n2])) == '22023'
    assert job_photos(admin, job) == [*own, n1]


def test_bad_photo_lists_are_refused(admin, two_users):
    a, _ = two_users
    p1, n1 = photo(admin, a), photo(admin, a)
    job = stacks(a, [[p1]])[0][0]
    ready(admin, job)
    assert sqlstate(a, 'select reread_intake_job(%s, %s)', (job, [])) == '22023'
    assert sqlstate(a, 'select reread_intake_job(%s, null)', (job,)) == '22023'
    assert sqlstate(a, 'select reread_intake_job(%s, %s)', (job, [n1, n1])) == '22023'
    assert sqlstate(a, 'select reread_intake_job(%s, array[%s, null]::uuid[])', (job, n1)) == '22023'


def test_another_owners_job_or_photo_is_not_found(admin, two_users):
    a, b = two_users
    p1, n1 = photo(admin, a), photo(admin, a)
    theirs = photo(admin, b)
    job = stacks(a, [[p1]])[0][0]
    ready(admin, job)
    assert sqlstate(b, 'select reread_intake_job(%s, %s)', (job, [photo(admin, b)])) == 'PT404'   # not their job
    assert sqlstate(a, 'select reread_intake_job(%s, %s)', (job, [theirs])) == 'PT404'            # not my photo
    assert job_photos(admin, job) == [p1]
    assert admin.execute('select intake_job_id from photos where id = %s', (theirs,)).fetchone()[0] is None


def test_a_photo_already_on_an_item_or_in_a_job_is_refused(admin, two_users):
    a, _ = two_users
    p1, p2 = photo(admin, a), photo(admin, a)
    job, other = (j[0] for j in stacks(a, [[p1], [p2]]))
    ready(admin, job)
    assert sqlstate(a, 'select reread_intake_job(%s, %s)', (job, [p2])) == 'PT409'   # in another job
    on_item = admin.execute('insert into items (owner_id, category_id, name) select %s, id, %s from categories '
                            'where owner_id is null limit 1 returning id', (a, 'x')).fetchone()[0]
    attached = photo(admin, a, item_id=on_item)
    assert sqlstate(a, 'select reread_intake_job(%s, %s)', (job, [attached])) == 'PT409'
    assert job_photos(admin, other) == [p2]


def test_a_job_whose_photos_are_gone_is_refused(admin, two_users):
    a, _ = two_users
    p1, n1 = photo(admin, a), photo(admin, a)
    job = stacks(a, [[p1]])[0][0]
    ready(admin, job)
    admin.execute('delete from photos where id = %s', (p1,))
    assert sqlstate(a, 'select reread_intake_job(%s, %s)', (job, [n1])) == 'PT409'


def test_the_read_counts_toward_the_daily_limit(admin, two_users):
    a, _ = two_users
    p1, n1, n2 = photo(admin, a), photo(admin, a), photo(admin, a)
    job = stacks(a, [[p1]])[0][0]
    ready(admin, job)
    # 197 others today + this job's 1 = 198; reading again sends 1 + 2 = 3 photos: over.
    admin.execute('insert into intake_jobs (owner_id) select %s from generate_series(1, 197)', (a,))
    assert today(a) == 198
    assert sqlstate(a, 'select reread_intake_job(%s, %s)', (job, [n1, n2])) == 'PT429'
    assert job_photos(admin, job) == [p1]
    admin.execute('delete from intake_jobs where owner_id = %s and id <> %s', (a, job))
    reread(a, job, [n1, n2])
    # Made today and read again today: counted as created (3) and as read again (3); over by the added two, never under.
    assert today(a) == 6


def test_reads_of_an_older_job_each_count_in_full(admin, two_users):
    # Review: overwriting retried_at and photo_count counted only the last read; a job made yesterday read again three times
    # today sends 2 + 3 + 4 = 9 photos, and all 9 count.
    a, _ = two_users
    p1, n1, n2, n3 = (photo(admin, a) for _ in range(4))
    job = stacks(a, [[p1]])[0][0]
    admin.execute("update intake_jobs set created_at = now() - interval '2 days' where id = %s", (job,))
    assert today(a) == 0
    for n in (n1, n2, n3):
        ready(admin, job)
        reread(a, job, [n])
    assert today(a) == 9
    # A read older than a day no longer counts.
    admin.execute("update intake_reads set created_at = now() - interval '25 hours' where job_id = %s and photos = 2", (job,))
    assert today(a) == 7


def test_each_try_again_counts_too(admin, two_users):
    # The same review: retry_intake_job() only set retried_at, so two retries in a day counted once.
    a, _ = two_users
    p1, p2 = photo(admin, a), photo(admin, a)
    job = stacks(a, [[p1, p2]])[0][0]
    for _ in range(2):
        admin.execute("update intake_jobs set status = 'failed' where id = %s", (job,))
        call(a, 'select retry_intake_job(%s)', (job,))
    assert today(a) == 2 + 2 + 2


def test_the_limits_page_counts_reads_and_says_when_one_frees_up(admin, two_users):
    a, _ = two_users
    p1, n1 = photo(admin, a), photo(admin, a)
    job = stacks(a, [[p1]])[0][0]
    admin.execute("update intake_jobs set created_at = now() - interval '2 days' where id = %s", (job,))
    ready(admin, job)
    reread(a, job, [n1])
    [(used, limit, next_at_in_a_day)] = call(a, "select photos_used, photos_limit, "
                                                "photos_next_at between now() + interval '23 hours' and now() + interval '1 day' "
                                                'from intake_limits_today()')
    assert (used, limit, next_at_in_a_day) == (2, 200, True)


def test_nobody_reads_or_writes_the_reads_log_directly(admin, two_users):
    a, _ = two_users
    assert sqlstate(a, 'select * from intake_reads') == '42501'
    assert sqlstate(a, "insert into intake_reads (owner_id, job_id, photos) values (%s, gen_random_uuid(), 1)", (a,)) == '42501'


def test_anon_cannot_call_it(admin, two_users):
    a, _ = two_users
    with connect() as conn:
        grants = conn.execute("select has_function_privilege('anon', 'public.reread_intake_job(uuid, uuid[])', 'execute'), "
                              "has_function_privilege('authenticated', 'public.reread_intake_job(uuid, uuid[])', 'execute')"
                              ).fetchone()
    assert grants == (False, True)
