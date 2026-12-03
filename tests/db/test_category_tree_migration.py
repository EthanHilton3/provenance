"""The category tree's generated migration (scripts/build_category_migration.py), F6 on.

The cloud ran the Nov 25 redesign migration, which a later migration must not edit, so a change to the tree file goes
in a new <timestamp>_category_tree.sql. These tests replay the cloud's situation in a transaction that is always
rolled back: the redesign's tree first (as the cloud has it), then the tree migration on top.
"""
import json
from datetime import datetime, timezone

import psycopg
import pytest

from conftest import REDESIGN_MIGRATION, TREE_MIGRATION, builder, connect, load_tree

COMBOS = ['4K UHD + Blu-ray', 'Blu-ray + DVD']


def builtin(conn, parent, name):
    row = conn.execute(
        "select c.id from categories c left join categories p on p.id = c.parent_id "
        "where c.owner_id is null and c.name = %s and p.name is not distinct from %s", (name, parent)).fetchone()
    assert row, f'no built-in {parent} › {name}'
    return row[0]


def disc_formats(conn):
    template = conn.execute('select field_template from categories where id = %s',
                            (builtin(conn, 'Movies & TV', 'Discs'),)).fetchone()[0]
    return next(f['options'] for f in template if f['key'] == 'format')


def snapshot(conn):
    """Every category row, with its physical location: an UPDATE moves a row, even one that changes nothing."""
    return conn.execute('select id, ctid, parent_id, name, description, field_template from categories '
                        'order by id').fetchall()


def run(conn, path):
    conn.execute(path.read_text(encoding='utf-8'))


@pytest.fixture
def cloud(make_user):
    """A rolled-back transaction holding the tree as the cloud has it (the redesign migration's), plus an owner."""
    owner = make_user('tree')
    with connect() as conn:
        with conn.transaction(force_rollback=True):
            run(conn, REDESIGN_MIGRATION)
            yield conn, owner


def test_the_discs_format_has_the_two_combos(admin):
    assert disc_formats(admin) == ['4K UHD', '4K UHD + Blu-ray', 'Blu-ray', 'Blu-ray + DVD', 'DVD', 'HD DVD', 'Other']


def test_on_the_clouds_tree_it_adds_the_combos_and_leaves_items_alone(cloud):
    conn, owner = cloud
    assert not set(COMBOS) & set(disc_formats(conn))   # what the cloud has before F6
    discs = builtin(conn, 'Movies & TV', 'Discs')
    mine = conn.execute("insert into categories (owner_id, parent_id, name) values (%s, %s, 'Criterion') returning id",
                        (owner, discs)).fetchone()[0]
    item = conn.execute(
        "insert into items (owner_id, name, category_id, attributes) values (%s, 'Dune', %s, %s) returning id",
        (owner, discs, json.dumps({'format': 'Blu-ray', 'packaging': 'Steelbook'}))).fetchone()[0]
    before_items = conn.execute('select * from items where id = %s', (item,)).fetchone()
    ids_before = {r[0] for r in snapshot(conn)}

    run(conn, TREE_MIGRATION)

    assert set(COMBOS) <= set(disc_formats(conn))
    assert {r[0] for r in snapshot(conn)} == ids_before            # no category made or removed; ids kept
    assert conn.execute('select * from items where id = %s', (item,)).fetchone() == before_items
    assert conn.execute('select parent_id from categories where id = %s', (mine,)).fetchone()[0] == discs


def test_the_result_is_exactly_the_tree_file(cloud):
    conn, _ = cloud
    run(conn, TREE_MIGRATION)
    expected = {(None, t['name']): (t['description'], t['fields']) for t in load_tree()['top']}
    expected |= {(t['name'], c['name']): (c['description'], c['fields'])
                 for t in load_tree()['top'] for c in t['children']}
    actual = {(r[0], r[1]): (r[2], r[3]) for r in conn.execute("""
        select p.name, c.name, c.description, c.field_template
        from categories c left join categories p on p.id = c.parent_id where c.owner_id is null""").fetchall()}
    assert actual == expected


def test_twice_changes_nothing_and_touches_no_row_that_matches(cloud):
    conn, _ = cloud
    run(conn, TREE_MIGRATION)
    first = snapshot(conn)
    run(conn, TREE_MIGRATION)
    assert snapshot(conn) == first      # same ctid: rows that already match are not even rewritten


def test_only_the_changed_category_is_rewritten(cloud):
    conn, _ = cloud
    before = {r[0]: r[1] for r in snapshot(conn)}
    run(conn, TREE_MIGRATION)
    moved = {r[0] for r in snapshot(conn) if before[r[0]] != r[1]}
    assert moved == {builtin(conn, 'Movies & TV', 'Discs')}


def test_a_new_category_in_the_file_is_added(cloud):
    """Adding a category needs no hand-written step: the parent is found by name."""
    conn, _ = cloud
    conn.execute("delete from categories where id = %s", (builtin(conn, 'Movies & TV', 'VHS & tapes'),))
    run(conn, TREE_MIGRATION)
    assert builtin(conn, 'Movies & TV', 'VHS & tapes')


@pytest.mark.parametrize('change', [
    # A built-in the file doesn't have (the file removed it): the migration can't delete it safely.
    "insert into categories (owner_id, parent_id, name) values (null, null, 'Mystery')",
    # A rename in the file without a step for it would leave the old row and add a new one.
    "update categories set name = 'Physical media' where owner_id is null and name = 'Discs'",
])
def test_a_rename_or_removal_stops_the_migration(cloud, change):
    conn, _ = cloud
    conn.execute(change)
    with pytest.raises(psycopg.errors.RaiseException, match='needs its own migration step'):
        with conn.transaction():
            run(conn, TREE_MIGRATION)


# --- the script's files (no database needed) -------------------------------------------------------------------

def test_new_is_timestamped_and_sorts_after_every_migration(tmp_path):
    (tmp_path / '20261126100000_catalog_works.sql').write_text('')
    path = builder.new_path(tmp_path, datetime(2026, 12, 3, 8, 14, 34, tzinfo=timezone.utc))
    assert path.name == '20261203081434_category_tree.sql'
    with pytest.raises(builder.TreeError, match='must sort last'):
        builder.new_path(tmp_path, datetime(2026, 11, 26, 9, tzinfo=timezone.utc))


def test_check_new_and_rewrite(tmp_path, capsys):
    sql = builder.build_sql(load_tree())
    assert builder.main(['--check'], tmp_path) == 1                    # none yet
    assert builder.main([], tmp_path, is_tracked=lambda p: False) == 2  # nothing to rewrite: use --new
    assert builder.main(['--new'], tmp_path) == 0
    [made] = list(tmp_path.glob('*_category_tree.sql'))
    assert made.read_text(encoding='utf-8') == sql
    assert builder.main(['--check'], tmp_path) == 0
    assert builder.main(['--new'], tmp_path) == 0                       # up to date: nothing written
    assert list(tmp_path.glob('*.sql')) == [made]

    made.write_text(sql + '-- edited\n', encoding='utf-8')
    assert builder.main(['--check'], tmp_path) == 1
    # A file git tracks may have run somewhere: it is never rewritten.
    assert builder.main([], tmp_path, is_tracked=lambda p: True) == 2
    assert builder.main([], tmp_path, is_tracked=lambda p: False) == 0  # untracked: rewritten in place
    assert builder.main(['--check'], tmp_path) == 0
    capsys.readouterr()


def test_the_redesign_migration_is_never_the_target():
    assert builder.newest() != builder.REDESIGN and builder.newest().name.endswith('_category_tree.sql')
    assert builder.tracked(builder.REDESIGN)
