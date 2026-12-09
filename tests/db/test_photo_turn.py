"""U3 in the database: a photo's stored turn (0, 90, 180 or 270; the owner's own photos only), photo_turns() giving
the turn for the paths every list, mosaic and the shared link return, and make_main_photo() putting a photo first."""
import uuid

import psycopg
import pytest
from psycopg import errors

from conftest import as_role, connect


def thing(conn, category_id, name, release=None, occasion=None):
    return conn.execute('insert into items (name, category_id, release_id, occasion_id) values (%s, %s, %s, %s) returning id',
                        (name, category_id, release, occasion)).fetchone()[0]


def photo(conn, owner, item, position=0, turn=None):
    path = f'{owner}/{uuid.uuid4()}.jpg'
    pid = conn.execute('insert into photos (item_id, storage_path, position) values (%s, %s, %s) returning id',
                       (item, path, position)).fetchone()[0]
    if turn is not None:
        conn.execute('update photos set turn = %s where id = %s', (turn, pid))
    return pid, path


def turns(conn, paths):
    return dict(conn.execute('select storage_path, turn from photo_turns(%s)', (list(paths),)).fetchall())


@pytest.fixture
def owner(make_user):
    return make_user('turner')


@pytest.fixture
def item(owner, category_id):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        return thing(conn, category_id, 'Spirited Away')


# --- the column -------------------------------------------------------------------------------------------------

def test_a_new_photo_is_not_turned_and_a_turn_is_a_quarter(owner, item):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid, _ = photo(conn, owner, item)
        assert conn.execute('select turn from photos where id = %s', (pid,)).fetchone()[0] == 0
        for t in (90, 180, 270, 0):
            conn.execute('update photos set turn = %s where id = %s', (t, pid))
            assert conn.execute('select turn from photos where id = %s', (pid,)).fetchone()[0] == t


@pytest.mark.parametrize('bad', [45, -90, 360, 91])
def test_any_other_turn_is_refused_by_the_check(owner, item, bad):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid, _ = photo(conn, owner, item)
    with connect() as conn:
        with pytest.raises(errors.CheckViolation, match='photos_turn_quarter'):
            with as_role(conn, 'authenticated', owner):
                conn.execute('update photos set turn = %s where id = %s', (bad, pid))


def test_a_null_turn_is_refused(owner, item):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid, _ = photo(conn, owner, item)
    with connect() as conn:
        with pytest.raises(errors.NotNullViolation):
            with as_role(conn, 'authenticated', owner):
                conn.execute('update photos set turn = null where id = %s', (pid,))


def test_another_owner_cannot_turn_my_photo_or_see_its_turn(owner, item, make_user):
    other = make_user('other')
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid, path = photo(conn, owner, item, turn=90)
    with connect() as conn:
        with as_role(conn, 'authenticated', other):
            assert conn.execute('update photos set turn = 180 where id = %s', (pid,)).rowcount == 0   # RLS: no row
            assert turns(conn, [path]) == {}
        with as_role(conn, 'anon'):
            with pytest.raises(errors.InsufficientPrivilege):
                conn.execute('update photos set turn = 180 where id = %s', (pid,))
        with as_role(conn, 'anon'):
            with pytest.raises(errors.InsufficientPrivilege):
                conn.execute('select * from photo_turns(%s)', ([path],))
        with as_role(conn, 'authenticated', owner):
            assert conn.execute('select turn from photos where id = %s', (pid,)).fetchone()[0] == 90


def test_the_file_path_is_never_changed_by_a_turn(owner, item):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        pid, path = photo(conn, owner, item)
        conn.execute('update photos set turn = 270 where id = %s', (pid,))
        assert conn.execute('select storage_path from photos where id = %s', (pid,)).fetchone()[0] == path


# --- photo_turns(): the turn in each reply --------------------------------------------------------------------------

def test_photo_turns_gives_only_the_turned_ones_and_only_mine(owner, item, make_user, category_id):
    other = make_user('other')
    with connect() as conn, as_role(conn, 'authenticated', owner):
        _, flat = photo(conn, owner, item)
        _, side = photo(conn, owner, item, 1, turn=90)
        _, down = photo(conn, owner, item, 2, turn=180)
        assert turns(conn, [flat, side, down, 'nowhere/x.jpg']) == {side: 90, down: 180}
        assert turns(conn, []) == {}
        assert conn.execute('select count(*) from photo_turns(null)').fetchone()[0] == 0
    with connect() as conn, as_role(conn, 'authenticated', other):
        theirs = thing(conn, category_id, 'Theirs')
        _, their_side = photo(conn, other, theirs, turn=270)
        assert turns(conn, [side, their_side]) == {their_side: 270}


@pytest.fixture
def placed(owner, category_id, admin):
    """A turned main photo on a thing that is in a collection (two deep), in a set on the owner's tab, from an occasion."""
    work = admin.execute("insert into works (title, kind) values ('Totoro', 'movie') returning id").fetchone()[0]
    rel = admin.execute("insert into releases (title) values ('Totoro (Blu-ray)') returning id").fetchone()[0]
    admin.execute('insert into release_works (release_id, work_id, position) values (%s, %s, 1)', (rel, work))
    the_set = admin.execute("insert into sets (name) values ('Ghibli') returning id").fetchone()[0]
    admin.execute('insert into set_members (set_id, work_id, position) values (%s, %s, 1)', (the_set, work))
    admin.execute('insert into user_sets (owner_id, set_id) values (%s, %s)', (owner, the_set))
    with connect() as conn, as_role(conn, 'authenticated', owner):
        occ = conn.execute("insert into occasions (name, kind) values ('Birthday', 'birthday') returning id").fetchone()[0]
        it = thing(conn, category_id, 'Totoro', rel, occ)
        _, main = photo(conn, owner, it, 0, turn=90)
        photo(conn, owner, it, 1, turn=180)
        top = conn.execute("insert into collections (name) values ('Films') returning id").fetchone()[0]
        low = conn.execute("insert into collections (name, parent_id) values ('Ghibli', %s) returning id", (top,)).fetchone()[0]
        conn.execute('insert into collection_items (collection_id, item_id) values (%s, %s)', (low, it))
    yield {'item': it, 'main': main, 'set': the_set, 'top': top, 'low': low, 'occasion': occ}
    admin.execute('delete from items where id = %s', (it,))
    admin.execute('delete from sets where id = %s', (the_set,))
    admin.execute('delete from releases where id = %s', (rel,))
    admin.execute('delete from works where id = %s', (work,))


def test_every_reply_that_gives_a_photo_path_has_its_turn(owner, placed):
    """The paths the backend signs come from these functions; photo_turns() gives each its turn (the main photo's, 90)."""
    p = placed
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            mosaic = conn.execute('select mosaic_paths from collection_summaries() where id = %s', (p['top'],)).fetchone()[0]
            things = [r[0] for r in conn.execute('select storage_path from collection_things(%s)', (p['low'],)).fetchall()]
            inside = [r[0] for r in conn.execute('select storage_path from collection_inside(%s)', (p['top'],)).fetchall()]
            sets = conn.execute('select mosaic_paths from set_progress(%s)', ([p['set']],)).fetchone()[0]
            occasion = [r[0] for r in conn.execute('select storage_path from occasion_things(%s)', (p['occasion'],)).fetchall()]
            for paths in (mosaic, things, inside, sets, occasion):
                assert paths == [p['main']]
                assert turns(conn, paths) == {p['main']: 90}
            token = conn.execute('select share_collection(%s)', (p['top'],)).fetchone()[0]
        with as_role(conn, 'service_role'):
            shared = [r[0] for r in conn.execute('select storage_path from shared_collection_photos(%s)', (token,)).fetchall()]
            assert shared == [p['main']]
            assert turns(conn, shared) == {p['main']: 90}


# --- make_main_photo() --------------------------------------------------------------------------------------------

def order(conn, item):
    return [r[0] for r in conn.execute('select id from photos where item_id = %s order by position, created_at', (item,)).fetchall()]


def test_make_main_puts_the_photo_first_and_keeps_the_rest_in_order(owner, item):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        a, _ = photo(conn, owner, item, 0)
        b, _ = photo(conn, owner, item, 1)
        c, _ = photo(conn, owner, item, 2, turn=270)
        conn.execute('select make_main_photo(%s)', (c,))
        assert order(conn, item) == [c, a, b]
        assert [r[0] for r in conn.execute('select position from photos where item_id = %s order by position', (item,))] == [0, 1, 2]
        conn.execute('select make_main_photo(%s)', (b,))
        assert order(conn, item) == [b, c, a]
        conn.execute('select make_main_photo(%s)', (b,))   # already first: nothing moves
        assert order(conn, item) == [b, c, a]
        assert conn.execute('select turn from photos where id = %s', (c,)).fetchone()[0] == 270   # its turn goes with it


def test_make_main_refuses_another_owners_photo_a_loose_one_and_a_missing_one(owner, item, make_user):
    other = make_user('other')
    with connect() as conn, as_role(conn, 'authenticated', owner):
        a, _ = photo(conn, owner, item, 0)
        b, _ = photo(conn, owner, item, 1)
        loose = conn.execute('insert into photos (storage_path) values (%s) returning id', (f'{owner}/{uuid.uuid4()}.jpg',)).fetchone()[0]
    for who, pid in ((other, b), (owner, loose), (owner, uuid.uuid4())):
        with connect() as conn:
            with pytest.raises(psycopg.Error) as e:
                with as_role(conn, 'authenticated', who):
                    conn.execute('select make_main_photo(%s)', (pid,))
            assert e.value.diag.sqlstate == 'PT404'
    with connect() as conn:
        with as_role(conn, 'anon'):
            with pytest.raises(errors.InsufficientPrivilege):
                conn.execute('select make_main_photo(%s)', (b,))
        with as_role(conn, 'authenticated', owner):
            assert order(conn, item) == [a, b]
