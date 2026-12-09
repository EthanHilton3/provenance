"""CK2 in the database: thank-yous are opt-in per occasion (on from the start for weddings, showers and graduations),
an item can follow its occasion or choose for itself, the date sent is set and cleared with the tick, and several are
marked at once in one transaction (each version checked, a conflict on any saves none, another owner's refused).
The rule lives in one function, needs_thank_you(), that people_summaries() and the page rows both use.

G1: the thank-you is one row per giver (item_givers), so the rule, the date and marking are per (item, person)."""
import json
import threading
import time
import uuid
from datetime import date, timedelta

import psycopg
import pytest

from conftest import as_role, connect


@pytest.fixture
def owner(make_user):
    return make_user('host')


@pytest.fixture
def other(make_user):
    return make_user('guest')


def occasion(conn, name, kind='wedding', thank_yous=None):
    if thank_yous is None:
        return conn.execute('insert into occasions (name, kind) values (%s, %s) returning id', (name, kind)).fetchone()[0]
    return conn.execute('insert into occasions (name, kind, thank_yous) values (%s, %s, %s) returning id',
                        (name, kind, thank_yous)).fetchone()[0]


def person(conn, name):
    return conn.execute('insert into people (name) values (%s) returning id', (name,)).fetchone()[0]


def thing(conn, category_id, name, occ=None, giver=None, needed=None, sent=False):
    it = conn.execute('insert into items (name, category_id, occasion_id, thank_you_needed) '
                      'values (%s, %s, %s, %s) returning id', (name, category_id, occ, needed)).fetchone()[0]
    for g in ([giver] if giver and not isinstance(giver, list) else giver or []):
        conn.execute('insert into item_givers (item_id, person_id, thank_you_sent) values (%s, %s, %s)', (it, g, sent))
    return it


def rows_of(conn, sql, *args):
    cur = conn.execute(sql, args)
    cols = [d.name for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def mark(conn, rows, sent=True, on=None):
    """rows: (item, person, version)."""
    body = [{'item': str(i), 'person': str(p), 'version': v} for i, p, v in rows]
    return conn.execute('select mark_thank_yous(%s::jsonb, %s, %s)', (json.dumps(body), sent, on)).fetchone()[0]


def sent_of(conn, item, person):
    return conn.execute('select thank_you_sent, thank_you_sent_on from item_givers where item_id = %s and person_id = %s',
                        (item, person)).fetchone()


def versions(conn, ids):
    return dict(conn.execute('select id, version from items where id = any(%s)', (list(ids),)).fetchall())


# ---- kinds and the occasion's switch --------------------------------------------------------------------------

def test_graduation_and_shower_are_kinds_and_a_made_up_one_isnt(owner):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        occasion(conn, 'Graduation 2024', 'graduation')
        occasion(conn, 'Baby shower', 'shower')
    with connect() as conn, pytest.raises(psycopg.errors.CheckViolation):
        with as_role(conn, 'authenticated', owner):
            occasion(conn, 'Prom', 'prom')


@pytest.mark.parametrize('kind,on', [('wedding', True), ('shower', True), ('graduation', True), ('birthday', False),
                                     ('holiday', False), ('inherited', False), ('other', False)])
def test_the_switch_starts_on_for_weddings_showers_and_graduations_only(owner, kind, on):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        occ = occasion(conn, kind, kind)
        assert conn.execute('select thank_yous from occasions where id = %s', (occ,)).fetchone()[0] is on
        # Chosen when made, it is kept either way.
        mine = occasion(conn, f'{kind} 2', kind, not on)
        assert conn.execute('select thank_yous from occasions where id = %s', (mine,)).fetchone()[0] is (not on)


# ---- the rule --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize('needed,switch,sent,want', [
    (None, True, False, True), (None, False, False, False), (None, None, False, False),   # follows the occasion
    (False, True, False, False), (True, False, False, True), (True, None, False, True),   # its own choice wins
    (True, True, True, False), (None, True, True, False),                                 # that person's is sent
])
def test_the_rule(owner, needed, switch, sent, want):
    """G1: per (item, person) row; a row only exists for a giver, so "only a gift ever asks" holds by itself."""
    with connect() as conn, as_role(conn, 'authenticated', owner):
        assert conn.execute('select needs_thank_you(%s, %s, %s)', (needed, switch, sent)).fetchone()[0] is want


def test_the_pages_and_the_counts_follow_the_switch_and_the_items_choice(owner, category_id):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        wed, bday = occasion(conn, 'Our wedding'), occasion(conn, 'Birthday', 'birthday')
        sam = person(conn, 'Sam')
        quilt = thing(conn, category_id, 'Quilt', wed, sam)                 # follows: on
        mixer = thing(conn, category_id, 'Mixer', wed, sam, needed=False)   # off for this one
        lego = thing(conn, category_id, 'Lego', bday, sam)                  # follows: off
        watch = thing(conn, category_id, 'Watch', bday, sam, needed=True)   # on for this one
        card = thing(conn, category_id, 'Card', None, sam, needed=True)     # on, with no occasion
        lamp = thing(conn, category_id, 'Lamp', wed)                        # no giver: never
        want = {r['item_id']: r['needs_thank_you'] for r in rows_of(conn, 'select * from person_things(%s)', sam)}
        assert want == {quilt: True, mixer: False, lego: False, watch: True, card: True}
        at_wed = {r['item_id']: r['needs_thank_you'] for r in rows_of(conn, 'select * from occasion_things(%s)', wed)}
        assert at_wed[lamp] is False
        assert conn.execute('select thanks_to_send from people_summaries()').fetchone()[0] == 3

        # The birthday's switch on: Lego now asks; Mixer still doesn't (its own choice); the count follows.
        conn.execute('update occasions set thank_yous = true where id = %s', (bday,))
        assert conn.execute('select thanks_to_send from people_summaries()').fetchone()[0] == 4
        # The wedding's off: Quilt stops asking; an item back to following its occasion follows it again.
        conn.execute('update occasions set thank_yous = false where id = %s', (wed,))
        conn.execute('update items set thank_you_needed = null where id = %s', (watch,))
        want = {r['item_id']: r['needs_thank_you'] for r in rows_of(conn, 'select * from person_things(%s)', sam)}
        assert want == {quilt: False, mixer: False, lego: True, watch: True, card: True}
        # A sent one no longer counts as to send.
        conn.execute('update item_givers set thank_you_sent = true where item_id = %s', (card,))
        assert conn.execute('select thanks_to_send from people_summaries()').fetchone()[0] == 2


# ---- the date sent ---------------------------------------------------------------------------------------------

def test_the_date_is_set_with_the_tick_and_cleared_with_it(owner, category_id):
    """G1: on each giver's row (item_givers), as CK2's was on the item."""
    with connect() as conn, as_role(conn, 'authenticated', owner):
        sam, kim = person(conn, 'Sam'), person(conn, 'Kim')
        it = thing(conn, category_id, 'Quilt', giver=sam)
        on = lambda: sent_of(conn, it, sam)  # noqa: E731
        upd = lambda sql: conn.execute(f'update item_givers set {sql} where item_id = %s and person_id = %s', (it, sam))  # noqa: E731
        today = conn.execute('select current_date').fetchone()[0]
        assert on() == (False, None)
        upd('thank_you_sent = true')
        assert on() == (True, today)                                 # today, when none is given
        upd("thank_you_sent_on = '2026-11-02'")
        upd('position = 0, thank_you_sent = true')
        assert on() == (True, date(2026, 11, 2))                     # kept while it stays sent
        upd('thank_you_sent = false')
        assert on() == (False, None)                                 # undone: the date goes
        upd("thank_you_sent_on = '2026-11-02'")
        assert on() == (False, None)                                 # never a date without the tick
        # Made sent: dated today; a given date is kept.
        a = thing(conn, category_id, 'Plates', giver=sam, sent=True)
        conn.execute("insert into item_givers (item_id, person_id, thank_you_sent, thank_you_sent_on) "
                     "values (%s, %s, true, '2026-10-01')", (a, kim))
        assert sent_of(conn, a, sam) == (True, today) and sent_of(conn, a, kim) == (True, date(2026, 10, 1))


def test_a_thank_you_marked_before_ck2_keeps_no_date_and_the_check_holds(admin, owner, category_id):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        sam = person(conn, 'Sam')
        it = thing(conn, category_id, 'Quilt', giver=sam, sent=True)
    admin.execute('alter table item_givers disable trigger item_givers_thank_you_date')
    try:
        admin.execute('update item_givers set thank_you_sent_on = null where item_id = %s', (it,))   # as the move left them
        with pytest.raises(psycopg.errors.CheckViolation):
            admin.execute("update item_givers set thank_you_sent = false, thank_you_sent_on = '2026-01-01' "
                          "where item_id = %s", (it,))
    finally:
        admin.execute('alter table item_givers enable trigger item_givers_thank_you_date')
    assert admin.execute('select thank_you_sent, thank_you_sent_on from item_givers where item_id = %s',
                         (it,)).fetchone() == (True, None)


# ---- several at once -------------------------------------------------------------------------------------------

def test_several_marked_sent_at_once_then_undone(owner, category_id):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        sam, kim = person(conn, 'Sam'), person(conn, 'Kim')
        wed = occasion(conn, 'Our wedding')
        ids = [thing(conn, category_id, f'Gift {n}', wed, sam) for n in range(3)]
        both = thing(conn, category_id, 'From two', wed, [sam, kim])
        v = versions(conn, [*ids, both])
        rows = [(i, sam, v[i]) for i in ids] + [(both, sam, v[both]), (both, kim, v[both])]
        out = mark(conn, rows, True, date(2026, 12, 1))
        assert sorted((o['item'], o['person']) for o in out) == sorted((str(i), str(p)) for i, p, _ in rows)
        assert all(o['sent'] is True and o['sent_on'] == '2026-12-01' for o in out)
        assert versions(conn, [*ids, both]) == {i: v[i] + 1 for i in [*ids, both]}      # each version bumped once
        assert {o['version'] for o in out if o['item'] == str(both)} == {v[both] + 1}
        assert conn.execute('select sum(thanks_to_send) from people_summaries()').fetchone()[0] == 0
        v = versions(conn, [*ids, both])
        out = mark(conn, [(both, kim, v[both])], False)                                # one person of two
        assert out[0]['sent'] is False and out[0]['sent_on'] is None
        assert sent_of(conn, both, sam) == (True, date(2026, 12, 1))
        today = conn.execute('select current_date').fetchone()[0]
        v = versions(conn, [*ids, both])
        out = mark(conn, [(both, kim, v[both])], True)                                 # no date: today
        assert out[0]['sent_on'] == today.isoformat()


def test_a_conflict_on_one_saves_none_and_says_which(owner, category_id):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        sam = person(conn, 'Sam')
        a, b, c = (thing(conn, category_id, n, giver=sam, needed=True) for n in ('Quilt', 'Mixer', 'Lamp'))
        v = versions(conn, [a, b, c])
        conn.execute("update items set notes = 'changed elsewhere' where id in (%s, %s)", (b, c))
    with connect() as conn, pytest.raises(psycopg.Error) as e:
        with as_role(conn, 'authenticated', owner):
            mark(conn, [(a, sam, v[a]), (b, sam, v[b]), (c, sam, v[c])])
    assert e.value.diag.sqlstate == 'PT409'
    named = json.loads(e.value.diag.message_detail)
    assert [x['name'] for x in named] == ['Lamp', 'Mixer'] and {x['id'] for x in named} == {str(b), str(c)}
    assert all(x['version'] == v[uuid.UUID(x['id'])] + 1 for x in named)
    with connect() as conn, as_role(conn, 'authenticated', owner):
        assert conn.execute('select count(*) from item_givers where item_id = any(%s) and thank_you_sent',
                            ([a, b, c],)).fetchone()[0] == 0
        assert versions(conn, [a])[a] == v[a]                                          # not touched at all


def test_another_owners_thing_is_refused_and_nothing_is_saved(admin, owner, other, category_id):
    with connect() as conn, as_role(conn, 'authenticated', other):
        kim = person(conn, 'Kim')
        theirs = thing(conn, category_id, 'Their gift', giver=kim, needed=True)
    with connect() as conn, as_role(conn, 'authenticated', owner):
        sam = person(conn, 'Sam')
        mine = thing(conn, category_id, 'My gift', giver=sam, needed=True)
    with connect() as conn, pytest.raises(psycopg.Error) as e:
        with as_role(conn, 'authenticated', owner):
            mark(conn, [(mine, sam, 1), (theirs, kim, 1)])
    assert e.value.diag.sqlstate == 'PT404'
    assert json.loads(e.value.diag.message_detail) == [{'item': str(theirs), 'person': str(kim)}]
    sent = dict(admin.execute('select item_id, thank_you_sent from item_givers where item_id in (%s, %s)',
                              (mine, theirs)).fetchall())
    assert sent == {mine: False, theirs: False}
    # A person who didn't give my thing is "not there" too.
    with connect() as conn, pytest.raises(psycopg.Error) as e:
        with as_role(conn, 'authenticated', owner):
            mark(conn, [(mine, person(conn, 'Nobody'), 1)])
    assert e.value.diag.sqlstate == 'PT404'
    # Plain SQL can't reach it either: RLS.
    with connect() as conn, as_role(conn, 'authenticated', owner):
        assert conn.execute('update item_givers set thank_you_sent = true where item_id = %s returning item_id',
                            (theirs,)).fetchall() == []


@pytest.mark.parametrize('items,sent,on,detail', [
    ([], True, None, 'count'),
    ('twice', True, None, 'repeated'),
    ('no-version', True, None, 'shape'),
    ('no-person', True, None, 'shape'),
    ('two-versions', True, None, 'versions'),
    ('one', None, None, 'sent'),
    ('one', True, 'future', 'date'),
])
def test_bad_calls_are_refused(owner, category_id, items, sent, on, detail):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        sam, kim = person(conn, 'Sam'), person(conn, 'Kim')
        it = thing(conn, category_id, 'Quilt', giver=[sam, kim], needed=True)
    one = {'item': str(it), 'person': str(sam), 'version': 1}
    body = {'twice': [one] * 2, 'no-version': [{'item': str(it), 'person': str(sam)}],
            'no-person': [{'item': str(it), 'version': 1}],
            'two-versions': [one, {'item': str(it), 'person': str(kim), 'version': 2}],
            'one': [one]}.get(items, items) if isinstance(items, str) else items
    when = date.today() + timedelta(days=5) if on == 'future' else on
    with connect() as conn, pytest.raises(psycopg.Error) as e:
        with as_role(conn, 'authenticated', owner):
            conn.execute('select mark_thank_yous(%s::jsonb, %s, %s)', (json.dumps(body), sent, when))
    assert e.value.diag.sqlstate == 'PT422' and e.value.diag.message_detail == detail


def test_closed_to_anon_and_needs_an_owner(admin, owner, category_id):
    with connect() as conn, pytest.raises(psycopg.errors.InsufficientPrivilege):
        with as_role(conn, 'anon'):
            conn.execute("select mark_thank_yous('[]'::jsonb, true, null)")
    with connect() as conn, pytest.raises(psycopg.Error) as e:
        with as_role(conn, 'service_role'):
            conn.execute("select mark_thank_yous('[]'::jsonb, true, null)")
    assert e.value.diag.sqlstate == 'PT404'


def test_a_mark_waits_for_a_merge_instead_of_deadlocking(admin, owner, category_id):
    """A merge holds the owner's lock and moves things in its own order. Without taking that lock first, a mark that
    locked the first thing and waited on the second, while the merge waited on the first, would deadlock (40P01).
    Here B plays a merge: it takes the lock and changes the second thing; the mark waits; B changes the first and
    commits. The mark then sees both changed and saves none (a conflict, never a deadlock)."""
    with connect() as conn, as_role(conn, 'authenticated', owner):
        sam = person(conn, 'Sam')
        first, second = sorted(thing(conn, category_id, n, giver=sam, needed=True) for n in ('A', 'B'))
        v = versions(conn, [first, second])
    b = connect()
    results = {}
    try:
        b.execute('set local role authenticated')
        b.execute("select set_config('request.jwt.claims', %s, true)", (json.dumps({'role': 'authenticated', 'sub': str(owner)}),))
        b.execute("select pg_advisory_xact_lock(hashtextextended('provenance.people.' || %s, 0))", (str(owner),))
        b.execute("update items set notes = 'merging' where id = %s", (second,))

        def run():
            with connect() as m:
                try:
                    with as_role(m, 'authenticated', owner):
                        mark(m, [(first, sam, v[first]), (second, sam, v[second])])
                    results['mark'] = 'ok'
                except psycopg.Error as e:
                    results['mark'] = e.diag.sqlstate

        t = threading.Thread(target=run)
        t.start()
        time.sleep(1.0)
        b.execute("update items set notes = 'merging' where id = %s", (first,))
        b.commit()
        t.join(20)
    finally:
        b.close()
    assert results == {'mark': 'PT409'}
    assert admin.execute('select count(*) from item_givers where item_id in (%s, %s) and thank_you_sent',
                         (first, second)).fetchone()[0] == 0
