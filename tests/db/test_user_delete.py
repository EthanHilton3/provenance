"""Deleting a user (G1 review, a bug from S14a): Supabase's auth service deletes auth.users as supabase_auth_admin, and
the delete cascades to everything the user owns. Trigger functions that run on that cascade must work for that role,
which has no rights on the app's tables, so the ones that write to them are security definer
(20261204224000_auth_delete_triggers.sql). This seeds a user with one of everything and deletes them as the auth
service does."""
import json
import os
import uuid

import psycopg

from conftest import as_role, connect

# Only the local stack's superuser can take on supabase_auth_admin. Never point this at production.
SUPER_URL = os.environ.get('PROVENANCE_SUPER_DB_URL', 'postgresql://supabase_admin:postgres@127.0.0.1:54322/postgres')


def test_a_user_with_one_of_everything_can_be_deleted_by_the_auth_service(admin, category_id):
    uid = admin.execute("insert into auth.users (id, email, aud, role) values (gen_random_uuid(), "
                        "'gone-' || gen_random_uuid() || '@test.local', 'authenticated', 'authenticated') "
                        "returning id").fetchone()[0]
    with connect() as conn, as_role(conn, 'authenticated', uid):
        top = conn.execute("insert into collections (name) values ('Anime and manga') returning id").fetchone()[0]
        inner = conn.execute("insert into collections (name, parent_id) values ('Manga', %s) returning id",
                             (top,)).fetchone()[0]
        occ = conn.execute("insert into occasions (name, kind) values ('Our wedding', 'wedding') returning id").fetchone()[0]
        things = [conn.execute('insert into items (name, category_id, occasion_id) values (%s, %s, %s) returning id',
                               (n, category_id, occ)).fetchone()[0] for n in ('Trigun Deluxe 1', 'Akira 1', 'Quilt')]
        for pos, it in enumerate(things):
            conn.execute('insert into collection_items (collection_id, item_id, position) values (%s, %s, %s)',
                         (inner if pos < 2 else top, it, pos if pos < 2 else None))
        conn.execute("insert into photos (item_id, storage_path) values (%s, %s)", (things[0], f'{uid}/x.jpg'))
        sue, bob = (conn.execute('insert into people (name) values (%s) returning id', (n,)).fetchone()[0]
                    for n in ('Aunt Sue', 'Uncle Bob'))
        group = conn.execute('select save_group(null, %s, %s)', ('Aunts and Uncles', [sue, bob])).fetchone()[0]
        version = conn.execute('select version from items where id = %s', (things[2],)).fetchone()[0]
        conn.execute('select set_item_givers(%s, %s, %s::jsonb)',
                     (things[2], version, json.dumps([{'group': group['id']}])))
        conn.execute('select mark_thank_yous(%s::jsonb, true)', (json.dumps(
            [{'item': str(things[2]), 'person': str(sue), 'version': version + 1}]),))
        s = conn.execute("insert into sets (name) values ('Trigun Deluxe') returning id").fetchone()[0]
        conn.execute("insert into set_members (set_id, position, name) values (%s, 1, 'Trigun Deluxe 1'), "
                     "(%s, 2, 'Trigun Maximum Deluxe 1')", (s, s))
        conn.execute('insert into set_piece_items (set_id, position, item_id) values (%s, 1, %s)', (s, things[0]))

    # An uploaded cover (the server sets it, not the user's own role).
    admin.execute('update collections set cover_path = %s where id = %s', (f'{uid}/covers/{uuid.uuid4()}.jpg', inner))
    with psycopg.connect(SUPER_URL) as su:
        with su.transaction():
            su.execute('set local role supabase_auth_admin')
            su.execute('delete from auth.users where id = %s', (uid,))
    for table in ('collections', 'collection_items', 'items', 'people', 'people_groups', 'item_givers', 'sets',
                  'occasions', 'photos'):
        assert admin.execute(f'select count(*) from {table} where owner_id = %s', (uid,)).fetchone()[0] == 0, table


def test_the_trigger_functions_that_run_as_definer_are_not_callable_by_anyone():
    with connect() as conn:
        rows = conn.execute(
            "select p.proname, p.prosecdef, has_function_privilege('authenticated', p.oid, 'execute'), "
            "has_function_privilege('anon', p.oid, 'execute'), array_to_string(p.proconfig, ',') "
            "from pg_proc p where p.pronamespace = 'public'::regnamespace and p.proname in "
            "('collection_items_touch', 'collections_touch_parents', 'collections_touch_after_delete')").fetchall()
    assert len(rows) == 3
    for name, definer, auth_x, anon_x, config in rows:
        assert definer, name
        assert not auth_x and not anon_x, name
        assert config == 'search_path=""', (name, config)
