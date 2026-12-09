-- Ethan's check of batch U (2026-12-09): "Add a photo and read again" under the AI's question on a review card.
--
-- When the AI asks something a photo could answer (which edition, what is on the back), the owner adds a photo or two
-- and the AI reads the card again from all of the job's photos together, up to 4 (the stack cap, MULTI_PHOTO_PLAN).
-- photos.intake_job_id already lets a job own several photos (P1), and the worker sends a job's photos in
-- (position, created_at) order up to its photo_count.
--
-- 1. intake_reads: one row per extra read of a job (a read again here, a Try again in retry_intake_job()), with how many
--    photos it sent. Before, a retry only set intake_jobs.retried_at, so a job read twice in a day counted once (the
--    review of this migration found it; a read again would have made it worse, since every read sends every photo).
--    No policies: only these functions write it, and only intake_photos_today() and intake_limits_today() read it.
-- 2. intake_photos_today() counts each job's photos when it was made (photo_count, if made today) plus every extra read
--    today. Close, never under: a job made today and read again counts its added photos with its making too (photo_count
--    is the job's photos now), so at most 3 over per job.
-- 3. intake_limits_today(): its "next one frees up at" follows the same rows.
-- 4. retry_intake_job(): as in P1, and the retry is logged in intake_reads (retried_at is still set, for the record).
-- 5. reread_intake_job(p_job_id, p_photo_ids):
--   * the caller's own job (another owner's is "not found", as everywhere), one item ('single'), waiting for the owner
--     (needs_review, or failed: another photo can help a photo the AI couldn't read);
--   * the new photos are the caller's, on no item and in no job, each once; the job's photos and the new ones come to at
--     most 4;
--   * the daily limit (200 photos) counts the read: every photo of the job is sent again;
--   * the new photos join the job after its own (the main photo stays first), photo_count becomes the new total, the read
--     is logged, and the job goes back to the queue with its card cleared and fresh attempts. The barcode columns are
--     kept: a lookup already made is final (P2).
--   It takes the same per-user lock as create_intake_jobs() and retry_intake_job(), so two requests cannot both slip
--   under the limit, and locks the job row (lock_own_intake_job), so it and confirm never both win: after a confirm the
--   job is done and this refuses; after this the job is queued and confirm refuses.
-- security definer, as their siblings: the caller cannot write intake_jobs or intake_reads directly.

-- 1 ------------------------------------------------------------------------------------------------------------
create table public.intake_reads (
  id         uuid primary key default gen_random_uuid(),
  owner_id   uuid not null references auth.users (id) on delete cascade,
  job_id     uuid not null,
  photos     integer not null check (photos between 1 and 4),
  created_at timestamptz not null default now(),
  foreign key (owner_id, job_id) references public.intake_jobs (owner_id, id) on delete cascade
);
create index intake_reads_owner_idx on public.intake_reads (owner_id, created_at desc);
alter table public.intake_reads enable row level security;   -- no policies: the functions below only
revoke all on public.intake_reads from anon, authenticated;

-- 2 ------------------------------------------------------------------------------------------------------------
create or replace function public.intake_photos_today(p_owner uuid) returns integer
language sql stable set search_path = '' as $$
  select ((select coalesce(sum(photo_count), 0) from public.intake_jobs
           where owner_id = p_owner and created_at > now() - interval '1 day')
        + (select coalesce(sum(photos), 0) from public.intake_reads
           where owner_id = p_owner and created_at > now() - interval '1 day'))::integer;
$$;
revoke execute on function public.intake_photos_today(uuid) from public, anon, authenticated;

-- 3 ------------------------------------------------------------------------------------------------------------
create or replace function public.intake_limits_today()
returns table (photos_used integer, photos_limit integer, photos_next_at timestamptz,
               lookups_used integer, lookups_next_at timestamptz)
language plpgsql stable security definer set search_path = '' as $$
declare
  v_owner uuid := auth.uid();
begin
  if v_owner is null then
    raise exception 'Sign in to see your limits' using errcode = '42501';
  end if;
  return query select
    public.intake_photos_today(v_owner),
    200,
    (select min(t) + interval '1 day' from (
       select j.created_at as t from public.intake_jobs j
       where j.owner_id = v_owner and j.created_at > now() - interval '1 day'
       union all
       select r.created_at from public.intake_reads r
       where r.owner_id = v_owner and r.created_at > now() - interval '1 day') counted),
    (select count(*)::integer from public.catalog_calls c
     where c.user_id = v_owner and c.provider = 'upcitemdb' and c.called_at > now() - interval '1 day'),
    (select min(c.called_at) + interval '1 day' from public.catalog_calls c
     where c.user_id = v_owner and c.provider = 'upcitemdb' and c.called_at > now() - interval '1 day');
end;
$$;
revoke execute on function public.intake_limits_today() from public, anon;
grant execute on function public.intake_limits_today() to authenticated;

-- 4 ------------------------------------------------------------------------------------------------------------
-- As in P1 (20261203193000), and the retry goes in intake_reads.
create or replace function public.retry_intake_job(p_job_id uuid) returns setof public.intake_jobs
language plpgsql volatile security definer set search_path = '' as $$
declare
  v_job   public.intake_jobs;
  v_used  integer;
  c_daily constant integer := 200;
begin
  -- Same per-user lock as create_intake_jobs(), so a retry and an upload cannot both slip under the limit.
  perform pg_advisory_xact_lock(hashtextextended('intake_jobs:' || coalesce(auth.uid()::text, ''), 0));
  v_job := public.lock_own_intake_job(p_job_id);
  if v_job.status <> 'failed' then
    raise exception 'Only a failed photo can be retried' using errcode = 'PT409';
  end if;
  if not exists (select 1 from public.photos where intake_job_id = v_job.id and owner_id = v_job.owner_id) then
    raise exception 'The photo for this job is gone; add the item by hand' using errcode = 'PT409';
  end if;
  v_used := public.intake_photos_today(v_job.owner_id);
  if v_used + v_job.photo_count > c_daily then
    raise exception 'Daily limit of % photos reached', c_daily using errcode = 'PT429';
  end if;
  insert into public.intake_reads (owner_id, job_id, photos) values (v_job.owner_id, v_job.id, v_job.photo_count);
  return query
    update public.intake_jobs
    set status = 'queued', attempts = 0, run_after = now(), error = null, card = null, locked_by = null,
        locked_at = null, retried_at = now()
    where id = v_job.id
    returning *;
end;
$$;

-- 5 ------------------------------------------------------------------------------------------------------------
create function public.reread_intake_job(p_job_id uuid, p_photo_ids uuid[]) returns setof public.intake_jobs
language plpgsql volatile security definer set search_path = '' as $$
declare
  v_owner uuid := auth.uid();
  v_job   public.intake_jobs;
  v_new   integer := coalesce(cardinality(p_photo_ids), 0);
  v_have  integer;
  v_last  integer;
  v_found integer;
  v_used  integer;
  c_daily constant integer := 200;   -- photos a day per user, as create_intake_jobs()
  c_stack constant integer := 4;     -- photos of one item in one AI call, as create_intake_jobs()
begin
  if v_owner is null then
    raise exception 'Sign in first' using errcode = '42501';
  end if;
  if v_new = 0 or array_position(p_photo_ids, null) is not null then
    raise exception 'Add a photo to read the card again' using errcode = '22023';
  end if;
  if (select count(distinct x) from unnest(p_photo_ids) x) <> v_new then
    raise exception 'A photo is sent twice' using errcode = '22023';
  end if;

  perform pg_advisory_xact_lock(hashtextextended('intake_jobs:' || v_owner::text, 0));
  v_job := public.lock_own_intake_job(p_job_id);
  if v_job.mode <> 'single' then
    raise exception 'Only a photo of one item is read again' using errcode = 'PT409';
  end if;
  if v_job.status not in ('needs_review', 'failed') then
    raise exception 'This card is not waiting for you' using errcode = 'PT409';
  end if;

  -- The job's own photos, locked: how many, and the last position (the new ones go after it).
  select count(*), coalesce(max(position), -1) into v_have, v_last from (
    select position from public.photos
    where intake_job_id = v_job.id and owner_id = v_owner and item_id is null
    for update
  ) own;
  if v_have = 0 then
    raise exception 'The photo for this job is gone; add the item by hand' using errcode = 'PT409';
  end if;
  if v_have + v_new > c_stack then
    raise exception 'A card is read from at most % photos; it has %', c_stack, v_have using errcode = '22023';
  end if;

  -- The new photos, locked: mine (someone else's is "not found"), on no item and in no job.
  select count(*) into v_found from (
    select 1 from public.photos where id = any(p_photo_ids) and owner_id = v_owner for update
  ) mine;
  if v_found < v_new then
    raise exception 'Photo not found' using errcode = 'PT404';
  end if;
  if exists (select 1 from public.photos
             where id = any(p_photo_ids) and (item_id is not null or intake_job_id is not null)) then
    raise exception 'A photo is already on an item or in intake' using errcode = 'PT409';
  end if;

  v_used := public.intake_photos_today(v_owner);
  if v_used + v_have + v_new > c_daily then
    raise exception 'Daily limit of % photos reached; % left today', c_daily, greatest(c_daily - v_used, 0)
      using errcode = 'PT429';
  end if;

  update public.photos p set intake_job_id = v_job.id, position = v_last + o.n
  from unnest(p_photo_ids) with ordinality o(id, n)
  where p.id = o.id and p.owner_id = v_owner;
  insert into public.intake_reads (owner_id, job_id, photos) values (v_owner, v_job.id, v_have + v_new);

  return query
    update public.intake_jobs
    set status = 'queued', attempts = 0, run_after = now(), error = null, card = null, locked_by = null,
        locked_at = null, photo_count = v_have + v_new
    where id = v_job.id
    returning *;
end;
$$;
revoke execute on function public.reread_intake_job(uuid, uuid[]) from public, anon;
grant execute on function public.reread_intake_job(uuid, uuid[]) to authenticated;
