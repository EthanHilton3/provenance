-- AO review fixes (code review, high). Builds on 20261204160000_already_own_it.sql. Reads only, as before.
--
-- 1. A close name counts only for a card with no release and no picked film (DESIGN.md: "for things with no
--    release"). A card that knows its release or its film already compares by those; by name, a series asks about
--    its neighbours (Toy Story 3 against Toy Story 2 is 0.71). So the name branch runs only when the card has no
--    release (its own, or one its barcode names) and no works.
-- 6. p_exclude_job: the card's own intake job. An item already saved from this same job (an earlier row of a group
--    photo, or this card saved in another tab) is not "something you have".
-- The argument list changes, so the old function is dropped and made again (create or replace would add an overload).

drop function public.owned_matches(uuid, text, text[], text, uuid, real, integer);

create function public.owned_matches(
  p_release_id  uuid    default null,
  p_barcode     text    default null,
  p_work_refs   text[]  default null,
  p_name        text    default null,
  p_category_id uuid    default null,
  p_threshold   real    default 0.45,
  p_limit       integer default 5,
  p_exclude_job uuid    default null)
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
    -- 1: only for a card that knows no release and no film.
    select i.id, 4, 'name', extensions.similarity(i.name, v_name), null
    from public.items i
    where v_name is not null and p_category_id is not null and i.owner_id = v_owner and i.category_id = p_category_id
      and not exists (select 1 from card_releases) and not exists (select 1 from card_works)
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
  where p_exclude_job is null or i.intake_job_id is distinct from p_exclude_job   -- 6 (null = none left out)
  order by b.rank, b.sim desc nulls last, i.created_at desc, i.id
  limit p_limit;
end;
$$;
revoke execute on function public.owned_matches(uuid, text, text[], text, uuid, real, integer, uuid) from public, anon;
grant execute on function public.owned_matches(uuid, text, text[], text, uuid, real, integer, uuid) to authenticated;
