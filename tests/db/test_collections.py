"""S14a in the database: collections nest at most two deep (insert and move, a dragged subtree counted, no loops,
same owner only), the counts every level below, cover photos, and the share link's function (catalog-safe fields,
nothing without the token, nothing after it is cleared)."""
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
    """Things at every level, one in two places, and two of them pieces of shared sets."""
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
    with connect() as conn, as_role(conn, 'authenticated', owner):
        t1 = thing(conn, category_id, 'Trigun vol 1', rel[0])
        t2 = thing(conn, category_id, 'Trigun vol 2', rel[1])
        ak = thing(conn, category_id, 'Akira vol 1', rel[2])
        poster = thing(conn, category_id, 'Poster')
        put(conn, tree['low'], t1, t2)
        put(conn, tree['mid'], ak, t1)          # t1 twice in the subtree: counted once
        put(conn, tree['top'], poster)
    yield {'t1': t1, 't2': t2, 'ak': ak, 'poster': poster}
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
        # Newest first, things with a photo before things without (t1 has none).
        assert rows['Anime and manga']['mosaic_paths'][:3] == [p_poster, p_ak, p_t2]
        assert rows['Trigun']['mosaic_item_ids'] == [s['t2'], s['t1']]
        assert rows['Trigun']['mosaic_paths'] == [p_t2, None]
        conn.execute('select set_collection_covers(%s, %s)', (tree['low'], [s['t1']]))
        rows = summaries(conn)
    assert rows['Trigun']['mosaic_item_ids'] == [s['t1'], s['t2']]
    assert rows['Trigun']['mosaic_names'] == ['Trigun vol 1', 'Trigun vol 2']


# --- covers --------------------------------------------------------------------------------------------------------

def test_covers_are_unique_per_collection_and_from_its_own_things(owner, tree, stocked, admin):
    s = stocked
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            conn.execute('select set_collection_covers(%s, %s)', (tree['mid'], [s['ak'], s['t1']]))
            conn.execute('select set_collection_covers(%s, %s)', (tree['mid'], [s['t1']]))  # replaces, no clash
        assert admin.execute('select item_id, cover_rank from collection_items where collection_id = %s and cover_rank is not null',
                             (tree['mid'],)).fetchall() == [(s['t1'], 1)]
        with pytest.raises(errors.UniqueViolation):
            with as_role(conn, 'authenticated', owner):
                conn.execute('update collection_items set cover_rank = 1 where collection_id = %s and item_id = %s',
                             (tree['mid'], s['ak']))
        for ids, detail in (([s['poster']], 'not_inside'), ([s['ak'], s['ak']], 'repeated'),
                            ([s['ak'], s['t1'], s['t2'], s['poster']], 'too_many')):
            with pytest.raises(psycopg.Error) as exc:
                with as_role(conn, 'authenticated', owner):
                    conn.execute('select set_collection_covers(%s, %s)', (tree['mid'], ids))
            assert exc.value.diag.message_detail == detail
        with pytest.raises(errors.CheckViolation):
            with as_role(conn, 'authenticated', owner):
                conn.execute('update collection_items set cover_rank = 4 where collection_id = %s and item_id = %s',
                             (tree['mid'], s['ak']))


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


# --- sharing --------------------------------------------------------------------------------------------------------

SAFE = ['collection_id', 'collection_name', 'parent_id', 'depth', 'item_id', 'item_name', 'category', 'release_title',
        'edition', 'format', 'condition_grade', 'sealed']


def test_share_function_gives_catalog_facts_for_the_tree_and_nothing_else(owner, tree, stocked):
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            token = conn.execute('select share_collection(%s)', (tree['mid'],)).fetchone()[0]
            assert conn.execute('select share_collection(%s)', (tree['mid'],)).fetchone()[0] == token  # kept
        with as_role(conn, 'anon'):
            cur = conn.execute('select * from get_shared_collection(%s)', (token,))
            cols = [d.name for d in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    assert cols == SAFE
    assert len(token) == 24
    # Manga first (depth 0, no parent shown), then Trigun inside it; Anime and manga above it is not in the link.
    assert [(r['collection_name'], r['depth']) for r in rows][:1] == [('Manga', 0)]
    assert rows[0]['parent_id'] is None
    assert {r['collection_name'] for r in rows} == {'Manga', 'Trigun'}
    assert sorted(r['item_name'] for r in rows) == ['Akira vol 1', 'Trigun vol 1', 'Trigun vol 1', 'Trigun vol 2']
    assert {r['release_title'] for r in rows} >= {'Trigun 1 (paperback)'}


def test_anon_sees_nothing_without_the_token_or_after_it_is_cleared(owner, tree, stocked):
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            token = conn.execute('select share_collection(%s)', (tree['low'],)).fetchone()[0]
        with as_role(conn, 'anon'):
            for wrong in (None, '', 'short', 'x' * 24, token[:-1] + ('A' if token[-1] != 'A' else 'B')):
                assert conn.execute('select count(*) from get_shared_collection(%s)', (wrong,)).fetchone()[0] == 0
            assert conn.execute('select count(*) from get_shared_collection(%s)', (token,)).fetchone()[0] == 2
        with pytest.raises(errors.InsufficientPrivilege):
            with as_role(conn, 'anon'):
                conn.execute('select * from collections')
        with as_role(conn, 'authenticated', owner):
            conn.execute('update collections set share_token = null where id = %s', (tree['low'],))
        with as_role(conn, 'anon'):
            assert conn.execute('select count(*) from get_shared_collection(%s)', (token,)).fetchone()[0] == 0


def test_an_empty_shared_collection_still_opens(owner, tree):
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            token = conn.execute('select share_collection(%s)', (tree['shelf'],)).fetchone()[0]
        with as_role(conn, 'anon'):
            rows = conn.execute('select collection_name, item_id from get_shared_collection(%s)', (token,)).fetchall()
    assert rows == [('Shelf', None)]


def test_photo_paths_only_for_the_service_role_and_only_for_shared_things(owner, tree, stocked):
    s = stocked
    with connect() as conn:
        with as_role(conn, 'authenticated', owner):
            main = photo(conn, owner, s['t2'])
            photo(conn, owner, s['t2'], 1)
            photo(conn, owner, s['poster'])             # in Anime and manga, not in the shared Trigun
            token = conn.execute('select share_collection(%s)', (tree['low'],)).fetchone()[0]
        for role in ('anon', 'authenticated'):
            with pytest.raises(errors.InsufficientPrivilege):
                with as_role(conn, role, owner if role == 'authenticated' else None):
                    conn.execute('select * from shared_collection_photos(%s)', (token,))
        with as_role(conn, 'service_role'):
            rows = conn.execute('select item_id, storage_path from shared_collection_photos(%s)', (token,)).fetchall()
            assert conn.execute('select count(*) from shared_collection_photos(%s)', ('x' * 24,)).fetchone()[0] == 0
    assert rows == [(s['t2'], main)]


def test_collection_functions_are_not_for_anon():
    with connect() as conn:
        for sql in ("select create_collection('x')", 'select add_collection_items(gen_random_uuid(), \'{}\')',
                    "select set_collection_covers(gen_random_uuid(), '{}')", 'select share_collection(gen_random_uuid())',
                    'select move_collection(gen_random_uuid(), null)', 'select delete_collection(gen_random_uuid())',
                    "select remove_collection_items(gen_random_uuid(), '{}')",
                    'select * from collection_things(gen_random_uuid())'):
            with pytest.raises(errors.InsufficientPrivilege):
                with as_role(conn, 'anon'):
                    conn.execute(sql)
