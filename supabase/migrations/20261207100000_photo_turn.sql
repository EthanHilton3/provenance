-- U3 (batch run U): a photo's stored turn, and "Make main" (docs/BATCH_U_PLAN.md "U3"; VISUAL_DIRECTION.md section 7,
-- the item page, parts 2 and 4).
--
-- 1. photos.turn: how far the photo is turned for showing, clockwise, in degrees: 0, 90, 180 or 270 (a check). The file
--    in storage is never rewritten, so a turn is undone by turning on to 0, and nothing is lost to re-encoding. Every
--    tile, thumbnail, the item page and the full screen draw the photo turned; the worker turns the pixels in memory
--    before the AI reads a turned photo again (backend/app/images.py turned_jpeg). Existing photos are all 0.
--    Who may set it: the owner only, by the table's own policy (photos_owner: for all, using and with check
--    owner_id = auth.uid()), which already confines every update to one's own rows. No new policy, grant or definer
--    function: the turn is a plain column of an owner-only row, and a definer function would step around RLS only to
--    check the owner by hand again.
-- 2. photo_turns(paths): the turn of each of the given photos (by storage path) that is turned. The lists, mosaics and
--    covers come from functions that return storage paths for the backend to sign (collection_summaries,
--    collection_things, collection_inside, set_progress, the grouping pages' *_things, shared_collection_photos); the
--    backend asks this one function for their turns right after signing, instead of every one of those functions being
--    made again with a turn column. Security invoker: a signed-in user gets only their own photos' turns (RLS); the
--    service role (the shared link, which signs the shared things' photos) gets the ones it asks for, which are only
--    those shared_collection_photos gave it. Never for anon.
-- 3. make_main_photo(photo): puts the photo first among its item's photos (P1: the main photo is the first, by position
--    then upload time) and numbers the rest after it in their order, in one statement, with the item's photo rows
--    locked so two at once can't interleave. Security invoker: RLS confines it to one's own photos; another owner's
--    photo, a photo on no item and a missing one are all "No such photo" (PT404).

-- 1 ------------------------------------------------------------------------------------------------------------
alter table public.photos
  add column turn smallint not null default 0,
  add constraint photos_turn_quarter check (turn in (0, 90, 180, 270));

-- 2 ------------------------------------------------------------------------------------------------------------
create function public.photo_turns(p_paths text[])
returns table (storage_path text, turn smallint)
language sql stable security invoker set search_path = '' as $$
  select p.storage_path, p.turn
  from public.photos p
  where p.storage_path = any(coalesce(p_paths, '{}')) and p.turn <> 0;
$$;
revoke execute on function public.photo_turns(text[]) from public, anon;
grant execute on function public.photo_turns(text[]) to authenticated, service_role;

-- 3 ------------------------------------------------------------------------------------------------------------
create function public.make_main_photo(p_photo_id uuid)
returns void
language plpgsql volatile security invoker set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_item  uuid;
begin
  select p.item_id into v_item from public.photos p
  where p.id = p_photo_id and p.owner_id = v_owner and p.item_id is not null;
  if v_item is null then
    raise exception 'No such photo' using errcode = 'PT404';
  end if;
  -- Every photo of the item, in one order, before any is renumbered.
  perform 1 from public.photos p where p.owner_id = v_owner and p.item_id = v_item order by p.id for update;
  update public.photos p set position = o.n - 1
  from (
    select x.id, row_number() over (order by (x.id = p_photo_id) desc, x.position, x.created_at, x.id) as n
    from public.photos x where x.owner_id = v_owner and x.item_id = v_item
  ) o
  where p.id = o.id and p.position is distinct from o.n - 1;
end;
$$;
revoke execute on function public.make_main_photo(uuid) from public, anon;
grant execute on function public.make_main_photo(uuid) to authenticated;
