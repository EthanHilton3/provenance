"""G1 in the database: several givers on one thing, and groups that give (docs/G1_PLAN.md).

An item's givers are item_givers rows, one per person, each with its own thank-you; a row may say which group it came
with. A group gift writes a row per member at the time, so changing the group later leaves past gifts alone. Tested:
RLS on the three tables and another owner's people, groups and items refused; the data move from items.giver_id; a
group gift's rows; a member change; delete group; merge people with a shared item; a stale version refused; the reads;
a review card's givers; the lock a merge takes; and that nothing shared reads these tables."""
import json
import re
import threading
import time
import uuid
from datetime import date
from pathlib import Path

import psycopg
import pytest

from conftest import as_role, connect
from test_intake_confirm import confirm, item, ready_job, two_users  # noqa: F401 (fixtures)

MIGRATION = Path(__file__).resolve().parents[2] / 'supabase' / 'migrations' / '20261204220000_givers_and_groups.sql'


@pytest.fixture
def owner(make_user):
    return make_user('host')


@pytest.fixture
def other(make_user):
    return make_user('guest')


def person(conn, name):
    return conn.execute('insert into people (name) values (%s) returning id', (name,)).fetchone()[0]


def thing(conn, category_id, name, occ=None):
    return conn.execute('insert into items (name, category_id, occasion_id) values (%s, %s, %s) returning id',
                        (name, category_id, occ)).fetchone()[0]


def wedding(conn):
    return conn.execute("insert into occasions (name, kind) values ('Our wedding', 'wedding') returning id").fetchone()[0]


def save_group(conn, name, members, group=None):
    return conn.execute('select save_group(%s, %s, %s)', (group, name, list(members))).fetchone()[0]


def set_givers(conn, it, givers, version=None):
    if version is None:
        version = conn.execute('select version from items where id = %s', (it,)).fetchone()[0]
    return conn.execute('select set_item_givers(%s, %s, %s::jsonb)', (it, version, json.dumps(givers))).fetchone()[0]


def rows(db, it):
    """(person, group, position, sent, sent_on) in order."""
    return db.execute('select person_id, via_group_id, position, thank_you_sent, thank_you_sent_on from item_givers '
                      'where item_id = %s order by position', (it,)).fetchall()


def refused(exc, sqlstate, detail=None):
    return exc.value.diag.sqlstate == sqlstate and (detail is None or exc.value.diag.message_detail == detail)


@pytest.fixture
def family(owner):
    """Aunt Sue, Uncle Bob and Aunt May in "Aunts and Uncles", and Cousin Al on his own."""
    with connect() as conn, as_role(conn, 'authenticated', owner):
        sue, bob, may, al = (person(conn, n) for n in ('Aunt Sue', 'Uncle Bob', 'Aunt May', 'Cousin Al'))
        group = save_group(conn, 'Aunts and Uncles', [sue, bob, may])
    return {'sue': sue, 'bob': bob, 'may': may, 'al': al, 'group': uuid.UUID(group['id'])}


# ---- groups ----------------------------------------------------------------------------------------------------

def test_save_group_makes_and_changes_a_group_in_order(owner, family):
    f = family
    with connect() as conn, as_role(conn, 'authenticated', owner):
        members = conn.execute('select person_id from people_group_members where group_id = %s order by position',
                               (f['group'],)).fetchall()
        assert [m[0] for m in members] == [f['sue'], f['bob'], f['may']]
        out = save_group(conn, '  Aunts & Uncles ', [f['may'], f['al']], group=f['group'])
        assert out['name'] == 'Aunts & Uncles' and [m['name'] for m in out['members']] == ['Aunt May', 'Cousin Al']
        assert conn.execute('select name from people_groups where id = %s', (f['group'],)).fetchone()[0] == 'Aunts & Uncles'
        # One at a time: a null name or null people stays as it is.
        assert save_group(conn, None, [f['sue']], group=f['group'])['name'] == 'Aunts & Uncles'
        out = conn.execute('select save_group(%s, %s, null)', (f['group'], 'The aunts')).fetchone()[0]
        assert out['name'] == 'The aunts' and [m['name'] for m in out['members']] == ['Aunt Sue']
        with pytest.raises(psycopg.Error) as e:
            conn.execute("select save_group(null, 'New', null)")      # a new group needs its people
        assert refused(e, 'PT422', 'members')


@pytest.mark.parametrize('name,members,detail', [
    ('', 'one', 'name'), ('x' * 61, 'one', 'name'), ('Fine', 'none', 'members'), ('Fine', 'thirty-one', 'members'),
    ('Fine', 'twice', 'repeated'), ('aunts AND uncles', 'one', 'taken'),
])
def test_bad_groups_are_refused(owner, family, name, members, detail):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        more = [person(conn, f'P{n}') for n in range(31)] if members == 'thirty-one' else []
    ids = {'one': [family['al']], 'none': [], 'thirty-one': more, 'twice': [family['al'], family['al']]}[members]
    with connect() as conn, pytest.raises(psycopg.Error) as e:
        with as_role(conn, 'authenticated', owner):
            save_group(conn, name, ids)
    assert refused(e, 'PT422', detail)


def test_a_group_takes_only_my_people_and_another_owners_group_is_not_there(owner, other, family):
    with connect() as conn, as_role(conn, 'authenticated', other):
        kim = person(conn, 'Kim')
        theirs = uuid.UUID(save_group(conn, 'Their family', [kim])['id'])
    for name, members, group in (('Mixed', [family['sue'], kim], None), ('Taken over', [family['sue']], theirs)):
        with connect() as conn, pytest.raises(psycopg.Error) as e:
            with as_role(conn, 'authenticated', owner):
                save_group(conn, name, members, group)
        assert refused(e, 'PT404')
    with connect() as conn, as_role(conn, 'authenticated', owner):
        assert conn.execute('select count(*) from people_groups where id = %s', (theirs,)).fetchone()[0] == 0
        assert conn.execute('select count(*) from group_summaries()').fetchone()[0] == 1


# ---- an item's givers ------------------------------------------------------------------------------------------

def test_a_group_gift_is_a_row_per_member_and_a_lone_pick_inside_it_is_one_row(owner, family, category_id):
    f = family
    with connect() as conn, as_role(conn, 'authenticated', owner):
        it = thing(conn, category_id, 'Mixer')
        out = set_givers(conn, it, [{'person': str(f['bob'])}, {'group': str(f['group'])}, {'person': str(f['al'])}])
        assert out['version'] == 2
        assert [(g['name'], g['group_name']) for g in out['givers']] == [
            ('Uncle Bob', 'Aunts and Uncles'), ('Aunt Sue', 'Aunts and Uncles'), ('Aunt May', 'Aunts and Uncles'),
            ('Cousin Al', None)]
        # Just some of the group, for this gift ("Who was in it for this gift").
        set_givers(conn, it, [{'group': str(f['group']), 'people': [str(f['sue']), str(f['may'])]}])
        assert [(r[0], r[1]) for r in rows(conn, it)] == [(f['sue'], f['group']), (f['may'], f['group'])]


def test_a_person_who_stays_keeps_their_thank_you_and_the_version_moves(owner, family, category_id):
    f = family
    with connect() as conn, as_role(conn, 'authenticated', owner):
        it = thing(conn, category_id, 'Quilt', wedding(conn))
        set_givers(conn, it, [{'person': str(f['sue'])}, {'person': str(f['al'])}])
        conn.execute("update item_givers set thank_you_sent = true, thank_you_sent_on = '2026-11-02' "
                     "where item_id = %s and person_id = %s", (it, f['sue']))
        out = set_givers(conn, it, [{'group': str(f['group'])}])          # Sue stays (now with the group), Al goes
        assert out['version'] == 3
        assert rows(conn, it) == [(f['sue'], f['group'], 0, True, date(2026, 11, 2)),
                                  (f['bob'], f['group'], 1, False, None), (f['may'], f['group'], 2, False, None)]
        assert [g['to_send'] for g in out['givers']] == [False, True, True]
        assert set_givers(conn, it, [])['givers'] == []                    # no givers: not a gift any more


def test_a_stale_version_is_refused_and_nothing_changes(owner, family, category_id):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        it = thing(conn, category_id, 'Lamp')
        set_givers(conn, it, [{'person': str(family['al'])}])
    with connect() as conn, pytest.raises(psycopg.Error) as e:
        with as_role(conn, 'authenticated', owner):
            set_givers(conn, it, [{'person': str(family['sue'])}], version=1)
    assert e.value.diag.sqlstate == 'PT409'
    assert json.loads(e.value.diag.message_detail) == {'id': str(it), 'name': 'Lamp', 'version': 2}
    with connect() as conn, as_role(conn, 'authenticated', owner):
        assert [r[0] for r in rows(conn, it)] == [family['al']]


@pytest.mark.parametrize('givers,detail', [
    ('not-a-list', 'count'), ([{'person': 'x', 'group': 'y'}], 'shape'), ([{}], 'shape'), ([{'person': 1}], 'shape'),
    ([{'person': 'p', 'people': []}], 'shape'), ([{'group': 'g', 'people': []}], 'empty'), ([{'who': 'p'}], 'shape'),
    ([{'person': 'p'}] * 51, 'count'),
])
def test_bad_givers_are_refused(owner, family, category_id, givers, detail):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        it = thing(conn, category_id, 'Lamp')
    sub = {'p': str(family['al']), 'g': str(family['group'])}
    body = json.loads(json.dumps(givers).replace('"p"', f'"{sub["p"]}"').replace('"g"', f'"{sub["g"]}"'))
    with connect() as conn, pytest.raises(psycopg.Error) as e:
        with as_role(conn, 'authenticated', owner):
            conn.execute('select set_item_givers(%s, 1, %s::jsonb)', (it, json.dumps(body)))
    assert refused(e, 'PT422', detail)


def test_another_owners_person_group_or_item_is_not_there(owner, other, family, category_id):
    with connect() as conn, as_role(conn, 'authenticated', other):
        kim = person(conn, 'Kim')
        their_group = uuid.UUID(save_group(conn, 'Theirs', [kim])['id'])
        their_item = thing(conn, category_id, 'Their thing')
    with connect() as conn, as_role(conn, 'authenticated', owner):
        mine = thing(conn, category_id, 'Mine')
    for it, givers, detail in ((mine, [{'person': str(kim)}], 'person'), (mine, [{'group': str(their_group)}], 'group'),
                               (mine, [{'group': str(family['group']), 'people': [str(kim)]}], 'person'),
                               (their_item, [{'person': str(family['al'])}], 'item')):
        with connect() as conn, pytest.raises(psycopg.Error) as e:
            with as_role(conn, 'authenticated', owner):
                set_givers(conn, it, givers, version=1)
        assert refused(e, 'PT404', detail)
    with connect() as conn, as_role(conn, 'authenticated', owner):
        assert rows(conn, mine) == []
    # Plain SQL can't link them either: the same-owner keys.
    for sql, args in (('insert into item_givers (item_id, person_id) values (%s, %s)', (mine, kim)),
                      ('insert into item_givers (item_id, person_id) values (%s, %s)', (their_item, family['al'])),
                      ('insert into item_givers (item_id, person_id, via_group_id) values (%s, %s, %s)',
                       (mine, family['al'], their_group)),
                      ('insert into people_group_members (group_id, person_id, position) values (%s, %s, 5)',
                       (family['group'], kim))):
        with connect() as conn, pytest.raises(psycopg.errors.ForeignKeyViolation):
            with as_role(conn, 'authenticated', owner):
                conn.execute(sql, args)


def test_rls_keeps_each_table_to_its_owner(admin, owner, other, family, category_id):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        it = thing(conn, category_id, 'Mixer')
        set_givers(conn, it, [{'group': str(family['group'])}])
    with connect() as conn, as_role(conn, 'authenticated', other):
        for table in ('people_groups', 'people_group_members', 'item_givers'):
            assert conn.execute(f'select count(*) from {table}').fetchone()[0] == 0
            assert conn.execute(f'delete from {table} returning 1').fetchall() == []
        assert conn.execute('update item_givers set thank_you_sent = true returning 1').fetchall() == []
        assert conn.execute('select givers_of(%s)', (it,)).fetchone()[0] == []
        assert conn.execute('select count(*) from group_things(%s)', (family['group'],)).fetchone()[0] == 0
        with pytest.raises(psycopg.errors.InsufficientPrivilege), conn.transaction():   # RLS: not a row as me
            conn.execute('insert into people_groups (owner_id, name) values (%s, %s)', (owner, 'Sneaky'))
    with connect() as conn:
        with as_role(conn, 'anon'):
            for table in ('people_groups', 'people_group_members', 'item_givers'):
                with pytest.raises(psycopg.errors.InsufficientPrivilege):
                    with conn.transaction():
                        conn.execute(f'select 1 from {table}')
            for fn in ("save_group(null, 'x', '{}')", 'delete_group(null)', "set_item_givers(null, 1, '[]')",
                       'group_summaries()', 'group_things(null)', 'givers_of(null)'):
                with pytest.raises(psycopg.errors.InsufficientPrivilege):
                    with conn.transaction():
                        conn.execute(f'select {fn}')
    assert admin.execute('select count(*) from item_givers where item_id = %s', (it,)).fetchone()[0] == 3


# ---- a member change, delete, merge ----------------------------------------------------------------------------

def test_changing_who_is_in_a_group_leaves_past_gifts_alone(owner, family, category_id):
    f = family
    with connect() as conn, as_role(conn, 'authenticated', owner):
        before = thing(conn, category_id, 'Before')
        set_givers(conn, before, [{'group': str(f['group'])}])
        save_group(conn, 'Aunts and Uncles', [f['sue'], f['al']], group=f['group'])    # Bob and May out, Al in
        after = thing(conn, category_id, 'After')
        set_givers(conn, after, [{'group': str(f['group'])}])
        assert [r[0] for r in rows(conn, before)] == [f['sue'], f['bob'], f['may']]
        assert [r[0] for r in rows(conn, after)] == [f['sue'], f['al']]
        # Renaming renames it everywhere: the rows point at the group.
        save_group(conn, 'The aunts', [f['sue'], f['al']], group=f['group'])
        assert {g['group_name'] for g in conn.execute('select givers_of(%s)', (before,)).fetchone()[0]} == {'The aunts'}


def test_deleting_a_group_keeps_its_gifts_from_each_person(owner, family, category_id):
    f = family
    with connect() as conn, as_role(conn, 'authenticated', owner):
        it = thing(conn, category_id, 'Mixer')
        set_givers(conn, it, [{'group': str(f['group'])}])
        assert conn.execute('select delete_group(%s)', (f['group'],)).fetchone()[0] == 1
        assert [(r[0], r[1]) for r in rows(conn, it)] == [(f['sue'], None), (f['bob'], None), (f['may'], None)]
        assert conn.execute('select count(*) from people_group_members').fetchone()[0] == 0
        with pytest.raises(psycopg.Error) as e:
            conn.execute('select delete_group(%s)', (f['group'],))
        assert refused(e, 'PT404')


def test_merging_people_moves_rows_and_memberships_and_folds_a_shared_gift(owner, family, category_id):
    f = family
    with connect() as conn, as_role(conn, 'authenticated', owner):
        sue2 = person(conn, 'Susan')
        both = thing(conn, category_id, 'Both gave it', wedding(conn))
        alone = thing(conn, category_id, 'Susan alone')
        set_givers(conn, both, [{'person': str(f['sue'])}, {'person': str(sue2)}])
        set_givers(conn, alone, [{'person': str(sue2)}])
        conn.execute("update item_givers set thank_you_sent = true, thank_you_sent_on = '2026-11-02' "
                     "where item_id = %s and person_id = %s", (both, f['sue']))
        conn.execute("update item_givers set thank_you_sent = true, thank_you_sent_on = '2026-10-01' "
                     "where item_id = %s and person_id = %s", (both, sue2))
        other_group = uuid.UUID(save_group(conn, 'Book club', [sue2, f['al']])['id'])
        save_group(conn, 'Aunts and Uncles', [f['sue'], sue2, f['bob']], group=f['group'])
        v = dict(conn.execute('select id, version from items where id in (%s, %s)', (both, alone)).fetchall())

        assert conn.execute('select merge_people(%s, %s)', (f['sue'], sue2)).fetchone()[0] == 2
        assert rows(conn, both) == [(f['sue'], None, 0, True, date(2026, 10, 1))]      # one row, the earlier date
        assert [r[0] for r in rows(conn, alone)] == [f['sue']]
        members = lambda g: [r[0] for r in conn.execute(  # noqa: E731
            'select person_id from people_group_members where group_id = %s order by position', (g,)).fetchall()]
        assert members(f['group']) == [f['sue'], f['bob']] and members(other_group) == [f['sue'], f['al']]
        assert dict(conn.execute('select id, version from items where id in (%s, %s)', (both, alone)).fetchall()) \
            == {both: v[both] + 1, alone: v[alone] + 1}
        assert conn.execute('select count(*) from people where id = %s', (sue2,)).fetchone()[0] == 0


def test_set_givers_waits_for_a_merge_instead_of_deadlocking(admin, owner, family, category_id):
    """B plays a merge: it holds the owner's people lock and changes the item. set_item_givers waits for the lock, then
    sees the newer version: a conflict, never a deadlock."""
    with connect() as conn, as_role(conn, 'authenticated', owner):
        it = thing(conn, category_id, 'Held')
    b = connect()
    results = {}
    try:
        b.execute('set local role authenticated')
        b.execute("select set_config('request.jwt.claims', %s, true)",
                  (json.dumps({'role': 'authenticated', 'sub': str(owner)}),))
        b.execute("select pg_advisory_xact_lock(hashtextextended('provenance.people.' || %s, 0))", (str(owner),))

        def run():
            with connect() as m:
                try:
                    with as_role(m, 'authenticated', owner):
                        set_givers(m, it, [{'person': str(family['al'])}], version=1)
                    results['set'] = 'ok'
                except psycopg.Error as e:
                    results['set'] = e.diag.sqlstate

        t = threading.Thread(target=run)
        t.start()
        time.sleep(1.0)
        assert 'set' not in results                       # still waiting on the lock
        b.execute("update items set notes = 'merged' where id = %s", (it,))
        b.commit()
        t.join(20)
    finally:
        b.close()
    assert results == {'set': 'PT409'}
    assert admin.execute('select count(*) from item_givers where item_id = %s', (it,)).fetchone()[0] == 0


# ---- the reads -------------------------------------------------------------------------------------------------

def test_summaries_and_pages(owner, family, category_id):
    f = family
    with connect() as conn, as_role(conn, 'authenticated', owner):
        wed = wedding(conn)
        mixer, quilt, card = (thing(conn, category_id, n, wed) for n in ('Mixer', 'Quilt', 'Card'))
        set_givers(conn, mixer, [{'group': str(f['group'])}])                    # the group: Sue, Bob, May
        set_givers(conn, quilt, [{'person': str(f['sue'])}, {'person': str(f['al'])}])
        set_givers(conn, card, [{'person': str(f['al'])}])
        conn.execute('update item_givers set thank_you_sent = true where item_id = %s and person_id = %s', (mixer, f['bob']))

        people = {r[0]: r[1:] for r in conn.execute(
            'select name, things, from_them, with_group, thanks_to_send from people_summaries()').fetchall()}
        assert people == {'Aunt Sue': (2, 1, 1, 2), 'Uncle Bob': (1, 0, 1, 0), 'Aunt May': (1, 0, 1, 1),
                          'Cousin Al': (2, 2, 0, 2)}
        g = conn.execute('select name, people, things, thanks_to_send, members from group_summaries()').fetchone()
        assert g[:4] == ('Aunts and Uncles', 3, 1, 2)
        assert [m['name'] for m in g[4]] == ['Aunt Sue', 'Uncle Bob', 'Aunt May']

        cur = conn.execute('select * from group_things(%s)', (f['group'],))
        cols = [d.name for d in cur.description]
        got = [dict(zip(cols, r)) for r in cur.fetchall()]
        assert [t['name'] for t in got] == ['Mixer'] and got[0]['needs_thank_you'] is True
        assert [(x['name'], x['sent'], x['to_send']) for x in got[0]['givers']] == [
            ('Aunt Sue', False, True), ('Uncle Bob', True, False), ('Aunt May', False, True)]
        assert sorted(r[0] for r in conn.execute('select name from person_things(%s)', (f['sue'],))) == ['Mixer', 'Quilt']
        assert len(conn.execute('select * from occasion_things(%s)', (wed,)).fetchall()) == 3
        assert conn.execute('select count(*) from group_things(null)').fetchone()[0] == 0


# ---- a review card's givers ------------------------------------------------------------------------------------

def test_confirm_saves_the_cards_givers_and_refuses_anothers(admin, two_users, ready_job, category_id):
    a, b = two_users
    with connect() as conn, as_role(conn, 'authenticated', a):
        sue, bob = person(conn, 'Aunt Sue'), person(conn, 'Uncle Bob')
        group = save_group(conn, 'Aunts and Uncles', [sue, bob])['id']
    with connect() as conn, as_role(conn, 'authenticated', b):
        kim = person(conn, 'Kim')
    job, _ = ready_job(a)
    made = confirm(a, job, [item(category_id, 'Mixer', givers=[{'group': group}])])
    assert [(r[0], str(r[1])) for r in rows(admin, made[0][0])] == [(sue, group), (bob, group)]
    assert admin.execute('select version from items where id = %s', (made[0][0],)).fetchone()[0] == 2

    job2, _ = ready_job(a)
    with pytest.raises(psycopg.Error) as e:
        confirm(a, job2, [item(category_id, 'Quilt', givers=[{'person': str(kim)}])])
    assert e.value.diag.sqlstate == 'PT404'
    assert admin.execute('select status from intake_jobs where id = %s', (job2,)).fetchone()[0] == 'needs_review'
    assert admin.execute("select count(*) from items where owner_id = %s and name = 'Quilt'", (a,)).fetchone()[0] == 0


# ---- the move and privacy --------------------------------------------------------------------------------------

def test_the_move_from_giver_id_carries_the_thank_you(admin, owner, category_id):
    """The migration's move, run again on a stand-in for the old items columns (the real move ran at reset): each
    giver_id becomes a row with its tick and date; an undated tick (before CK2) stays undated; no giver, no row."""
    sql = MIGRATION.read_text(encoding='utf-8')
    move = re.search(r'insert into public\.item_givers .*?where i\.giver_id is not null;', sql, re.S).group(0)
    with connect() as conn, as_role(conn, 'authenticated', owner):
        sue, bob = person(conn, 'Aunt Sue'), person(conn, 'Uncle Bob')
        quilt, mixer, card, lamp = (thing(conn, category_id, n) for n in ('Quilt', 'Mixer', 'Card', 'Lamp'))
    with connect() as conn:
        with pytest.raises(_Rollback), conn.transaction():
            conn.execute('alter table item_givers disable trigger item_givers_thank_you_date')
            conn.execute('create temp table old_items (id uuid, owner_id uuid, giver_id uuid, thank_you_sent boolean, '
                         'thank_you_sent_on date, created_at timestamptz default now())')
            conn.execute("insert into old_items (id, owner_id, giver_id, thank_you_sent, thank_you_sent_on) values "
                         "(%s, %s, %s, true, '2026-11-02'), (%s, %s, %s, false, null), (%s, %s, %s, true, null), "
                         "(%s, %s, null, true, null)",
                         (quilt, owner, sue, mixer, owner, bob, card, owner, sue, lamp, owner))
            conn.execute(move.replace('from public.items i', 'from pg_temp.old_items i'))
            got = {r[0]: r[1:] for r in conn.execute(
                'select item_id, person_id, via_group_id, thank_you_sent, thank_you_sent_on from item_givers '
                'where owner_id = %s', (owner,)).fetchall()}
            assert got == {quilt: (sue, None, True, date(2026, 11, 2)), mixer: (bob, None, False, None),
                           card: (sue, None, True, None)}
            raise _Rollback
    cols = {r[0] for r in admin.execute("select column_name from information_schema.columns "
                                        "where table_schema = 'public' and table_name = 'items'")}
    assert not cols & {'giver_id', 'thank_you_sent', 'thank_you_sent_on'}
    assert admin.execute("select count(*) from pg_indexes where indexname = 'items_giver_idx'").fetchone()[0] == 0


class _Rollback(Exception):
    pass


def test_only_the_private_functions_read_the_giver_tables(admin):
    """Givers are private: the shared link, shared releases and the catalog never read these tables."""
    readers = {r[0] for r in admin.execute(
        "select p.proname from pg_proc p join pg_namespace n on n.oid = p.pronamespace "
        "where n.nspname = 'public' and p.prosrc ~ '(item_givers|people_groups|people_group_members)'").fetchall()}
    assert readers == {'givers_of', 'save_group', 'delete_group', 'set_item_givers', 'mark_thank_yous', 'merge_people',
                       'confirm_intake_job', 'people_summaries', 'group_summaries', 'grouping_things',
                       'delete_person', 'save_item'}   # the G1 review (20261204223000)
