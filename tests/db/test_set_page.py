"""S15b in the database: what a set's page and the item page's In sets rely on. Deleting my set takes its pieces, fills
and tab row and keeps my things; nobody else can rename, delete or take a set off my tab; a fill can change to another of
my things but can't move to another piece or set; and the nested reads the page makes (a piece's film, its releases, the
items of those releases, their photos and collections) show only MY things, even when someone else owns the same release.
The same joins as the API's nested selects, as the authenticated role, so these are the real RLS policies and grants."""
import uuid

import psycopg
import pytest
from psycopg import errors

from conftest import as_role, connect
from test_sets import add_to_tab, catalog_set, item, made, make_private, photo, release_of, rows, work  # noqa: F401 (made is a fixture)


@pytest.fixture
def two(make_user):
    return make_user('owner'), make_user('other')


def test_deleting_my_set_takes_its_pieces_fills_and_tab_row_and_keeps_my_things(two, category_id, admin):
    me, _ = two
    thing = item(admin, me, category_id, 'Trigun vol 1')
    sid = make_private(me, 'Trigun manga', [{'name': 'Volume 1', 'item_id': str(thing)}, {'name': 'Volume 2'}])
    with connect() as conn, as_role(conn, 'authenticated', me):
        assert [r[0] for r in conn.execute('delete from sets where id = %s returning id', (sid,))] == [sid]
    for table in ('set_members', 'set_piece_items', 'user_sets'):
        assert admin.execute(f'select count(*) from {table} where set_id = %s', (sid,)).fetchone()[0] == 0
    assert admin.execute('select count(*) from items where id = %s', (thing,)).fetchone()[0] == 1


def test_nobody_else_can_rename_delete_or_take_my_set_off_my_tab(two, admin, made):
    me, other = two
    sid = make_private(me, 'Mine', [{'name': 'One'}])
    cat = catalog_set(admin, made, 'Ready-made', [work(admin, made, 'Film')])
    assert add_to_tab(me, cat) is True
    with connect() as conn, as_role(conn, 'authenticated', other):
        assert conn.execute("update sets set name = 'x' where id = any(%s) returning id", ([sid, cat],)).fetchall() == []
        assert conn.execute('delete from sets where id = any(%s) returning id', ([sid, cat],)).fetchall() == []
        assert conn.execute('delete from user_sets where set_id = any(%s) returning set_id', ([sid, cat],)).fetchall() == []
    # I can't rename or delete a catalog set either; it comes off my tab instead.
    with connect() as conn, as_role(conn, 'authenticated', me):
        assert conn.execute("update sets set name = 'x' where id = %s returning id", (cat,)).fetchall() == []
        assert conn.execute('delete from sets where id = %s returning id', (cat,)).fetchall() == []
        assert conn.execute('delete from user_sets where set_id = %s returning set_id', (cat,)).fetchall() == [(cat,)]
    assert admin.execute('select name from sets where id = any(%s) order by name', ([sid, cat],)).fetchall() == [('Mine',), ('Ready-made',)]


def test_a_fill_changes_to_another_of_my_things_but_cannot_move_or_take_a_stranger(two, category_id, admin):
    me, other = two
    a, b = item(admin, me, category_id, 'A'), item(admin, me, category_id, 'B')
    theirs = item(admin, other, category_id, 'Theirs')
    sid = make_private(me, 'Mugs', [{'name': 'Blue', 'item_id': str(a)}, {'name': 'Red'}])
    with connect() as conn, as_role(conn, 'authenticated', me):
        assert conn.execute('update set_piece_items set item_id = %s where set_id = %s and position = 1 returning item_id',
                            (b, sid)).fetchall() == [(b,)]
    with connect() as conn, pytest.raises(errors.InsufficientPrivilege):
        with as_role(conn, 'authenticated', me):   # a fill never moves to another piece: only its thing changes
            conn.execute('update set_piece_items set position = 2 where set_id = %s and position = 1', (sid,))
    with connect() as conn, pytest.raises(errors.ForeignKeyViolation):
        with as_role(conn, 'authenticated', me):
            conn.execute('update set_piece_items set item_id = %s where set_id = %s and position = 1', (theirs, sid))
    with connect() as conn, as_role(conn, 'authenticated', me):
        assert conn.execute('delete from set_piece_items where set_id = %s and position = 1 returning item_id', (sid,)).fetchall() == [(b,)]


def test_the_pages_nested_reads_show_only_my_things_even_for_a_release_someone_else_owns_too(two, category_id, admin, made):
    me, other = two
    film = work(admin, made, 'The Fellowship of the Ring')
    rel = release_of(admin, made, 'Fellowship (Blu-ray)', film)
    mine = item(admin, me, category_id, 'My disc', rel)
    theirs = item(admin, other, category_id, 'Their disc', rel)
    path = photo(admin, me, mine)
    photo(admin, other, theirs)
    sid = catalog_set(admin, made, 'Ready-made trilogy', [film])
    add_to_tab(me, sid)
    coll = admin.execute("insert into collections (owner_id, name) values (%s, 'Films') returning id", (me,)).fetchone()[0]
    admin.execute('insert into collection_items (owner_id, collection_id, item_id) values (%s, %s, %s)', (me, coll, mine))
    # set_members -> works -> release_works -> releases -> items -> photos / collection_items, as the page's select reads it
    held = """select sm.position, w.title, i.id, ph.storage_path, ci.collection_id
              from set_members sm
              join works w on w.id = sm.work_id
              join release_works rw on rw.work_id = w.id
              join releases r on r.id = rw.release_id
              join items i on i.release_id = r.id
              left join photos ph on ph.item_id = i.id
              left join collection_items ci on ci.item_id = i.id
              where sm.set_id = %s"""
    with connect() as conn, as_role(conn, 'authenticated', me):
        assert conn.execute(held, (sid,)).fetchall() == [(1, 'The Fellowship of the Ring', mine, path, coll)]
        # the item page: which sets this thing's film belongs to, and the strip's holders
        assert rows(conn, 'select * from set_progress(%s)', ([sid],))[0]['have'] == 1
    with connect() as conn, as_role(conn, 'authenticated', other):
        assert [r[2] for r in conn.execute(held, (sid,))] == [theirs]   # never mine, whatever the set
        assert conn.execute('select count(*) from collection_items').fetchone()[0] == 0
        assert conn.execute('select count(*) from set_progress(%s)', ([sid],)).fetchone()[0] == 0   # not on their tab
