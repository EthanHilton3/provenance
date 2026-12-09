"""AO in the database: owned_matches() finds my own items that look like a card's thing, each once at its strongest
match (same release, same barcode on an item without a release, same work in another release, a close name in the
same category), strongest first, at most p_limit; another user's items are never returned, even with the same release
or barcode; the name threshold is the caller's. works_i_own() gives the works any of my items' releases hold.
"""
import random

import pytest
from psycopg import errors
from psycopg.types.json import Jsonb

from conftest import as_role, connect, random_upc

THRESHOLD = 0.45


@pytest.fixture
def cat(admin):
    """Two built-in categories: Films (where the matches are) and another (where a close name is not one)."""
    rows = admin.execute(
        "select c.id, c.name from categories c where c.owner_id is null and c.parent_id is not null order by c.name limit 2"
    ).fetchall()
    return {'here': rows[0][0], 'other': rows[1][0]}


@pytest.fixture
def made(admin):
    ids = {'releases': [], 'works': []}
    yield ids
    admin.execute('delete from items where release_id = any(%s)', (ids['releases'],))
    admin.execute('delete from releases where id = any(%s)', (ids['releases'],))
    admin.execute('delete from works where id = any(%s)', (ids['works'],))


def work(admin, made, title):
    ref = f'tmdb_movie:{random.randint(10**8, 10**9)}'
    wid = admin.execute("insert into works (title, kind, catalog_ref) values (%s, 'movie', %s) returning id",
                        (title, ref)).fetchone()[0]
    made['works'].append(wid)
    return wid, ref


def release(admin, made, title, fmt, works=(), barcode=None):
    rid = admin.execute('insert into releases (title, format, barcode) values (%s, %s, %s) returning id',
                        (title, fmt, barcode)).fetchone()[0]
    made['releases'].append(rid)
    for pos, w in enumerate(works, 1):
        admin.execute('insert into release_works (release_id, work_id, position) values (%s, %s, %s)', (rid, w, pos))
    return rid


def item(admin, owner, name, category, release_id=None, attributes=None, job=None):
    return admin.execute(
        'insert into items (owner_id, name, category_id, release_id, attributes, intake_job_id) '
        'values (%s, %s, %s, %s, %s, %s) returning id',
        (owner, name, category, release_id, Jsonb(attributes or {}), job)).fetchone()[0]


def matches(user, **kw):
    args = {'p_release_id': None, 'p_barcode': None, 'p_work_refs': None, 'p_name': None, 'p_category_id': None,
            'p_threshold': THRESHOLD, 'p_limit': 5, 'p_exclude_job': None, **kw}
    with connect() as conn, as_role(conn, 'authenticated', user):
        cur = conn.execute(
            'select item_id, name, match, similarity, work_title, release_format from owned_matches('
            'p_release_id => %(p_release_id)s::uuid, p_barcode => %(p_barcode)s::text, '
            'p_work_refs => %(p_work_refs)s::text[], p_name => %(p_name)s::text, p_category_id => %(p_category_id)s::uuid, '
            'p_threshold => %(p_threshold)s::real, p_limit => %(p_limit)s::integer, '
            'p_exclude_job => %(p_exclude_job)s::uuid)', args)
        return cur.fetchall()


def ean(upc):
    return '0' + upc


# --- each kind of match ---------------------------------------------------------------------------------------------

def test_the_same_release(make_user, made, admin, cat):
    me = make_user('me')
    rel = release(admin, made, 'Spirited Away (Blu-ray)', 'Blu-ray')
    mine = item(admin, me, 'Spirited Away', cat['here'], rel)
    out = matches(me, p_release_id=rel)
    assert [(r[0], r[2]) for r in out] == [(mine, 'release')]


def test_a_barcode_that_names_a_release_i_own_is_the_same_release(make_user, made, admin, cat):
    me = make_user('me')
    upc = random_upc()
    rel = release(admin, made, 'Spirited Away (Blu-ray)', 'Blu-ray', barcode=upc)
    mine = item(admin, me, 'Spirited Away', cat['here'], rel)
    # Stored as EAN-13; the card may send either spelling.
    for code in (upc, ean(upc)):
        assert [(r[0], r[2]) for r in matches(me, p_barcode=code)] == [(mine, 'release')]


def test_the_same_barcode_on_an_item_without_a_release(make_user, admin, cat):
    me = make_user('me')
    code = ean(random_upc())
    kept = item(admin, me, 'Mystery box', cat['here'], attributes={'barcode': code})
    job = admin.execute("insert into intake_jobs (owner_id, barcode, barcode_source, status) values (%s, %s, 'photo', 'done') returning id",
                        (me, code)).fetchone()[0]
    via_job = item(admin, me, 'Photographed box', cat['here'], job=job)
    out = matches(me, p_barcode=code)
    assert {r[0] for r in out} == {kept, via_job} and {r[2] for r in out} == {'barcode'}
    assert matches(me, p_barcode=code[1:]) and not matches(me, p_barcode=ean(random_upc()))


def test_the_same_work_in_another_release(make_user, made, admin, cat):
    me = make_user('me')
    w, ref = work(admin, made, 'Spirited Away')
    dvd = release(admin, made, 'Spirited Away (DVD)', 'DVD', [w])
    bluray = release(admin, made, 'Spirited Away (Blu-ray)', 'Blu-ray', [w])
    mine = item(admin, me, 'Spirited Away DVD', cat['here'], dvd)
    out = matches(me, p_release_id=bluray)
    assert out == [(mine, 'Spirited Away DVD', 'work', None, 'Spirited Away', 'DVD')]
    # A picked catalog film (no release yet) finds it the same way.
    assert [(r[0], r[2]) for r in matches(me, p_work_refs=[ref])] == [(mine, 'work')]


def test_a_box_set_finds_each_film_i_own(make_user, made, admin, cat):
    me = make_user('me')
    a, _ = work(admin, made, 'The Fellowship of the Ring')
    b, _ = work(admin, made, 'The Two Towers')
    box = release(admin, made, 'Trilogy', '4K UHD', [a, b])
    one = item(admin, me, 'Fellowship', cat['here'], release(admin, made, 'Fellowship (DVD)', 'DVD', [a]))
    two = item(admin, me, 'Two Towers', cat['here'], release(admin, made, 'Two Towers (DVD)', 'DVD', [b]))
    assert {r[0] for r in matches(me, p_release_id=box)} == {one, two}


def test_a_close_name_in_the_same_category_only(make_user, admin, cat):
    me = make_user('me')
    near = item(admin, me, 'Scarecrow, straw, garden', cat['here'])
    item(admin, me, 'Scarecrow, straw, garden', cat['other'])   # same name, another category: not a match
    item(admin, me, 'Teapot', cat['here'])
    out = matches(me, p_name='Scarecrow straw garden', p_category_id=cat['here'])
    assert [(r[0], r[2]) for r in out] == [(near, 'name')] and out[0][3] >= THRESHOLD
    # A name alone, or a category alone, asks nothing.
    assert matches(me, p_name='Scarecrow straw garden') == []
    assert matches(me, p_category_id=cat['here']) == []


def test_the_threshold_is_the_callers(make_user, admin, cat):
    me = make_user('me')
    item(admin, me, 'Blue ceramic teapot', cat['here'])
    probe = {'p_name': 'Blue teapot', 'p_category_id': cat['here']}
    sim = admin.execute("select extensions.similarity('Blue ceramic teapot', 'Blue teapot')").fetchone()[0]
    assert matches(me, p_threshold=sim - 0.01, **probe)
    assert not matches(me, p_threshold=min(1.0, sim + 0.01), **probe)
    for bad in (0, -0.1, 1.5):
        with pytest.raises(errors.InvalidParameterValue):
            matches(me, p_threshold=bad, **probe)


# --- order, once per item, the limit --------------------------------------------------------------------------------

def test_strongest_first_and_each_item_once(make_user, made, admin, cat):
    me = make_user('me')
    w, _ = work(admin, made, 'Spirited Away')
    code = ean(random_upc())
    bluray = release(admin, made, 'Spirited Away (Blu-ray)', 'Blu-ray', [w], barcode=code)
    dvd = release(admin, made, 'Spirited Away (DVD)', 'DVD', [w])
    by_name = item(admin, me, 'Spirited Away poster', cat['here'])
    by_work = item(admin, me, 'Spirited Away', cat['here'], dvd)
    by_code = item(admin, me, 'Spirited Away loose disc', cat['here'], attributes={'barcode': code})
    same = item(admin, me, 'Spirited Away', cat['here'], bluray)   # release and work both match: once, as release
    out = matches(me, p_release_id=bluray, p_barcode=code, p_name='Spirited Away', p_category_id=cat['here'],
                  p_threshold=0.3)
    # A card that knows its release compares by it, never by name (review 1): the poster is not asked about.
    assert [(r[0], r[2]) for r in out] == [(same, 'release'), (by_code, 'barcode'), (by_work, 'work')]
    # With no release and no film, the name is what it has.
    assert [(r[0], r[2]) for r in matches(me, p_name='Spirited Away poster', p_category_id=cat['here'])][0] == (by_name, 'name')


def test_at_most_the_limit(make_user, made, admin, cat):
    me = make_user('me')
    rel = release(admin, made, 'Spirited Away (Blu-ray)', 'Blu-ray')
    for n in range(7):
        item(admin, me, f'Spirited Away copy {n}', cat['here'], rel)
    assert len(matches(me, p_release_id=rel)) == 5
    assert len(matches(me, p_release_id=rel, p_limit=2)) == 2
    with pytest.raises(errors.InvalidParameterValue):
        matches(me, p_release_id=rel, p_limit=21)


# --- privacy ---------------------------------------------------------------------------------------------------------

def test_another_users_items_are_never_returned(make_user, made, admin, cat):
    me, them = make_user('me'), make_user('them')
    w, ref = work(admin, made, 'Spirited Away')
    code = ean(random_upc())
    rel = release(admin, made, 'Spirited Away (Blu-ray)', 'Blu-ray', [w], barcode=code)
    item(admin, them, 'Spirited Away', cat['here'], rel)
    item(admin, them, 'Loose disc', cat['here'], attributes={'barcode': ean(random_upc())})
    theirs_code = admin.execute("select attributes->>'barcode' from items where owner_id = %s and release_id is null",
                                (them,)).fetchone()[0]
    for kw in ({'p_release_id': rel}, {'p_barcode': code}, {'p_barcode': theirs_code}, {'p_work_refs': [ref]},
               {'p_name': 'Spirited Away', 'p_category_id': cat['here']}):
        assert matches(me, **kw) == [], kw
    assert len(matches(them, p_release_id=rel)) == 1   # the owner still sees their own


def test_no_user_and_anon_see_nothing(make_user, made, admin, cat):
    me = make_user('me')
    rel = release(admin, made, 'Spirited Away (Blu-ray)', 'Blu-ray')
    item(admin, me, 'Spirited Away', cat['here'], rel)
    with connect() as conn, as_role(conn, 'authenticated'):
        assert conn.execute('select * from owned_matches(p_release_id => %s::uuid)', (rel,)).fetchall() == []
    with connect() as conn, pytest.raises(errors.InsufficientPrivilege), as_role(conn, 'anon'):
        conn.execute('select * from owned_matches(p_release_id => %s::uuid)', (rel,))


# --- works I own -----------------------------------------------------------------------------------------------------

def test_works_i_own(make_user, made, admin, cat):
    me, them = make_user('me'), make_user('them')
    a, _ = work(admin, made, 'The Fellowship of the Ring')
    b, _ = work(admin, made, 'The Two Towers')
    c, _ = work(admin, made, 'The Return of the King')
    box = release(admin, made, 'Trilogy', '4K UHD', [a, b])
    dvd = release(admin, made, 'Fellowship (DVD)', 'DVD', [a])
    item(admin, me, 'Trilogy', cat['here'], box)
    item(admin, me, 'Fellowship', cat['here'], dvd)
    item(admin, me, 'No release', cat['here'])
    item(admin, them, 'Return', cat['here'], release(admin, made, 'Return (DVD)', 'DVD', [c]))
    with connect() as conn, as_role(conn, 'authenticated', me):
        everything = conn.execute('select work_id, items from works_i_own()').fetchall()
        some = conn.execute('select work_id from works_i_own(%s)', ([b, c],)).fetchall()
    mine = {w: n for w, n in everything if w in (a, b, c)}
    assert mine == {a: 2, b: 1}            # another user's film is not mine
    assert [r[0] for r in some] == [b]
    with connect() as conn, pytest.raises(errors.InsufficientPrivilege), as_role(conn, 'anon'):
        conn.execute('select * from works_i_own()')


def test_the_owner_release_index_exists(admin):
    assert admin.execute("select 1 from pg_indexes where indexname = 'items_owner_release_idx'").fetchone()


def test_the_threshold_script_computes_pg_trgms_similarity(admin):
    """scripts/owned_threshold.py works without a database; its similarity must be the one owned_matches() uses."""
    import importlib.util
    from conftest import REPO
    spec = importlib.util.spec_from_file_location('owned_threshold', REPO / 'scripts' / 'owned_threshold.py')
    ot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ot)
    for a, b in [('Spirited Away', 'Spirited Away (Blu-ray)'), ('Scarecrow, straw, garden', 'scarecrow felt'),
                 ('Blue ceramic teapot', 'Blue teapot'), ('LEGO 10305 Lion Knights Castle', 'Lego Lion Knights castle'),
                 ('Café crème mug', 'Cafe creme mug'), ('a', 'a b'), ('x-wing_fighter', 'X wing fighter')]:
        pg = admin.execute('select extensions.similarity(%s, %s)', (a, b)).fetchone()[0]
        assert ot.similarity(a, b) == pytest.approx(pg, abs=1e-6), (a, b)


# --- review fixes ---------------------------------------------------------------------------------------------------

def test_a_card_with_a_release_or_film_never_asks_by_name(make_user, made, admin, cat):
    """Review 1: Toy Story 3 is not Toy Story 2, though their names are 0.71 alike."""
    me = make_user('me')
    two, _ = work(admin, made, 'Toy Story 2')
    three, three_ref = work(admin, made, 'Toy Story 3')
    item(admin, me, 'Toy Story 2', cat['here'], release(admin, made, 'Toy Story 2 (Blu-ray)', 'Blu-ray', [two]))
    rel3 = release(admin, made, 'Toy Story 3 (Blu-ray)', 'Blu-ray', [three])
    near = {'p_name': 'Toy Story 3', 'p_category_id': cat['here']}
    assert matches(me, p_release_id=rel3, **near) == []
    assert matches(me, p_work_refs=[three_ref], **near) == []
    code = ean(random_upc())
    admin.execute('update releases set barcode = %s where id = %s', (code, rel3))
    assert matches(me, p_barcode=code, **near) == [], 'a barcode that names a release is a release too'
    # With nothing but a name, the close name still asks (the series question is the threshold Eval's).
    assert [r[2] for r in matches(me, **near)] == ['name']


def test_the_cards_own_intake_job_is_left_out(make_user, admin, cat):
    """Review 6: an item already saved from this same photo (another row, or another tab) is not asked about."""
    me = make_user('me')
    job = admin.execute("insert into intake_jobs (owner_id, mode, status) values (%s, 'group', 'done') returning id",
                        (me,)).fetchone()[0]
    other = admin.execute("insert into intake_jobs (owner_id, mode, status) values (%s, 'single', 'done') returning id",
                          (me,)).fetchone()[0]
    from_this = item(admin, me, 'Trigun Maximum vol 1', cat['here'], job=job)
    from_other = item(admin, me, 'Trigun Maximum vol 1', cat['here'], job=other)
    probe = {'p_name': 'Trigun Maximum vol 1', 'p_category_id': cat['here']}
    assert {r[0] for r in matches(me, **probe)} == {from_this, from_other}
    assert [r[0] for r in matches(me, p_exclude_job=job, **probe)] == [from_other]
    plain = item(admin, me, 'Trigun Maximum vol 1', cat['here'])   # no job at all: never excluded
    assert {r[0] for r in matches(me, p_exclude_job=job, **probe)} == {from_other, plain}
