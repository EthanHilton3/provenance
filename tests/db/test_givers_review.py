"""G1's review fixes in the database (20261204223000_givers_review.sql; progress/g1-givers.md "Review"). Each test
failed before its fix."""
import json
import uuid
from datetime import date

import psycopg
import pytest

from conftest import as_role, connect
from test_givers import family, other, owner, person, refused, rows, save_group, set_givers, thing, wedding  # noqa: F401


def version_of(db, it):
    return db.execute('select version from items where id = %s', (it,)).fetchone()[0]


def save_item(conn, it, version, values, givers=None):
    return conn.execute('select save_item(%s, %s, %s::jsonb, %s::jsonb)',
                        (it, version, json.dumps(values), None if givers is None else json.dumps(givers))).fetchone()[0]


# ---- 1: an edit's columns and its givers, all or nothing ----

def test_an_edit_whose_givers_are_refused_saves_nothing(admin, owner, family, category_id):
    f = family
    with connect() as conn, as_role(conn, 'authenticated', owner):
        it = thing(conn, category_id, 'Lamp')
        v = version_of(conn, it)
    gone = uuid.uuid4()
    with connect() as conn, as_role(conn, 'authenticated', owner):
        with pytest.raises(psycopg.Error) as e:
            save_item(conn, it, v, {'name': 'Brass lamp', 'notes': 'from the attic'}, [{'person': str(gone)}])
    assert refused(e, 'PT404', 'person')
    assert admin.execute('select name, notes, version from items where id = %s', (it,)).fetchone() == ('Lamp', None, v)
    # The retry, on the same version, saves both.
    with connect() as conn, as_role(conn, 'authenticated', owner):
        out = save_item(conn, it, v, {'name': 'Brass lamp', 'notes': None}, [{'person': str(f['al'])}])
    assert out['name'] == 'Brass lamp' and out['version'] == v + 2
    assert [g['name'] for g in out['givers']] == ['Cousin Al']


def test_save_item_checks_the_version_and_only_editable_columns(admin, owner, family, category_id):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        it = thing(conn, category_id, 'Lamp')
        v = version_of(conn, it)
    with connect() as conn, as_role(conn, 'authenticated', owner):
        with pytest.raises(psycopg.Error) as e:
            save_item(conn, it, v - 1 if v > 1 else v + 5, {'name': 'x'}, [])
    assert refused(e, 'PT409')
    for bad in ({'owner_id': str(uuid.uuid4())}, {'version': 99}):
        with connect() as conn, as_role(conn, 'authenticated', owner):
            with pytest.raises(psycopg.Error) as e:
                save_item(conn, it, v, bad, [])
        assert refused(e, 'PT422', 'values')
    assert admin.execute('select name, version from items where id = %s', (it,)).fetchone() == ('Lamp', v)


def test_a_new_item_with_refused_givers_is_not_made(admin, owner, family, category_id):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        with pytest.raises(psycopg.Error) as e:
            save_item(conn, None, None, {'name': 'Orphan', 'category_id': str(category_id)}, [{'group': str(uuid.uuid4())}])
    assert refused(e, 'PT404', 'group')
    assert admin.execute("select count(*) from items where owner_id = %s and name = 'Orphan'", (owner,)).fetchone()[0] == 0
    with connect() as conn, as_role(conn, 'authenticated', owner):
        out = save_item(conn, None, None, {'name': 'Mixer', 'category_id': str(category_id)}, [{'group': str(family['group'])}])
    assert out['owner_id'] == str(owner) and out['intent'] == 'keep' and out['attributes'] == {}   # defaults kept
    assert [g['name'] for g in out['givers']] == ['Aunt Sue', 'Uncle Bob', 'Aunt May']


# ---- 2: a merge never makes up a date ----

def test_merging_keeps_an_undated_sent_thank_you_undated(admin, owner, family, category_id):
    f = family
    with connect() as conn, as_role(conn, 'authenticated', owner):
        susan = person(conn, 'Susan')
        it = thing(conn, category_id, 'Card', wedding(conn))
        set_givers(conn, it, [{'person': str(f['sue'])}, {'person': str(susan)}])
    # Susan's was marked before CK2's dates: sent, no date.
    admin.execute('alter table item_givers disable trigger item_givers_thank_you_date')
    try:
        admin.execute('update item_givers set thank_you_sent = true, thank_you_sent_on = null '
                      'where item_id = %s and person_id = %s', (it, susan))
    finally:
        admin.execute('alter table item_givers enable trigger item_givers_thank_you_date')
    with connect() as conn, as_role(conn, 'authenticated', owner):
        conn.execute('select merge_people(%s, %s)', (f['sue'], susan))
    assert [(r[0], r[3], r[4]) for r in rows(admin, it)] == [(f['sue'], True, None)]


# ---- 4 and 7: a group pick's people ----

def test_a_group_with_no_one_in_it_is_refused(admin, owner, family, category_id):
    f = family
    with connect() as conn, as_role(conn, 'authenticated', owner):
        it = thing(conn, category_id, 'Lamp')
        v = version_of(conn, it)
    admin.execute('delete from people_group_members where group_id = %s', (f['group'],))
    with connect() as conn, as_role(conn, 'authenticated', owner):
        with pytest.raises(psycopg.Error) as e:
            set_givers(conn, it, [{'group': str(f['group'])}])
    assert refused(e, 'PT422', 'empty-group')
    assert version_of(admin, it) == v


def test_a_group_picks_people_only_from_its_members_or_who_was_in_it_for_this_gift(admin, owner, family, category_id):
    f = family
    with connect() as conn, as_role(conn, 'authenticated', owner):
        it = thing(conn, category_id, 'Mixer')
        set_givers(conn, it, [{'group': str(f['group'])}])
    with connect() as conn, as_role(conn, 'authenticated', owner):
        with pytest.raises(psycopg.Error) as e:
            set_givers(conn, it, [{'group': str(f['group']), 'people': [str(f['sue']), str(f['al'])]}])
    assert refused(e, 'PT422', 'not-in-group')
    # Aunt May leaves the group; this gift may keep her (she was in it), a new gift may not.
    with connect() as conn, as_role(conn, 'authenticated', owner):
        save_group(conn, None, [f['sue'], f['bob']], f['group'])
        set_givers(conn, it, [{'group': str(f['group']), 'people': [str(f['sue']), str(f['may'])]}])
        new = thing(conn, category_id, 'Quilt')
    with connect() as conn, as_role(conn, 'authenticated', owner):
        with pytest.raises(psycopg.Error) as e:
            set_givers(conn, new, [{'group': str(f['group']), 'people': [str(f['may'])]}])
    assert refused(e, 'PT422', 'not-in-group')
    assert [r[0] for r in rows(admin, it)] == [f['sue'], f['may']]


# ---- 8: deleting a group or a person moves the versions of the things they gave ----

def test_deleting_a_group_or_a_person_gives_their_things_a_new_version(admin, owner, family, category_id):
    f = family
    with connect() as conn, as_role(conn, 'authenticated', owner):
        mixer, quilt, lamp = (thing(conn, category_id, n) for n in ('Mixer', 'Quilt', 'Lamp'))
        set_givers(conn, mixer, [{'group': str(f['group'])}])
        set_givers(conn, quilt, [{'person': str(f['al'])}])
    before = {it: version_of(admin, it) for it in (mixer, quilt, lamp)}
    with connect() as conn, as_role(conn, 'authenticated', owner):
        assert conn.execute('select delete_group(%s)', (f['group'],)).fetchone()[0] == 1
        conn.execute('select delete_person(%s)', (f['al'],))
    after = {it: version_of(admin, it) for it in (mixer, quilt, lamp)}
    assert after == {mixer: before[mixer] + 1, quilt: before[quilt] + 1, lamp: before[lamp]}
    assert rows(admin, quilt) == []
    assert admin.execute('select count(*) from people where id = %s', (f['al'],)).fetchone()[0] == 0
    with connect() as conn, as_role(conn, 'authenticated', owner):
        with pytest.raises(psycopg.Error) as e:
            conn.execute('select delete_person(%s)', (f['al'],))
    assert refused(e, 'PT404', 'person')


def test_another_owner_cannot_delete_my_person(admin, owner, other, family):
    with connect() as conn, as_role(conn, 'authenticated', other):
        with pytest.raises(psycopg.Error) as e:
            conn.execute('select delete_person(%s)', (family['sue'],))
    assert refused(e, 'PT404', 'person')
    assert admin.execute('select count(*) from people where id = %s', (family['sue'],)).fetchone()[0] == 1


# ---- 10: marking one already sent keeps its date ----

def test_marking_an_already_sent_thank_you_again_keeps_its_date(admin, owner, family, category_id):
    f = family
    with connect() as conn, as_role(conn, 'authenticated', owner):
        it = thing(conn, category_id, 'Quilt', wedding(conn))
        set_givers(conn, it, [{'person': str(f['sue'])}, {'person': str(f['bob'])}])
        v = version_of(conn, it)
        conn.execute('select mark_thank_yous(%s::jsonb, true, %s)',
                     (json.dumps([{'item': str(it), 'person': str(f['sue']), 'version': v}]), date(2026, 11, 2)))
        v = version_of(conn, it)
        conn.execute('select mark_thank_yous(%s::jsonb, true, %s)', (json.dumps(
            [{'item': str(it), 'person': str(f['sue']), 'version': v},
             {'item': str(it), 'person': str(f['bob']), 'version': v}]), date(2026, 12, 3)))
    assert [(r[0], r[4]) for r in rows(admin, it)] == [(f['sue'], date(2026, 11, 2)), (f['bob'], date(2026, 12, 3))]


# ---- 11: merge_occasions takes its things in id order ----

def test_merging_occasions_locks_its_things_in_id_order_first(admin):
    src = admin.execute("select prosrc from pg_proc where proname = 'merge_occasions'").fetchone()[0]
    lock = src.index('order by i.id for no key update')
    assert lock < src.index('update public.items set occasion_id = p_keep')
