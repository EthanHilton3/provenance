-- S15a: private sets, the Sets tab, New set (batch run C, part 4; docs/BATCH_C_PLAN.md "S15a").
--
-- Ethan, 2026-12-04: a set someone makes is PRIVATE (owner-only, read and write). Ready-made checklists in the shared
-- catalog (owner_id null) are read by every signed-in user and written only by the service role. A made set's pieces
-- the catalog doesn't know are private names, never new shared works (F7's rule).
--
-- 1. sets.owner_id: null is a catalog set; set is a private set. sets.source + sets.external_id (unique together):
--    a catalog set made from a catalog's list ('tmdb_collection', '119'), so the same TMDB collection is one set however
--    many people add it, even at once (ON CONFLICT on the unique pair). created_by stays hidden (column grants, as works
--    and releases since S12). An owner never changes (a trigger), so a private set can't turn into a catalog one.
-- 2. set_members gets a surrogate key, so a piece can be a name with no work: `name`, `work_id` nullable, at least one
--    of them; `position` not null, 1, 2, 3..., unique per set. A catalog set's pieces need a work (a trigger). Its RLS
--    follows its set: read where the set can be read, written only in my own private set.
-- 3. user_sets(owner_id, set_id): the sets on my Sets tab. A private set is put on it when it is made (a trigger); a
--    catalog set when I add it. Only a catalog set can be taken off (a private set is deleted instead).
-- 4. set_piece_items(owner_id, set_id, position, item_id): I fill a piece with one of my things by hand (a named piece,
--    or a piece whose work none of my items links). Private. Same-owner keys: the item is mine (another user's items can
--    never fill my pieces) and the set is on my tab; the piece must exist.
-- 5. set_progress(set ids): per set on my tab, in one query under RLS: total pieces, have (a piece with a work I own,
--    through AO's works_i_own(), or a piece filled by hand, each piece once), still need, done %, and three mosaic photos.
-- 6. find_catalog_sets(query, limit, external ids): catalog sets whose name has every word typed (or made from the TMDB
--    collections a search found), with their piece counts and whether each is on my tab. create_private_set(name, pieces): a private set with its named pieces and the ones I filled, in one
--    transaction. add_to_my_sets(set): puts a set I can read on my tab, once.
--    catalog_set_from_collection(source, external id, name, works): the service role makes a catalog set from a
--    catalog's list once (its works come from the catalog service, as F5 makes them); a second call returns the first.
-- 7. collection_summaries(): its Sets count also counts the sets a thing fills a piece of by hand (my private sets'
--    named pieces have no work to count them by). RLS keeps every other user's private sets out of it.

-- 1 ------------------------------------------------------------------------------------------------------------
alter table public.sets
  add column owner_id    uuid default auth.uid() references auth.users (id) on delete cascade,
  add column source      text check (source in ('tmdb_collection')),
  add column external_id text check (external_id ~ '^[A-Za-z0-9_-]{1,40}$'),
  add constraint sets_source_external check ((source is null) = (external_id is null)),
  add constraint sets_source_is_catalog check (source is null or owner_id is null),
  add constraint sets_name_length check (length(name) <= 300),
  add constraint sets_source_external_key unique (source, external_id);
create index sets_owner_idx on public.sets (owner_id) where owner_id is not null;

create function public.sets_keep_owner() returns trigger
language plpgsql set search_path = '' as $$
begin
  if new.owner_id is distinct from old.owner_id or new.source is distinct from old.source
     or new.external_id is distinct from old.external_id then
    raise exception 'A set keeps its owner and source' using errcode = 'PT422', detail = 'owner';
  end if;
  return new;
end;
$$;
create trigger sets_keep_owner before update on public.sets
  for each row execute function public.sets_keep_owner();

drop policy sets_read on public.sets;
create policy sets_read on public.sets for select to authenticated
  using (owner_id is null or owner_id = (select auth.uid()));
create policy sets_insert on public.sets for insert to authenticated
  with check (owner_id = (select auth.uid()) and source is null);
create policy sets_update on public.sets for update to authenticated
  using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy sets_delete on public.sets for delete to authenticated
  using (owner_id = (select auth.uid()));

revoke all on public.sets from authenticated;
grant select (id, name, description, owner_id, source, external_id, created_at) on public.sets to authenticated;
grant insert (name, description), update (name, description), delete on public.sets to authenticated;

-- 2 ------------------------------------------------------------------------------------------------------------
alter table public.set_members drop constraint set_members_pkey;
alter table public.set_members
  add column id   uuid not null default gen_random_uuid(),
  add column name text check (length(btrim(name)) between 1 and 300),
  alter column work_id drop not null;
alter table public.set_members add primary key (id);

-- Any catalog rows from before had no order promised: number them in the order they had, then by work.
update public.set_members sm set position = n.pos
from (select id, row_number() over (partition by set_id order by position nulls last, work_id) as pos
      from public.set_members) n
where n.id = sm.id and sm.position is distinct from n.pos;

alter table public.set_members
  alter column position set not null,
  add constraint set_members_position_positive check (position > 0),
  add constraint set_members_work_or_name check (work_id is not null or name is not null),
  add constraint set_members_set_position_key unique (set_id, position),
  add constraint set_members_set_work_key unique (set_id, work_id);

create function public.set_members_check() returns trigger
language plpgsql set search_path = '' as $$
begin
  if new.work_id is null and exists (select 1 from public.sets s where s.id = new.set_id and s.owner_id is null) then
    raise exception 'A piece of a catalog set needs a work' using errcode = 'PT422', detail = 'catalog_piece';
  end if;
  return new;
end;
$$;
create trigger set_members_check before insert or update on public.set_members
  for each row execute function public.set_members_check();

drop policy set_members_read on public.set_members;
create policy set_members_read on public.set_members for select to authenticated
  using (exists (select 1 from public.sets s where s.id = set_members.set_id));
create policy set_members_write on public.set_members for all to authenticated
  using (exists (select 1 from public.sets s where s.id = set_members.set_id and s.owner_id = (select auth.uid())))
  with check (exists (select 1 from public.sets s where s.id = set_members.set_id and s.owner_id = (select auth.uid())));

revoke all on public.set_members from authenticated;
grant select (id, set_id, work_id, name, position) on public.set_members to authenticated;
grant insert (set_id, work_id, name, position), update (work_id, name, position), delete on public.set_members to authenticated;

-- 3 ------------------------------------------------------------------------------------------------------------
create table public.user_sets (
  owner_id  uuid not null default auth.uid() references auth.users (id) on delete cascade,
  set_id    uuid not null references public.sets (id) on delete cascade,
  added_at  timestamptz not null default now(),
  primary key (owner_id, set_id)
);
create index user_sets_set_idx on public.user_sets (set_id);
alter table public.user_sets enable row level security;
create policy user_sets_read on public.user_sets for select to authenticated
  using (owner_id = (select auth.uid()));
-- Only a set I can read (a catalog set, or my own).
create policy user_sets_insert on public.user_sets for insert to authenticated
  with check (owner_id = (select auth.uid()) and exists (select 1 from public.sets s where s.id = user_sets.set_id));
-- Only a catalog set comes off the tab; my own set is deleted instead (which takes it off).
create policy user_sets_delete on public.user_sets for delete to authenticated
  using (owner_id = (select auth.uid())
         and exists (select 1 from public.sets s where s.id = user_sets.set_id and s.owner_id is null));
revoke all on public.user_sets from anon, authenticated;
grant select, insert (set_id), delete on public.user_sets to authenticated;

-- Security definer: users may only send set_id to user_sets (owner_id is their own by default); the row it writes is
-- the new set's owner, whom sets_insert has already checked is auth.uid().
create function public.sets_on_my_tab() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.user_sets (owner_id, set_id) values (new.owner_id, new.id) on conflict do nothing;
  return null;
end;
$$;
create trigger sets_on_my_tab after insert on public.sets
  for each row when (new.owner_id is not null) execute function public.sets_on_my_tab();

-- 4 ------------------------------------------------------------------------------------------------------------
create table public.set_piece_items (
  owner_id    uuid not null default auth.uid() references auth.users (id) on delete cascade,
  set_id      uuid not null,
  position    integer not null,
  item_id     uuid not null,
  created_at  timestamptz not null default now(),
  primary key (owner_id, set_id, position),
  foreign key (owner_id, set_id) references public.user_sets (owner_id, set_id) on delete cascade,
  foreign key (set_id, position) references public.set_members (set_id, position) on delete cascade on update cascade,
  foreign key (owner_id, item_id) references public.items (owner_id, id) on delete cascade
);
create index set_piece_items_item_idx on public.set_piece_items (owner_id, item_id);
create index set_piece_items_piece_idx on public.set_piece_items (set_id, position);
alter table public.set_piece_items enable row level security;
create policy set_piece_items_owner on public.set_piece_items for all to authenticated
  using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
revoke all on public.set_piece_items from anon, authenticated;
grant select, insert (set_id, position, item_id), update (item_id), delete on public.set_piece_items to authenticated;

-- 5 ------------------------------------------------------------------------------------------------------------
create function public.set_progress(p_set_ids uuid[] default null)
returns table (id uuid, name text, mine boolean, source text, external_id text, added_at timestamptz,
               total integer, have integer, need integer, done integer,
               mosaic_item_ids uuid[], mosaic_names text[], mosaic_paths text[])
language sql stable security invoker set search_path = '' as $$
  with tab as (
    select us.set_id, us.added_at
    from public.user_sets us
    join public.sets s on s.id = us.set_id
    where us.owner_id = (select auth.uid()) and (p_set_ids is null or us.set_id = any (p_set_ids))
  ),
  pieces as (
    select sm.set_id, sm.position, sm.work_id from public.set_members sm join tab t on t.set_id = sm.set_id
  ),
  owned as (                    -- AO's "works I own", narrowed to these sets' works
    select o.work_id from public.works_i_own(
      coalesce((select array_agg(distinct p.work_id) from pieces p where p.work_id is not null), '{}')) o
  ),
  fills as (
    select f.set_id, f.position, f.item_id
    from public.set_piece_items f join tab t on t.set_id = f.set_id
    where f.owner_id = (select auth.uid())
  ),
  had as (                      -- each piece I have, once: its work is one I own, or I filled it by hand
    select p.set_id, p.position from pieces p
    where p.work_id in (select ow.work_id from owned ow)
       or exists (select 1 from fills f where f.set_id = p.set_id and f.position = p.position)
  ),
  holders as (                  -- my things that hold a piece, each at its first piece
    select h.set_id, h.item_id, min(h.position) as position from (
      select f.set_id, f.item_id, f.position from fills f
      union all
      select p.set_id, i.id, p.position
      from pieces p
      join public.release_works rw on rw.work_id = p.work_id
      join public.items i on i.release_id = rw.release_id and i.owner_id = (select auth.uid())
    ) h group by h.set_id, h.item_id
  ),
  main_photo as (               -- an item's main photo is its first (P1)
    select distinct on (ph.item_id) ph.item_id, ph.storage_path
    from public.photos ph where ph.item_id in (select ho.item_id from holders ho)
    order by ph.item_id, ph.position, ph.created_at
  ),
  ranked as (
    select ho.set_id, ho.item_id, i.name, mp.storage_path,
           row_number() over (partition by ho.set_id order by (mp.storage_path is null), ho.position, ho.item_id) as ord
    from holders ho
    join public.items i on i.id = ho.item_id
    left join main_photo mp on mp.item_id = ho.item_id
  ),
  counts as (
    select t.set_id,
           (select count(*)::integer from pieces p where p.set_id = t.set_id) as total,
           (select count(*)::integer from had h where h.set_id = t.set_id) as have
    from tab t
  )
  select s.id, s.name, s.owner_id is not null, s.source, s.external_id, t.added_at,
         c.total, c.have, c.total - c.have,
         -- Rounded, but 100 only when every piece is there (and 0 only when none is).
         case when c.total = 0 then 0
              when c.have = c.total then 100
              when c.have = 0 then 0
              else least(99, greatest(1, round(c.have * 100.0 / c.total)::integer)) end,
         coalesce((select array_agg(r.item_id order by r.ord) from ranked r where r.set_id = s.id and r.ord <= 3), '{}'),
         coalesce((select array_agg(r.name order by r.ord) from ranked r where r.set_id = s.id and r.ord <= 3), '{}'),
         coalesce((select array_agg(r.storage_path order by r.ord) from ranked r where r.set_id = s.id and r.ord <= 3), '{}')
  from tab t
  join public.sets s on s.id = t.set_id
  join counts c on c.set_id = t.set_id
  order by t.added_at desc, s.id;
$$;
revoke execute on function public.set_progress(uuid[]) from public, anon;
grant execute on function public.set_progress(uuid[]) to authenticated;

-- 6 ------------------------------------------------------------------------------------------------------------
-- Catalog sets whose name holds every word typed (case ignored; % and _ are literal), or made from these TMDB
-- collections (p_external_ids: the ones a catalog search found, so a result already made is offered as that set).
create function public.find_catalog_sets(p_query text, p_limit integer default 10, p_external_ids text[] default null)
returns table (id uuid, name text, source text, external_id text, pieces integer, on_tab boolean)
language sql stable security invoker set search_path = '' as $$
  with words as (
    select replace(replace(replace(w, '\', '\\'), '%', '\%'), '_', '\_') as w
    from regexp_split_to_table(btrim(coalesce(p_query, '')), '\s+') w
    where w <> ''
  )
  select s.id, s.name, s.source, s.external_id,
         (select count(*)::integer from public.set_members sm where sm.set_id = s.id),
         exists (select 1 from public.user_sets us where us.set_id = s.id and us.owner_id = (select auth.uid()))
  from public.sets s
  where s.owner_id is null
    and ((exists (select 1 from words) and not exists (select 1 from words where s.name not ilike '%' || words.w || '%'))
         or (s.source = 'tmdb_collection' and s.external_id = any (coalesce(p_external_ids, '{}'))))
  order by length(s.name), s.name, s.id
  limit least(greatest(coalesce(p_limit, 10), 1), 50);
$$;
revoke execute on function public.find_catalog_sets(text, integer, text[]) from public, anon;
grant execute on function public.find_catalog_sets(text, integer, text[]) to authenticated;

-- A private set with its pieces in order: [{"name": "Volume 1", "item_id": "<one of mine>"}, {"name": "Volume 2"}].
-- Every piece is a name (a made set never makes a shared work); item_id fills it with one of my things.
create function public.create_private_set(p_name text, p_pieces jsonb)
returns uuid
language plpgsql security invoker set search_path = '' as $$
declare
  v_id uuid;
  v_n  integer;
begin
  if (select auth.uid()) is null then
    raise exception 'Sign in to make a set' using errcode = '42501';
  end if;
  if jsonb_typeof(p_pieces) is distinct from 'array' then
    raise exception 'The pieces are a list' using errcode = '22023';
  end if;
  v_n := jsonb_array_length(p_pieces);
  if v_n < 1 or v_n > 500 then
    raise exception 'A set has 1 to 500 pieces' using errcode = 'PT422', detail = 'pieces';
  end if;
  if exists (select 1 from jsonb_array_elements(p_pieces) e
             where jsonb_typeof(e) <> 'object' or nullif(btrim(coalesce(e->>'name', '')), '') is null) then
    raise exception 'Every piece needs a name' using errcode = 'PT422', detail = 'piece_name';
  end if;
  insert into public.sets (name) values (btrim(p_name)) returning id into v_id;   -- the trigger puts it on my tab
  insert into public.set_members (set_id, position, name)
  select v_id, e.ord, btrim(e.value->>'name')
  from jsonb_array_elements(p_pieces) with ordinality e(value, ord);
  insert into public.set_piece_items (set_id, position, item_id)
  select v_id, e.ord, (e.value->>'item_id')::uuid
  from jsonb_array_elements(p_pieces) with ordinality e(value, ord)
  where nullif(e.value->>'item_id', '') is not null;
  return v_id;
end;
$$;
revoke execute on function public.create_private_set(text, jsonb) from public, anon;
grant execute on function public.create_private_set(text, jsonb) to authenticated;

-- Puts a set I can read on my tab. True if it went on, false if it was there already; PT404 if I can't read it.
create function public.add_to_my_sets(p_set_id uuid)
returns boolean
language plpgsql security invoker set search_path = '' as $$
declare
  v_added integer;
begin
  if not exists (select 1 from public.sets s where s.id = p_set_id) then
    raise exception 'That set isn''t there' using errcode = 'PT404';
  end if;
  insert into public.user_sets (set_id) values (p_set_id) on conflict do nothing;
  get diagnostics v_added = row_count;
  return v_added > 0;
end;
$$;
revoke execute on function public.add_to_my_sets(uuid) from public, anon;
grant execute on function public.add_to_my_sets(uuid) to authenticated;

-- The service role makes a catalog set from a catalog's list, once: the unique (source, external_id) decides, so two
-- people adding the same TMDB collection at once get one set (the second waits for the first and returns it). An
-- existing set keeps its pieces. {set_id, created}.
create function public.catalog_set_from_collection(p_source text, p_external_id text, p_name text, p_work_ids uuid[])
returns jsonb
language plpgsql security invoker set search_path = '' as $$
declare
  v_id uuid;
  v_n  integer := coalesce(array_length(p_work_ids, 1), 0);
begin
  if v_n < 1 or v_n > 100 then
    raise exception 'A catalog set has 1 to 100 works' using errcode = 'PT422', detail = 'pieces';
  end if;
  if (select count(distinct w) from unnest(p_work_ids) w) <> v_n or array_position(p_work_ids, null) is not null then
    raise exception 'A catalog set lists each work once' using errcode = 'PT422', detail = 'repeated';
  end if;
  insert into public.sets (owner_id, name, source, external_id)
  values (null, left(btrim(p_name), 300), p_source, p_external_id)
  on conflict (source, external_id) do nothing
  returning id into v_id;
  if v_id is null then
    select s.id into v_id from public.sets s where s.source = p_source and s.external_id = p_external_id;
    return jsonb_build_object('set_id', v_id, 'created', false);
  end if;
  insert into public.set_members (set_id, work_id, position)
  select v_id, u.w, u.ord from unnest(p_work_ids) with ordinality u(w, ord);
  return jsonb_build_object('set_id', v_id, 'created', true);
end;
$$;
revoke execute on function public.catalog_set_from_collection(text, text, text, uuid[]) from public, anon, authenticated;
grant execute on function public.catalog_set_from_collection(text, text, text, uuid[]) to service_role;

-- 7 ------------------------------------------------------------------------------------------------------------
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
    group by x.top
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
