-- V4a: cutouts and framing (docs/VISUAL_DIRECTION.md section 6.4; section 1, "Changed 2026-12-09, V4").
--
-- A photo can have its background taken off: the owner chooses per photo (the Cut out switch), and a worker on the
-- owner's computer (backend/app/cutouts.py, the free local BiRefNet model through rembg) makes the cutout after the item
-- is saved, one photo at a time, the main photo first. The original file is never changed; the cutout is its own file
-- beside it in the private `photos` bucket (WebP with transparency, trimmed to the object). V4b frames tiles with the
-- numbers stored here (Adjust); it needs no migration of its own.
--
-- 1. Columns on public.photos:
--    * cutout_wanted: the owner's switch. Off by default; the app turns it on for the main photo when photos are added.
--    * cutout_status: none | queued | working | done | failed. cutout_path: the cutout file (the owner's folder, like
--      storage_path). cutout_error: a short reason for a failed one. cutout_changed_at: when the status last changed
--      (the item page says "Waiting for the cutout worker" after two minutes with no change). cutout_attempts,
--      cutout_run_after, cutout_locked_by, cutout_locked_at: the worker's queue, lease and backoff, as intake_jobs has.
--    * Framing, per version: cutout_zoom/x/y for the cutout and taken_zoom/x/y for the photo as taken. Null (all three)
--      means the default framing: a cutout fits the object inside the tile 4% from each side, 6% from the top and 20%
--      from the bottom, centred; a photo as taken covers the tile. Set, the picture is laid out that default way, then
--      scaled by zoom (1 to 3) about the tile's centre and moved by x and y, fractions of the tile's width and height
--      (-1 to 1). Numbers only, never a new file.
--    * The turn (U3) stays a property of the photo: the cutout is made from the file as stored (never turned) and is
--      shown turned by the photo's turn, exactly as the original is. Turning a photo never needs a new cutout.
-- 2. Who writes what. The owner (RLS, photos_owner) reads their own rows and may change cutout_wanted and the framing,
--    and may ask for one thing more: a failed cutout back in the queue ("Try again"). Every other cutout column is the
--    worker's (service role): a trigger refuses an owner's write to them (42501). Another user never sees a row at all
--    (photos_owner), and anon has no rights on photos (initial schema).
--    The switch, in the same trigger, for everyone:
--      on, with a done cutout: stays done (the file was kept, so it shows at once);
--      on, with none or a failed one: queued, with fresh attempts;
--      off: a queued or failed one goes back to none; a done one stays done (its file is kept); a working one finishes.
--    A cutout is only made once the photo is on an item (after the item is saved; a review card's photos on confirm):
--    the claim skips photos on no item, and attaching a queued photo to an item restarts its clock.
-- 3. claim_cutout(worker, lease): the worker's claim, in the intake worker's style: FOR UPDATE SKIP LOCKED, one photo,
--    a lease after which a stopped worker's photo is taken again (up to 3 tries). Order: main photos first (the first
--    of an item's photos by position, upload time, id, as P1 and make_main_photo use), then the oldest item, then the
--    photo's place. fail_stale_cutouts(lease) marks failed a photo whose worker stopped on its last try. Service role
--    only.
-- 4. photo_turns(paths) gains the cutout and framing columns. It already gives the lists, mosaics and the shared link
--    each photo's turn by storage path (U3); now it also gives a photo's cutout path (only when it is wanted and done)
--    and its framing, so the backend signs the cutout beside the photo. Rows: a turned photo, one with a cutout to show,
--    or one framed. Security invoker as before (RLS: one's own; the service role for the shared link asks only for the
--    shared things' paths).
-- 5. The bucket accepts image/webp beside image/jpeg (the cutout files). Deleting a photo or an item removes the cutout
--    file with the original (backend/app/photos.py), as photo files are deleted today.

-- 1 ------------------------------------------------------------------------------------------------------------
alter table public.photos
  add column cutout_wanted      boolean not null default false,
  add column cutout_status      text not null default 'none',
  add column cutout_path        text,
  add column cutout_error       text,
  add column cutout_changed_at  timestamptz,
  add column cutout_attempts    smallint not null default 0,
  add column cutout_run_after   timestamptz,
  add column cutout_locked_by   text,
  add column cutout_locked_at   timestamptz,
  add column cutout_zoom        numeric(5, 4),
  add column cutout_x           numeric(5, 4),
  add column cutout_y           numeric(5, 4),
  add column taken_zoom         numeric(5, 4),
  add column taken_x            numeric(5, 4),
  add column taken_y            numeric(5, 4),
  add constraint photos_cutout_status check (cutout_status in ('none', 'queued', 'working', 'done', 'failed')),
  add constraint photos_cutout_path_owner check (cutout_path is null or cutout_path like owner_id::text || '/%'),
  add constraint photos_cutout_path_unique unique (cutout_path),
  add constraint photos_cutout_done_has_file check (cutout_status <> 'done' or cutout_path is not null),
  add constraint photos_cutout_error_short check (cutout_error is null or length(cutout_error) <= 300),
  add constraint photos_cutout_attempts check (cutout_attempts between 0 and 100),
  add constraint photos_cutout_framing check (
    (cutout_zoom is null and cutout_x is null and cutout_y is null)
    or (cutout_zoom is not null and cutout_x is not null and cutout_y is not null
        and cutout_zoom between 1 and 3 and cutout_x between -1 and 1 and cutout_y between -1 and 1)),
  add constraint photos_taken_framing check (
    (taken_zoom is null and taken_x is null and taken_y is null)
    or (taken_zoom is not null and taken_x is not null and taken_y is not null
        and taken_zoom between 1 and 3 and taken_x between -1 and 1 and taken_y between -1 and 1));

create index photos_cutout_queue_idx on public.photos (cutout_run_after) where cutout_status in ('queued', 'working');

-- 2 ------------------------------------------------------------------------------------------------------------
create function public.photos_cutout_rules()
returns trigger
language plpgsql set search_path = '' as $$
declare
  -- The signed-in user (or anon) as PostgREST sets the role; the worker (service_role) and the app's own definer
  -- functions (confirm_intake_job and the like, which never touch these columns) are trusted.
  v_owner boolean := current_user in ('authenticated', 'anon');
begin
  if tg_op = 'INSERT' then
    if v_owner and (new.cutout_status <> 'none' or new.cutout_path is not null or new.cutout_error is not null
                    or new.cutout_attempts <> 0 or new.cutout_run_after is not null or new.cutout_locked_by is not null
                    or new.cutout_locked_at is not null or new.cutout_changed_at is not null) then
      raise exception 'Only the cutout worker sets a cutout' using errcode = '42501';
    end if;
    if new.cutout_wanted and new.cutout_status = 'none' then
      new.cutout_status := 'queued';
      new.cutout_run_after := now();
    end if;
    if new.cutout_status <> 'none' then
      new.cutout_changed_at := coalesce(new.cutout_changed_at, now());
    end if;
    return new;
  end if;

  -- UPDATE. An owner may change the switch and the framing; of the worker's columns, only "Try again": a failed one
  -- back to queued, while it is wanted.
  if v_owner and (new.cutout_status, new.cutout_path, new.cutout_error, new.cutout_attempts, new.cutout_run_after,
                  new.cutout_locked_by, new.cutout_locked_at, new.cutout_changed_at)
           is distinct from (old.cutout_status, old.cutout_path, old.cutout_error, old.cutout_attempts, old.cutout_run_after,
                             old.cutout_locked_by, old.cutout_locked_at, old.cutout_changed_at) then
    if not (old.cutout_status = 'failed' and new.cutout_status = 'queued' and new.cutout_wanted
            and (new.cutout_path, new.cutout_error, new.cutout_attempts, new.cutout_run_after, new.cutout_locked_by,
                 new.cutout_locked_at, new.cutout_changed_at)
                is not distinct from (old.cutout_path, old.cutout_error, old.cutout_attempts, old.cutout_run_after,
                                      old.cutout_locked_by, old.cutout_locked_at, old.cutout_changed_at)) then
      raise exception 'Only the cutout worker sets a cutout' using errcode = '42501';
    end if;
    new.cutout_attempts := 0;          -- Try again: fresh tries, now
    new.cutout_error := null;
    new.cutout_run_after := now();
  end if;

  -- The switch.
  if new.cutout_wanted and not old.cutout_wanted and new.cutout_status in ('none', 'failed') then
    new.cutout_status := 'queued';
    new.cutout_attempts := 0;
    new.cutout_error := null;
    new.cutout_run_after := now();
  elsif not new.cutout_wanted and new.cutout_status in ('queued', 'failed') then
    -- Off: nothing waits for it, and an old failure is no longer news. (Also catches a worker's retry write for a photo
    -- switched off while it was being cut out.)
    new.cutout_status := 'none';
    new.cutout_error := null;
    new.cutout_run_after := null;
  end if;

  -- Saved onto an item (a review card's confirm): a photo already queued starts its wait now, not when it was uploaded.
  if old.item_id is null and new.item_id is not null and new.cutout_status = 'queued' then
    new.cutout_run_after := now();
    new.cutout_changed_at := now();
  end if;

  if new.cutout_status is distinct from old.cutout_status then
    new.cutout_changed_at := now();
  end if;
  return new;
end;
$$;
revoke execute on function public.photos_cutout_rules() from public, anon, authenticated;

create trigger photos_cutout_rules before insert or update on public.photos
  for each row execute function public.photos_cutout_rules();

-- 3 ------------------------------------------------------------------------------------------------------------
create function public.claim_cutout(p_worker text, p_lease interval default interval '5 minutes')
returns table (id uuid, owner_id uuid, item_id uuid, storage_path text, cutout_path text, turn smallint,
               attempts integer, max_attempts integer)
language sql volatile set search_path = '' as $$
  with next_photo as (
    select p.id
    from public.photos p
    join public.items i on i.owner_id = p.owner_id and i.id = p.item_id
    where p.cutout_wanted
      and p.cutout_attempts < 3
      and ((p.cutout_status = 'queued' and coalesce(p.cutout_run_after, '-infinity') <= now())
           or (p.cutout_status = 'working' and p.cutout_locked_at < now() - p_lease))
    order by
      (not exists (select 1 from public.photos q
                   where q.owner_id = p.owner_id and q.item_id = p.item_id
                     and (q.position, q.created_at, q.id) < (p.position, p.created_at, p.id))) desc,
      i.created_at, i.id, p.position, p.created_at, p.id
    limit 1
    for update of p skip locked
  )
  update public.photos p
  set cutout_status = 'working', cutout_locked_by = p_worker, cutout_locked_at = now(),
      cutout_attempts = p.cutout_attempts + 1
  from next_photo
  where p.id = next_photo.id
  returning p.id, p.owner_id, p.item_id, p.storage_path, p.cutout_path, p.turn, p.cutout_attempts::integer, 3;
$$;
revoke execute on function public.claim_cutout(text, interval) from public, anon, authenticated;
grant execute on function public.claim_cutout(text, interval) to service_role;

create function public.fail_stale_cutouts(p_lease interval default interval '5 minutes')
returns integer
language sql volatile set search_path = '' as $$
  with failed as (
    update public.photos
    set cutout_status = 'failed', cutout_locked_by = null, cutout_locked_at = null,
        cutout_error = 'The cutout worker stopped while cutting this one out (' || cutout_attempts || ' tries).'
    where cutout_status = 'working' and cutout_attempts >= 3 and cutout_locked_at < now() - p_lease
    returning 1
  )
  select count(*)::integer from failed;
$$;
revoke execute on function public.fail_stale_cutouts(interval) from public, anon, authenticated;
grant execute on function public.fail_stale_cutouts(interval) to service_role;

-- 4 ------------------------------------------------------------------------------------------------------------
drop function public.photo_turns(text[]);
create function public.photo_turns(p_paths text[])
returns table (storage_path text, turn smallint, cutout_path text,
               cutout_zoom numeric, cutout_x numeric, cutout_y numeric,
               taken_zoom numeric, taken_x numeric, taken_y numeric)
language sql stable security invoker set search_path = '' as $$
  select p.storage_path, p.turn,
         case when p.cutout_wanted and p.cutout_status = 'done' then p.cutout_path end,
         case when p.cutout_wanted and p.cutout_status = 'done' then p.cutout_zoom end,
         case when p.cutout_wanted and p.cutout_status = 'done' then p.cutout_x end,
         case when p.cutout_wanted and p.cutout_status = 'done' then p.cutout_y end,
         p.taken_zoom, p.taken_x, p.taken_y
  from public.photos p
  where p.storage_path = any(coalesce(p_paths, '{}'))
    and (p.turn <> 0 or (p.cutout_wanted and p.cutout_status = 'done') or p.taken_zoom is not null);
$$;
revoke execute on function public.photo_turns(text[]) from public, anon;
grant execute on function public.photo_turns(text[]) to authenticated, service_role;

-- 5 ------------------------------------------------------------------------------------------------------------
update storage.buckets set allowed_mime_types = array['image/jpeg', 'image/webp'] where id = 'photos';
