-- S14a: nested collections, their counts and cover photos, and sharing by link (docs/BATCH_C_PLAN.md, S14a;
-- docs/VISUAL_DIRECTION.md section 7, "Collections" and "A collection").
--
-- 1. collections.parent_id: a collection may sit inside another of the same owner's (a same-owner composite key, as
--    every private link; deleting a collection deletes the ones inside it, never the things). updated_at, for "Sorted by
--    recently changed": touched by a rename or a move, by things going in or out, and by a collection made or moved
--    inside it, all the way up.
-- 2. Nesting stops at two deep: a top-level collection is depth 0, the deepest allowed depth 2 (Anime and manga > Manga
--    > Trigun). collections_check_nesting() refuses an insert or a move that would put any collection at depth 3,
--    counting the moved collection's own subtree, and refuses a loop (a collection inside itself or one inside it).
--    It takes a per-owner advisory lock first, so two moves at once can't make depth 3 between them: the second waits
--    for the first to commit, and its queries (a new snapshot each, in READ COMMITTED, PostgREST's level) see the first
--    one's result. Errors are PT422 with detail 'too_deep' or 'loop'; the API words them.
-- 3. collection_items.cover_rank: 1 to 3, unique per collection, null otherwise ("Change the cover photos").
-- 4. collection_summaries(): every one of my collections with Subcollections, Things and Sets counted over every level
--    below (Things: distinct items; Sets: distinct sets any of those things is a piece of, through release_works and
--    set_members; S15a adds private sets) and its three mosaic photos (the chosen covers first, then the newest things
--    from it and below, photos before none). Security invoker: RLS decides what it sees.
-- 5. create_collection(), add_collection_items(), set_collection_covers(), share_collection(): small invoker functions
--    so each change is one transaction (a collection is never made without the things picked for it).
-- 6. get_shared_collection(token), replaced: the shared collection and every collection inside it, with the same
--    catalog-safe fields as before (never price paid, location, notes, giver or occasion). Anon may call it. A wrong or
--    cleared token returns nothing. shared_collection_photos(token) gives the main photo path of each thing it listed,
--    for the backend's service role only, which signs them for a short time.

-- 1 ------------------------------------------------------------------------------------------------------------
alter table public.collections
  add column parent_id  uuid,
  add column updated_at timestamptz not null default now(),
  add constraint collections_parent_not_self check (parent_id <> id),
  add constraint collections_parent_fk foreign key (owner_id, parent_id)
    references public.collections (owner_id, id) on delete cascade;
create index collections_parent_idx on public.collections (owner_id, parent_id);

create trigger collections_touch before update on public.collections
  for each row execute function public.touch_updated_at();

-- 2 ------------------------------------------------------------------------------------------------------------
create function public.collections_check_nesting() returns trigger
language plpgsql set search_path = '' as $$
declare
  v_depth  integer := 0;        -- where NEW would sit: 0 at the top level
  v_height integer := 0;        -- levels of collections inside NEW (a move carries them along)
  v_at     uuid := new.parent_id;
begin
  if new.parent_id is null then
    return new;                 -- the top level is never too deep, and can't make a loop
  end if;
  perform pg_advisory_xact_lock(hashtextextended('provenance.collections.' || new.owner_id::text, 0));

  -- Up from the new parent. Every collection already sits at most two deep, so the walk ends within three steps.
  while v_at is not null and v_depth <= 3 loop
    if v_at = new.id then
      raise exception 'A collection can''t go inside itself, or inside a collection that is inside it.'
        using errcode = 'PT422', detail = 'loop';
    end if;
    v_depth := v_depth + 1;
    select c.parent_id into v_at from public.collections c where c.id = v_at and c.owner_id = new.owner_id;
    -- Not found (not mine, or gone): v_at is null and the walk ends; the foreign key refuses the row.
  end loop;

  if tg_op = 'UPDATE' then
    with recursive below as (
      select c.id, 1 as lvl from public.collections c where c.parent_id = new.id and c.owner_id = new.owner_id
      union all
      select c.id, b.lvl + 1 from public.collections c join below b on c.parent_id = b.id
      where c.owner_id = new.owner_id and b.lvl < 3
    )
    select coalesce(max(lvl), 0) into v_height from below;
  end if;

  if v_depth + v_height > 2 then
    if v_height > 0 then
      raise exception 'That would put the collections inside it more than two deep. Collections nest at most two deep.'
        using errcode = 'PT422', detail = 'too_deep';
    end if;
    raise exception 'Collections nest at most two deep, so this one can''t go there.'
      using errcode = 'PT422', detail = 'too_deep';
  end if;
  return new;
end;
$$;
create trigger collections_nesting before insert or update of parent_id on public.collections
  for each row execute function public.collections_check_nesting();

-- A collection made or moved inside another changes the ones above it ("recently changed").
create function public.collections_touch_parents() returns trigger
language plpgsql set search_path = '' as $$
begin
  with recursive up as (
    select c.id, c.parent_id, 0 as lvl from public.collections c
    where c.id in (new.parent_id, case when tg_op = 'UPDATE' then old.parent_id end)
    union all
    select c.id, c.parent_id, u.lvl + 1 from public.collections c join up u on c.id = u.parent_id where u.lvl < 3
  )
  update public.collections set updated_at = now() where id in (select id from up);
  return null;
end;
$$;
create trigger collections_touch_parents after insert or update of parent_id on public.collections
  for each row execute function public.collections_touch_parents();

-- 3 ------------------------------------------------------------------------------------------------------------
alter table public.collection_items
  add column cover_rank smallint check (cover_rank between 1 and 3);
create unique index collection_items_cover_idx on public.collection_items (collection_id, cover_rank)
  where cover_rank is not null;

-- Things going in or out change the collection and the ones above it. Statement-level, so adding 200 things touches
-- each collection once. A collection being deleted is gone by the time this runs, so it touches nothing.
create function public.collection_items_touch() returns trigger
language plpgsql set search_path = '' as $$
begin
  with recursive up as (
    select c.id, c.parent_id, 0 as lvl from public.collections c where c.id in (select collection_id from changed)
    union all
    select c.id, c.parent_id, u.lvl + 1 from public.collections c join up u on c.id = u.parent_id where u.lvl < 3
  )
  update public.collections set updated_at = now() where id in (select id from up);
  return null;
end;
$$;
create trigger collection_items_touch_added after insert on public.collection_items
  referencing new table as changed for each statement execute function public.collection_items_touch();
create trigger collection_items_touch_removed after delete on public.collection_items
  referencing old table as changed for each statement execute function public.collection_items_touch();

-- 4 ------------------------------------------------------------------------------------------------------------
create function public.collection_summaries()
returns table (id uuid, name text, parent_id uuid, depth integer, created_at timestamptz, updated_at timestamptz,
               shared boolean, subcollections integer, things integer, own_things integer, sets integer,
               mosaic_item_ids uuid[], mosaic_names text[], mosaic_paths text[])
language sql stable security invoker set search_path = '' as $$
  with recursive mine as (
    select c.id, c.name, c.parent_id, c.created_at, c.updated_at, c.share_token is not null as shared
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
    select t.top, ci.item_id, max(ci.added_at) as added_at,
           max(ci.cover_rank) filter (where ci.collection_id = t.top) as cover_rank
    from tree t join public.collection_items ci on ci.collection_id = t.node
    group by t.top, ci.item_id
  ),
  main_photo as (               -- an item's main photo is its first (P1: the one chosen to show first)
    select distinct on (p.item_id) p.item_id, p.storage_path
    from public.photos p where p.item_id in (select th.item_id from things th)
    order by p.item_id, p.position, p.created_at
  ),
  ranked as (
    select th.top, th.item_id, i.name, mp.storage_path,
           row_number() over (partition by th.top
                              order by th.cover_rank nulls last, (mp.storage_path is null), th.added_at desc, th.item_id) as ord
    from things th
    join public.items i on i.id = th.item_id
    left join main_photo mp on mp.item_id = th.item_id
  ),
  set_counts as (
    select th.top, count(distinct sm.set_id)::integer as sets
    from things th
    join public.items i on i.id = th.item_id
    join public.release_works rw on rw.release_id = i.release_id
    join public.set_members sm on sm.work_id = rw.work_id
    group by th.top
  )
  select m.id, m.name, m.parent_id, coalesce(l.depth, 0), m.created_at, m.updated_at, m.shared,
         (select count(*)::integer from tree t where t.top = m.id and t.lvl > 0),
         (select count(*)::integer from things th where th.top = m.id),
         (select count(*)::integer from public.collection_items ci where ci.collection_id = m.id),
         coalesce((select s.sets from set_counts s where s.top = m.id), 0),
         coalesce((select array_agg(r.item_id order by r.ord) from ranked r where r.top = m.id and r.ord <= 3), '{}'),
         coalesce((select array_agg(r.name order by r.ord) from ranked r where r.top = m.id and r.ord <= 3), '{}'),
         coalesce((select array_agg(r.storage_path order by r.ord) from ranked r where r.top = m.id and r.ord <= 3), '{}')
  from mine m
  left join levels l on l.id = m.id
  order by m.updated_at desc, m.id;
$$;
revoke execute on function public.collection_summaries() from public, anon;
grant execute on function public.collection_summaries() to authenticated;

-- 5 ------------------------------------------------------------------------------------------------------------
-- A new collection with the things picked for it, in one transaction. RLS and the same-owner keys refuse another
-- owner's parent or items; the nesting trigger refuses depth 3.
create function public.create_collection(p_name text, p_parent_id uuid default null, p_item_ids uuid[] default '{}')
returns uuid
language plpgsql security invoker set search_path = '' as $$
declare
  v_id uuid;
begin
  insert into public.collections (name, parent_id) values (p_name, p_parent_id) returning id into v_id;
  insert into public.collection_items (collection_id, item_id)
  select v_id, x from (select distinct unnest(coalesce(p_item_ids, '{}')) as x) picked;
  return v_id;
end;
$$;
revoke execute on function public.create_collection(text, uuid, uuid[]) from public, anon;
grant execute on function public.create_collection(text, uuid, uuid[]) to authenticated;

-- Adds things; ones already in it are left as they are. Returns how many went in.
create function public.add_collection_items(p_collection_id uuid, p_item_ids uuid[])
returns integer
language plpgsql security invoker set search_path = '' as $$
declare
  v_added integer;
begin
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
revoke execute on function public.add_collection_items(uuid, uuid[]) from public, anon;
grant execute on function public.add_collection_items(uuid, uuid[]) to authenticated;

-- The cover photos: up to three of the collection's own things, in order. An empty list goes back to the newest three.
-- The collection's row is locked first, so two changes at once can't both take rank 1.
create function public.set_collection_covers(p_collection_id uuid, p_item_ids uuid[])
returns void
language plpgsql security invoker set search_path = '' as $$
declare
  v_ids uuid[] := coalesce(p_item_ids, '{}');
  i integer;
begin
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
revoke execute on function public.set_collection_covers(uuid, uuid[]) from public, anon;
grant execute on function public.set_collection_covers(uuid, uuid[]) to authenticated;

-- Makes the share link (or keeps the one it has) and returns its token. Stop sharing clears share_token.
create function public.share_collection(p_collection_id uuid)
returns text
language plpgsql security invoker set search_path = '' as $$
declare
  v_token text;
begin
  update public.collections set share_token = coalesce(share_token, public.new_share_token())
  where id = p_collection_id returning share_token into v_token;
  if v_token is null then
    raise exception 'No such collection' using errcode = 'PT404';
  end if;
  return v_token;
end;
$$;
revoke execute on function public.share_collection(uuid) from public, anon;
grant execute on function public.share_collection(uuid) to authenticated;

-- 6 ------------------------------------------------------------------------------------------------------------
-- Replaced: the old one listed only the things directly in the shared collection, and its columns change.
drop function public.get_shared_collection(text);

-- The only way anon reads private data. One row per thing (a collection with nothing in it gives one row with the
-- thing's columns null), the shared collection first (depth 0, parent_id null), then the ones inside it, newest things
-- first. Never price_paid, location, notes, giver, occasion or the owner.
create function public.get_shared_collection(p_token text)
returns table (collection_id uuid, collection_name text, parent_id uuid, depth integer,
               item_id uuid, item_name text, category text, release_title text, edition text, format text,
               condition_grade text, sealed boolean)
language sql stable security definer set search_path = '' as $$
  with recursive tree as (
    select c.id, c.name, null::uuid as parent_id, 0 as depth, c.owner_id
    from public.collections c
    where p_token is not null and length(p_token) >= 22 and c.share_token = p_token
    union all
    select c.id, c.name, c.parent_id, t.depth + 1, c.owner_id
    from public.collections c join tree t on c.parent_id = t.id and c.owner_id = t.owner_id
    where t.depth < 2
  )
  select t.id, t.name, t.parent_id, t.depth, i.id, i.name, cat.name, r.title, r.edition, r.format,
         i.condition_grade, i.sealed
  from tree t
  left join public.collection_items ci on ci.collection_id = t.id
  left join public.items i on i.id = ci.item_id and i.owner_id = t.owner_id
  left join public.categories cat on cat.id = i.category_id
  left join public.releases r on r.id = i.release_id
  order by t.depth, t.name, t.id, ci.added_at desc nulls last, i.name;
$$;
revoke execute on function public.get_shared_collection(text) from public;
grant execute on function public.get_shared_collection(text) to anon, authenticated;

-- The main photo's path of each thing get_shared_collection() lists for this token, and of nothing else. For the
-- backend's service role, which signs them for a short time; anon and users never see a path through it.
create function public.shared_collection_photos(p_token text)
returns table (item_id uuid, storage_path text)
language sql stable security invoker set search_path = '' as $$
  select distinct on (p.item_id) p.item_id, p.storage_path
  from public.photos p
  where p.item_id in (select s.item_id from public.get_shared_collection(p_token) s where s.item_id is not null)
  order by p.item_id, p.position, p.created_at;
$$;
revoke execute on function public.shared_collection_photos(text) from public, anon, authenticated;
grant execute on function public.shared_collection_photos(text) to service_role;
