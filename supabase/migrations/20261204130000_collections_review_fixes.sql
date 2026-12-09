-- S14a review fixes (code review, high). Builds on 20261204120000_nested_collections.sql.
--
-- 1. One lock order for every change to a collection's place or contents: the owner's advisory lock first, then rows.
--    Before this, a move (a plain update of parent_id) took the moved row's lock and then waited in the nesting trigger
--    for the advisory lock, while a collection made inside it held the advisory lock and then waited for that row (its
--    "recently changed" touch): a deadlock. Now moves, deletes and adding or removing things go through functions that
--    take the owner's lock before touching any row, and a plain update of parent_id is no longer allowed (the column
--    privilege is gone), so nothing can take the locks the other way round.
--    move_collection() is security definer because authenticated can no longer update parent_id; it checks the owner
--    itself, and the same-owner foreign key refuses another owner's parent as before.
-- 2. A collection deleted from inside another touches the ones above it ("recently changed"), as making one does.
-- 3. collection_things(): a collection's own things with each one's main photo path, in one call. The API used to list
--    the photos with item_id=in.(...) in the URL, which a collection with a few hundred things made too long.

-- 1 ------------------------------------------------------------------------------------------------------------
-- What a signed-in user may still change directly: the name, the description, the share link (Stop sharing clears it)
-- and updated_at (the touch triggers run as the user). parent_id changes only through move_collection().
revoke update on public.collections from anon, authenticated;
grant update (name, description, share_token, updated_at) on public.collections to authenticated;

-- Moves a collection (p_parent_id null: the top level). The owner's lock comes first; the nesting trigger then takes
-- it again (it is the same transaction, so it doesn't wait) and refuses depth 3 or a loop.
create function public.move_collection(p_collection_id uuid, p_parent_id uuid)
returns void
language plpgsql security definer set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
begin
  if v_owner is null then
    raise exception 'No such collection' using errcode = 'PT404';
  end if;
  perform pg_advisory_xact_lock(hashtextextended('provenance.collections.' || v_owner::text, 0));
  update public.collections set parent_id = p_parent_id where id = p_collection_id and owner_id = v_owner;
  if not found then
    raise exception 'No such collection' using errcode = 'PT404';
  end if;
end;
$$;
revoke execute on function public.move_collection(uuid, uuid) from public, anon;
grant execute on function public.move_collection(uuid, uuid) to authenticated;

-- Deletes a collection and the ones inside it; the things are kept.
create function public.delete_collection(p_collection_id uuid)
returns void
language plpgsql security invoker set search_path = '' as $$
begin
  perform pg_advisory_xact_lock(hashtextextended('provenance.collections.' || (select auth.uid())::text, 0));
  delete from public.collections where id = p_collection_id;
  if not found then
    raise exception 'No such collection' using errcode = 'PT404';
  end if;
end;
$$;
revoke execute on function public.delete_collection(uuid) from public, anon;
grant execute on function public.delete_collection(uuid) to authenticated;

-- Takes things out of a collection (never deletes them). Returns how many came out.
create function public.remove_collection_items(p_collection_id uuid, p_item_ids uuid[])
returns integer
language plpgsql security invoker set search_path = '' as $$
declare
  v_removed integer;
begin
  perform pg_advisory_xact_lock(hashtextextended('provenance.collections.' || (select auth.uid())::text, 0));
  if not exists (select 1 from public.collections c where c.id = p_collection_id) then
    raise exception 'No such collection' using errcode = 'PT404';
  end if;
  delete from public.collection_items
  where collection_id = p_collection_id and item_id = any(coalesce(p_item_ids, '{}'));
  get diagnostics v_removed = row_count;
  return v_removed;
end;
$$;
revoke execute on function public.remove_collection_items(uuid, uuid[]) from public, anon;
grant execute on function public.remove_collection_items(uuid, uuid[]) to authenticated;

-- The same functions as before, now taking the owner's lock first.
create or replace function public.create_collection(p_name text, p_parent_id uuid default null, p_item_ids uuid[] default '{}')
returns uuid
language plpgsql security invoker set search_path = '' as $$
declare
  v_id uuid;
begin
  perform pg_advisory_xact_lock(hashtextextended('provenance.collections.' || (select auth.uid())::text, 0));
  insert into public.collections (name, parent_id) values (p_name, p_parent_id) returning id into v_id;
  insert into public.collection_items (collection_id, item_id)
  select v_id, x from (select distinct unnest(coalesce(p_item_ids, '{}')) as x) picked;
  return v_id;
end;
$$;

create or replace function public.add_collection_items(p_collection_id uuid, p_item_ids uuid[])
returns integer
language plpgsql security invoker set search_path = '' as $$
declare
  v_added integer;
begin
  perform pg_advisory_xact_lock(hashtextextended('provenance.collections.' || (select auth.uid())::text, 0));
  if not exists (select 1 from public.collections c where c.id = p_collection_id) then
    raise exception 'No such collection' using errcode = 'PT404';
  end if;
  insert into public.collection_items (collection_id, item_id)
  select p_collection_id, x from (select distinct unnest(coalesce(p_item_ids, '{}')) as x) picked
  on conflict (collection_id, item_id) do nothing;
  get diagnostics v_added = row_count;
  return v_added;
end;
$$;

create or replace function public.set_collection_covers(p_collection_id uuid, p_item_ids uuid[])
returns void
language plpgsql security invoker set search_path = '' as $$
declare
  v_ids uuid[] := coalesce(p_item_ids, '{}');
  i integer;
begin
  perform pg_advisory_xact_lock(hashtextextended('provenance.collections.' || (select auth.uid())::text, 0));
  perform 1 from public.collections c where c.id = p_collection_id for update;
  if not found then
    raise exception 'No such collection' using errcode = 'PT404';
  end if;
  if cardinality(v_ids) > 3 then
    raise exception 'Pick at most three cover photos.' using errcode = 'PT422', detail = 'too_many';
  end if;
  if cardinality(v_ids) <> (select count(distinct x) from unnest(v_ids) x) then
    raise exception 'Pick each cover photo once.' using errcode = 'PT422', detail = 'repeated';
  end if;
  if exists (select 1 from unnest(v_ids) x
             where not exists (select 1 from public.collection_items ci
                               where ci.collection_id = p_collection_id and ci.item_id = x)) then
    raise exception 'A cover photo has to be one of the things in this collection itself.'
      using errcode = 'PT422', detail = 'not_inside';
  end if;
  update public.collection_items set cover_rank = null
  where collection_id = p_collection_id and cover_rank is not null;
  for i in 1 .. cardinality(v_ids) loop
    update public.collection_items set cover_rank = i where collection_id = p_collection_id and item_id = v_ids[i];
  end loop;
end;
$$;

-- 2 ------------------------------------------------------------------------------------------------------------
-- A deleted collection changes the ones above it. The collections deleted with it (inside it) have parents that are
-- going too, so their walk finds nothing.
create function public.collections_touch_after_delete() returns trigger
language plpgsql set search_path = '' as $$
begin
  with recursive up as (
    select c.id, c.parent_id, 0 as lvl from public.collections c where c.id = old.parent_id
    union all
    select c.id, c.parent_id, u.lvl + 1 from public.collections c join up u on c.id = u.parent_id where u.lvl < 3
  )
  update public.collections set updated_at = now() where id in (select id from up);
  return null;
end;
$$;
create trigger collections_touch_after_delete after delete on public.collections
  for each row when (old.parent_id is not null) execute function public.collections_touch_after_delete();

-- 3 ------------------------------------------------------------------------------------------------------------
-- A collection's own things, newest first, each with its main photo's path (its first, as the item page orders them).
-- Security invoker: RLS decides what it sees, so another owner's collection gives nothing.
create function public.collection_things(p_collection_id uuid)
returns table (item_id uuid, added_at timestamptz, cover_rank smallint, name text, category_id uuid, release_id uuid,
               condition_grade text, sealed boolean, created_at timestamptz, storage_path text)
language sql stable security invoker set search_path = '' as $$
  select ci.item_id, ci.added_at, ci.cover_rank, i.name, i.category_id, i.release_id, i.condition_grade, i.sealed,
         i.created_at,
         (select p.storage_path from public.photos p where p.item_id = i.id order by p.position, p.created_at limit 1)
  from public.collection_items ci
  join public.items i on i.id = ci.item_id
  where ci.collection_id = p_collection_id
  order by ci.added_at desc, ci.item_id;
$$;
revoke execute on function public.collection_things(uuid) from public, anon;
grant execute on function public.collection_things(uuid) to authenticated;
