"""F7 in the database: "None of these" on a box set shares the release with no work (no fake film named after the
franchise), and that release can be given its films later. No migration: create_user_release() already took a
release with no work (S12, a title of nothing but copy words); these tests pin that down for a set.
"""
import uuid

from conftest import as_role, connect
from test_catalog import direction
from test_intake_confirm import confirm, item, ready_job, two_users  # noqa: F401 (fixtures)
from test_release_sets import TRILOGY, create_set, films, links, made  # noqa: F401 (made is a fixture)


def works_by(admin, user):
    return admin.execute('select count(*) from works where created_by = %s', (user,)).fetchone()[0]


def test_none_of_these_on_a_set_shares_the_release_and_makes_no_work(make_user, made, admin):
    u = make_user('u')
    with connect() as conn, as_role(conn, 'service_role'):
        out = create_set(conn, made, 'Studio Ghibli 4-Film Collection', None, direction(), fmt='Blu-ray', user=u)
    assert out['status'] == 'created' and out['release']['title'] == 'Studio Ghibli 4-Film Collection'
    assert links(admin, out['release']['id']) == [] and works_by(admin, u) == 0


def test_a_set_shared_with_no_films_is_given_them_later_in_order(make_user, made, admin):
    u = make_user('u')
    with connect() as conn, as_role(conn, 'service_role'):
        rel = create_set(conn, made, 'The Lord of the Rings Trilogy', None, direction(), user=u)['release']
        ids = films(conn, made, u)
        got = conn.execute('select link_release_works(%s, %s)', (rel['id'], ids)).fetchone()[0]
    assert got['linked'] is True and links(admin, rel['id']) == TRILOGY


def test_a_second_box_with_no_films_is_offered_the_first(make_user, made):
    u = make_user('u')
    base = direction()
    with connect() as conn, as_role(conn, 'service_role'):
        first = create_set(conn, made, 'Studio Ghibli 4-Film Collection', None, base, fmt='Blu-ray', user=u)['release']
        again = create_set(conn, made, 'Studio Ghibli 4 Film Collection', None, base, fmt='Blu-ray', user=u)
    assert again['status'] == 'similar' and again['similar'][0]['id'] == first['id']
    assert again['similar'][0]['work_titles'] in (None, [])          # no films to show under it


def test_an_item_saved_with_a_set_release_that_has_no_films(admin, made, two_users, ready_job, category_id):
    a, b = two_users
    with connect() as conn, as_role(conn, 'service_role'):
        rel = create_set(conn, made, 'Studio Ghibli 4-Film Collection', None, direction(), fmt='Blu-ray', user=a)['release']
    job, _ = ready_job(a)
    rows = confirm(a, job, [item(category_id, 'Ghibli box', release_id=rel['id'])])
    assert admin.execute('select release_id from items where id = %s', (rows[0][0],)).fetchone()[0] == uuid.UUID(rel['id'])
    with connect() as conn, as_role(conn, 'authenticated', b):    # shared: anyone signed in reads the release
        assert conn.execute('select title from releases where id = %s', (rel['id'],)).fetchone()[0] == \
            'Studio Ghibli 4-Film Collection'
