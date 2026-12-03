"""F5 in the database: a box set is one release with several works, in order (release_works), made in one transaction
under the S12 lock; read-only to users like the rest of the shared catalog; and an item confirmed with it reads all
its films.
"""
import threading
import uuid

import psycopg
import pytest
from psycopg import errors
from psycopg.types.json import Jsonb

from conftest import as_role, connect, random_upc
from test_catalog import MAX, at_distance, direction, from_catalog, ref, vtext
from test_intake_confirm import confirm, item, ready_job, two_users  # noqa: F401 (fixtures)


@pytest.fixture
def made(admin):
    ids = {'releases': [], 'refs': []}
    yield ids
    admin.execute('delete from releases where id = any(%s)', (ids['releases'],))
    admin.execute('delete from works where catalog_ref = any(%s)', (ids['refs'],))


def films(conn, made, user, titles=('The Fellowship of the Ring', 'The Two Towers', 'The Return of the King')):
    """Catalog works for a set's films, as the API makes them before the release (work_from_catalog())."""
    out = []
    for t in titles:
        r = ref()
        made['refs'].append(r)
        out.append(from_catalog(conn, r, t, user, 2001)['id'])
    return out


def create_set(conn, made, title, work_ids, vector=None, *, fmt='4K UHD', barcode=None, user=None, declined=()):
    out = conn.execute(
        'select create_user_release(p_title => %s, p_format => %s, p_edition => null, p_barcode => %s, '
        'p_embedding => %s, p_work_id => null, p_new_work => null, p_created_by => %s, p_max_distance => %s, '
        'p_declined => %s, p_work_ids => %s)',
        (title, fmt, barcode, vtext(vector) if vector else None, user, MAX, list(declined),
         [str(w) for w in work_ids] if work_ids is not None else None),
    ).fetchone()[0]
    if out['release']:
        made['releases'].append(out['release']['id'])
    return out


def links(admin, release_id):
    return admin.execute('select w.title, rw.position from release_works rw join works w on w.id = rw.work_id '
                         'where rw.release_id = %s order by rw.position', (release_id,)).fetchall()


TRILOGY = [('The Fellowship of the Ring', 1), ('The Two Towers', 2), ('The Return of the King', 3)]


# --- one release, all its films, in order -------------------------------------------------------------------------

def test_a_set_release_links_every_film_in_order(make_user, made, admin):
    u = make_user('u')
    with connect() as conn, as_role(conn, 'service_role'):
        ids = films(conn, made, u)
        out = create_set(conn, made, 'The Lord of the Rings Trilogy', ids, direction(), user=u)
    assert out['status'] == 'created' and 'created_by' not in out['release']
    assert links(admin, out['release']['id']) == TRILOGY


def test_a_set_that_finds_a_similar_release_makes_nothing(make_user, made, admin):
    u = make_user('u')
    base = direction()
    with connect() as conn, as_role(conn, 'service_role'):
        ids = films(conn, made, u)
        first = create_set(conn, made, 'The Lord of the Rings Trilogy', ids, base, user=u)['release']
        again = create_set(conn, made, 'Lord of the Rings trilogy', ids[:2], at_distance(base, 0.01), user=u)
    assert again['status'] == 'similar' and again['release'] is None
    s = again['similar'][0]
    assert s['id'] == first['id'] and s['work_title'] == 'The Fellowship of the Ring'
    assert s['work_titles'] == [t for t, _ in TRILOGY]          # "use it?" shows every film of the box
    assert links(admin, first['id']) == TRILOGY


def test_a_barcode_set_keeps_the_films_it_was_first_given(make_user, made, admin):
    a, b = make_user('a'), make_user('b')
    code = '0' + random_upc()
    with connect() as conn, as_role(conn, 'service_role'):
        ids = films(conn, made, a)
        first = create_set(conn, made, 'Trilogy', ids, barcode=code, user=a)
        second = create_set(conn, made, 'Trilogy', list(reversed(ids[1:])), barcode=code, user=b)
    assert second['status'] == 'existing' and second['release']['id'] == first['release']['id']
    assert links(admin, first['release']['id']) == TRILOGY


@pytest.mark.parametrize('work_ids, also', [
    ('empty', {}),                                    # an empty set
    ('dup', {}),                                      # the same film twice
    ('one', {'p_work_id': True}),                     # a set and one work
    ('one', {'p_new_work': True}),                    # a set and "none of these"
])
def test_bad_sets_are_refused_and_nothing_is_made(make_user, made, admin, work_ids, also):
    u = make_user('u')
    title = f'Bad set {uuid.uuid4().hex[:6]}'
    with connect() as conn:
        with as_role(conn, 'service_role'):
            ids = films(conn, made, u, ('A', 'B'))
        wanted = {'empty': [], 'dup': [ids[0], ids[0]], 'one': ids}[work_ids]
        with pytest.raises(errors.InvalidParameterValue), as_role(conn, 'service_role'):
            conn.execute(
                'select create_user_release(p_title => %s, p_format => null, p_edition => null, p_barcode => null, '
                'p_embedding => null, p_work_id => %s, p_new_work => %s, p_created_by => %s, p_max_distance => %s, '
                'p_work_ids => %s)',
                (title, ids[0] if also.get('p_work_id') else None,
                 Jsonb({'title': 'x', 'kind': 'movie'}) if also.get('p_new_work') else None, u, MAX,
                 [str(w) for w in wanted]))
    assert admin.execute('select count(*) from releases where title = %s', (title,)).fetchone()[0] == 0


def test_positions_are_unique_within_a_release(make_user, made, admin):
    u = make_user('u')
    with connect() as conn, as_role(conn, 'service_role'):
        ids = films(conn, made, u, ('A', 'B'))
        rel = create_set(conn, made, 'Two films', ids[:1], direction(), user=u)['release']
    with pytest.raises(errors.UniqueViolation):
        admin.execute('insert into release_works (release_id, work_id, position) values (%s, %s, 1)', (rel['id'], ids[1]))
    with pytest.raises(errors.CheckViolation):
        admin.execute('insert into release_works (release_id, work_id, position) values (%s, %s, 0)', (rel['id'], ids[1]))


# --- link_release_works(): a barcode release with no works yet gets the set ---------------------------------------

def test_link_release_works_once_then_keeps_them(make_user, made, admin):
    u = make_user('u')
    with connect() as conn, as_role(conn, 'service_role'):
        ids = films(conn, made, u)
        rel = conn.execute('select create_user_release(%s, null, null, %s, null, null, null, %s, %s, %s)',
                           ('Barcode set', '0' + random_upc(), u, MAX, [])).fetchone()[0]['release']
        made['releases'].append(rel['id'])
        first = conn.execute('select link_release_works(%s, %s)', (rel['id'], ids)).fetchone()[0]
        second = conn.execute('select link_release_works(%s, %s)', (rel['id'], ids[:1])).fetchone()[0]
    assert first == {'work_ids': [str(i) for i in ids], 'linked': True}
    assert second == {'work_ids': [str(i) for i in ids], 'linked': False}
    assert links(admin, rel['id']) == TRILOGY


def test_unknown_release_is_404(make_user):
    with connect() as conn, pytest.raises(psycopg.Error) as e:
        with as_role(conn, 'service_role'):
            conn.execute('select link_release_works(%s, %s)', (uuid.uuid4(), [uuid.uuid4()]))
    assert e.value.sqlstate == 'PT404'


# --- two people confirming the same set at once -------------------------------------------------------------------

def _at_once(first, second):
    """Runs `first` in a transaction left open while `second` starts on another connection; returns both answers."""
    out = {}
    with connect() as conn_a, connect() as conn_b:
        with as_role(conn_a, 'service_role'):
            out['a'] = first(conn_a)

            def run_b():
                with as_role(conn_b, 'service_role'):
                    out['b'] = second(conn_b)

            t = threading.Thread(target=run_b)
            t.start()
            t.join(timeout=1)
            assert t.is_alive(), "B waits for A's lock"
        t.join(timeout=10)
    return out


def test_two_people_sharing_the_same_set_without_a_barcode_at_once(make_user, made, admin):
    a, b = make_user('a'), make_user('b')
    base = direction()
    with connect() as conn, as_role(conn, 'service_role'):
        ids = films(conn, made, a)
    out = _at_once(lambda c: create_set(c, made, 'The Lord of the Rings Trilogy', ids, base, user=a),
                   lambda c: create_set(c, made, 'Lord of the Rings Trilogy', ids, at_distance(base, 0.01), user=b))
    assert out['a']['status'] == 'created'
    assert out['b']['status'] == 'similar' and out['b']['similar'][0]['id'] == out['a']['release']['id']
    assert out['b']['similar'][0]['work_titles'] == [t for t, _ in TRILOGY]
    assert links(admin, out['a']['release']['id']) == TRILOGY


def test_two_people_sharing_the_same_barcode_set_at_once(make_user, made, admin):
    a, b = make_user('a'), make_user('b')
    code = '0' + random_upc()
    with connect() as conn, as_role(conn, 'service_role'):
        ids = films(conn, made, a)
    out = _at_once(lambda c: create_set(c, made, 'Trilogy', ids, barcode=code, user=a),
                   lambda c: create_set(c, made, 'Trilogy', ids[::-1], barcode=code, user=b))
    assert out['a']['status'] == 'created' and out['b']['status'] == 'existing'
    assert out['a']['release']['id'] == out['b']['release']['id']
    assert links(admin, out['a']['release']['id']) == TRILOGY      # one list, A's order, no twin links


def test_two_people_linking_a_set_to_one_release_at_once(make_user, made, admin):
    a, b = make_user('a'), make_user('b')
    with connect() as conn, as_role(conn, 'service_role'):
        ids = films(conn, made, a)
        other = films(conn, made, b, ('Something else',))
        rel = conn.execute('select create_user_release(%s, null, null, %s, null, null, null, %s, %s, %s)',
                           ('Contested set', '0' + random_upc(), a, MAX, [])).fetchone()[0]['release']
        made['releases'].append(rel['id'])
    q = 'select link_release_works(%s, %s)'
    out = _at_once(lambda c: c.execute(q, (rel['id'], ids)).fetchone()[0],
                   lambda c: c.execute(q, (rel['id'], other)).fetchone()[0])
    assert out['a']['linked'] and not out['b']['linked'] and out['b']['work_ids'] == [str(i) for i in ids]
    assert links(admin, rel['id']) == TRILOGY


# --- confirm: the item gets the set release, and its owner reads all its films ------------------------------------

def test_confirm_with_a_set_release_and_the_owner_reads_every_film(admin, made, two_users, ready_job, category_id):
    a, _ = two_users
    with connect() as conn, as_role(conn, 'service_role'):
        ids = films(conn, made, a)
        rel = create_set(conn, made, 'The Lord of the Rings Trilogy', ids, direction(), user=a)['release']
    job, _ = ready_job(a)
    rows = confirm(a, job, [item(category_id, 'LOTR trilogy', release_id=rel['id'])])
    assert admin.execute('select release_id from items where id = %s', (rows[0][0],)).fetchone()[0] == uuid.UUID(rel['id'])
    with connect() as conn, as_role(conn, 'authenticated', a):
        got = conn.execute(
            'select w.title, w.catalog_ref is not null from items i join release_works rw on rw.release_id = i.release_id '
            'join works w on w.id = rw.work_id where i.id = %s order by rw.position', (rows[0][0],)).fetchall()
    assert got == [(t, True) for t, _ in TRILOGY]


# --- RLS and grants: shared catalog facts, read-only to users -----------------------------------------------------

def test_users_read_a_sets_links_but_anon_does_not(make_user, made):
    u = make_user('u')
    with connect() as conn, as_role(conn, 'service_role'):
        ids = films(conn, made, u)
        rel = create_set(conn, made, 'Readable set', ids, direction(), user=u)['release']
    other = make_user('other')
    with connect() as conn, as_role(conn, 'authenticated', other):     # any signed-in user: shared catalog facts
        assert conn.execute('select count(*) from release_works where release_id = %s', (rel['id'],)).fetchone()[0] == 3
    with connect() as conn, pytest.raises(errors.InsufficientPrivilege), as_role(conn, 'anon'):
        conn.execute('select * from release_works limit 1')


@pytest.mark.parametrize('sql', [
    'insert into release_works (release_id, work_id, position) select release_id, work_id, 9 from release_works limit 1',
    'update release_works set position = position',
    'delete from release_works',
    'select link_release_works(gen_random_uuid(), array[gen_random_uuid()])',
    "select create_user_release('x', null, null, null, null, null, null, null, 0.1, '{}', array[gen_random_uuid()])",
])
@pytest.mark.parametrize('role', ['authenticated', 'anon'])
def test_users_cannot_write_set_links(make_user, sql, role):
    u = make_user('u')
    with connect() as conn, pytest.raises(errors.InsufficientPrivilege):
        with as_role(conn, role, u if role == 'authenticated' else None):
            conn.execute(sql)


def test_who_made_a_set_stays_hidden(make_user, made):
    u = make_user('u')
    with connect() as conn, as_role(conn, 'service_role'):
        ids = films(conn, made, u)
        create_set(conn, made, 'Hidden maker', ids, direction(), user=u)
    with connect() as conn, pytest.raises(errors.InsufficientPrivilege), as_role(conn, 'authenticated', u):
        conn.execute('select w.created_by from release_works rw join works w on w.id = rw.work_id limit 1')
