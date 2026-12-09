-- CK3's review (code-review high), the database side:
--
-- 1. shared_collection_tree() no longer gives anon when a thing was put in a collection (a timestamp is not a catalog
--    fact). In its place, `newest_rank`: one number per thing over the whole shared tree, 1 the newest (by the latest
--    time it went into any collection in the tree, item id as the tiebreak), so the shared page can still order Newest
--    and Oldest. The function is made again (its columns change); the two service-role functions that read it are made
--    again with the same bodies.
-- 2. delete_collection() returns the uploaded covers' paths of every collection it deletes (it and the ones inside it),
--    read under the owner's lock in the same transaction as the delete, so the backend deletes exactly those files: a
--    collection moved out of the subtree, or a cover uploaded, at the same time can't be caught by a list read earlier.

-- 1 ------------------------------------------------------------------------------------------------------------
drop function public.shared_collection_tree(text, uuid);

create function public.shared_collection_tree(p_token text, p_collection_id uuid default null)
returns table (collection_id uuid, collection_name text, parent_id uuid, depth integer, has_cover boolean, sets integer,
               mosaic_item_ids uuid[],
               item_id uuid, item_name text, category text, release_title text, edition text, format text,
               condition_grade text, sealed boolean, newest_rank integer)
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
  recency as (                  -- one rank per thing over the whole tree: 1 is the newest
    select w.item_id, row_number() over (order by max(w.added_at) desc, w.item_id)::integer as newest_rank
    from own w group by w.item_id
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
         i.id, i.name, cat.name, rel.title, rel.edition, rel.format, i.condition_grade, i.sealed, rc.newest_rank
  from ok o
  left join own w on w.collection_id = o.id
  left join public.items i on i.id = w.item_id
  left join recency rc on rc.item_id = w.item_id
  left join public.categories cat on cat.id = i.category_id
  left join public.releases rel on rel.id = i.release_id
  order by o.depth, o.name, o.id, w.added_at desc nulls last, i.name;
$$;
revoke execute on function public.shared_collection_tree(text, uuid) from public;
grant execute on function public.shared_collection_tree(text, uuid) to anon, authenticated;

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

create or replace function public.shared_collection_covers(p_token text)
returns table (collection_id uuid, storage_path text)
language sql stable security invoker set search_path = '' as $$
  select c.id, c.cover_path
  from public.collections c
  where c.cover_path is not null
    and c.id in (select s.collection_id from public.shared_collection_tree(p_token) s);
$$;
revoke execute on function public.shared_collection_covers(text) from public, anon, authenticated;
grant execute on function public.shared_collection_covers(text) to service_role;

-- 2 ------------------------------------------------------------------------------------------------------------
drop function public.delete_collection(uuid);

-- Deletes a collection and the ones inside it (never the things) and returns their uploaded covers' paths, read after
-- the owner's lock, so nothing can move in or out of the subtree, or get a new cover, between the read and the delete.
create function public.delete_collection(p_collection_id uuid)
returns text[]
language plpgsql security invoker set search_path = '' as $$
declare
  v_paths text[];
begin
  perform pg_advisory_xact_lock(hashtextextended('provenance.collections.' || (select auth.uid())::text, 0));
  if not exists (select 1 from public.collections c where c.id = p_collection_id) then
    raise exception 'No such collection' using errcode = 'PT404';
  end if;
  with recursive below as (
    select c.id, c.cover_path, 0 as lvl from public.collections c where c.id = p_collection_id
    union all
    select c.id, c.cover_path, b.lvl + 1 from public.collections c join below b on c.parent_id = b.id where b.lvl < 2
  )
  select coalesce(array_agg(b.cover_path order by b.lvl, b.id) filter (where b.cover_path is not null), '{}')
  into v_paths from below b;
  delete from public.collections where id = p_collection_id;
  return v_paths;
end;
$$;
revoke execute on function public.delete_collection(uuid) from public, anon;
grant execute on function public.delete_collection(uuid) to authenticated;
