-- CK3 (batch run C2): collection views and the shared link (docs/BATCH_C2_PLAN.md "CK3"; VISUAL_DIRECTION.md section 6.2
-- "an uploaded cover" and section 7 "A collection", changed 2026-12-04).
--
-- 1. collections.cover_path: one uploaded cover photo per collection, kept privately like an item's photos. The file sits
--    in the owner's own folder of the private `photos` bucket, at <owner id>/covers/<uuid>.jpg, so the bucket's
--    own-folder policies (20261124000000_photos_bucket.sql: read, insert and delete only where the first folder is your
--    own id; anon has none) already cover it and no new storage policy is needed; the check below ties the column to the
--    same folder, and `unique` keeps one file to one collection. While it is set it replaces the chosen things on the
--    tile; cleared, they come back (collection_covers is untouched). Users can't write the column directly (S14a's column
--    grants); set_collection_cover_photo() sets or clears it and hands back the old path for the backend to delete.
-- 2. "Recently changed" stays as S14a decided (a cover change doesn't count): the before-update touch now fires only for
--    the columns that do count. The triggers that touch the collections above set updated_at themselves, as before.
-- 3. collection_summaries() also returns cover_path (for the backend to sign; never sent to the app as a path).
-- 4. shared_collection_tree(token, collection id): the shared link laid out like a collection's page. The whole tree
--    under the shared collection (two levels at most), each collection with its own things, catalog-safe fields only:
--    names, category, the release's title, edition and format, condition, sealed, and when it was put in the collection.
--    Never price paid, location, notes, giver, occasion, created_by or the owner. Per collection: whether it has an
--    uploaded cover (not its path), its Sets count (sets on the owner's Sets tab that any thing from it and below is in,
--    as collection_summaries counts), and its mosaic's four things (chosen covers first, then the newest from it and
--    below, photos first). A collection id outside the token's tree, a wrong token and a cleared one all return nothing.
--    It replaces get_shared_collection(), which is dropped.
-- 5. shared_collection_photos(token) reads from the new function; shared_collection_covers(token) gives the uploaded
--    covers' paths of the collections in that tree. Both for the backend's service role only, which signs them briefly.

-- 1 ------------------------------------------------------------------------------------------------------------
alter table public.collections
  add column cover_path text unique,
  add constraint collections_cover_path_own_folder
    check (cover_path ~ ('^' || owner_id::text || '/covers/[0-9a-f-]{36}\.jpg$'));

-- Sets (a path) or clears (null) a collection's uploaded cover and returns the path it had, so the backend can delete
-- that file. Security definer: users may not update the column themselves. Mine only; the path must be in my own
-- covers folder. Takes the owner's lock before the row, as every collection change does (S14a's lock order).
create function public.set_collection_cover_photo(p_collection_id uuid, p_path text)
returns text
language plpgsql security definer set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_old   text;
begin
  if v_owner is null then
    raise exception 'No such collection' using errcode = 'PT404';
  end if;
  if p_path is not null and p_path !~ ('^' || v_owner::text || '/covers/[0-9a-f-]{36}\.jpg$') then
    raise exception 'That file can''t be a cover photo.' using errcode = 'PT422', detail = 'cover_path';
  end if;
  perform pg_advisory_xact_lock(hashtextextended('provenance.collections.' || v_owner::text, 0));
  select c.cover_path into v_old from public.collections c
  where c.id = p_collection_id and c.owner_id = v_owner for update;
  if not found then
    raise exception 'No such collection' using errcode = 'PT404';
  end if;
  update public.collections set cover_path = p_path where id = p_collection_id and owner_id = v_owner;
  return v_old;
end;
$$;
revoke execute on function public.set_collection_cover_photo(uuid, text) from public, anon;
grant execute on function public.set_collection_cover_photo(uuid, text) to authenticated;

-- 2 ------------------------------------------------------------------------------------------------------------
drop trigger collections_touch on public.collections;
create trigger collections_touch before update of name, description, share_token, parent_id on public.collections
  for each row execute function public.touch_updated_at();

-- 3 ------------------------------------------------------------------------------------------------------------
-- As 20261204190000_check_fixes.sql, with cover_path at the end (a new column, so the function is made again).
drop function public.collection_summaries();
create function public.collection_summaries()
returns table (id uuid, name text, parent_id uuid, depth integer, created_at timestamptz, updated_at timestamptz,
               shared boolean, subcollections integer, things integer, own_things integer, sets integer,
               mosaic_item_ids uuid[], mosaic_names text[], mosaic_paths text[], cover_path text)
language sql stable security invoker set search_path = '' as $$
  with recursive mine as (
    select c.id, c.name, c.parent_id, c.created_at, c.updated_at, c.share_token is not null as shared, c.cover_path
    from public.collections c where c.owner_id = (select auth.uid())
  ),
  levels as (
    select m.id, 0 as depth from mine m where m.parent_id is null
    union all
    select m.id, l.depth + 1 from mine m join levels l on m.parent_id = l.id where l.depth < 3
  ),
  tree as (                     -- each collection with itself and every collection below it
    select m.id as top, m.id as node, 0 as lvl from mine m
    union all
    select t.top, m.id, t.lvl + 1 from tree t join mine m on m.parent_id = t.node where t.lvl < 3
  ),
  things as (                   -- each collection's distinct things, from it and below
    select t.top, ci.item_id, max(ci.added_at) as added_at
    from tree t join public.collection_items ci on ci.collection_id = t.node
    group by t.top, ci.item_id
  ),
  main_photo as (               -- an item's main photo is its first (P1: the one chosen to show first)
    select distinct on (p.item_id) p.item_id, p.storage_path
    from public.photos p where p.item_id in (select th.item_id from things th)
    order by p.item_id, p.position, p.created_at
  ),
  ranked as (                   -- the chosen covers still inside it first, by rank; then the newest, photos first
    select th.top, th.item_id, i.name, mp.storage_path,
           row_number() over (partition by th.top
                              order by cc.rank nulls last, (mp.storage_path is null), th.added_at desc, th.item_id) as ord
    from things th
    join public.items i on i.id = th.item_id
    left join main_photo mp on mp.item_id = th.item_id
    left join public.collection_covers cc on cc.collection_id = th.top and cc.item_id = th.item_id
  ),
  my_tab as (                   -- only the sets on my Sets tab count (Ethan, 2026-12-04)
    select us.set_id from public.user_sets us where us.owner_id = (select auth.uid())
  ),
  set_counts as (               -- sets a thing belongs to: through its release's works, or a piece it fills by hand
    select x.top, count(distinct x.set_id)::integer as sets
    from (
      select th.top, sm.set_id
      from things th
      join public.items i on i.id = th.item_id
      join public.release_works rw on rw.release_id = i.release_id
      join public.set_members sm on sm.work_id = rw.work_id
      union all
      select th.top, f.set_id
      from things th
      join public.set_piece_items f on f.item_id = th.item_id and f.owner_id = (select auth.uid())
    ) x
    where x.set_id in (select t.set_id from my_tab t)
    group by x.top
  )
  select m.id, m.name, m.parent_id, coalesce(l.depth, 0), m.created_at, m.updated_at, m.shared,
         (select count(*)::integer from tree t where t.top = m.id and t.lvl > 0),
         (select count(*)::integer from things th where th.top = m.id),
         (select count(*)::integer from public.collection_items ci where ci.collection_id = m.id),
         coalesce((select s.sets from set_counts s where s.top = m.id), 0),
         coalesce((select array_agg(r.item_id order by r.ord) from ranked r where r.top = m.id and r.ord <= 4), '{}'),
         coalesce((select array_agg(r.name order by r.ord) from ranked r where r.top = m.id and r.ord <= 4), '{}'),
         coalesce((select array_agg(r.storage_path order by r.ord) from ranked r where r.top = m.id and r.ord <= 4), '{}'),
         m.cover_path
  from mine m
  left join levels l on l.id = m.id
  order by m.updated_at desc, m.id;
$$;
revoke execute on function public.collection_summaries() from public, anon;
grant execute on function public.collection_summaries() to authenticated;

-- 4 ------------------------------------------------------------------------------------------------------------
-- The only way anon reads private data. One row per (collection, one of its own things); a collection with nothing of
-- its own gives one row with the thing's columns null. The shared collection first (depth 0, parent_id null), then the
-- ones inside it by depth and name, newest things first. With p_collection_id, the same tree, but only if that
-- collection is in it (the page /s/<token>/<id>); otherwise nothing, the same as a wrong token.
create function public.shared_collection_tree(p_token text, p_collection_id uuid default null)
returns table (collection_id uuid, collection_name text, parent_id uuid, depth integer, has_cover boolean, sets integer,
               mosaic_item_ids uuid[],
               item_id uuid, item_name text, category text, release_title text, edition text, format text,
               condition_grade text, sealed boolean, added_at timestamptz)
language sql stable security definer set search_path = '' as $$
  with recursive tree as (
    select c.id, c.name, null::uuid as parent_id, 0 as depth, c.owner_id, c.cover_path
    from public.collections c
    where p_token is not null and length(p_token) >= 22 and c.share_token = p_token
    union all
    select c.id, c.name, c.parent_id, t.depth + 1, c.owner_id, c.cover_path
    from public.collections c join tree t on c.parent_id = t.id and c.owner_id = t.owner_id
    where t.depth < 2
  ),
  ok as (                       -- the tree, only when the collection asked for is in it (none asked: the shared one)
    select t.* from tree t
    where p_collection_id is null or exists (select 1 from tree x where x.id = p_collection_id)
  ),
  below as (                    -- each collection with itself and every collection below it
    select o.id as top, o.id as node, 0 as lvl from ok o
    union all
    select b.top, o.id, b.lvl + 1 from below b join ok o on o.parent_id = b.node where b.lvl < 2
  ),
  own as (                      -- each collection's own things
    select o.id as collection_id, ci.item_id, ci.added_at
    from ok o
    join public.collection_items ci on ci.collection_id = o.id
    join public.items i on i.id = ci.item_id and i.owner_id = o.owner_id
  ),
  things as (                   -- each collection's distinct things, from it and below
    select b.top, w.item_id, max(w.added_at) as added_at
    from below b join own w on w.collection_id = b.node
    group by b.top, w.item_id
  ),
  main_photo as (
    select distinct on (p.item_id) p.item_id, p.storage_path
    from public.photos p where p.item_id in (select w.item_id from own w)
    order by p.item_id, p.position, p.created_at
  ),
  ranked as (                   -- as collection_summaries: chosen covers by rank, then the newest, photos first
    select th.top, th.item_id,
           row_number() over (partition by th.top
                              order by cc.rank nulls last, (mp.storage_path is null), th.added_at desc, th.item_id) as ord
    from things th
    left join main_photo mp on mp.item_id = th.item_id
    left join public.collection_covers cc on cc.collection_id = th.top and cc.item_id = th.item_id
  ),
  tab as (                      -- the owner's Sets tab
    select us.set_id from public.user_sets us where us.owner_id in (select o.owner_id from ok o)
  ),
  set_counts as (
    select x.top, count(distinct x.set_id)::integer as sets
    from (
      select th.top, sm.set_id
      from things th
      join public.items i on i.id = th.item_id
      join public.release_works rw on rw.release_id = i.release_id
      join public.set_members sm on sm.work_id = rw.work_id
      union all
      select th.top, f.set_id
      from things th
      join public.set_piece_items f on f.item_id = th.item_id and f.owner_id in (select o.owner_id from ok o)
    ) x
    where x.set_id in (select t.set_id from tab t)
    group by x.top
  )
  select o.id, o.name, o.parent_id, o.depth, o.cover_path is not null,
         coalesce((select s.sets from set_counts s where s.top = o.id), 0),
         coalesce((select array_agg(r.item_id order by r.ord) from ranked r where r.top = o.id and r.ord <= 4), '{}'),
         i.id, i.name, cat.name, rel.title, rel.edition, rel.format, i.condition_grade, i.sealed, w.added_at
  from ok o
  left join own w on w.collection_id = o.id
  left join public.items i on i.id = w.item_id
  left join public.categories cat on cat.id = i.category_id
  left join public.releases rel on rel.id = i.release_id
  order by o.depth, o.name, o.id, w.added_at desc nulls last, i.name;
$$;
revoke execute on function public.shared_collection_tree(text, uuid) from public;
grant execute on function public.shared_collection_tree(text, uuid) to anon, authenticated;

-- 5 ------------------------------------------------------------------------------------------------------------
-- The main photo's path of each thing shared_collection_tree() lists for this token, and of nothing else.
create or replace function public.shared_collection_photos(p_token text)
returns table (item_id uuid, storage_path text)
language sql stable security invoker set search_path = '' as $$
  select distinct on (p.item_id) p.item_id, p.storage_path
  from public.photos p
  where p.item_id in (select s.item_id from public.shared_collection_tree(p_token) s where s.item_id is not null)
  order by p.item_id, p.position, p.created_at;
$$;
revoke execute on function public.shared_collection_photos(text) from public, anon, authenticated;
grant execute on function public.shared_collection_photos(text) to service_role;

-- The uploaded cover's path of each collection in this token's tree that has one.
create function public.shared_collection_covers(p_token text)
returns table (collection_id uuid, storage_path text)
language sql stable security invoker set search_path = '' as $$
  select c.id, c.cover_path
  from public.collections c
  where c.cover_path is not null
    and c.id in (select s.collection_id from public.shared_collection_tree(p_token) s);
$$;
revoke execute on function public.shared_collection_covers(text) from public, anon, authenticated;
grant execute on function public.shared_collection_covers(text) to service_role;

-- Replaced by shared_collection_tree().
drop function public.get_shared_collection(text);
