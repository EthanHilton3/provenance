-- S14b review fixes (code review, high). Builds on 20261204140000_occasions_people.sql.
--
-- 1. No deadlock between a merge and an item save. The merges locked both rows FOR UPDATE before moving the items, but
--    saving an item (or confirming a review card) that holds an item or intake-job row and points it at the occasion or
--    person needs FOR KEY SHARE on that row for its foreign key check, which FOR UPDATE blocks: each waited for the
--    other (40P01, "Database error"). Now both rows are locked FOR NO KEY UPDATE, in id order, which a foreign key check
--    doesn't wait for, yet a rename or a delete of either still does; the owner's advisory lock still makes two merges
--    run one after the other. Merging occasions moves the intake jobs before the items. Then the merged row goes.
-- 2. move_intake_occasion() works only inside merge_occasions(): the merge sets a transaction-local flag naming the
--    occasion it is merging, and the helper refuses any other call (it is security definer, since only the server
--    writes intake jobs, so it shouldn't be a general tool).

-- 2 ------------------------------------------------------------------------------------------------------------
create or replace function public.move_intake_occasion(p_from uuid, p_to uuid)
returns integer
language plpgsql security definer set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_moved integer;
begin
  if coalesce(current_setting('provenance.merging', true), '') <> p_from::text then
    raise exception 'Only a merge moves intake jobs' using errcode = '42501';
  end if;
  if v_owner is null
     or (select count(*) from public.occasions o where o.id in (p_from, p_to) and o.owner_id = v_owner) <> 2 then
    raise exception 'No such occasion' using errcode = 'PT404';
  end if;
  update public.intake_jobs set occasion_id = p_to where owner_id = v_owner and occasion_id = p_from;
  get diagnostics v_moved = row_count;
  return v_moved;
end;
$$;

-- 1 ------------------------------------------------------------------------------------------------------------
create or replace function public.merge_occasions(p_keep uuid, p_merged uuid)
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
  -- Both rows in id order. NO KEY UPDATE: a foreign key check (FOR KEY SHARE) doesn't wait for it; a rename or a delete does.
  if (select count(*) from (select o.id from public.occasions o
                            where o.id in (p_keep, p_merged) and o.owner_id = v_owner
                            order by o.id for no key update) locked) <> 2 then
    raise exception 'No such occasion' using errcode = 'PT404';
  end if;
  perform set_config('provenance.merging', p_merged::text, true);
  perform public.move_intake_occasion(p_merged, p_keep);
  perform set_config('provenance.merging', '', true);
  update public.items set occasion_id = p_keep where occasion_id = p_merged and owner_id = v_owner;
  get diagnostics v_moved = row_count;
  delete from public.occasions where id = p_merged and owner_id = v_owner;
  return v_moved;
end;
$$;

create or replace function public.merge_people(p_keep uuid, p_merged uuid)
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
                            order by p.id for no key update) locked) <> 2 then
    raise exception 'No such person' using errcode = 'PT404';
  end if;
  update public.items set giver_id = p_keep where giver_id = p_merged and owner_id = v_owner;
  get diagnostics v_moved = row_count;
  delete from public.people where id = p_merged and owner_id = v_owner;
  return v_moved;
end;
$$;
