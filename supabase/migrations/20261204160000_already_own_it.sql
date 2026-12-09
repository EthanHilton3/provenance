-- AO: Already own it? (batch C). Reads only: nothing here writes a row.
--
-- 1. items (owner_id, release_id): my copies of a release, found without reading anyone else's.
-- 2. owned_matches(): before a card saves, up to p_limit of MY items that look like the thing on the card, each once,
--    at its strongest match, strongest first:
--      release  the same release (or an item whose release has the card's barcode: one barcode, one release)
--      barcode  the same barcode on an item saved without a release (attributes.barcode, which the scan miss, the
--               photo card and add by hand keep, or its intake job's barcode)
--      work     the same film, show or book in another release (release_works): the card's release's works, or the
--               catalog refs the card picked (works.catalog_ref)
--      name     a close name in the same category (pg_trgm similarity >= p_threshold). The threshold is the
--               caller's: a placeholder (0.45) until an Eval picks it from the owner's own items. The rows compared
--               are one owner's one category (items_owner_category_idx), so similarity() is computed on few rows;
--               the `%` operator (items_name_trgm_idx) would need the threshold set per transaction instead.
--    Security invoker under RLS, and owner_id = auth.uid() as well: another user's items are never compared or
--    returned, even with the same release or barcode. It never blocks, merges or skips: the card asks.
-- 3. works_i_own(): the works linked to any release of any of my items, with how many of my items hold each. S15's
--    "what am I missing?" anti-joins a set's members against it. p_work_ids narrows it to those works.

-- 1 ------------------------------------------------------------------------------------------------------------
create index items_owner_release_idx on public.items (owner_id, release_id) where release_id is not null;

-- 2 ------------------------------------------------------------------------------------------------------------
create function public.owned_matches(
  p_release_id  uuid    default null,
  p_barcode     text    default null,
  p_work_refs   text[]  default null,
  p_name        text    default null,
  p_category_id uuid    default null,
  p_threshold   real    default 0.45,
  p_limit       integer default 5)
returns table (item_id uuid, name text, category_id uuid, release_id uuid, match text, similarity real,
               work_title text, work_kind text, release_format text, release_edition text, created_at timestamptz)
language plpgsql stable security invoker set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_codes text[];
  v_name  text := nullif(btrim(coalesce(p_name, '')), '');
begin
  if v_owner is null then
    return;
  end if;
  if p_threshold is null or p_threshold <= 0 or p_threshold > 1 then
    raise exception 'The name threshold is between 0 and 1' using errcode = '22023';
  end if;
  if p_limit is null or p_limit < 1 or p_limit > 20 then
    raise exception 'The limit is between 1 and 20' using errcode = '22023';
  end if;
  -- The barcode as stored (EAN-13 for a UPC-A, as normalize_barcode()) and as typed (a 12-digit UPC-A).
  if p_barcode ~ '^[0-9]{8,14}$' then
    v_codes := array_remove(array[
      p_barcode,
      case when length(p_barcode) = 12 then '0' || p_barcode end,
      case when length(p_barcode) = 13 and left(p_barcode, 1) = '0' then substr(p_barcode, 2) end,
      case when length(p_barcode) = 14 and left(p_barcode, 1) = '0' then substr(p_barcode, 2) end], null);
  end if;

  return query
  with card_works as (
    select rw.work_id from public.release_works rw where p_release_id is not null and rw.release_id = p_release_id
    union
    select w.id from public.works w where p_work_refs is not null and w.catalog_ref = any (p_work_refs)
  ),
  card_releases as (   -- the card's release, and the release its barcode names
    select p_release_id as id where p_release_id is not null
    union
    select r.id from public.releases r where v_codes is not null and r.barcode = any (v_codes)
  ),
  hits as (
    select i.id, 1 as rank, 'release'::text as kind, null::real as sim, null::uuid as work_id
    from public.items i
    where i.owner_id = v_owner and i.release_id in (select id from card_releases)
    union all
    select i.id, 2, 'barcode', null, null
    from public.items i
    where v_codes is not null and i.owner_id = v_owner and i.release_id is null
      and (exists (select 1 from unnest(v_codes) c where i.attributes @> jsonb_build_object('barcode', c))
           or exists (select 1 from public.intake_jobs j
                      where j.owner_id = v_owner and j.id = i.intake_job_id and j.barcode = any (v_codes)))
    union all
    select i.id, 3, 'work', null, rw.work_id
    from public.items i
    join public.release_works rw on rw.release_id = i.release_id
    where i.owner_id = v_owner and rw.work_id in (select work_id from card_works)
    union all
    select i.id, 4, 'name', extensions.similarity(i.name, v_name), null
    from public.items i
    where v_name is not null and p_category_id is not null and i.owner_id = v_owner and i.category_id = p_category_id
      and extensions.similarity(i.name, v_name) >= p_threshold
  ),
  best as (   -- each item once, at its strongest match
    select distinct on (h.id) h.id, h.rank, h.kind, h.sim, h.work_id
    from hits h
    order by h.id, h.rank, h.sim desc nulls last
  )
  select i.id, i.name, i.category_id, i.release_id, b.kind, b.sim, w.title, w.kind, r.format, r.edition, i.created_at
  from best b
  join public.items i on i.id = b.id
  left join public.releases r on r.id = i.release_id
  left join public.works w on w.id = b.work_id
  order by b.rank, b.sim desc nulls last, i.created_at desc, i.id
  limit p_limit;
end;
$$;
revoke execute on function public.owned_matches(uuid, text, text[], text, uuid, real, integer) from public, anon;
grant execute on function public.owned_matches(uuid, text, text[], text, uuid, real, integer) to authenticated;

-- 3 ------------------------------------------------------------------------------------------------------------
create function public.works_i_own(p_work_ids uuid[] default null)
returns table (work_id uuid, title text, kind text, items integer)
language sql stable security invoker set search_path = '' as $$
  select rw.work_id, w.title, w.kind, count(distinct i.id)::integer
  from public.items i
  join public.release_works rw on rw.release_id = i.release_id
  join public.works w on w.id = rw.work_id
  where i.owner_id = (select auth.uid()) and i.release_id is not null
    and (p_work_ids is null or rw.work_id = any (p_work_ids))
  group by rw.work_id, w.title, w.kind
  order by w.title, rw.work_id;
$$;
revoke execute on function public.works_i_own(uuid[]) from public, anon;
grant execute on function public.works_i_own(uuid[]) to authenticated;
