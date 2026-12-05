"""R1 in the database: full price (MSRP) on the shared release. Filled once by the service role only
(set_release_msrp(), or create_user_release() for a new release), then kept; both or neither of price and currency;
never negative; every signed-in user reads it like the other release facts; anon reads nothing; and what I paid, who
gave it and the occasion stay on my private item. Prices here are made up.
"""
import threading
import uuid
from decimal import Decimal

import psycopg
import pytest
from psycopg import errors

from conftest import as_role, connect, random_upc
from test_catalog import MAX, at_distance, direction, made, vtext  # noqa: F401 (fixture)
from test_intake_confirm import confirm, item, ready_job, two_users  # noqa: F401 (fixtures)


def release(conn, made, title='A 4K steelbook', *, barcode=None, vector=None, user=None, msrp=None, currency='USD'):
    out = conn.execute(
        'select create_user_release(p_title => %s, p_format => %s, p_edition => null, p_barcode => %s, '
        'p_embedding => %s, p_work_id => null, p_new_work => null, p_created_by => %s, p_max_distance => %s, '
        'p_msrp => %s, p_msrp_currency => %s)',
        (title, '4K UHD', barcode, vtext(vector) if vector else None, user, MAX, msrp, currency),
    ).fetchone()[0]
    if out['release']:
        made['releases'].append(out['release']['id'])
    return out


def set_msrp(conn, release_id, amount, currency='USD'):
    return conn.execute('select set_release_msrp(%s, %s, %s)', (release_id, amount, currency)).fetchone()[0]


def msrp_of(admin, release_id):
    return admin.execute('select msrp, msrp_currency from releases where id = %s', (release_id,)).fetchone()


# --- filled once, then kept ---------------------------------------------------------------------------------------

def test_a_release_gets_its_full_price_once_and_keeps_it(make_user, made, admin):
    u = make_user('u')
    with connect() as conn, as_role(conn, 'service_role'):
        rel = release(conn, made, barcode='0' + random_upc(), user=u)['release']
        assert rel['msrp'] is None and rel['msrp_currency'] is None
        first = set_msrp(conn, rel['id'], Decimal('59.99'))
        second = set_msrp(conn, rel['id'], Decimal('19.99'), 'CAD')
    assert first == {'msrp': 59.99, 'msrp_currency': 'USD', 'set': True}
    assert second == {'msrp': 59.99, 'msrp_currency': 'USD', 'set': False}     # kept, and the answer says so
    assert msrp_of(admin, rel['id']) == (Decimal('59.99'), 'USD')


def test_the_currency_defaults_to_usd_and_is_read_as_capitals(make_user, made, admin):
    u = make_user('u')
    with connect() as conn, as_role(conn, 'service_role'):
        a = release(conn, made, barcode='0' + random_upc(), user=u)['release']
        b = release(conn, made, barcode='0' + random_upc(), user=u)['release']
        conn.execute('select set_release_msrp(%s, 10)', (a['id'],))
        set_msrp(conn, b['id'], Decimal('12.50'), ' eur ')
    assert msrp_of(admin, a['id']) == (Decimal('10.00'), 'USD')
    assert msrp_of(admin, b['id']) == (Decimal('12.50'), 'EUR')


def test_a_full_price_of_zero_is_refused(make_user, made, admin):
    """R1 review: a full price can't be corrected, so a 0 (a gift typed in the wrong field) is never stored."""
    u = make_user('u')
    with connect() as conn, as_role(conn, 'service_role'):
        rel = release(conn, made, barcode='0' + random_upc(), user=u)['release']
    with connect() as conn, pytest.raises(psycopg.Error) as e:
        with as_role(conn, 'service_role'):
            set_msrp(conn, rel['id'], 0)
    assert e.value.sqlstate == '22023'
    assert msrp_of(admin, rel['id']) == (None, None)
    with connect() as conn, as_role(conn, 'service_role'):
        assert set_msrp(conn, rel['id'], Decimal('0.01'))['set'] is True        # the smallest real price
        assert set_msrp(conn, rel['id'], Decimal('1000000'))['set'] is False    # the largest, refused only as kept


@pytest.mark.parametrize('amount, currency', [
    (Decimal('-0.01'), 'USD'), (Decimal('1.234'), 'USD'), (Decimal('100000000'), 'USD'), (None, 'USD'),
    (Decimal('0'), 'USD'), (Decimal('1000000.01'), 'USD'),                       # R1 review: more than 0, at most 1,000,000
    (Decimal('5'), 'US'), (Decimal('5'), 'U1D'), (Decimal('5'), 'DOLLARS'), (Decimal('5'), ''),
])
def test_bad_full_prices_are_refused_and_nothing_is_set(make_user, made, admin, amount, currency):
    u = make_user('u')
    with connect() as conn, as_role(conn, 'service_role'):
        rel = release(conn, made, barcode='0' + random_upc(), user=u)['release']
    with connect() as conn, pytest.raises(psycopg.Error) as e:
        with as_role(conn, 'service_role'):
            set_msrp(conn, rel['id'], amount, currency)
    assert e.value.sqlstate == '22023'
    assert msrp_of(admin, rel['id']) == (None, None)


def test_unknown_release_is_404():
    with connect() as conn, pytest.raises(psycopg.Error) as e:
        with as_role(conn, 'service_role'):
            set_msrp(conn, uuid.uuid4(), 5)
    assert e.value.sqlstate == 'PT404'


@pytest.mark.parametrize('sql', [
    "update releases set msrp = 5 where id = %s",                                  # a price with no currency
    "update releases set msrp_currency = 'USD' where id = %s",                     # a currency with no price
    "update releases set msrp = -1, msrp_currency = 'USD' where id = %s",          # negative
    "update releases set msrp = 5, msrp_currency = 'usd' where id = %s",           # not an ISO 4217 code
    "update releases set msrp = 0, msrp_currency = 'USD' where id = %s",           # R1 review: 0 is no full price
    "update releases set msrp = 1000000.01, msrp_currency = 'USD' where id = %s",  # R1 review: over the bound
])
def test_the_table_holds_both_or_neither_and_never_negative(make_user, made, admin, sql):
    u = make_user('u')
    with connect() as conn, as_role(conn, 'service_role'):
        rel = release(conn, made, barcode='0' + random_upc(), user=u)['release']
    with pytest.raises(errors.CheckViolation):
        admin.execute(sql, (rel['id'],))


# --- create_user_release() takes it too ---------------------------------------------------------------------------

def test_a_new_release_starts_with_its_full_price(make_user, made, admin):
    u = make_user('u')
    with connect() as conn, as_role(conn, 'service_role'):
        out = release(conn, made, 'New with a price', vector=direction(), user=u, msrp=Decimal('39.99'), currency='GBP')
    assert out['status'] == 'created'
    assert out['release']['msrp'] == 39.99 and out['release']['msrp_currency'] == 'GBP'
    assert 'created_by' not in out['release'] and 'embedding' not in out['release']
    assert msrp_of(admin, out['release']['id']) == (Decimal('39.99'), 'GBP')


def test_an_existing_barcode_release_keeps_its_full_price_or_gets_one(make_user, made, admin):
    a, b = make_user('a'), make_user('b')
    priced, bare = '0' + random_upc(), '0' + random_upc()
    with connect() as conn, as_role(conn, 'service_role'):
        release(conn, made, barcode=priced, user=a, msrp=Decimal('59.99'))
        release(conn, made, barcode=bare, user=a)
        kept = release(conn, made, barcode=priced, user=b, msrp=Decimal('9.99'), currency='EUR')
        filled = release(conn, made, barcode=bare, user=b, msrp=Decimal('24.00'))
    assert kept['status'] == 'existing' and kept['release']['msrp'] == 59.99 and kept['release']['msrp_currency'] == 'USD'
    assert filled['status'] == 'existing' and filled['release']['msrp'] == 24.0


def test_a_similar_release_makes_nothing_and_sets_no_price(make_user, made, admin):
    u = make_user('u')
    base = direction()
    with connect() as conn, as_role(conn, 'service_role'):
        first = release(conn, made, 'Close twin', vector=base, user=u)['release']
        again = release(conn, made, 'Close twin', vector=at_distance(base, 0.01), user=u, msrp=Decimal('5'))
    assert again['status'] == 'similar' and again['release'] is None
    assert msrp_of(admin, first['id']) == (None, None)


@pytest.mark.parametrize('amount, currency', [(Decimal('-1'), 'USD'), (Decimal('1.001'), 'USD'), (Decimal('1'), 'X'),
                                              (Decimal('0'), 'USD'), (Decimal('1000001'), 'USD')])
def test_create_user_release_refuses_a_bad_full_price(make_user, made, amount, currency):
    u = make_user('u')
    with connect() as conn, pytest.raises(psycopg.Error) as e:
        with as_role(conn, 'service_role'):
            release(conn, made, barcode='0' + random_upc(), user=u, msrp=amount, currency=currency)
    assert e.value.sqlstate == '22023'


# --- two people filling it at once ---------------------------------------------------------------------------------

def test_two_people_filling_one_full_price_at_once_give_it_one(make_user, made, admin):
    u = make_user('u')
    with connect() as conn, as_role(conn, 'service_role'):
        rel = release(conn, made, barcode='0' + random_upc(), user=u)['release']
    out = {}
    with connect() as conn_a, connect() as conn_b:
        with as_role(conn_a, 'service_role'):
            out['a'] = set_msrp(conn_a, rel['id'], Decimal('59.99'))

            def run_b():
                with as_role(conn_b, 'service_role'):
                    out['b'] = set_msrp(conn_b, rel['id'], Decimal('49.99'), 'CAD')

            t = threading.Thread(target=run_b)
            t.start()
            t.join(timeout=1)
            assert t.is_alive(), "B waits for A's row lock"
        t.join(timeout=10)
    assert out['a']['set'] is True
    assert out['b'] == {'msrp': 59.99, 'msrp_currency': 'USD', 'set': False}
    assert msrp_of(admin, rel['id']) == (Decimal('59.99'), 'USD')


# --- who may read and write it -------------------------------------------------------------------------------------

def test_every_signed_in_user_reads_the_full_price_but_anon_does_not(make_user, made):
    u, other = make_user('u'), make_user('other')
    with connect() as conn, as_role(conn, 'service_role'):
        rel = release(conn, made, barcode='0' + random_upc(), user=u, msrp=Decimal('59.99'))['release']
    with connect() as conn, as_role(conn, 'authenticated', other):
        assert conn.execute('select msrp, msrp_currency from releases where id = %s',
                            (rel['id'],)).fetchone() == (Decimal('59.99'), 'USD')
    with connect() as conn, pytest.raises(errors.InsufficientPrivilege), as_role(conn, 'anon'):
        conn.execute('select msrp from releases limit 1')


@pytest.mark.parametrize('sql', [
    'select set_release_msrp(gen_random_uuid(), 5)',
    "select set_release_msrp(gen_random_uuid(), 5, 'USD')",
    "select create_user_release('x', null, null, null, null, null, null, null, 0.1, '{}', null, 5, 'USD')",
    "update releases set msrp = 5, msrp_currency = 'USD'",
    "update releases set msrp = null, msrp_currency = null",
])
@pytest.mark.parametrize('role', ['authenticated', 'anon'])
def test_users_cannot_write_the_full_price(make_user, sql, role):
    u = make_user('u')
    with connect() as conn, pytest.raises(errors.InsufficientPrivilege):
        with as_role(conn, role, u if role == 'authenticated' else None):
            conn.execute(sql)


def test_who_made_a_release_stays_hidden(make_user, made):
    u = make_user('u')
    with connect() as conn, as_role(conn, 'service_role'):
        release(conn, made, barcode='0' + random_upc(), user=u, msrp=Decimal('5'))
    with connect() as conn, pytest.raises(errors.InsufficientPrivilege), as_role(conn, 'authenticated', u):
        conn.execute('select created_by, msrp from releases limit 1')


def test_what_i_paid_who_gave_it_and_the_occasion_stay_mine(admin, made, two_users, ready_job, category_id):
    a, b = two_users
    with connect() as conn, as_role(conn, 'service_role'):
        rel = release(conn, made, barcode='0' + random_upc(), user=a, msrp=Decimal('59.99'))['release']
    with connect() as conn, as_role(conn, 'authenticated', a):
        person = conn.execute("insert into people (name) values ('A made-up aunt') returning id").fetchone()[0]
        occasion = conn.execute("insert into occasions (name) values ('A made-up birthday') returning id").fetchone()[0]
    job, _ = ready_job(a)
    rows = confirm(a, job, [item(category_id, 'Steelbook', release_id=rel['id'], price_paid=39.99,
                                 givers=[{'person': str(person)}], occasion_id=str(occasion))])
    assert admin.execute('select price_paid from items where id = %s', (rows[0][0],)).fetchone()[0] == Decimal('39.99')
    assert admin.execute('select person_id from item_givers where item_id = %s', (rows[0][0],)).fetchone()[0] == person
    with connect() as conn, as_role(conn, 'authenticated', b):     # the other owner of the same release
        assert conn.execute('select count(*) from item_givers where item_id = %s', (rows[0][0],)).fetchone()[0] == 0
        assert conn.execute('select count(*) from items where release_id = %s', (rel['id'],)).fetchone()[0] == 0
        assert conn.execute('select count(*) from people where id = %s', (person,)).fetchone()[0] == 0
        assert conn.execute('select count(*) from occasions where id = %s', (occasion,)).fetchone()[0] == 0
        assert conn.execute('select msrp from releases where id = %s', (rel['id'],)).fetchone()[0] == Decimal('59.99')
    # The release itself holds catalog facts only: no column for a price paid, a giver or an occasion.
    cols = {r[0] for r in admin.execute("select column_name from information_schema.columns "
                                        "where table_schema = 'public' and table_name = 'releases'")}
    assert not cols & {'price_paid', 'giver_id', 'occasion_id', 'owner_id'}
