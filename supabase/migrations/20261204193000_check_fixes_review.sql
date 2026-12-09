-- CK1 review fixes (code review, high). Builds on 20261204190000_check_fixes.sql.
--
-- 1. A cover thing that leaves a collection stops being a cover. collection_summaries() already hid a cover whose thing
--    was no longer inside, but its collection_covers row stayed, so the thing came back as a cover, unchosen, when it
--    was put back anywhere below (taken out with the chip's ×, then added to a collection inside). Now every way a thing
--    leaves a collection's subtree deletes the covers it no longer qualifies for, in that collection and the ones above:
--    a thing taken out (remove_collection_items(), or a direct delete under RLS), a collection moved
--    (move_collection()) and a collection deleted (delete_collection(), whose things go by cascade). Statement
--    triggers on collection_items (delete) and collections (update of the place, delete) call
--    prune_collection_covers() for the owners touched, so no path is missed. It only deletes rows, takes no lock of
--    its own (the callers above already hold the owner's lock; taking it here, after rows, would invert S14a's lock
--    order) and is security definer because users can only read collection_covers. A deleted thing's covers already
--    go by the foreign key's cascade.
-- 2. set_members_check(): the TMDB-film rule applies only when a piece is made or its work (or set) changes, so a
--    piece the one-time repair couldn't place can still be renumbered. Changing such a piece's work to one that isn't
--    a TMDB film is still refused.

-- 1 ------------------------------------------------------------------------------------------------------------
create function public.prune_collection_covers(p_owners uuid[])
returns integer
language plpgsql security definer set search_path = '' as $$
declare
  v_pruned integer;
begin
  with recursive below (top_id, id) as (
    select c.id, c.id from public.collections c where c.owner_id = any(p_owners)
    union all
    select b.top_id, c.id from below b join public.collections c on c.parent_id = b.id
  )
  delete from public.collection_covers cc
  where cc.owner_id = any(p_owners)
    and not exists (select 1 from below b
                    join public.collection_items ci on ci.collection_id = b.id
                    where b.top_id = cc.collection_id and ci.item_id = cc.item_id);
  get diagnostics v_pruned = row_count;
  return v_pruned;
end;
$$;
revoke execute on function public.prune_collection_covers(uuid[]) from public, anon, authenticated;

create function public.collection_items_left() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  perform public.prune_collection_covers(array(select distinct g.owner_id from gone g));
  return null;
end;
$$;
revoke execute on function public.collection_items_left() from public, anon, authenticated;

create trigger collection_items_left after delete on public.collection_items
  referencing old table as gone for each statement execute function public.collection_items_left();

create function public.collections_moved() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  perform public.prune_collection_covers(array(
    select distinct n.owner_id from was o join now_is n on n.id = o.id
    where n.parent_id is distinct from o.parent_id));
  return null;
end;
$$;
revoke execute on function public.collections_moved() from public, anon, authenticated;

-- Transition tables can't go with a column list, so this fires on every update and prunes only where a place changed.
create trigger collections_moved after update on public.collections
  referencing old table as was new table as now_is for each statement execute function public.collections_moved();

create function public.collections_gone() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  perform public.prune_collection_covers(array(select distinct g.owner_id from gone g));
  return null;
end;
$$;
revoke execute on function public.collections_gone() from public, anon, authenticated;

create trigger collections_gone after delete on public.collections
  referencing old table as gone for each statement execute function public.collections_gone();

-- Covers already stale today go now.
select public.prune_collection_covers(array(select distinct owner_id from public.collection_covers));

-- 2 ------------------------------------------------------------------------------------------------------------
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
  if v_source = 'tmdb_collection'
     and (tg_op = 'INSERT' or new.work_id is distinct from old.work_id or new.set_id is distinct from old.set_id)
     and not exists (select 1 from public.works w where w.id = new.work_id and left(w.catalog_ref, 11) = 'tmdb_movie:') then
    raise exception 'A piece of a TMDB collection is one of its films' using errcode = 'PT422', detail = 'collection_piece';
  end if;
  return new;
end;
$$;
