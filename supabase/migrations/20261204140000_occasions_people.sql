-- S14b: occasions and people as Items groupings, their pages, merging, and thank-yous.
--
-- 1. people_summaries(): every person of mine with how many things they gave and how many still want a thank-you.
-- 2. occasion_things(id) and person_things(id): an occasion's or a person's things, newest first, each with its main
--    photo's path, its giver and occasion (names too), its version (the thank-you tick goes through the item's version
--    check) and whether it still wants a thank-you. One call each, so a page of hundreds of things never puts ids in a URL.
-- 3. merge_occasions(keep, merged) and merge_people(keep, merged): every item of the merged one moves to the kept one,
--    then the merged row goes, in one transaction. Security invoker, so RLS limits them to my own rows: another
--    owner's row is "not there" (PT404), and merging a row into itself is refused (PT422, detail 'same').
--    Lock order: the owner's advisory lock for that kind (so two merges at once run one after the other), then both
--    rows FOR UPDATE in id order, then the items. An item edit that picks the merged occasion at the same moment waits
--    for the merge and then finds it gone (a foreign key error), never half-merged.
--    An open intake job keeps its occasion: move_intake_occasion() (security definer, because only the server writes
--    intake jobs) re-points the caller's own jobs from one of the caller's occasions to another, and nothing else.
--
-- "Still wants a thank-you": it has a giver, no thank-you is recorded, and its occasion (if any) isn't an inheritance.
-- Deleting an occasion or a person keeps the things: the same-owner keys already clear the link (on delete set null).

-- 1 ------------------------------------------------------------------------------------------------------------
create function public.people_summaries()
returns table (id uuid, name text, relationship text, created_at timestamptz, things bigint, thanks_to_send bigint)
language sql stable security invoker set search_path = '' as $$
  select p.id, p.name, p.relationship, p.created_at,
         count(i.id),
         count(i.id) filter (where not i.thank_you_sent and o.kind is distinct from 'inherited')
  from public.people p
  left join public.items i on i.giver_id = p.id and i.owner_id = p.owner_id
  left join public.occasions o on o.id = i.occasion_id
  group by p.id
  order by lower(p.name), p.created_at;
$$;
revoke execute on function public.people_summaries() from public, anon;
grant execute on function public.people_summaries() to authenticated;

-- 2 ------------------------------------------------------------------------------------------------------------
-- The rows both pages show. Security invoker: RLS decides what it sees.
create function public.grouping_things(p_occasion_id uuid, p_giver_id uuid)
returns table (item_id uuid, name text, category_id uuid, release_id uuid, created_at timestamptz, version integer,
               occasion_id uuid, occasion_name text, occasion_kind text, giver_id uuid, giver_name text,
               thank_you_sent boolean, needs_thanks boolean, storage_path text)
language sql stable security invoker set search_path = '' as $$
  select i.id, i.name, i.category_id, i.release_id, i.created_at, i.version,
         i.occasion_id, o.name, o.kind, i.giver_id, g.name,
         i.thank_you_sent,
         (i.giver_id is not null and not i.thank_you_sent and o.kind is distinct from 'inherited'),
         (select p.storage_path from public.photos p where p.item_id = i.id order by p.position, p.created_at limit 1)
  from public.items i
  left join public.occasions o on o.id = i.occasion_id
  left join public.people g on g.id = i.giver_id
  where (p_occasion_id is not null or p_giver_id is not null)
    and (p_occasion_id is null or i.occasion_id = p_occasion_id)
    and (p_giver_id is null or i.giver_id = p_giver_id)
  order by i.created_at desc, i.id desc;
$$;
-- The two callers below run it as the user, so the user needs it too; it reads nothing RLS doesn't allow.
revoke execute on function public.grouping_things(uuid, uuid) from public, anon;
grant execute on function public.grouping_things(uuid, uuid) to authenticated;

create function public.occasion_things(p_occasion_id uuid)
returns table (item_id uuid, name text, category_id uuid, release_id uuid, created_at timestamptz, version integer,
               occasion_id uuid, occasion_name text, occasion_kind text, giver_id uuid, giver_name text,
               thank_you_sent boolean, needs_thanks boolean, storage_path text)
language sql stable security invoker set search_path = '' as $$
  select * from public.grouping_things(p_occasion_id, null) where p_occasion_id is not null;
$$;
create function public.person_things(p_person_id uuid)
returns table (item_id uuid, name text, category_id uuid, release_id uuid, created_at timestamptz, version integer,
               occasion_id uuid, occasion_name text, occasion_kind text, giver_id uuid, giver_name text,
               thank_you_sent boolean, needs_thanks boolean, storage_path text)
language sql stable security invoker set search_path = '' as $$
  select * from public.grouping_things(null, p_person_id) where p_person_id is not null;
$$;
revoke execute on function public.occasion_things(uuid), public.person_things(uuid) from public, anon;
grant execute on function public.occasion_things(uuid), public.person_things(uuid) to authenticated;

-- 3 ------------------------------------------------------------------------------------------------------------
-- Re-points the caller's own open and closed intake jobs from one of the caller's occasions to another. Security
-- definer because authenticated can't update intake_jobs (only the server writes them); it checks the owner itself.
create function public.move_intake_occasion(p_from uuid, p_to uuid)
returns integer
language plpgsql security definer set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_moved integer;
begin
  if v_owner is null
     or (select count(*) from public.occasions o where o.id in (p_from, p_to) and o.owner_id = v_owner) <> 2 then
    raise exception 'No such occasion' using errcode = 'PT404';
  end if;
  update public.intake_jobs set occasion_id = p_to where owner_id = v_owner and occasion_id = p_from;
  get diagnostics v_moved = row_count;
  return v_moved;
end;
$$;
revoke execute on function public.move_intake_occasion(uuid, uuid) from public, anon;
grant execute on function public.move_intake_occasion(uuid, uuid) to authenticated;

-- Merges one occasion into another. Returns how many things moved.
create function public.merge_occasions(p_keep uuid, p_merged uuid)
returns integer
language plpgsql security invoker set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_moved integer;
begin
  if v_owner is null then
    raise exception 'No such occasion' using errcode = 'PT404';
  end if;
  if p_keep = p_merged then
    raise exception 'An occasion can''t be merged into itself.' using errcode = 'PT422', detail = 'same';
  end if;
  perform pg_advisory_xact_lock(hashtextextended('provenance.occasions.' || v_owner::text, 0));
  -- Both rows, locked in id order; RLS hides another owner's, so a count under 2 means one isn't mine (or is gone).
  if (select count(*) from (select o.id from public.occasions o
                            where o.id in (p_keep, p_merged) and o.owner_id = v_owner
                            order by o.id for update) locked) <> 2 then
    raise exception 'No such occasion' using errcode = 'PT404';
  end if;
  update public.items set occasion_id = p_keep where occasion_id = p_merged and owner_id = v_owner;
  get diagnostics v_moved = row_count;
  perform public.move_intake_occasion(p_merged, p_keep);
  delete from public.occasions where id = p_merged and owner_id = v_owner;
  return v_moved;
end;
$$;
revoke execute on function public.merge_occasions(uuid, uuid) from public, anon;
grant execute on function public.merge_occasions(uuid, uuid) to authenticated;

-- Merges one person into another. Returns how many things moved.
create function public.merge_people(p_keep uuid, p_merged uuid)
returns integer
language plpgsql security invoker set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_moved integer;
begin
  if v_owner is null then
    raise exception 'No such person' using errcode = 'PT404';
  end if;
  if p_keep = p_merged then
    raise exception 'A person can''t be merged into themselves.' using errcode = 'PT422', detail = 'same';
  end if;
  perform pg_advisory_xact_lock(hashtextextended('provenance.people.' || v_owner::text, 0));
  if (select count(*) from (select p.id from public.people p
                            where p.id in (p_keep, p_merged) and p.owner_id = v_owner
                            order by p.id for update) locked) <> 2 then
    raise exception 'No such person' using errcode = 'PT404';
  end if;
  update public.items set giver_id = p_keep where giver_id = p_merged and owner_id = v_owner;
  get diagnostics v_moved = row_count;
  delete from public.people where id = p_merged and owner_id = v_owner;
  return v_moved;
end;
$$;
revoke execute on function public.merge_people(uuid, uuid) from public, anon;
grant execute on function public.merge_people(uuid, uuid) to authenticated;
