"""S15a in the database: private sets (owner-only, pieces and fills included), catalog sets (read by all, written by
the service role only, each piece a work), positions, my Sets tab (user_sets), pieces filled by hand with my own
things only, progress in one query (work-owned and hand-filled pieces counted once), the catalog set made from a TMDB
collection once even at the same moment, and collection counts that see private sets' filled pieces."""
import threading
import uuid

import psycopg
import pytest
from psycopg import errors
from psycopg.types.json import Jsonb

from conftest import as_role, connect


# --- helpers --------------------------------------------------------------------------------------------------------

@pytest.fixture
def made(admin):
    ids = {'releases': [], 'works': [], 'sets': []}
    yield ids
    admin.execute('delete from sets where id = any(%s)', (ids['sets'],))
    admin.execute('delete from items where release_id = any(%s)', (ids['releases'],))
    admin.execute('delete from releases where id = any(%s)', (ids['releases'],))
    admin.execute('delete from works where id = any(%s)', (ids['works'],))


def work(admin, made, title):
    wid = admin.execute("insert into works (title, kind) values (%s, 'movie') returning id", (title,)).fetchone()[0]
    made['works'].append(wid)
    return wid


def release_of(admin, made, title, *works):
    rid = admin.execute('insert into releases (title) values (%s) returning id', (title,)).fetchone()[0]
    made['releases'].append(rid)
    for pos, w in enumerate(works, 1):
        admin.execute('insert into release_works (release_id, work_id, position) values (%s, %s, %s)', (rid, w, pos))
    return rid


def item(admin, owner, category, name, release=None):
    return admin.execute('insert into items (owner_id, name, category_id, release_id) values (%s, %s, %s, %s) returning id',
                         (owner, name, category, release)).fetchone()[0]


def photo(admin, owner, item_id, position=0):
    path = f'{owner}/{uuid.uuid4()}.jpg'
    admin.execute('insert into photos (owner_id, item_id, storage_path, position) values (%s, %s, %s, %s)',
                  (owner, item_id, path, position))
    return path


def catalog_set(admin, made, name, works, source=None, external_id=None):
    """A catalog set (owner null) as the service role makes one."""
    sid = admin.execute('insert into sets (name, source, external_id) values (%s, %s, %s) returning id',
                        (name, source, external_id)).fetchone()[0]
    made['sets'].append(sid)
    for pos, w in enumerate(works, 1):
        admin.execute('insert into set_members (set_id, work_id, position) values (%s, %s, %s)', (sid, w, pos))
    return sid


def make_private(user, name, pieces):
    with connect() as conn, as_role(conn, 'authenticated', user):
        return conn.execute('select create_private_set(%s, %s)', (name, Jsonb(pieces))).fetchone()[0]


def rows(conn, sql, args=()):
    cur = conn.execute(sql, args)
    cols = [d.name for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def progress(user, set_ids=None):
    with connect() as conn, as_role(conn, 'authenticated', user):
        return {r['name']: r for r in rows(conn, 'select * from set_progress(%s)', (set_ids,))}


def add_to_tab(user, set_id):
    with connect() as conn, as_role(conn, 'authenticated', user):
        return conn.execute('select add_to_my_sets(%s)', (set_id,)).fetchone()[0]


@pytest.fixture
def two(make_user):
    return make_user('owner'), make_user('other')


# --- private sets ---------------------------------------------------------------------------------------------------

def test_a_private_set_is_invisible_to_another_user_pieces_and_fills_too(two, category_id, admin):
    me, other = two
    mine = item(admin, me, category_id, 'Trigun vol 1')
    sid = make_private(me, 'Zqxj manga', [{'name': 'Volume 1', 'item_id': str(mine)}, {'name': 'Volume 2'}])
    with connect() as conn, as_role(conn, 'authenticated', me):
        assert conn.execute('select owner_id from sets where id = %s', (sid,)).fetchone()[0] == me
        assert [r[0] for r in conn.execute('select name from set_members where set_id = %s order by position', (sid,))] == \
            ['Volume 1', 'Volume 2']
        assert conn.execute('select count(*) from set_piece_items where set_id = %s', (sid,)).fetchone()[0] == 1
    with connect() as conn, as_role(conn, 'authenticated', other):
        assert conn.execute('select count(*) from sets where id = %s', (sid,)).fetchone()[0] == 0
        assert conn.execute('select count(*) from set_members where set_id = %s', (sid,)).fetchone()[0] == 0
        assert conn.execute('select count(*) from set_piece_items where set_id = %s', (sid,)).fetchone()[0] == 0
        assert conn.execute('select count(*) from user_sets where set_id = %s', (sid,)).fetchone()[0] == 0
        assert rows(conn, 'select * from set_progress()') == []
        assert rows(conn, "select * from find_catalog_sets('Zqxj')") == []
        # Nor can they change it, or put it on their tab.
        assert conn.execute("update sets set name = 'mine now' where id = %s returning id", (sid,)).fetchall() == []
        assert conn.execute('delete from set_members where set_id = %s returning id', (sid,)).fetchall() == []
        with pytest.raises(psycopg.Error) as e:
            conn.execute('select add_to_my_sets(%s)', (sid,))
        assert e.value.sqlstate == 'PT404'
    with connect() as conn:
        with pytest.raises(errors.InsufficientPrivilege), as_role(conn, 'anon'):
            conn.execute('select id from sets')


def test_a_made_set_is_on_my_tab_from_the_start_and_only_deleting_takes_it_off(two, admin):
    me, _ = two
    sid = make_private(me, 'Mugs', [{'name': 'Blue'}])
    assert set(progress(me)) == {'Mugs'}
    with connect() as conn, as_role(conn, 'authenticated', me):
        assert conn.execute('delete from user_sets where set_id = %s returning set_id', (sid,)).fetchall() == []
        conn.execute('delete from sets where id = %s', (sid,))
    assert progress(me) == {}
    assert admin.execute('select count(*) from set_members where set_id = %s', (sid,)).fetchone()[0] == 0


def test_my_own_set_pieces_and_fills_can_be_written_by_me(two, category_id, admin):
    me, _ = two
    a = item(admin, me, category_id, 'Blue mug')
    sid = make_private(me, 'Mugs', [{'name': 'Blue'}, {'name': 'Red'}])
    with connect() as conn, as_role(conn, 'authenticated', me):
        conn.execute("insert into set_members (set_id, position, name) values (%s, 3, 'Green')", (sid,))
        conn.execute("update sets set name = 'Mugs I like' where id = %s", (sid,))
        conn.execute('insert into set_piece_items (set_id, position, item_id) values (%s, 1, %s)', (sid, a))
    assert progress(me)['Mugs I like']['have'] == 1


def test_made_pieces_are_names_and_never_make_works(two, admin):
    me, _ = two
    before = admin.execute('select count(*) from works').fetchone()[0]
    sid = make_private(me, 'Trigun manga', [{'name': f'Volume {n}'} for n in range(1, 14)])
    assert admin.execute('select count(*) from works').fetchone()[0] == before
    got = admin.execute('select position, name, work_id from set_members where set_id = %s order by position', (sid,)).fetchall()
    assert [g[0] for g in got] == list(range(1, 14)) and all(g[2] is None for g in got) and got[12][1] == 'Volume 13'


@pytest.mark.parametrize('pieces, detail', [
    ([], 'pieces'),
    ([{'name': '  '}], 'piece_name'),
    ([{'item_id': None}], 'piece_name'),
    ([{'name': f'p{n}'} for n in range(501)], 'pieces'),
])
def test_a_made_set_needs_named_pieces(two, pieces, detail):
    me, _ = two
    with pytest.raises(psycopg.Error) as e:
        make_private(me, 'Bad', pieces)
    assert e.value.sqlstate == 'PT422' and e.value.diag.message_detail == detail


def test_another_users_items_never_fill_my_pieces(two, category_id, admin, made):
    me, other = two
    theirs = item(admin, other, category_id, 'Their mug')
    with pytest.raises(errors.ForeignKeyViolation):
        make_private(me, 'Mugs', [{'name': 'Blue', 'item_id': str(theirs)}])
    sid = make_private(me, 'Mugs', [{'name': 'Blue'}])
    with connect() as conn, pytest.raises(errors.ForeignKeyViolation):
        with as_role(conn, 'authenticated', me):
            conn.execute('insert into set_piece_items (set_id, position, item_id) values (%s, 1, %s)', (sid, theirs))
    # Nor can they fill a piece of my set with their own thing (it is not on their tab, and they can't see it).
    with connect() as conn, pytest.raises(psycopg.Error):
        with as_role(conn, 'authenticated', other):
            conn.execute('insert into set_piece_items (set_id, position, item_id) values (%s, 1, %s)', (sid, theirs))
    assert admin.execute('select count(*) from set_piece_items where set_id = %s', (sid,)).fetchone()[0] == 0


def test_a_fill_needs_the_set_on_my_tab_and_a_real_piece(two, category_id, admin, made):
    me, _ = two
    w = work(admin, made, 'Film')
    cat_set = catalog_set(admin, made, 'Films', [w])
    mine = item(admin, me, category_id, 'A thing')
    with connect() as conn, pytest.raises(errors.ForeignKeyViolation):
        with as_role(conn, 'authenticated', me):   # not on my tab yet
            conn.execute('insert into set_piece_items (set_id, position, item_id) values (%s, 1, %s)', (cat_set, mine))
    assert add_to_tab(me, cat_set) is True
    with connect() as conn, pytest.raises(errors.ForeignKeyViolation):
        with as_role(conn, 'authenticated', me):   # no piece 2
            conn.execute('insert into set_piece_items (set_id, position, item_id) values (%s, 2, %s)', (cat_set, mine))
    with connect() as conn, as_role(conn, 'authenticated', me):
        conn.execute('insert into set_piece_items (set_id, position, item_id) values (%s, 1, %s)', (cat_set, mine))
        # Taking a catalog set off my tab takes my fills with it.
        conn.execute('delete from user_sets where set_id = %s', (cat_set,))
        assert conn.execute('select count(*) from set_piece_items where set_id = %s', (cat_set,)).fetchone()[0] == 0


# --- catalog sets ---------------------------------------------------------------------------------------------------

def test_a_catalog_set_is_read_only_to_users(two, admin, made):
    me, _ = two
    w = work(admin, made, 'Film')
    sid = catalog_set(admin, made, 'Films', [w])
    with connect() as conn, as_role(conn, 'authenticated', me):
        assert conn.execute('select name, owner_id from sets where id = %s', (sid,)).fetchone() == ('Films', None)
        assert conn.execute('select count(*) from set_members where set_id = %s', (sid,)).fetchone()[0] == 1
        assert conn.execute("update sets set name = 'x' where id = %s returning id", (sid,)).fetchall() == []
        assert conn.execute('delete from sets where id = %s returning id', (sid,)).fetchall() == []
        assert conn.execute('delete from set_members where set_id = %s returning id', (sid,)).fetchall() == []
    with connect() as conn, pytest.raises(errors.InsufficientPrivilege):
        with as_role(conn, 'authenticated', me):
            conn.execute("insert into sets (name, source, external_id) values ('x', 'tmdb_collection', '1')")
    with connect() as conn, pytest.raises(errors.InsufficientPrivilege):
        with as_role(conn, 'authenticated', me):
            conn.execute('update sets set owner_id = null')
    with connect() as conn, pytest.raises(errors.InsufficientPrivilege):   # RLS: not my set
        with as_role(conn, 'authenticated', me):
            conn.execute("insert into set_members (set_id, position, work_id) values (%s, 2, %s)", (sid, w))
    with connect() as conn, pytest.raises(errors.InsufficientPrivilege):   # created_by stays hidden
        with as_role(conn, 'authenticated', me):
            conn.execute('select created_by from sets')


def test_a_catalog_piece_needs_a_work(admin, made):
    sid = catalog_set(admin, made, 'Films', [])
    with pytest.raises(psycopg.Error) as e:
        admin.execute("insert into set_members (set_id, position, name) values (%s, 1, 'Just a name')", (sid,))
    assert e.value.sqlstate == 'PT422' and e.value.diag.message_detail == 'catalog_piece'


def test_a_set_keeps_its_owner(two, admin, made):
    me, _ = two
    sid = make_private(me, 'Mine', [{'name': 'A'}])
    with pytest.raises(psycopg.Error) as e:
        admin.execute('update sets set owner_id = null where id = %s', (sid,))
    assert e.value.sqlstate == 'PT422'


def test_positions_are_unique_positive_and_required(two, admin, made):
    me, _ = two
    sid = make_private(me, 'Mine', [{'name': 'A'}, {'name': 'B'}])
    with connect() as conn, as_role(conn, 'authenticated', me):
        with pytest.raises(errors.UniqueViolation):
            with conn.transaction():
                conn.execute("insert into set_members (set_id, position, name) values (%s, 2, 'Again')", (sid,))
        with pytest.raises(errors.NotNullViolation):
            with conn.transaction():
                conn.execute("insert into set_members (set_id, name) values (%s, 'No place')", (sid,))
        with pytest.raises(errors.CheckViolation):
            with conn.transaction():
                conn.execute("insert into set_members (set_id, position, name) values (%s, 0, 'Zero')", (sid,))
        with pytest.raises(errors.CheckViolation):   # a name or a work, at least one
            with conn.transaction():
                conn.execute('insert into set_members (set_id, position) values (%s, 3)', (sid,))


def ext_id() -> str:
    """A collection id no other test (or a local walk) has used."""
    return str(uuid.uuid4().int % 10**11)


def test_a_catalog_set_from_a_collection_is_made_once(admin, made, two):
    me, _ = two
    works = [work(admin, made, t) for t in ('One', 'Two', 'Three')]
    ext = ext_id()
    call = "select catalog_set_from_collection('tmdb_collection', %s, %s, %s)"
    with connect() as conn, as_role(conn, 'service_role'):
        first = conn.execute(call, (ext, 'Trilogy', works)).fetchone()[0]
        again = conn.execute(call, (ext, 'Other name', works[:1])).fetchone()[0]
    made['sets'].append(first['set_id'])
    assert first['created'] is True and again == {'set_id': first['set_id'], 'created': False}
    got = admin.execute('select position, work_id from set_members where set_id = %s order by position', (first['set_id'],)).fetchall()
    assert got == [(1, works[0]), (2, works[1]), (3, works[2])]
    assert admin.execute('select owner_id, source, external_id from sets where id = %s', (first['set_id'],)).fetchone() == \
        (None, 'tmdb_collection', ext)
    with connect() as conn, pytest.raises(errors.InsufficientPrivilege):
        with as_role(conn, 'authenticated', me):
            conn.execute("select catalog_set_from_collection('tmdb_collection', '120', 'x', %s)", (works,))


@pytest.mark.parametrize('ids', [[], 'twice', 'null'])
def test_a_catalog_set_from_a_collection_needs_distinct_works(admin, made, ids):
    w = work(admin, made, 'One')
    arg = [] if ids == [] else [w, w] if ids == 'twice' else [w, None]
    with pytest.raises(psycopg.Error) as e:
        with connect() as conn, as_role(conn, 'service_role'):
            conn.execute("select catalog_set_from_collection('tmdb_collection', %s, 'x', %s::uuid[])", (ext_id(), arg))
    assert e.value.sqlstate == 'PT422'


def test_two_people_adding_the_same_collection_at_once_make_one_set(admin, made):
    works = [work(admin, made, t) for t in ('One', 'Two')]
    ext = ext_id()
    call = "select catalog_set_from_collection('tmdb_collection', %s, 'Duo', %s)"
    out = {}
    with connect() as conn_a, connect() as conn_b:
        with as_role(conn_a, 'service_role'):
            out['a'] = conn_a.execute(call, (ext, works)).fetchone()[0]

            def run_b():
                with as_role(conn_b, 'service_role'):
                    out['b'] = conn_b.execute(call, (ext, works)).fetchone()[0]

            t = threading.Thread(target=run_b)
            t.start()
            t.join(timeout=1)
            assert t.is_alive(), 'B waits for A to commit'
        t.join(timeout=10)
    made['sets'].append(out['a']['set_id'])
    assert out['a']['created'] is True and out['b'] == {'set_id': out['a']['set_id'], 'created': False}
    assert admin.execute('select count(*) from sets where external_id = %s', (ext,)).fetchone()[0] == 1
    assert admin.execute('select count(*) from set_members where set_id = %s', (out['a']['set_id'],)).fetchone()[0] == 2


def test_add_to_my_sets_once(two, admin, made):
    me, _ = two
    sid = catalog_set(admin, made, 'Films', [work(admin, made, 'Film')])
    assert add_to_tab(me, sid) is True
    assert add_to_tab(me, sid) is False
    with pytest.raises(psycopg.Error) as e:
        add_to_tab(me, uuid.uuid4())
    assert e.value.sqlstate == 'PT404'
    with connect() as conn, as_role(conn, 'authenticated', me):
        conn.execute('delete from user_sets where set_id = %s', (sid,))   # a catalog set can come off
    assert progress(me) == {}


def test_find_catalog_sets_by_every_word(two, admin, made):
    me, _ = two
    w = work(admin, made, 'Film')
    lotr = catalog_set(admin, made, 'The Qwlord of the Qwrings Collection', [w])
    catalog_set(admin, made, 'The Qwlord of the Flies 100%_set', [w])
    make_private(me, 'Qwlord of my qwrings', [{'name': 'A'}])
    add_to_tab(me, lotr)
    with connect() as conn, as_role(conn, 'authenticated', me):
        got = rows(conn, "select * from find_catalog_sets('qwrings QWLORD')")
        assert [(g['name'], g['pieces'], g['on_tab']) for g in got] == [('The Qwlord of the Qwrings Collection', 1, True)]
        assert [g['name'] for g in rows(conn, 'select * from find_catalog_sets(%s)', ('qwlord 100%_',))] == ['The Qwlord of the Flies 100%_set']
        assert [g['name'] for g in rows(conn, 'select * from find_catalog_sets(%s)', ('qwlord %',))] == ['The Qwlord of the Flies 100%_set']
        assert rows(conn, "select * from find_catalog_sets('   ')") == []


def test_find_catalog_sets_by_the_collections_a_search_found(two, admin, made):
    me, _ = two
    ext = ext_id()
    tmdb = catalog_set(admin, made, 'Zzyx Collection', [work(admin, made, 'Film')], 'tmdb_collection', ext)
    with connect() as conn, as_role(conn, 'authenticated', me):
        got = rows(conn, 'select * from find_catalog_sets(%s, 10, %s)', ('', [ext, ext_id()]))
        assert [(g['id'], g['external_id'], g['pieces']) for g in got] == [(tmdb, ext, 1)]


# --- progress -------------------------------------------------------------------------------------------------------

def test_progress_counts_work_owned_and_hand_filled_pieces_once(two, category_id, admin, made):
    me, other = two
    w1, w2, w3, w4 = (work(admin, made, t) for t in ('One', 'Two', 'Three', 'Four'))
    sid = catalog_set(admin, made, 'Quartet', [w1, w2, w3, w4])
    add_to_tab(me, sid)
    add_to_tab(other, sid)
    r1, box = release_of(admin, made, 'One (disc)', w1), release_of(admin, made, 'Two and Three', w2, w3)
    a = item(admin, me, category_id, 'One, first copy', r1)
    item(admin, me, category_id, 'One, second copy', r1)        # two copies: still one piece
    b = item(admin, me, category_id, 'A loose disc')
    item(admin, other, category_id, 'Their box', box)            # theirs never counts for me
    pa = photo(admin, me, a)
    with connect() as conn, as_role(conn, 'authenticated', me):
        # Piece 1 is held by a work I own AND filled by hand: once. Piece 4 is filled by hand only.
        conn.execute('insert into set_piece_items (set_id, position, item_id) values (%s, 1, %s), (%s, 4, %s)', (sid, b, sid, b))
    got = progress(me)['Quartet']
    assert (got['total'], got['have'], got['need'], got['done'], got['mine']) == (4, 2, 2, 50, False)
    assert got['mosaic_item_ids'][0] == a and got['mosaic_paths'][0] == pa   # a photo first
    assert set(got['mosaic_item_ids']) == {a, b} or len(got['mosaic_item_ids']) == 3
    theirs = progress(other)['Quartet']
    assert (theirs['have'], theirs['need'], theirs['done']) == (2, 2, 50)   # their box: pieces 2 and 3
    assert progress(me, [uuid.uuid4()]) == {}
    assert set(progress(me, [sid])) == {'Quartet'}


def test_done_is_100_only_when_complete_and_0_only_when_empty(two, category_id, admin):
    me, _ = two
    things = [item(admin, me, category_id, f'Vol {n}') for n in range(1, 251)]
    sid = make_private(me, 'Long', [{'name': f'Vol {n}', **({'item_id': str(things[n - 1])} if n < 250 else {})}
                                    for n in range(1, 251)])
    assert progress(me)['Long']['done'] == 99                  # 249 of 250 rounds to 100, but it isn't done
    make_private(me, 'One of 250', [{'name': f'P {n}', **({'item_id': str(things[0])} if n == 1 else {})}
                                    for n in range(1, 251)])
    assert progress(me)['One of 250']['done'] == 1             # 0.4% rounds to 0, but it has begun
    with connect() as conn, as_role(conn, 'authenticated', me):
        conn.execute('insert into set_piece_items (set_id, position, item_id) values (%s, 250, %s)', (sid, things[0]))
    assert (progress(me)['Long']['have'], progress(me)['Long']['done']) == (250, 100)


# --- collection counts ----------------------------------------------------------------------------------------------

def test_collection_counts_see_my_private_sets_filled_pieces(two, category_id, admin):
    me, other = two
    t1 = item(admin, me, category_id, 'Trigun vol 1')
    with connect() as conn, as_role(conn, 'authenticated', me):
        col = conn.execute("insert into collections (name) values ('Trigun') returning id").fetchone()[0]
        conn.execute('insert into collection_items (collection_id, item_id) values (%s, %s)', (col, t1))
    make_private(me, 'Trigun manga', [{'name': 'Volume 1', 'item_id': str(t1)}, {'name': 'Volume 2'}])
    make_private(other, 'Their set', [{'name': 'X'}])
    with connect() as conn, as_role(conn, 'authenticated', me):
        got = rows(conn, 'select name, sets from collection_summaries()')
    assert got == [{'name': 'Trigun', 'sets': 1}]
