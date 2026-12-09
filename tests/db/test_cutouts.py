"""V4a in the database: a photo's cutout (the owner's switch, the worker's status and file), its framing numbers, the
worker's claim (main photos first, oldest item first, one at a time, FOR UPDATE SKIP LOCKED, a lease) and who may write
what (supabase/migrations/20261209120000_photo_cutouts.sql)."""
import uuid

import pytest
from psycopg import errors

from conftest import as_role, connect

WORKER = 'test-cutouts'


def thing(conn, category_id, name='Spirited Away'):
    return conn.execute('insert into items (name, category_id) values (%s, %s) returning id', (name, category_id)).fetchone()[0]


def photo(conn, owner, item, position=0, wanted=False):
    path = f'{owner}/{uuid.uuid4()}.jpg'
    return conn.execute('insert into photos (item_id, storage_path, position, cutout_wanted) values (%s, %s, %s, %s) returning id',
                        (item, path, position, wanted)).fetchone()[0]


def state(conn, pid):
    row = conn.execute('select cutout_wanted, cutout_status, cutout_path, cutout_error, cutout_attempts, cutout_changed_at '
                       'from photos where id = %s', (pid,)).fetchone()
    return dict(zip(('wanted', 'status', 'path', 'error', 'attempts', 'changed_at'), row)) if row else None


def claim(lease='5 minutes', worker=WORKER):
    with connect() as conn, as_role(conn, 'service_role'):
        rows = conn.execute('select id, owner_id, item_id, storage_path, turn, attempts, max_attempts from claim_cutout(%s, %s)',
                            (worker, lease)).fetchall()
    return rows[0] if rows else None


def finish(admin, pid, owner, status='done'):
    """What the worker writes: as the service role, scoped to its claim."""
    path = f'{owner}/{pid}-cutout-test.webp' if status == 'done' else None
    with connect() as conn, as_role(conn, 'service_role'):
        return conn.execute("update photos set cutout_status = %s, cutout_path = %s, cutout_locked_by = null, cutout_locked_at = null "
                            "where id = %s and cutout_locked_by = %s and cutout_status = 'working'",
                            (status, path, pid, WORKER)).rowcount


@pytest.fixture
def owner(make_user):
    return make_user('cutter')


@pytest.fixture
def item(owner, category_id):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        return thing(conn, category_id)


@pytest.fixture(autouse=True)
def nothing_else_waiting(admin):
    """The claim takes any owner's photo: start with an empty queue (other tests' photos are gone with their users)."""
    admin.execute("update photos set cutout_wanted = false where cutout_status in ('queued', 'working')")


# --- the switch and the status ----------------------------------------------------------------------------------

def test_a_new_photo_has_no_cutout_and_no_framing(owner, item):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item)
        assert state(conn, pid) == {'wanted': False, 'status': 'none', 'path': None, 'error': None, 'attempts': 0, 'changed_at': None}
        assert conn.execute('select cutout_zoom, cutout_x, cutout_y, taken_zoom, taken_x, taken_y from photos where id = %s',
                            (pid,)).fetchone() == (None,) * 6


def test_a_photo_added_with_the_switch_on_is_queued(owner, item):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item, wanted=True)
        s = state(conn, pid)
        assert s['status'] == 'queued' and s['changed_at'] is not None


def test_switching_on_queues_and_off_unqueues(owner, item):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item)
        conn.execute('update photos set cutout_wanted = true where id = %s', (pid,))
        assert state(conn, pid)['status'] == 'queued'
        conn.execute('update photos set cutout_wanted = false where id = %s', (pid,))
        assert state(conn, pid)['status'] == 'none'


def test_a_done_cutout_is_kept_when_switched_off_and_shows_at_once_when_on_again(owner, item, admin):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item, wanted=True)
    assert claim()[0] == pid
    assert finish(admin, pid, owner) == 1
    with connect() as conn, as_role(conn, 'authenticated', owner):
        done = state(conn, pid)
        assert done['status'] == 'done' and done['path'].endswith('.webp')
        conn.execute('update photos set cutout_wanted = false where id = %s', (pid,))
        off = state(conn, pid)
        assert off['status'] == 'done' and off['path'] == done['path']   # the file is kept
        conn.execute('update photos set cutout_wanted = true where id = %s', (pid,))
        assert state(conn, pid)['status'] == 'done'                      # instant: nothing to queue
    assert claim() is None


def test_the_owner_cannot_write_the_workers_columns(owner, item):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item)
    bad = [("cutout_status = 'done', cutout_path = %s", (f'{owner}/x.webp',)), ("cutout_status = 'working'", ()),
           ("cutout_path = %s", (f'{owner}/x.webp',)), ("cutout_error = 'x'", ()), ('cutout_attempts = 2', ()),
           ("cutout_locked_by = 'me'", ()), ('cutout_changed_at = now()', ()), ('cutout_run_after = now()', ())]
    for sets, args in bad:
        with connect() as conn:
            with pytest.raises(errors.InsufficientPrivilege, match='Only the cutout worker'):
                with as_role(conn, 'authenticated', owner):
                    conn.execute(f'update photos set {sets} where id = %s', (*args, pid))
    with connect() as conn:
        with pytest.raises(errors.InsufficientPrivilege, match='Only the cutout worker'):
            with as_role(conn, 'authenticated', owner):
                conn.execute("insert into photos (item_id, storage_path, cutout_status, cutout_path) values (%s, %s, 'done', %s)",
                             (item, f'{owner}/{uuid.uuid4()}.jpg', f'{owner}/y.webp'))


def test_try_again_is_the_one_status_an_owner_may_set(owner, item, admin):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item, wanted=True)
    assert claim()[0] == pid
    with connect() as conn, as_role(conn, 'service_role'):
        conn.execute("update photos set cutout_status = 'failed', cutout_error = 'The cutout model failed. Gave up after 3 tries.', "
                     "cutout_attempts = 3, cutout_locked_by = null, cutout_locked_at = null where id = %s", (pid,))
    with connect() as conn, as_role(conn, 'authenticated', owner):
        failed = state(conn, pid)
        assert failed['status'] == 'failed' and failed['error'].startswith('The cutout model failed')
        conn.execute("update photos set cutout_status = 'queued' where id = %s", (pid,))
        again = state(conn, pid)
        assert again['status'] == 'queued' and again['attempts'] == 0 and again['error'] is None
        assert again['changed_at'] >= failed['changed_at']
    # Not from any other status.
    assert claim()[0] == pid
    with connect() as conn:
        with pytest.raises(errors.InsufficientPrivilege):
            with as_role(conn, 'authenticated', owner):
                conn.execute("update photos set cutout_status = 'queued' where id = %s", (pid,))   # being cut out: no
    with connect() as conn, as_role(conn, 'authenticated', owner):
        other = photo(conn, owner, item, position=1)
    with connect() as conn:
        with pytest.raises(errors.InsufficientPrivilege):
            with as_role(conn, 'authenticated', owner):
                conn.execute("update photos set cutout_status = 'queued' where id = %s", (other,))  # none: use the switch


def test_switching_on_a_failed_one_queues_it_with_fresh_tries_and_off_clears_it(owner, item):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item, wanted=True)
    assert claim()[0] == pid
    with connect() as conn, as_role(conn, 'service_role'):
        conn.execute("update photos set cutout_status = 'failed', cutout_error = 'x', cutout_attempts = 3 where id = %s", (pid,))
    with connect() as conn, as_role(conn, 'authenticated', owner):
        conn.execute('update photos set cutout_wanted = false where id = %s', (pid,))
        assert state(conn, pid)['status'] == 'none' and state(conn, pid)['error'] is None
        conn.execute('update photos set cutout_wanted = true where id = %s', (pid,))
        s = state(conn, pid)
        assert s['status'] == 'queued' and s['attempts'] == 0


def test_a_retry_write_for_a_photo_switched_off_meanwhile_goes_back_to_none(owner, item):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item, wanted=True)
    assert claim()[0] == pid
    with connect() as conn, as_role(conn, 'authenticated', owner):
        conn.execute('update photos set cutout_wanted = false where id = %s', (pid,))
        assert state(conn, pid)['status'] == 'working'   # a working one finishes
    with connect() as conn, as_role(conn, 'service_role'):
        conn.execute("update photos set cutout_status = 'queued', cutout_error = 'x; will retry', cutout_locked_by = null "
                     "where id = %s and cutout_locked_by = %s", (pid, WORKER))
        assert state(conn, pid)['status'] == 'none'


def test_another_user_never_sees_or_changes_a_cutout(owner, item, make_user):
    other = make_user('other')
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item, wanted=True)
    with connect() as conn:
        with as_role(conn, 'authenticated', other):
            assert conn.execute('select cutout_status from photos where id = %s', (pid,)).fetchall() == []
            assert conn.execute('update photos set cutout_wanted = false, cutout_zoom = 2, cutout_x = 0, cutout_y = 0 '
                                'where id = %s', (pid,)).rowcount == 0
        with pytest.raises(errors.InsufficientPrivilege):
            with as_role(conn, 'anon'):
                conn.execute('select cutout_status from photos where id = %s', (pid,))
    with connect() as conn, as_role(conn, 'authenticated', owner):
        assert state(conn, pid)['status'] == 'queued'


# --- framing ----------------------------------------------------------------------------------------------------

def test_the_owner_saves_framing_for_each_version(owner, item):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item)
        conn.execute('update photos set cutout_zoom = 1.5, cutout_x = -0.25, cutout_y = 0.1, '
                     'taken_zoom = 3, taken_x = 1, taken_y = -1 where id = %s', (pid,))
        got = conn.execute('select cutout_zoom, cutout_x, cutout_y, taken_zoom, taken_x, taken_y from photos where id = %s',
                           (pid,)).fetchone()
        assert [float(v) for v in got] == [1.5, -0.25, 0.1, 3, 1, -1]
        conn.execute('update photos set taken_zoom = null, taken_x = null, taken_y = null where id = %s', (pid,))   # Reset


@pytest.mark.parametrize('sets', [
    'cutout_zoom = 0.9, cutout_x = 0, cutout_y = 0', 'cutout_zoom = 3.1, cutout_x = 0, cutout_y = 0',
    'cutout_zoom = 1, cutout_x = 1.5, cutout_y = 0', 'taken_zoom = 1, taken_x = 0, taken_y = -1.01',
    'cutout_zoom = 2',                                   # all three or none
    'taken_x = 0, taken_y = 0',
])
def test_framing_out_of_range_or_half_set_is_refused(owner, item, sets):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item)
    with connect() as conn:
        with pytest.raises(errors.CheckViolation, match='framing'):
            with as_role(conn, 'authenticated', owner):
                conn.execute(f'update photos set {sets} where id = %s', (pid,))


# --- the claim --------------------------------------------------------------------------------------------------

def test_only_the_service_role_claims_or_reaps(owner):
    for fn in ("claim_cutout('x', interval '5 minutes')", "fail_stale_cutouts(interval '5 minutes')"):
        for role in ('authenticated', 'anon'):
            with connect() as conn:
                with pytest.raises(errors.InsufficientPrivilege):
                    with as_role(conn, role, owner if role == 'authenticated' else None):
                        conn.execute(f'select * from {fn}')


def test_a_photo_on_no_item_waits_until_it_is_saved(owner, item):
    """A review card's photos: queued while on the card, cut out only once confirm puts them on an item, and the clock
    starts then."""
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = conn.execute('insert into photos (storage_path, cutout_wanted) values (%s, true) returning id',
                           (f'{owner}/{uuid.uuid4()}.jpg',)).fetchone()[0]
        before = state(conn, pid)
        assert before['status'] == 'queued'
    assert claim() is None
    with connect() as conn, as_role(conn, 'authenticated', owner):
        conn.execute('update photos set item_id = %s where id = %s', (item, pid))
        assert state(conn, pid)['changed_at'] > before['changed_at']
    assert claim()[0] == pid


def test_main_photos_first_then_the_oldest_item(owner, category_id, admin):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        old, new = thing(conn, category_id, 'Old'), thing(conn, category_id, 'New')
    admin.execute("update items set created_at = now() - interval '1 day' where id = %s", (old,))
    with connect() as conn, as_role(conn, 'authenticated', owner):
        old_second = photo(conn, owner, old, position=1, wanted=True)
        new_main = photo(conn, owner, new, position=0, wanted=True)
        old_main = photo(conn, owner, old, position=0, wanted=True)
        new_second = photo(conn, owner, new, position=1, wanted=True)
        photo(conn, owner, new, position=2)                      # not wanted: never claimed
    order = []
    while (row := claim()) is not None:
        order.append(row[0])
        finish(admin, row[0], owner)
    assert order == [old_main, new_main, old_second, new_second]


def test_the_claim_gives_what_the_worker_needs_and_counts_the_try(owner, item):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item, wanted=True)
        conn.execute('update photos set turn = 90 where id = %s', (pid,))
    row = claim()
    assert row[0] == pid and row[1] == owner and row[2] == item and row[3].startswith(f'{owner}/')
    assert row[4] == 90 and row[5] == 1 and row[6] == 3
    with connect() as conn, as_role(conn, 'authenticated', owner):
        assert state(conn, pid)['status'] == 'working'


def test_skip_locked_two_workers_never_get_the_same_photo(owner, item, admin):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        a = photo(conn, owner, item, position=0, wanted=True)
        b = photo(conn, owner, item, position=1, wanted=True)
    holder = connect()
    try:
        holder.execute('select 1 from photos where id = %s for update', (a,))   # another worker mid-claim on `a`
        row = claim(worker='second')
        assert row[0] == b
    finally:
        holder.rollback()
        holder.close()


def test_the_lease_brings_back_a_stopped_workers_photo_then_it_fails(owner, item, admin):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item, wanted=True)
    assert claim()[0] == pid
    assert claim() is None                     # held while the lease runs
    for n in (2, 3):
        admin.execute("update photos set cutout_locked_at = now() - interval '10 minutes' where id = %s", (pid,))
        row = claim(worker=f'w{n}')
        assert row[0] == pid and row[5] == n
    admin.execute("update photos set cutout_locked_at = now() - interval '10 minutes' where id = %s", (pid,))
    assert claim() is None                     # out of tries
    with connect() as conn, as_role(conn, 'service_role'):
        assert conn.execute("select fail_stale_cutouts(interval '5 minutes')").fetchone()[0] == 1
    with connect() as conn, as_role(conn, 'authenticated', owner):
        s = state(conn, pid)
        assert s['status'] == 'failed' and 'stopped' in s['error']


def test_a_late_write_after_a_takeover_or_a_delete_matches_nothing(owner, item, admin):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item, wanted=True)
    assert claim()[0] == pid
    admin.execute("update photos set cutout_locked_at = now() - interval '10 minutes' where id = %s", (pid,))
    assert claim(worker='other')[0] == pid
    assert finish(admin, pid, owner) == 0               # the first worker's write: no longer its claim
    with connect() as conn, as_role(conn, 'authenticated', owner):
        conn.execute('delete from photos where id = %s', (pid,))
    with connect() as conn, as_role(conn, 'service_role'):
        assert conn.execute("update photos set cutout_status = 'done', cutout_path = %s where id = %s and "
                            "cutout_locked_by = 'other' and cutout_status = 'working'", (f'{owner}/z.webp', pid)).rowcount == 0


def test_a_done_cutout_needs_its_file_in_the_owners_folder(owner, item, make_user):
    other = make_user('other')
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item, wanted=True)
    assert claim()[0] == pid
    with connect() as conn:
        with pytest.raises(errors.CheckViolation, match='photos_cutout_done_has_file'):
            with as_role(conn, 'service_role'):
                conn.execute("update photos set cutout_status = 'done' where id = %s", (pid,))
    with connect() as conn:
        with pytest.raises(errors.CheckViolation, match='photos_cutout_path_owner'):
            with as_role(conn, 'service_role'):
                conn.execute("update photos set cutout_status = 'done', cutout_path = %s where id = %s", (f'{other}/x.webp', pid))


# --- photo_turns(): the cutout and framing beside the turn ------------------------------------------------------

def test_photo_turns_gives_a_cutout_only_when_wanted_and_done(owner, item, admin):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid = photo(conn, owner, item, wanted=True)
        plain = photo(conn, owner, item, position=1)
        conn.execute('update photos set taken_zoom = 1.2, taken_x = 0, taken_y = 0.1 where id = %s', (plain,))
        paths = dict(conn.execute('select id, storage_path from photos where id = any(%s)', ([pid, plain],)).fetchall())
    assert claim()[0] == pid
    finish(admin, pid, owner)

    def looks(conn):
        rows = conn.execute('select storage_path, turn, cutout_path, taken_zoom from photo_turns(%s)', (list(paths.values()),)).fetchall()
        return {r[0]: r[1:] for r in rows}

    with connect() as conn, as_role(conn, 'authenticated', owner):
        got = looks(conn)
        assert got[paths[pid]][1].endswith('.webp') and got[paths[pid]][0] == 0
        assert got[paths[plain]][1] is None and float(got[paths[plain]][2]) == 1.2
        conn.execute('update photos set cutout_wanted = false where id = %s', (pid,))
        assert paths[pid] not in looks(conn)            # off: shown as taken
    with connect() as conn, as_role(conn, 'service_role'):
        assert set(looks(conn)) == {paths[plain]}      # the shared link asks as the service role


def test_the_bucket_takes_webp_cutouts(admin):
    types = admin.execute("select allowed_mime_types from storage.buckets where id = 'photos'").fetchone()[0]
    assert set(types) == {'image/jpeg', 'image/webp'}
