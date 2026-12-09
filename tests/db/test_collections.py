"""S14a in the database: collections nest at most two deep (insert and move, a dragged subtree counted, no loops,
same owner only), the counts every level below, cover photos, and the share link's function (catalog-safe fields,
nothing without the token, nothing after it is cleared)."""
import datetime
import threading
import uuid

import psycopg
import pytest
from psycopg import errors

from conftest import as_role, connect


def make(conn, name, parent=None):
    return conn.execute('insert into collections (name, parent_id) values (%s, %s) returning id', (name, parent)).fetchone()[0]


def move(conn, collection, parent):
    """Moves go through move_collection(), which takes the owner's lock before any row (a plain update is refused)."""
    conn.execute('select move_collection(%s, %s)', (collection, parent))


def thing(conn, category_id, name, release=None):
    return conn.execute('insert into items (name, category_id, release_id, price_paid, location, notes) '
                        "values (%s, %s, %s, 12.50, 'hall closet', 'from the garage') returning id",
                        (name, category_id, release)).fetchone()[0]


def put(conn, collection, *items):
    for i in items:
        conn.execute('insert into collection_items (collection_id, item_id) values (%s, %s)', (collection, i))


def photo(conn, owner, item, position=0):
    path = f'{owner}/{uuid.uuid4()}.jpg'
    conn.execute('insert into photos (item_id, storage_path, position) values (%s, %s, %s)', (item, path, position))
    return path


def summaries(conn):
    cur = conn.execute('select * from collection_summaries()')
    cols = [d.name for d in cur.description]
    return {r[cols.index('name')]: dict(zip(cols, r)) for r in cur.fetchall()}


def refused(detail):
    """A PT422 raise from the nesting trigger, with its detail."""
    def check(exc):
        return exc.value.diag.sqlstate == 'PT422' and exc.value.diag.message_detail == detail
    return check


@pytest.fixture
def owner(make_user):
    return make_user('collector')


@pytest.fixture
def tree(owner):
    """Anime and manga > Manga > Trigun, plus Shelf at the top."""
    with connect() as conn, as_role(conn, 'authenticated', owner):
        top = make(conn, 'Anime and manga')
        mid = make(conn, 'Manga', top)
        low = make(conn, 'Trigun', mid)
        shelf = make(conn, 'Shelf')
    return {'top': top, 'mid': mid, 'low': low, 'shelf': shelf}


# --- depth --------------------------------------------------------------------------------------------------------

def test_depth_zero_to_two_is_allowed(owner, tree):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        rows = summaries(conn)
    assert [rows[n]['depth'] for n in ('Anime and manga', 'Manga', 'Trigun', 'Shelf')] == [0, 1, 2, 0]
    assert rows['Manga']['parent_id'] == tree['top']


def test_a_third_level_is_refused_on_insert(owner, tree):
    with connect() as conn:
        with pytest.raises(psycopg.Error) as exc:
            with as_role(conn, 'authenticated', owner):
                make(conn, 'Volume 1', tree['low'])
    assert refused('too_deep')(exc)
    assert 'two deep' in exc.value.diag.message_primary


def test_a_third_level_is_refused_on_move(owner, tree):
    with connect() as conn:
        with pytest.raises(psycopg.Error) as exc:
            with as_role(conn, 'authenticated', owner):
                move(conn, tree['shelf'], tree['low'])
    assert refused('too_deep')(exc)


def test_a_move_that_drags_its_subtree_too_deep_is_refused(owner, tree):
    """Manga has Trigun inside; Manga under Shelf is fine (depth 1, Trigun 2), but Anime and manga under Shelf would put
    Trigun at depth 3."""
    with connect() as conn:
        with pytest.raises(psycopg.Error) as exc:
            with as_role(conn, 'authenticated', owner):
                move(conn, tree['top'], tree['shelf'])
        assert refused('too_deep')(exc)
        assert 'inside it' in exc.value.diag.message_primary
        with as_role(conn, 'authenticated', owner):
            move(conn, tree['mid'], tree['shelf'])
            rows = summaries(conn)
    assert (rows['Manga']['depth'], rows['Trigun']['depth']) == (1, 2)


def test_a_loop_is_refused(owner, tree):
    with connect() as conn:
        for target in (tree['low'], tree['mid']):
            with pytest.raises(psycopg.Error) as exc:
                with as_role(conn, 'authenticated', owner):
                    move(conn, tree['top'], target)
            assert refused('loop')(exc)
        with pytest.raises(psycopg.Error) as exc:   # inside itself: the trigger says so before the check constraint
            with as_role(conn, 'authenticated', owner):
                move(conn, tree['shelf'], tree['shelf'])
        assert refused('loop')(exc)


def test_another_owners_parent_is_refused(owner, make_user, tree):
    other = make_user('other')
    with connect() as conn:
        with pytest.raises(errors.ForeignKeyViolation):
            with as_role(conn, 'authenticated', other):
                make(conn, 'Sneaky', tree['shelf'])
        with as_role(conn, 'authenticated', other):
            mine = make(conn, 'Mine')
        with pytest.raises(errors.ForeignKeyViolation):
            with as_role(conn, 'authenticated', other):
                move(conn, mine, tree['shelf'])
        with pytest.raises(psycopg.Error) as exc:   # and they can't see or move the owner's
            with as_role(conn, 'authenticated', other):
                move(conn, tree['mid'], None)
        assert exc.value.diag.sqlstate == 'PT404'


def test_two_moves_at_once_cant_make_depth_three(owner, make_user):
    """A under B and C under A, at the same time: each alone is fine, together they would make depth 3. The per-owner
    lock makes the second wait and then see the first."""
    with connect() as conn, as_role(conn, 'authenticated', owner):
        b_parent = make(conn, 'Top')
        b = make(conn, 'B', b_parent)        # depth 1
        a = make(conn, 'A')                  # depth 0, will go under B (depth 2)
        c = make(conn, 'C')                  # will go under A
    first, second = connect(), connect()
    errors_seen = []
    try:
        with first.transaction():
            first.execute('set local role authenticated')
            first.execute("select set_config('request.jwt.claims', %s, true)", (f'{{"role":"authenticated","sub":"{owner}"}}',))
            move(first, a, b)

            def other():
                try:
                    with second.transaction():
                        second.execute('set local role authenticated')
                        second.execute("select set_config('request.jwt.claims', %s, true)", (f'{{"role":"authenticated","sub":"{owner}"}}',))
                        move(second, c, a)
                except psycopg.Error as e:
                    errors_seen.append(e)
            t = threading.Thread(target=other)
            t.start()
            t.join(0.5)
            assert t.is_alive(), 'the second move should wait for the first one'
        t.join(5)
    finally:
        first.close()
        second.close()
    assert len(errors_seen) == 1 and errors_seen[0].diag.message_detail == 'too_deep'


# --- counts ---------------------------------------------------------------------------------------------------------

@pytest.fixture
def stocked(owner, tree, category_id, admin):
    """Things at every level, one in two places, and two of them pieces of shared sets, both on the owner's Sets tab
    (only sets on my tab count, CK1)."""
    works = [admin.execute("insert into works (title, kind) values (%s, 'book') returning id", (t,)).fetchone()[0]
             for t in ('Trigun 1', 'Trigun 2', 'Akira 1')]
    rel = [admin.execute('insert into releases (title) values (%s) returning id', (t,)).fetchone()[0]
           for t in ('Trigun 1 (paperback)', 'Trigun 2 (paperback)', 'Akira 1 (hardcover)')]
    for r, w in zip(rel, works):
        admin.execute('insert into release_works (release_id, work_id, position) values (%s, %s, 1)', (r, w))
    trigun_set = admin.execute("insert into sets (name) values ('Trigun') returning id").fetchone()[0]
    akira_set = admin.execute("insert into sets (name) values ('Akira') returning id").fetchone()[0]
    admin.execute('insert into set_members (set_id, work_id, position) values (%s, %s, 1), (%s, %s, 2), (%s, %s, 1)',
                  (trigun_set, works[0], trigun_set, works[1], akira_set, works[2]))
    admin.execute('insert into user_sets (owner_id, set_id) values (%s, %s), (%s, %s)', (owner, trigun_set, owner, akira_set))
    with connect() as conn, as_role(conn, 'authenticated', owner):
        t1 = thing(conn, category_id, 'Trigun vol 1', rel[0])
        t2 = thing(conn, category_id, 'Trigun vol 2', rel[1])
        ak = thing(conn, category_id, 'Akira vol 1', rel[2])
        poster = thing(conn, category_id, 'Poster')
        put(conn, tree['low'], t1, t2)
        put(conn, tree['mid'], ak, t1)          # t1 twice in the subtree: counted once
        put(conn, tree['top'], poster)
    yield {'t1': t1, 't2': t2, 'ak': ak, 'poster': poster, 'trigun_set': trigun_set, 'akira_set': akira_set}
    admin.execute('delete from items where id = any(%s)', ([t1, t2, ak, poster],))
    admin.execute('delete from sets where id = any(%s)', ([trigun_set, akira_set],))
    admin.execute('delete from releases where id = any(%s)', (rel,))
    admin.execute('delete from works where id = any(%s)', (works,))


def test_counts_cover_every_level_below(owner, tree, stocked):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        rows = summaries(conn)
    pick = lambda n: (rows[n]['subcollections'], rows[n]['things'], rows[n]['sets'], rows[n]['own_things'])  # noqa: E731
    assert pick('Anime and manga') == (2, 4, 2, 1)
    assert pick('Manga') == (1, 3, 2, 2)
    assert pick('Trigun') == (0, 2, 1, 2)
    assert pick('Shelf') == (0, 0, 0, 0)


def test_only_sets_on_my_tab_count(owner, tree, stocked, admin):
    """A thing in a catalog set that isn't on my tab adds nothing to its collection's Sets count; adding the set to my
    tab does (Ethan, 2026-12-04: only sets on my Sets tab count, everywhere)."""
    admin.execute('delete from user_sets where owner_id = %s and set_id = %s', (owner, stocked['akira_set']))
    with connect() as conn, as_role(conn, 'authenticated', owner):
        rows = summaries(conn)
        assert [rows[n]['sets'] for n in ('Anime and manga', 'Manga', 'Trigun')] == [1, 1, 1]
        conn.execute('select add_to_my_sets(%s)', (stocked['akira_set'],))
        rows = summaries(conn)
    assert [rows[n]['sets'] for n in ('Anime and manga', 'Manga', 'Trigun')] == [2, 2, 1]


def test_counts_are_mine_only(owner, make_user, tree, stocked):
    other = make_user('other')
    with connect() as conn, as_role(conn, 'authenticated', other):
        assert summaries(conn) == {}
    with connect() as conn:  # anon may not call it at all
        with pytest.raises(errors.InsufficientPrivilege):
            with as_role(conn, 'anon'):
                conn.execute('select * from collection_summaries()')


def test_mosaic_takes_covers_first_then_the_newest_with_photos(owner, tree, stocked, admin):
    s = stocked
    # The fixture put everything in at once (one transaction, one now()): spread them out, the poster newest.
    for age, item in enumerate((s['poster'], s['ak'], s['t2'], s['t1'])):
        admin.execute("update collection_items set added_at = now() - make_interval(mins => %s) where item_id = %s", (age, item))
    with connect() as conn, as_role(conn, 'authenticated', owner):
        p_t2 = photo(conn, owner, s['t2'])
        photo(conn, owner, s['t2'], 1)          # not the main one
        p_ak = photo(conn, owner, s['ak'])
        p_poster = photo(conn, owner, s['poster'])
        rows = summaries(conn)
        # The four newest, things with a photo before things without (t1 has none).
        assert rows['Anime and manga']['mosaic_paths'] == [p_poster, p_ak, p_t2, None]
        assert rows['Anime and manga']['mosaic_item_ids'][3] == s['t1']
        assert rows['Trigun']['mosaic_item_ids'] == [s['t2'], s['t1']]
        assert rows['Trigun']['mosaic_paths'] == [p_t2, None]
        conn.execute('select set_collection_covers(%s, %s)', (tree['low'], [s['t1']]))
        # A cover from two levels down, on the top collection: chosen first, then the newest.
        conn.execute('select set_collection_covers(%s, %s)', (tree['top'], [s['t2'], s['t1']]))
        rows = summaries(conn)
    assert rows['Trigun']['mosaic_item_ids'] == [s['t1'], s['t2']]
    assert rows['Trigun']['mosaic_names'] == ['Trigun vol 1', 'Trigun vol 2']
    assert rows['Anime and manga']['mosaic_item_ids'] == [s['t2'], s['t1'], s['poster'], s['ak']]


# --- covers --------------------------------------------------------------------------------------------------------

def covers(admin, collection):
    return admin.execute('select item_id, rank from collection_covers where collection_id = %s order by rank',
                         (collection,)).fetchall()


def test_covers_come_from_anywhere_inside_up_to_four(owner, tree, stocked, admin):
    """A cover thing may be in the collection or any collection below it (CK1), up to four, each once, in order; a new
    choice replaces the old; an empty one goes back to the newest."""
    s = stocked
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            # Anime and manga holds the poster itself, Akira in Manga, the Trigun volumes two levels down.
            conn.execute('select set_collection_covers(%s, %s)', (tree['top'], [s['t2'], s['ak'], s['poster'], s['t1']]))
        assert covers(admin, tree['top']) == [(s['t2'], 1), (s['ak'], 2), (s['poster'], 3), (s['t1'], 4)]
        with as_role(conn, 'authenticated', owner):
            conn.execute('select set_collection_covers(%s, %s)', (tree['top'], [s['t1']]))   # replaces, no clash
        assert covers(admin, tree['top']) == [(s['t1'], 1)]
        for coll, ids, detail in ((tree['mid'], [s['poster']], 'not_inside'),   # the poster is above Manga, not in it
                                  (tree['low'], [s['ak']], 'not_inside'),       # Akira is beside Trigun, not in it
                                  (tree['shelf'], [s['t1']], 'not_inside'),
                                  (tree['top'], [s['ak'], s['ak']], 'repeated'),
                                  (tree['top'], [s['ak'], s['t1'], s['t2'], s['poster'], s['ak']], 'too_many')):
            with pytest.raises(psycopg.Error) as exc:
                with as_role(conn, 'authenticated', owner):
                    conn.execute('select set_collection_covers(%s, %s)', (coll, ids))
            assert exc.value.diag.sqlstate == 'PT422' and exc.value.diag.message_detail == detail
        assert covers(admin, tree['top']) == [(s['t1'], 1)]   # a refusal changes nothing
        with as_role(conn, 'authenticated', owner):
            conn.execute("select set_collection_covers(%s, '{}')", (tree['top'],))
        assert covers(admin, tree['top']) == []


def test_covers_are_written_only_through_the_function_and_only_by_the_owner(owner, make_user, tree, stocked, admin):
    s = stocked
    other = make_user('other')
    with connect() as conn:
        for sql, args in (('insert into collection_covers (collection_id, item_id, rank) values (%s, %s, 1)', (tree['top'], s['t1'])),
                          ('delete from collection_covers', ())):
            with pytest.raises(errors.InsufficientPrivilege):
                with as_role(conn, 'authenticated', owner):
                    conn.execute(sql, args)
        with pytest.raises(psycopg.Error) as exc:   # another owner's collection is "not there"
            with as_role(conn, 'authenticated', other):
                conn.execute('select set_collection_covers(%s, %s)', (tree['top'], [s['t1']]))
        assert exc.value.diag.sqlstate == 'PT404'
        with as_role(conn, 'authenticated', owner):
            conn.execute('select set_collection_covers(%s, %s)', (tree['top'], [s['t1']]))
        with as_role(conn, 'authenticated', other):   # and can't read mine
            assert conn.execute('select count(*) from collection_covers').fetchone()[0] == 0
        with pytest.raises(errors.InsufficientPrivilege):
            with as_role(conn, 'anon'):
                conn.execute('select * from collection_covers')


def test_a_cover_that_leaves_the_collection_stops_showing(owner, tree, stocked):
    """A cover thing taken out of the collection (or out of the one below it that held it) no longer shows on the tile,
    and the tile takes the newest instead."""
    s = stocked
    with connect() as conn, as_role(conn, 'authenticated', owner):
        conn.execute('select set_collection_covers(%s, %s)', (tree['top'], [s['t2']]))
        assert summaries(conn)['Anime and manga']['mosaic_item_ids'][0] == s['t2']
        conn.execute('select remove_collection_items(%s, %s)', (tree['low'], [s['t2']]))
        rows = summaries(conn)
    assert s['t2'] not in rows['Anime and manga']['mosaic_item_ids']


def test_a_cover_taken_out_and_put_back_below_is_not_a_cover_again(owner, tree, stocked, admin):
    """CK1 review 2: a cover thing taken out (the chip's ×) loses its cover row, so putting it back in a collection below
    doesn't make it the cover again unchosen; a thing still inside another way keeps its cover."""
    s = stocked
    with connect() as conn, as_role(conn, 'authenticated', owner):
        photo(conn, owner, s['ak'])                                   # photos first: Akira leads once no cover is chosen
        conn.execute('select set_collection_covers(%s, %s)', (tree['top'], [s['t2']]))
        conn.execute('select set_collection_covers(%s, %s)', (tree['mid'], [s['t1']]))
        conn.execute('select remove_collection_items(%s, %s)', (tree['low'], [s['t2'], s['t1']]))
        assert covers(conn, tree['top']) == []
        assert covers(conn, tree['mid']) == [(s['t1'], 1)]            # t1 is still in Manga itself
        conn.execute('select add_collection_items(%s, %s)', (tree['mid'], [s['t2']]))
        first = summaries(conn)['Anime and manga']['mosaic_item_ids'][0]
    assert covers(admin, tree['top']) == []
    assert first != s['t2'] and first == s['ak']


def test_a_cover_goes_when_its_collection_below_moves_out_or_is_deleted(owner, tree, stocked, admin):
    """CK1 review 2: moving the collection that held a cover thing out of the tree, or deleting it, or a direct delete
    under RLS, takes that cover off the collections above; covers still inside stay."""
    s = stocked
    with connect() as conn, as_role(conn, 'authenticated', owner):
        conn.execute('select set_collection_covers(%s, %s)', (tree['top'], [s['t2'], s['ak']]))
        move(conn, tree['low'], tree['shelf'])                        # Trigun (with t2) leaves Anime and manga
        assert covers(conn, tree['top']) == [(s['ak'], 2)]
        move(conn, tree['low'], tree['mid'])                          # back: t2 isn't a cover again
        assert covers(conn, tree['top']) == [(s['ak'], 2)]
        conn.execute('select set_collection_covers(%s, %s)', (tree['top'], [s['t2'], s['ak']]))
        conn.execute('select delete_collection(%s)', (tree['low'],))
        assert covers(conn, tree['top']) == [(s['ak'], 2)]
        conn.execute('delete from collection_items where collection_id = %s and item_id = %s', (tree['mid'], s['ak']))
    assert covers(admin, tree['top']) == []


def test_old_cover_ranks_moved_to_their_own_table(admin):
    """cover_rank is gone from collection_items (its covers were copied to collection_covers by the migration)."""
    cols = {r[0] for r in admin.execute("select column_name from information_schema.columns "
                                        "where table_schema = 'public' and table_name = 'collection_items'")}
    assert 'cover_rank' not in cols


def test_collection_inside_lists_every_thing_below_with_where_it_is(owner, make_user, tree, stocked):
    s = stocked
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            conn.execute('select set_collection_covers(%s, %s)', (tree['top'], [s['ak']]))
            rows = conn.execute('select item_id, collection_id, cover_rank from collection_inside(%s)', (tree['top'],)).fetchall()
        assert sorted((str(i), str(c), r) for i, c, r in rows) == sorted([
            (str(s['poster']), str(tree['top']), None), (str(s['ak']), str(tree['mid']), 1),
            (str(s['t1']), str(tree['mid']), None), (str(s['t1']), str(tree['low']), None),
            (str(s['t2']), str(tree['low']), None)])
        with as_role(conn, 'authenticated', make_user('other')):
            assert conn.execute('select count(*) from collection_inside(%s)', (tree['top'],)).fetchone()[0] == 0


# --- create, add, delete -------------------------------------------------------------------------------------------

def test_create_with_things_is_one_step_and_refuses_others_things(owner, make_user, tree, stocked, category_id):
    other = make_user('other')
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            new = conn.execute('select create_collection(%s, %s, %s)',
                               ('Volumes', tree['top'], [stocked['t1'], stocked['t2'], stocked['t1']])).fetchone()[0]
            assert conn.execute('select count(*) from collection_items where collection_id = %s', (new,)).fetchone()[0] == 2
            assert conn.execute('select add_collection_items(%s, %s)', (new, [stocked['t1'], stocked['ak']])).fetchone()[0] == 1
        with pytest.raises(errors.ForeignKeyViolation):
            with as_role(conn, 'authenticated', other):
                conn.execute('select create_collection(%s, null, %s)', ('Theirs', [stocked['t1']]))
        with as_role(conn, 'authenticated', other):  # nothing half-made
            assert conn.execute('select count(*) from collections').fetchone()[0] == 0
        with pytest.raises(psycopg.Error) as exc:
            with as_role(conn, 'authenticated', other):
                conn.execute('select add_collection_items(%s, %s)', (tree['top'], [stocked['t1']]))
        assert exc.value.diag.sqlstate == 'PT404'


def test_delete_takes_the_collections_inside_and_keeps_the_things(owner, tree, stocked):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        conn.execute('select delete_collection(%s)', (tree['mid'],))
        left = {r[0] for r in conn.execute('select name from collections')}
        assert left == {'Anime and manga', 'Shelf'}
        assert conn.execute('select count(*) from items where id = any(%s)', (list(stocked.values()),)).fetchone()[0] == 4


def test_recently_changed_moves_up_the_tree(owner, tree, stocked, admin):
    with admin.transaction():   # past the touch trigger, to start from yesterday
        admin.execute('set local session_replication_role = replica')
        admin.execute("update collections set updated_at = now() - interval '1 day' where id = any(%s)", (list(tree.values()),))
    with connect() as conn, as_role(conn, 'authenticated', owner):
        put(conn, tree['low'], stocked['poster'])
    rows = dict(admin.execute("select name, updated_at > now() - interval '1 hour' from collections where id = any(%s)",
                              (list(tree.values()),)).fetchall())
    assert rows == {'Anime and manga': True, 'Manga': True, 'Trigun': True, 'Shelf': False}


def backdate(admin, tree):
    with admin.transaction():   # past the touch trigger, to start from yesterday
        admin.execute('set local session_replication_role = replica')
        admin.execute("update collections set updated_at = now() - interval '1 day' where id = any(%s)", (list(tree.values()),))


def fresh(admin, ids):
    return dict(admin.execute("select name, updated_at > now() - interval '1 hour' from collections where id = any(%s)",
                              (list(ids),)).fetchall())


def test_deleting_one_inside_changes_the_ones_above(owner, tree, admin):
    """Review fix 6: deleting Trigun changes Manga and Anime and manga, as making it did."""
    backdate(admin, tree)
    with connect() as conn, as_role(conn, 'authenticated', owner):
        conn.execute('select delete_collection(%s)', (tree['low'],))
    assert fresh(admin, tree.values()) == {'Anime and manga': True, 'Manga': True, 'Shelf': False}


def test_a_moved_out_or_deleted_collection_is_refused_plainly(owner, make_user, tree):
    other = make_user('other')
    with connect() as conn:
        for sql, args in (('select delete_collection(%s)', (tree['mid'],)),
                          ('select remove_collection_items(%s, %s)', (tree['mid'], []))):
            with pytest.raises(psycopg.Error) as exc:
                with as_role(conn, 'authenticated', other):
                    conn.execute(sql, args)
            assert exc.value.diag.sqlstate == 'PT404'


def test_a_plain_update_of_parent_id_is_refused(owner, tree):
    """Review fix 3: a move goes through move_collection(), which takes the owner's lock before any row; renaming and
    stopping sharing still work directly."""
    with connect() as conn:
        with pytest.raises(errors.InsufficientPrivilege):
            with as_role(conn, 'authenticated', owner):
                conn.execute('update collections set parent_id = %s where id = %s', (tree['shelf'], tree['mid']))
        with as_role(conn, 'authenticated', owner):
            conn.execute("update collections set name = 'Comics', share_token = null where id = %s", (tree['mid'],))
            assert conn.execute('select name from collections where id = %s', (tree['mid'],)).fetchone()[0] == 'Comics'


def test_a_move_and_a_collection_made_inside_at_once_dont_deadlock(owner):
    """Review fix 3, the reviewer's case: one transaction holds the owner's lock and makes a collection inside P (its
    touch updates P's row) while another moves P under Q. Before, the move took P's row lock and then waited for the
    owner's lock: a deadlock (40P01). Now the move waits for the owner's lock before touching P, and they run one after
    the other."""
    with connect() as conn, as_role(conn, 'authenticated', owner):
        p = make(conn, 'P')
        q = make(conn, 'Q')
    claims = f'{{"role":"authenticated","sub":"{owner}"}}'
    making, moving = connect(), connect()
    seen = {}
    try:
        with making.transaction():
            making.execute('set local role authenticated')
            making.execute("select set_config('request.jwt.claims', %s, true)", (claims,))
            making.execute("select pg_advisory_xact_lock(hashtextextended('provenance.collections.' || %s, 0))", (str(owner),))

            def mover():
                try:
                    with moving.transaction():
                        moving.execute('set local role authenticated')
                        moving.execute("select set_config('request.jwt.claims', %s, true)", (claims,))
                        move(moving, p, q)
                    seen['move'] = 'ok'
                except psycopg.Error as e:
                    seen['move'] = e.diag.sqlstate
            t = threading.Thread(target=mover)
            t.start()
            t.join(0.7)
            assert t.is_alive(), 'the move should wait for the owner\'s lock'
            making.execute("select create_collection('Child', %s)", (p,))
        t.join(10)
        assert not t.is_alive()
    finally:
        making.close()
        moving.close()
    assert seen == {'move': 'ok'}
    with connect() as conn, as_role(conn, 'authenticated', owner):
        rows = summaries(conn)
    assert (rows['P']['parent_id'], rows['P']['depth'], rows['Child']['depth']) == (q, 1, 2)


def test_collection_things_gives_each_things_main_photo_in_one_call(owner, tree, category_id, admin):
    """Review fix 1: a collection with 300 things opens in one call (no ids in a URL), each with its first photo."""
    with connect() as conn, as_role(conn, 'authenticated', owner):
        ids = [r[0] for r in conn.execute(
            'insert into items (name, category_id) select %s || g, %s from generate_series(1, 300) g returning id',
            ('Card ', category_id)).fetchall()]
        conn.execute('select add_collection_items(%s, %s)', (tree['low'], ids))
        second = photo(conn, owner, ids[0], position=1)
        first = photo(conn, owner, ids[0], position=0)
        rows = conn.execute('select item_id, storage_path from collection_things(%s)', (tree['low'],)).fetchall()
        assert conn.execute('select count(*) from collection_things(%s)', (tree['mid'],)).fetchone()[0] == 0
    try:
        assert len(rows) == 300 and dict(rows)[ids[0]] == first and second not in dict(rows).values()
    finally:
        admin.execute('delete from items where id = any(%s)', (ids,))


def test_remove_takes_things_out_and_keeps_them(owner, tree, stocked):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        n = conn.execute('select remove_collection_items(%s, %s)', (tree['low'], [stocked['t1'], stocked['poster']])).fetchone()[0]
        assert n == 1
        assert conn.execute('select count(*) from items where id = %s', (stocked['t1'],)).fetchone()[0] == 1


def test_remove_from_one_collection_leaves_the_others_and_refuses_another_owner(owner, make_user, tree, stocked):
    """The item page's "Remove from this collection" (CK1): t1 is in Trigun and in Manga; out of Trigun, still in Manga.
    Another owner's call is refused as "not there" and takes nothing out."""
    t1 = stocked['t1']
    with connect() as conn:
        with pytest.raises(psycopg.Error) as exc:
            with as_role(conn, 'authenticated', make_user('other')):
                conn.execute('select remove_collection_items(%s, %s)', (tree['low'], [t1]))
        assert exc.value.diag.sqlstate == 'PT404'
        with as_role(conn, 'authenticated', owner):
            assert conn.execute('select remove_collection_items(%s, %s)', (tree['low'], [t1])).fetchone()[0] == 1
            left = {r[0] for r in conn.execute('select collection_id from collection_items where item_id = %s', (t1,))}
    assert left == {tree['mid']}


# --- sharing --------------------------------------------------------------------------------------------------------

SAFE = ['collection_id', 'collection_name', 'parent_id', 'depth', 'has_cover', 'sets', 'mosaic_item_ids',
        'item_id', 'item_name', 'category', 'release_title', 'edition', 'format', 'condition_grade', 'sealed', 'newest_rank']


def shared(conn, token, collection=None):
    cur = conn.execute('select * from shared_collection_tree(%s, %s)', (token, collection))
    cols = [d.name for d in cur.description]
    return cols, [dict(zip(cols, r)) for r in cur.fetchall()]


def test_share_function_gives_catalog_facts_for_the_tree_and_nothing_else(owner, tree, stocked):
    """CK3: the tree under the shared collection, each collection's own things, these columns and nothing else."""
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            token = conn.execute('select share_collection(%s)', (tree['mid'],)).fetchone()[0]
            assert conn.execute('select share_collection(%s)', (tree['mid'],)).fetchone()[0] == token  # kept
        with as_role(conn, 'anon'):
            cols, rows = shared(conn, token)
    assert cols == SAFE
    assert not {'price_paid', 'location', 'notes', 'giver_id', 'occasion_id', 'created_by', 'owner_id', 'cover_path',
                'storage_path', 'acquired_at'} & set(cols)
    assert len(token) == 24
    # Manga first (depth 0, no parent shown), then Trigun inside it; Anime and manga above it is not in the link.
    assert [(r['collection_name'], r['depth']) for r in rows][:1] == [('Manga', 0)]
    assert rows[0]['parent_id'] is None
    assert {r['collection_name'] for r in rows} == {'Manga', 'Trigun'}
    own = {(r['collection_name'], r['item_name']) for r in rows}
    assert own == {('Manga', 'Akira vol 1'), ('Manga', 'Trigun vol 1'), ('Trigun', 'Trigun vol 1'), ('Trigun', 'Trigun vol 2')}
    assert {r['release_title'] for r in rows} >= {'Trigun 1 (paperback)'}
    # No time at all (review 1): only an order, one rank per thing over the whole tree, 1 the newest.
    ranks = {r['item_name']: r['newest_rank'] for r in rows}
    assert sorted(ranks.values()) == [1, 2, 3]
    assert len({(r['item_id'], r['newest_rank']) for r in rows}) == 3   # Trigun vol 1, in two places, has one rank
    # Per collection, counted from it and below: the Sets on the owner's tab (Trigun and Akira), and the mosaic's things.
    by = {r['collection_name']: r for r in rows}
    assert (by['Manga']['sets'], by['Trigun']['sets']) == (2, 1)
    assert set(by['Manga']['mosaic_item_ids']) == {stocked['t1'], stocked['t2'], stocked['ak']}
    assert set(by['Trigun']['mosaic_item_ids']) == {stocked['t1'], stocked['t2']}
    assert by['Manga']['has_cover'] is False


def test_the_share_function_returns_no_time_or_date_column(owner, tree, stocked, admin):
    """Review 1: when a thing went into a collection is not a catalog fact; nothing of a date or time type goes to anon."""
    # The fixture puts everything in in one transaction (one time): give each a different day, Poster the latest.
    for days, key in ((1, 'ak'), (2, 't2'), (3, 't1'), (4, 'poster')):
        admin.execute("update collection_items set added_at = '2026-12-01'::timestamptz + %s * interval '1 day' "
                      'where item_id = %s', (days, stocked[key]))
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            token = conn.execute('select share_collection(%s)', (tree['top'],)).fetchone()[0]
        types = conn.execute(
            "select format_type(t, null) from pg_proc p, unnest(p.proallargtypes) with ordinality a(t, n) "
            "join unnest(p.proargmodes) with ordinality m(mode, n2) on m.n2 = a.n "
            "where p.proname = 'shared_collection_tree' and m.mode = 't'").fetchall()
        with as_role(conn, 'anon'):
            cur = conn.execute('select * from shared_collection_tree(%s)', (token,))
            rows = cur.fetchall()
    kinds = {t[0] for t in types}
    assert kinds and not {k for k in kinds if 'time' in k or k == 'date'}, kinds
    assert not any(isinstance(v, (datetime.date, datetime.datetime)) for r in rows for v in r)
    # One rank per thing over the whole tree, 1 the newest; Trigun vol 1, in two collections, has one rank.
    with connect() as conn, as_role(conn, 'anon'):
        named = set(conn.execute('select item_name, newest_rank from shared_collection_tree(%s) where item_id is not null',
                                 (token,)).fetchall())
    assert named == {('Poster', 1), ('Trigun vol 1', 2), ('Trigun vol 2', 3), ('Akira vol 1', 4)}


def test_a_collection_inside_the_link_opens_and_one_outside_it_doesnt(owner, tree, stocked, make_user):
    """/s/<token>/<id>: an id in the token's tree gives the same tree; the collection above it, another of the owner's,
    another owner's and a made-up one give nothing, the same as a wrong token."""
    other = make_user('other')
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            token = conn.execute('select share_collection(%s)', (tree['mid'],)).fetchone()[0]
        with as_role(conn, 'authenticated', other):
            theirs = make(conn, 'Theirs')
        with as_role(conn, 'anon'):
            _, whole = shared(conn, token)
            _, inside = shared(conn, token, tree['low'])
            _, itself = shared(conn, token, tree['mid'])
            for outside in (tree['top'], tree['shelf'], theirs, uuid.uuid4()):
                assert shared(conn, token, outside)[1] == [], outside
            assert shared(conn, 'x' * 24, tree['low'])[1] == []
    assert inside == whole == itself and whole


def test_anon_sees_nothing_without_the_token_or_after_it_is_cleared(owner, tree, stocked):
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            token = conn.execute('select share_collection(%s)', (tree['low'],)).fetchone()[0]
        with as_role(conn, 'anon'):
            for wrong in (None, '', 'short', 'x' * 24, token[:-1] + ('A' if token[-1] != 'A' else 'B')):
                assert conn.execute('select count(*) from shared_collection_tree(%s)', (wrong,)).fetchone()[0] == 0
                assert conn.execute('select count(*) from shared_collection_tree(%s, %s)', (wrong, tree['low'])).fetchone()[0] == 0
            assert conn.execute('select count(*) from shared_collection_tree(%s)', (token,)).fetchone()[0] == 2
        with pytest.raises(errors.InsufficientPrivilege):
            with as_role(conn, 'anon'):
                conn.execute('select * from collections')
        with pytest.raises(errors.UndefinedFunction):   # the old function is gone
            with as_role(conn, 'anon'):
                conn.execute('select * from get_shared_collection(%s)', (token,))
        with as_role(conn, 'authenticated', owner):
            conn.execute('update collections set share_token = null where id = %s', (tree['low'],))
        with as_role(conn, 'anon'):
            assert conn.execute('select count(*) from shared_collection_tree(%s)', (token,)).fetchone()[0] == 0


def test_an_empty_shared_collection_still_opens(owner, tree):
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            token = conn.execute('select share_collection(%s)', (tree['shelf'],)).fetchone()[0]
        with as_role(conn, 'anon'):
            rows = conn.execute('select collection_name, item_id, sets, mosaic_item_ids from shared_collection_tree(%s)',
                                (token,)).fetchall()
    assert rows == [('Shelf', None, 0, [])]


def test_photo_paths_only_for_the_service_role_and_only_for_shared_things(owner, tree, stocked):
    s = stocked
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            main = photo(conn, owner, s['t2'])
            photo(conn, owner, s['t2'], 1)
            photo(conn, owner, s['poster'])             # in Anime and manga, not in the shared Trigun
            token = conn.execute('select share_collection(%s)', (tree['low'],)).fetchone()[0]
        for role in ('anon', 'authenticated'):
            for fn in ('shared_collection_photos', 'shared_collection_covers'):
                with pytest.raises(errors.InsufficientPrivilege):
                    with as_role(conn, role, owner if role == 'authenticated' else None):
                        conn.execute(f'select * from {fn}(%s)', (token,))
        with as_role(conn, 'service_role'):
            rows = conn.execute('select item_id, storage_path from shared_collection_photos(%s)', (token,)).fetchall()
            assert conn.execute('select count(*) from shared_collection_photos(%s)', ('x' * 24,)).fetchone()[0] == 0
    assert rows == [(s['t2'], main)]


# --- an uploaded cover (CK3) ------------------------------------------------------------------------------------------

def cover_file(owner):
    return f'{owner}/covers/{uuid.uuid4()}.jpg'


def test_an_uploaded_cover_is_set_and_cleared_only_through_its_function_and_only_in_my_folder(owner, tree, make_user):
    other = make_user('other')
    first, second = cover_file(owner), cover_file(owner)
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            before = conn.execute('select updated_at from collections where id = %s', (tree['mid'],)).fetchone()[0]
            assert conn.execute('select set_collection_cover_photo(%s, %s)', (tree['mid'], first)).fetchone()[0] is None
            assert conn.execute('select set_collection_cover_photo(%s, %s)', (tree['mid'], second)).fetchone()[0] == first
            rows = summaries(conn)
            after = conn.execute('select updated_at from collections where id = %s', (tree['mid'],)).fetchone()[0]
        assert rows['Manga']['cover_path'] == second and rows['Trigun']['cover_path'] is None
        assert after == before                          # a cover isn't a change for "recently changed"
        # Not a path in my own covers folder: an item photo's shape, another owner's folder, a path that climbs out.
        for bad in (f'{owner}/{uuid.uuid4()}.jpg', cover_file(other), f'{owner}/covers/../x.jpg', 'covers/x.jpg'):
            with pytest.raises(psycopg.Error) as exc:
                with as_role(conn, 'authenticated', owner):
                    conn.execute('select set_collection_cover_photo(%s, %s)', (tree['low'], bad))
            assert exc.value.diag.sqlstate == 'PT422' and exc.value.diag.message_detail == 'cover_path'
        # Not directly, and not someone else's collection.
        with pytest.raises(errors.InsufficientPrivilege):
            with as_role(conn, 'authenticated', owner):
                conn.execute('update collections set cover_path = %s where id = %s', (cover_file(owner), tree['low']))
        with pytest.raises(psycopg.Error) as exc:
            with as_role(conn, 'authenticated', other):
                conn.execute('select set_collection_cover_photo(%s, %s)', (tree['mid'], cover_file(other)))
        assert exc.value.diag.sqlstate == 'PT404'
        with pytest.raises(errors.InsufficientPrivilege):
            with as_role(conn, 'anon'):
                conn.execute('select set_collection_cover_photo(%s, null)', (tree['mid'],))
        # Cleared: the old path comes back for the backend to delete, and the chosen things show again.
        with as_role(conn, 'authenticated', owner):
            assert conn.execute('select set_collection_cover_photo(%s, null)', (tree['mid'],)).fetchone()[0] == second
            assert summaries(conn)['Manga']['cover_path'] is None


def test_delete_returns_the_covers_of_exactly_what_it_deletes(owner, tree, make_user):
    """Review 2: read under the owner's lock with the delete, so a collection moved out first keeps its cover."""
    other = make_user('other')
    paths = {k: cover_file(owner) for k in ('top', 'mid', 'low', 'shelf')}
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            for k, p in paths.items():
                conn.execute('select set_collection_cover_photo(%s, %s)', (tree[k], p))
            move(conn, tree['low'], tree['shelf'])                       # Trigun leaves the subtree
            gone = conn.execute('select delete_collection(%s)', (tree['top'],)).fetchone()[0]
            left = {r[0] for r in conn.execute('select cover_path from collections where cover_path is not null')}
        assert sorted(gone) == sorted([paths['top'], paths['mid']])
        assert left == {paths['low'], paths['shelf']}
        with as_role(conn, 'authenticated', owner):
            mine = make(conn, 'Bare')
            assert conn.execute('select delete_collection(%s)', (mine,)).fetchone()[0] == []
        with pytest.raises(psycopg.Error) as exc:                         # not mine: nothing deleted, nothing returned
            with as_role(conn, 'authenticated', other):
                conn.execute('select delete_collection(%s)', (tree['shelf'],))
        assert exc.value.diag.sqlstate == 'PT404'


def test_the_shared_link_says_which_collections_have_a_cover_and_signs_only_theirs(owner, tree, stocked, make_user):
    other = make_user('other')
    path = cover_file(owner)
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            conn.execute('select set_collection_cover_photo(%s, %s)', (tree['low'], path))
            conn.execute('select set_collection_cover_photo(%s, %s)', (tree['shelf'], cover_file(owner)))  # not shared
            token = conn.execute('select share_collection(%s)', (tree['mid'],)).fetchone()[0]
        with as_role(conn, 'authenticated', other):
            theirs = make(conn, 'Theirs')
            conn.execute('select set_collection_cover_photo(%s, %s)', (theirs, cover_file(other)))
        with as_role(conn, 'anon'):
            _, rows = shared(conn, token)
        with as_role(conn, 'service_role'):
            covers = conn.execute('select collection_id, storage_path from shared_collection_covers(%s)', (token,)).fetchall()
            assert conn.execute('select count(*) from shared_collection_covers(%s)', ('x' * 24,)).fetchone()[0] == 0
    assert {r['collection_name']: r['has_cover'] for r in rows} == {'Manga': False, 'Trigun': True}
    assert covers == [(tree['low'], path)]


def test_collection_functions_are_not_for_anon():
    with connect() as conn:
        for sql in ("select create_collection('x')", 'select add_collection_items(gen_random_uuid(), \'{}\')',
                    "select set_collection_covers(gen_random_uuid(), '{}')", 'select share_collection(gen_random_uuid())',
                    'select move_collection(gen_random_uuid(), null)', 'select delete_collection(gen_random_uuid())',
                    "select remove_collection_items(gen_random_uuid(), '{}')",
                    'select * from collection_things(gen_random_uuid())', 'select * from collection_inside(gen_random_uuid())',
                    'select set_collection_cover_photo(gen_random_uuid(), null)'):
            with pytest.raises(errors.InsufficientPrivilege):
                with as_role(conn, 'anon'):
                    conn.execute(sql)
