-- CK1: the fixes from Ethan's check of batch C (docs/BATCH_C2_PLAN.md "CK1"; docs/VISUAL_DIRECTION.md 6.2 and 7).
-- Builds on 20261204120000_nested_collections.sql, 20261204130000_collections_review_fixes.sql and
-- 20261204180000_private_sets.sql.
--
-- 1. A TMDB collection's catalog set is made of its films (item 1). The cause of the bug: the S15b walk seeded catalog
--    sets straight into the local database (as the admin, not through the app), keyed by real TMDB collection ids
--    (tmdb_collection 119 for The Lord of the Rings) but with pieces that were new works it made itself, with no
--    catalog_ref and shortened titles ("The Two Towers"). The app's own path makes each film by its tmdb_movie ref
--    (work_from_catalog(), as F5 does), but POST /api/sets/add reuses any catalog set already keyed by the collection,
--    and nothing in the database said a TMDB collection's pieces must be TMDB films; so adding the collection later put
--    that seeded set on Ethan's tab, whose pieces matched none of the films his 4K box links.
--    a. set_members_check() now also refuses a piece of a tmdb_collection set whose work isn't a TMDB film
--       (catalog_ref tmdb_movie:<id>): detail 'collection_piece'.
--    b. repair_tmdb_collection_sets() relinks the pieces of catalog sets already made that way to the works with those
--       films' TMDB ids, where they exist. Which film a piece was is read from the collection's own facts as the
--       catalog service cached them (catalog_cache, never typed text): the cached film whose title is the piece's,
--       or ends with ": " and the piece's title ("The Lord of the Rings: The Two Towers"), when exactly one does. The
--       works it unlinks are deleted when nothing else uses them. It runs once here; local only today (the cloud has no
--       such set). Pieces it can't place are left as they are and named in a notice.
-- 2. Cover things move to their own table (item 7): collection_covers (collection, item, rank 1 to 4), an item allowed
--    only if it is in the collection or any collection below it. set_collection_covers() checks that under the owner's
--    advisory lock (S14a's lock order: the lock first, then rows) and is now security definer, because users can only
--    read the table: the function is the one way to write it. collection_items.cover_rank (1 to 3, things directly
--    inside) is copied over and dropped, and collection_things() loses that column.
--    collection_inside(id): every thing in a collection and below, each with the collection it is in, its main photo
--    and its cover rank, for the cover sheet's tick list ("In Manga › Trigun").
-- 3. collection_summaries(): the mosaic is up to four (the chosen covers still inside, by rank, then the newest from it
--    and below, photos first), and Sets counts a set only when it is on the owner's Sets tab (user_sets), as the item
--    page's In sets and the set page already do (item 8; Ethan, 2026-12-04).

-- 1a -----------------------------------------------------------------------------------------------------------
create or replace function public.set_members_check() returns trigger
language plpgsql set search_path = '' as $$
declare
  v_catalog boolean;
  v_source  text;
begin
  select s.owner_id is null, s.source into v_catalog, v_source from public.sets s where s.id = new.set_id;
  if v_catalog and new.work_id is null then
    raise exception 'A piece of a catalog set needs a work' using errcode = 'PT422', detail = 'catalog_piece';
  end if;
  if v_source = 'tmdb_collection' and not exists (
       select 1 from public.works w where w.id = new.work_id and left(w.catalog_ref, 11) = 'tmdb_movie:') then
    raise exception 'A piece of a TMDB collection is one of its films' using errcode = 'PT422', detail = 'collection_piece';
  end if;
  return new;
end;
$$;

-- 1b -----------------------------------------------------------------------------------------------------------
create function public.repair_tmdb_collection_sets()
returns integer
language plpgsql volatile set search_path = '' as $$
declare
  r        record;
  v_parts  jsonb;
  v_refs   text[];
  v_work   uuid;
  v_fixed  integer := 0;
  v_old    uuid[] := '{}';
begin
  for r in
    select sm.id as member_id, sm.set_id, sm.position, sm.work_id, w.title, s.external_id, s.name as set_name
    from public.set_members sm
    join public.sets s on s.id = sm.set_id
    join public.works w on w.id = sm.work_id
    where s.source = 'tmdb_collection' and s.owner_id is null
      and (w.catalog_ref is null or left(w.catalog_ref, 11) <> 'tmdb_movie:')
    order by sm.set_id, sm.position
  loop
    -- The collection's films, as the catalog service cached them: work:<ref> holds the fact itself, and
    -- work:<ref>:fetch the answer it came in ({items: [fact]}).
    select coalesce(
             (select c.response->'parts' from public.catalog_cache c where c.key = 'work:tmdb_collection:' || r.external_id),
             (select c.response->'items'->0->'parts' from public.catalog_cache c
              where c.key = 'work:tmdb_collection:' || r.external_id || ':fetch'))
      into v_parts;
    select array_agg(p->>'ref') into v_refs
    from jsonb_array_elements(coalesce(v_parts, '[]'::jsonb)) p
    where left(p->>'ref', 11) = 'tmdb_movie:'
      and (lower(btrim(p->>'title')) = lower(btrim(r.title))
           or right(lower(btrim(p->>'title')), length(btrim(r.title)) + 2) = ': ' || lower(btrim(r.title)));
    v_work := null;
    if cardinality(v_refs) = 1 then
      select w.id into v_work from public.works w where w.catalog_ref = v_refs[1];
    end if;
    if v_work is null or exists (select 1 from public.set_members x where x.set_id = r.set_id and x.work_id = v_work) then
      raise notice 'Set "%" piece % ("%") left as it is: no single film of that collection to relink it to',
        r.set_name, r.position, r.title;
      continue;
    end if;
    update public.set_members set work_id = v_work where id = r.member_id;
    v_old := v_old || r.work_id;
    v_fixed := v_fixed + 1;
  end loop;
  -- The duplicate films it unlinked go, when nothing else uses them.
  delete from public.works w
  where w.id = any (v_old) and w.catalog_ref is null
    and not exists (select 1 from public.set_members x where x.work_id = w.id)
    and not exists (select 1 from public.release_works x where x.work_id = w.id)
    and not exists (select 1 from public.wishlist x where x.work_id = w.id);
  return v_fixed;
end;
$$;
revoke execute on function public.repair_tmdb_collection_sets() from public, anon, authenticated;
grant execute on function public.repair_tmdb_collection_sets() to service_role;

select public.repair_tmdb_collection_sets();

-- 2 ------------------------------------------------------------------------------------------------------------
create table public.collection_covers (
  owner_id       uuid not null default auth.uid() references auth.users (id) on delete cascade,
  collection_id  uuid not null,
  item_id        uuid not null,
  rank           smallint not null check (rank between 1 and 4),
  primary key (collection_id, rank),
  unique (collection_id, item_id),
  foreign key (owner_id, collection_id) references public.collections (owner_id, id) on delete cascade,
  foreign key (owner_id, item_id)       references public.items (owner_id, id) on delete cascade
);
create index collection_covers_item_idx on public.collection_covers (owner_id, item_id);
alter table public.collection_covers enable row level security;
create policy collection_covers_read on public.collection_covers for select to authenticated
  using (owner_id = (select auth.uid()));
revoke all on public.collection_covers from anon, authenticated;
grant select on public.collection_covers to authenticated;

insert into public.collection_covers (owner_id, collection_id, item_id, rank)
select ci.owner_id, ci.collection_id, ci.item_id, ci.cover_rank
from public.collection_items ci where ci.cover_rank is not null;

drop function public.collection_things(uuid);
alter table public.collection_items drop column cover_rank;   -- its unique index goes with it

-- A collection's own things, newest first, each with its main photo's path. As before, without cover_rank.
create function public.collection_things(p_collection_id uuid)
returns table (item_id uuid, added_at timestamptz, name text, category_id uuid, release_id uuid,
               condition_grade text, sealed boolean, created_at timestamptz, storage_path text)
language sql stable security invoker set search_path = '' as $$
  select ci.item_id, ci.added_at, i.name, i.category_id, i.release_id, i.condition_grade, i.sealed, i.created_at,
         (select p.storage_path from public.photos p where p.item_id = i.id order by p.position, p.created_at limit 1)
  from public.collection_items ci
  join public.items i on i.id = ci.item_id
  where ci.collection_id = p_collection_id
  order by ci.added_at desc, ci.item_id;
$$;
revoke execute on function public.collection_things(uuid) from public, anon;
grant execute on function public.collection_things(uuid) to authenticated;

-- Up to four cover things, in order, each in the collection or in any collection below it. An empty list goes back to
-- the four newest. Security definer: users may only read collection_covers, so this is the one way to write it; it
-- checks the owner itself, takes the owner's lock before any row, and reads only the owner's rows.
create or replace function public.set_collection_covers(p_collection_id uuid, p_item_ids uuid[])
returns void
language plpgsql security definer set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_ids   uuid[] := coalesce(p_item_ids, '{}');
begin
  if v_owner is null then
    raise exception 'No such collection' using errcode = 'PT404';
  end if;
  perform pg_advisory_xact_lock(hashtextextended('provenance.collections.' || v_owner::text, 0));
  perform 1 from public.collections c where c.id = p_collection_id and c.owner_id = v_owner for update;
  if not found then
    raise exception 'No such collection' using errcode = 'PT404';
  end if;
  if cardinality(v_ids) > 4 then
    raise exception 'Pick at most four cover things.' using errcode = 'PT422', detail = 'too_many';
  end if;
  if array_position(v_ids, null) is not null or cardinality(v_ids) <> (select count(distinct x) from unnest(v_ids) x) then
    raise exception 'Pick each cover thing once.' using errcode = 'PT422', detail = 'repeated';
  end if;
  if exists (
    with recursive below as (
      select p_collection_id as id, 0 as lvl
      union all
      select c.id, b.lvl + 1 from public.collections c join below b on c.parent_id = b.id
      where c.owner_id = v_owner and b.lvl < 2
    )
    select 1 from unnest(v_ids) x
    where not exists (select 1 from public.collection_items ci join below b on b.id = ci.collection_id
                      where ci.item_id = x and ci.owner_id = v_owner)) then
    raise exception 'A cover thing has to be in this collection or in a collection inside it.'
      using errcode = 'PT422', detail = 'not_inside';
  end if;
  delete from public.collection_covers where collection_id = p_collection_id and owner_id = v_owner;
  insert into public.collection_covers (owner_id, collection_id, item_id, rank)
  select v_owner, p_collection_id, u.x, u.n from unnest(v_ids) with ordinality u(x, n);
end;
$$;
revoke execute on function public.set_collection_covers(uuid, uuid[]) from public, anon;
grant execute on function public.set_collection_covers(uuid, uuid[]) to authenticated;

-- Every thing in a collection and below, one row per (thing, collection it is in), newest first, with its main photo's
-- path and its rank among this collection's covers (null if it isn't one). Security invoker: RLS decides.
create function public.collection_inside(p_collection_id uuid)
returns table (item_id uuid, collection_id uuid, name text, category_id uuid, added_at timestamptz, storage_path text,
               cover_rank smallint)
language sql stable security invoker set search_path = '' as $$
  with recursive below as (
    select c.id, 0 as lvl from public.collections c where c.id = p_collection_id
    union all
    select c.id, b.lvl + 1 from public.collections c join below b on c.parent_id = b.id where b.lvl < 2
  )
  select ci.item_id, ci.collection_id, i.name, i.category_id, ci.added_at,
         (select p.storage_path from public.photos p where p.item_id = i.id order by p.position, p.created_at limit 1),
         cc.rank
  from below b
  join public.collection_items ci on ci.collection_id = b.id
  join public.items i on i.id = ci.item_id
  left join public.collection_covers cc on cc.collection_id = p_collection_id and cc.item_id = ci.item_id
  order by ci.added_at desc, ci.item_id, ci.collection_id;
$$;
revoke execute on function public.collection_inside(uuid) from public, anon;
grant execute on function public.collection_inside(uuid) to authenticated;

-- 3 ------------------------------------------------------------------------------------------------------------
create or replace function public.collection_summaries()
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
         coalesce((select array_agg(r.storage_path order by r.ord) from ranked r where r.top = m.id and r.ord <= 4), '{}')
  from mine m
  left join levels l on l.id = m.id
  order by m.updated_at desc, m.id;
$$;
