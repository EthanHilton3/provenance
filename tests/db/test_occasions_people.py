"""S14b in the database: merging occasions and people (every item moves, the merged row goes, nothing is left
pointing at it; another owner's rows and a self-merge are refused), deleting one keeps its things, the people list's
counts, and the rows an occasion's or a person's page shows (main photo, version, who needs a thank-you; CK2's rule,
tested in full in test_thank_yous.py)."""
import json
import threading
import time
import uuid

import psycopg
import pytest

from conftest import as_role, connect


@pytest.fixture
def owner(make_user):
    return make_user('host')


@pytest.fixture
def other(make_user):
    return make_user('guest')


def occasion(conn, name, kind='wedding'):
    return conn.execute('insert into occasions (name, kind) values (%s, %s) returning id', (name, kind)).fetchone()[0]


def person(conn, name):
    return conn.execute('insert into people (name) values (%s) returning id', (name,)).fetchone()[0]


def thing(conn, category_id, name, occ=None, giver=None, sent=False):
    """A thing, and (G1) its giver as an item_givers row."""
    it = conn.execute('insert into items (name, category_id, occasion_id) values (%s, %s, %s) returning id',
                      (name, category_id, occ)).fetchone()[0]
    if giver:
        conn.execute('insert into item_givers (item_id, person_id, thank_you_sent) values (%s, %s, %s)', (it, giver, sent))
    return it


def givers(db, item):
    return [r[0] for r in db.execute('select person_id from item_givers where item_id = %s order by position, person_id',
                                     (item,)).fetchall()]


def refused(sqlstate, detail=None):
    def check(exc):
        return exc.value.diag.sqlstate == sqlstate and (detail is None or exc.value.diag.message_detail == detail)
    return check


def test_merging_occasions_moves_every_item_and_drops_the_merged_one(admin, owner, category_id):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        keep, merged = occasion(conn, 'Our wedding'), occasion(conn, 'Wedding')
        a = thing(conn, category_id, 'Toaster', merged)
        b = thing(conn, category_id, 'Quilt', merged)
        c = thing(conn, category_id, 'Mixer', keep)
        moved = conn.execute('select merge_occasions(%s, %s)', (keep, merged)).fetchone()[0]
    assert moved == 2
    rows = dict(admin.execute('select id, occasion_id from items where id = any(%s)', ([a, b, c],)).fetchall())
    assert set(rows.values()) == {keep}
    assert admin.execute('select count(*) from occasions where id = %s', (merged,)).fetchone()[0] == 0
    assert admin.execute('select count(*) from items where occasion_id = %s', (merged,)).fetchone()[0] == 0


def test_merging_occasions_moves_the_intake_jobs_too(admin, owner):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        keep, merged = occasion(conn, 'Christmas 2025'), occasion(conn, 'Christmas')
    job = admin.execute('insert into intake_jobs (owner_id, occasion_id) values (%s, %s) returning id',
                        (owner, merged)).fetchone()[0]
    with connect() as conn, as_role(conn, 'authenticated', owner):
        conn.execute('select merge_occasions(%s, %s)', (keep, merged))
    assert admin.execute('select occasion_id from intake_jobs where id = %s', (job,)).fetchone()[0] == keep


def test_merging_people_moves_every_gift(admin, owner, category_id):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        keep, merged = person(conn, 'Grandma'), person(conn, 'Grandma Jo')
        a = thing(conn, category_id, 'Quilt', giver=merged)
        b = thing(conn, category_id, 'Vase', giver=keep)
        assert conn.execute('select merge_people(%s, %s)', (keep, merged)).fetchone()[0] == 1
    assert givers(admin, a) == [keep] and givers(admin, b) == [keep]
    assert admin.execute('select count(*) from people where id = %s', (merged,)).fetchone()[0] == 0


@pytest.mark.parametrize('fn,make', [('merge_occasions', occasion), ('merge_people', person)])
def test_a_row_is_never_merged_into_itself(owner, fn, make):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        one = make(conn, 'Same')
        with pytest.raises(psycopg.Error) as exc:
            conn.execute(f'select {fn}(%s, %s)', (one, one))
        assert refused('PT422', 'same')(exc)


@pytest.mark.parametrize('fn,make,col', [('merge_occasions', occasion, 'occasion_id'), ('merge_people', person, 'giver_id')])
def test_another_owners_row_is_not_there(admin, owner, other, category_id, fn, make, col):
    """Neither way round: their row into mine, or mine into theirs. Nothing moves and nothing is deleted."""
    with connect() as conn, as_role(conn, 'authenticated', other):
        theirs = make(conn, 'Theirs')
        their_item = thing(conn, category_id, 'Their thing', **({'occ': theirs} if col == 'occasion_id' else {'giver': theirs}))
    with connect() as conn, as_role(conn, 'authenticated', owner):
        mine = make(conn, 'Mine')
    for keep, merged in ((mine, theirs), (theirs, mine)):
        with connect() as conn:
            with pytest.raises(psycopg.Error) as exc, as_role(conn, 'authenticated', owner):
                conn.execute(f'select {fn}(%s, %s)', (keep, merged))
            assert refused('PT404')(exc)
    table = 'occasions' if fn == 'merge_occasions' else 'people'
    assert admin.execute(f'select count(*) from {table} where id = any(%s)', ([mine, theirs],)).fetchone()[0] == 2
    if col == 'giver_id':
        assert givers(admin, their_item) == [theirs]
    else:
        assert admin.execute(f'select {col} from items where id = %s', (their_item,)).fetchone()[0] == theirs


def test_the_service_role_cant_merge_without_an_owner(admin, owner):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        a, b = occasion(conn, 'A'), occasion(conn, 'B')
    with connect() as conn:
        with pytest.raises(psycopg.Error) as exc, as_role(conn, 'service_role'):
            conn.execute('select merge_occasions(%s, %s)', (a, b))
        assert refused('PT404')(exc)


def test_merge_and_its_helper_are_closed_to_anon(owner):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        a, b = occasion(conn, 'A'), occasion(conn, 'B')
    for sql in ('select merge_occasions(%s, %s)', 'select merge_people(%s, %s)', 'select move_intake_occasion(%s, %s)'):
        with connect() as conn:
            with pytest.raises(psycopg.errors.InsufficientPrivilege), as_role(conn, 'anon'):
                conn.execute(sql, (a, b))


def test_move_intake_occasion_takes_only_my_own_occasions(admin, owner, other):
    """It is security definer (only the server writes intake jobs), so it checks both occasions are the caller's, even
    inside a merge (the flag the merge sets is faked here to reach that check)."""
    with connect() as conn, as_role(conn, 'authenticated', owner):
        mine = occasion(conn, 'Mine')
    with connect() as conn, as_role(conn, 'authenticated', other):
        theirs = occasion(conn, 'Theirs')
    their_job = admin.execute('insert into intake_jobs (owner_id, occasion_id) values (%s, %s) returning id',
                              (other, theirs)).fetchone()[0]
    for src, dst in ((theirs, mine), (mine, theirs)):
        with connect() as conn:
            with pytest.raises(psycopg.Error) as exc, as_role(conn, 'authenticated', owner):
                conn.execute("select set_config('provenance.merging', %s, true)", (str(src),))
                conn.execute('select move_intake_occasion(%s, %s)', (src, dst))
            assert refused('PT404')(exc)
    assert admin.execute('select occasion_id from intake_jobs where id = %s', (their_job,)).fetchone()[0] == theirs


def test_move_intake_occasion_is_refused_outside_a_merge(admin, owner):
    """Review: a signed-in user could call it directly. Now only merge_occasions() can (its transaction-local flag)."""
    with connect() as conn, as_role(conn, 'authenticated', owner):
        a, b = occasion(conn, 'A'), occasion(conn, 'B')
    job = admin.execute('insert into intake_jobs (owner_id, occasion_id) values (%s, %s) returning id', (owner, a)).fetchone()[0]
    with connect() as conn:
        with pytest.raises(psycopg.errors.InsufficientPrivilege), as_role(conn, 'authenticated', owner):
            conn.execute('select move_intake_occasion(%s, %s)', (a, b))
    with connect() as conn:   # a flag for another occasion doesn't open it either
        with pytest.raises(psycopg.errors.InsufficientPrivilege), as_role(conn, 'authenticated', owner):
            conn.execute("select set_config('provenance.merging', %s, true)", (str(b),))
            conn.execute('select move_intake_occasion(%s, %s)', (a, b))
    assert admin.execute('select occasion_id from intake_jobs where id = %s', (job,)).fetchone()[0] == a
    with connect() as conn, as_role(conn, 'authenticated', owner):   # the merge itself still moves it, and clears the flag
        conn.execute('select merge_occasions(%s, %s)', (b, a))
        assert conn.execute("select current_setting('provenance.merging', true)").fetchone()[0] == ''
    assert admin.execute('select occasion_id from intake_jobs where id = %s', (job,)).fetchone()[0] == b


def test_two_merges_at_once_one_way_and_the_other_dont_deadlock(admin, owner, category_id):
    """A into B and B into A at the same moment: the owner's lock makes them run one after the other. The second finds
    its row gone and is refused; every thing ends up on the one occasion left."""
    with connect() as conn, as_role(conn, 'authenticated', owner):
        a, b = occasion(conn, 'A'), occasion(conn, 'B')
        items = [thing(conn, category_id, f'T{n}', a if n % 2 else b) for n in range(6)]
    results, barrier = {}, threading.Barrier(2)

    def run(keep, merged, key):
        with connect() as conn:
            try:
                with as_role(conn, 'authenticated', owner):
                    barrier.wait()
                    conn.execute('select merge_occasions(%s, %s)', (keep, merged))
                results[key] = 'ok'
            except psycopg.Error as e:
                results[key] = e.diag.sqlstate

    threads = [threading.Thread(target=run, args=(a, b, 'ab')), threading.Thread(target=run, args=(b, a, 'ba'))]
    for t in threads:
        t.start()
    for t in threads:
        t.join(20)
    assert sorted(results.values()) == ['PT404', 'ok']
    left = admin.execute('select id from occasions where id = any(%s)', ([a, b],)).fetchall()
    assert len(left) == 1
    assert {r[0] for r in admin.execute('select occasion_id from items where id = any(%s)', (items,)).fetchall()} == {left[0][0]}


def test_deleting_an_occasion_or_a_person_keeps_the_things(admin, owner, category_id):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        occ, giver = occasion(conn, 'Birthday 2022', 'birthday'), person(conn, 'Sam')
        it = thing(conn, category_id, 'Lego set', occ, giver)
        conn.execute('delete from occasions where id = %s', (occ,))
        conn.execute('delete from people where id = %s', (giver,))
    row = admin.execute('select occasion_id, owner_id from items where id = %s', (it,)).fetchone()
    assert row == (None, owner) and givers(admin, it) == []


def test_people_summaries_count_gifts_and_thanks_left(owner, other, category_id):
    with connect() as conn, as_role(conn, 'authenticated', other):
        person(conn, 'Not mine')
    with connect() as conn, as_role(conn, 'authenticated', owner):
        wed, heir = occasion(conn, 'Our wedding'), occasion(conn, 'From Grandpa', 'inherited')
        grandma, zed = person(conn, 'grandma'), person(conn, 'Zed')
        thing(conn, category_id, 'Quilt', wed, grandma)
        thing(conn, category_id, 'Plates', wed, grandma, sent=True)
        thing(conn, category_id, 'Watch', heir, grandma)            # an inheritance's switch is off
        thing(conn, category_id, 'Card', None, grandma)              # CK2: no occasion and no choice of its own: none
        rows = conn.execute('select name, things, from_them, with_group, thanks_to_send from people_summaries()').fetchall()
    assert rows == [('grandma', 4, 4, 0, 1), ('Zed', 0, 0, 0, 0)]


def test_an_occasions_and_a_persons_rows(owner, category_id):
    with connect() as conn, as_role(conn, 'authenticated', owner):
        wed, heir = occasion(conn, 'Our wedding'), occasion(conn, 'Estate', 'inherited')
        sam = person(conn, 'Sam')
        quilt = thing(conn, category_id, 'Quilt', wed, sam)
        mixer = thing(conn, category_id, 'Mixer', wed)
        watch = thing(conn, category_id, 'Watch', heir, sam)
        path = f'{owner}/{uuid.uuid4()}.jpg'
        conn.execute('insert into photos (item_id, storage_path, position) values (%s, %s, 1), (%s, %s, 0)',
                     (quilt, f'{owner}/second.jpg', quilt, path))
        conn.execute('update items set name = name where id = %s', (quilt,))   # version 2
        cur = conn.execute('select * from occasion_things(%s)', (wed,))
        cols = [d.name for d in cur.description]
        at_wedding = {r[cols.index('name')]: dict(zip(cols, r)) for r in cur.fetchall()}
        cur = conn.execute('select * from person_things(%s)', (sam,))
        from_sam = {r[cols.index('name')]: dict(zip(cols, r)) for r in cur.fetchall()}
        assert conn.execute('select count(*) from grouping_things(null, null, null)').fetchone()[0] == 0
        assert conn.execute('select count(*) from occasion_things(null)').fetchone()[0] == 0
    assert set(at_wedding) == {'Quilt', 'Mixer'} and set(from_sam) == {'Quilt', 'Watch'}
    q = at_wedding['Quilt']
    assert (q['storage_path'], q['version'], q['occasion_name'], q['needs_thank_you']) == (path, 2, 'Our wedding', True)
    assert [(g['name'], g['group'], g['sent'], g['to_send']) for g in q['givers']] == [('Sam', None, False, True)]
    assert at_wedding['Mixer']['needs_thank_you'] is False and from_sam['Watch']['needs_thank_you'] is False
    assert at_wedding['Mixer']['item_id'] == mixer and from_sam['Watch']['item_id'] == watch


def test_another_owners_occasion_shows_nothing(owner, other, category_id):
    with connect() as conn, as_role(conn, 'authenticated', other):
        theirs = occasion(conn, 'Their wedding')
        thing(conn, category_id, 'Their gift', theirs)
    with connect() as conn, as_role(conn, 'authenticated', owner):
        assert conn.execute('select count(*) from occasion_things(%s)', (theirs,)).fetchone()[0] == 0


@pytest.mark.parametrize('kind,hold', [('occasion', 'item'), ('occasion', 'job'), ('person', 'item')])
def test_a_merge_and_an_item_save_at_once_dont_deadlock(admin, owner, category_id, kind, hold):
    """Review (reproduced twice): the merge locked both rows FOR UPDATE, so a save holding an item (or a review card's
    confirm holding its intake job) that then pointed a thing at the occasion or person waited on the merge's lock while
    the merge waited on its row: 40P01. Now the rows are locked FOR NO KEY UPDATE, which a foreign key check passes.
    B holds its row, the merge starts and waits, B writes the occasion or person to a thing and commits: both succeed and
    nothing is left on the merged row."""
    col, make, fn = (('occasion_id', occasion, 'merge_occasions') if kind == 'occasion'
                     else ('giver_id', person, 'merge_people'))
    with connect() as conn, as_role(conn, 'authenticated', owner):
        keep, merged = make(conn, 'Keep'), make(conn, 'Merged')
        if kind == 'occasion':
            it = conn.execute(f'insert into items (name, category_id, {col}) values (%s, %s, %s) returning id',
                              ('Held', category_id, merged)).fetchone()[0]
        else:   # G1: the giver is an item_givers row; a second thing gets one while the merge waits
            it = thing(conn, category_id, 'Held', giver=merged)
            later = thing(conn, category_id, 'Later')
    job = admin.execute('insert into intake_jobs (owner_id, occasion_id) values (%s, %s) returning id',
                        (owner, merged if kind == 'occasion' else None)).fetchone()[0]
    b = connect()
    results = {}
    try:
        if hold == 'item':
            b.execute('set local role authenticated')
            b.execute("select set_config('request.jwt.claims', %s, true)", (json.dumps({'role': 'authenticated', 'sub': str(owner)}),))
            b.execute("update items set notes = 'editing' where id = %s", (it,))
        else:   # a review card's confirm holds its job (the server's role)
            b.execute('select 1 from intake_jobs where id = %s for update', (job,))

        def run():
            with connect() as m:
                try:
                    with as_role(m, 'authenticated', owner):
                        m.execute(f'select {fn}(%s, %s)', (keep, merged))
                    results['merge'] = 'ok'
                except psycopg.Error as e:
                    results['merge'] = e.diag.sqlstate

        t = threading.Thread(target=run)
        t.start()
        time.sleep(1.0)            # the merge is now waiting on B's row
        try:
            if hold == 'item' and kind == 'person':
                b.execute('insert into item_givers (item_id, person_id) values (%s, %s)', (later, merged))
            elif hold == 'item':
                b.execute(f'update items set {col} = %s where id = %s', (keep, it))
            else:
                b.execute(f'insert into items (owner_id, name, category_id, {col}) values (%s, %s, %s, %s)',
                          (owner, 'Confirmed', category_id, merged))
            b.commit()
            results['save'] = 'ok'
        except psycopg.Error as e:
            b.rollback()
            results['save'] = e.diag.sqlstate
        t.join(20)
    finally:
        b.close()
    assert results == {'merge': 'ok', 'save': 'ok'}
    if kind == 'person':
        assert admin.execute('select count(*) from item_givers where person_id = %s', (merged,)).fetchone()[0] == 0
        assert givers(admin, it) == [keep] and givers(admin, later) == [keep]
    else:
        assert admin.execute(f'select count(*) from items where {col} = %s', (merged,)).fetchone()[0] == 0
        assert admin.execute(f'select count(*) from items where owner_id = %s and {col} is null', (owner,)).fetchone()[0] == 0
    if kind == 'occasion':
        assert admin.execute('select occasion_id from intake_jobs where id = %s', (job,)).fetchone()[0] == keep
