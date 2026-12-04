-- P2: barcodes read off photos, and the daily counters (docs/BATCH_B2_PLAN.md "P2").
--
-- 1. intake_jobs.barcode_source: where the job's barcode came from. 'scan_miss': the scan page looked it up and the
--    catalog did not know it ("photograph the box"), so it is never looked up a second time. 'photo': read off one of
--    the job's photos on the device, before upload; the worker looks it up before the model reads the photos. Every
--    barcode before this migration was a scan miss.
-- 2. intake_jobs.barcode_lookup and barcode_release_id: what the worker's lookup found, set once per job by the worker
--    (service role; users cannot write intake_jobs). 'found' with the shared release, 'not_found', or 'unavailable'
--    (the budget is spent or the catalog did not answer). A hit is offered on the card; nothing is saved until the
--    owner confirms, and the owner can decline it.
-- 3. create_intake_jobs() takes p_stack_barcodes: one code or null per stack, in the order of p_stacks. Single mode
--    only (a "Many items" photo never takes one), and no code on two stacks: one code per stack, one stack per code.
--    p_barcode (a scan miss, one item) still works; not both at once.
-- 4. intake_limits_today(): the caller's own two counters, for the Add buttons. Photos read today
--    (intake_photos_today(), limit 200) and barcode lookups today (the caller's catalog_calls rows, counted the way
--    begin_catalog_call() counts them: a code the shared catalog or the cache answered made no call and does not
--    count), each with the time the oldest counted one leaves the 24-hour window. Only ever the caller's own.

-- 1, 2 ---------------------------------------------------------------------------------------------------------
alter table public.intake_jobs
  add column barcode_source     text check (barcode_source in ('photo', 'scan_miss')),
  add column barcode_lookup     text check (barcode_lookup in ('found', 'not_found', 'unavailable')),
  add column barcode_release_id uuid references public.releases (id) on delete set null;

update public.intake_jobs set barcode_source = 'scan_miss' where barcode is not null;

alter table public.intake_jobs
  add constraint intake_jobs_barcode_has_source check ((barcode is null) = (barcode_source is null)),
  -- Only a code read off a photo is looked up by the worker; a scan miss was looked up already.
  add constraint intake_jobs_lookup_only_photo check (barcode_lookup is null or barcode_source = 'photo'),
  add constraint intake_jobs_release_only_found check (barcode_release_id is null or barcode_lookup = 'found');

-- 3 ------------------------------------------------------------------------------------------------------------
drop function public.create_intake_jobs(uuid[], text, uuid, text, jsonb);

-- As in P1, plus p_stack_barcodes.
create function public.create_intake_jobs(p_photo_ids uuid[], p_mode text, p_occasion_id uuid default null,
                                          p_barcode text default null, p_stacks jsonb default null,
                                          p_stack_barcodes jsonb default null)
returns setof public.intake_jobs
language plpgsql volatile security definer set search_path = '' as $$
declare
  v_owner  uuid := auth.uid();
  v_stacks jsonb;
  v_stack  jsonb;
  v_ids    uuid[];
  v_codes  text[];
  v_code   text;
  v_found  integer;
  v_used   integer;
  v_job    public.intake_jobs;
  v_i      integer;
  c_daily  constant integer := 200;   -- photos a day per user (design: abuse and cost limits)
  c_stack  constant integer := 4;     -- photos of one item in one AI call (MULTI_PHOTO_PLAN default 1)
begin
  if v_owner is null then
    raise exception 'Sign in to add photos' using errcode = '42501';
  end if;
  if p_mode is null or p_mode not in ('single', 'group') then
    raise exception 'mode must be single or group' using errcode = '22023';
  end if;

  if p_stacks is not null then
    if p_photo_ids is not null then
      raise exception 'Send photo_ids or stacks, not both' using errcode = '22023';
    end if;
    if jsonb_typeof(p_stacks) <> 'array' or (case when jsonb_typeof(p_stacks) = 'array' then jsonb_array_length(p_stacks) end) = 0 then
      raise exception 'Send between 1 and 50 photos' using errcode = '22023';
    end if;
    for v_stack in select s from jsonb_array_elements(p_stacks) s loop
      if (case when jsonb_typeof(v_stack) = 'array' then jsonb_array_length(v_stack) else 0 end) not between 1 and c_stack then
        raise exception 'A stack holds 1 to % photos of one item', c_stack using errcode = '22023';
      end if;
      if jsonb_array_length(v_stack) > 1 and p_mode <> 'single' then
        raise exception 'Only photos of one item can be stacked; a shelf photo goes on its own' using errcode = '22023';
      end if;
      if exists (select 1 from jsonb_array_elements(v_stack) e where jsonb_typeof(e) <> 'string') then
        raise exception 'A stack lists photo ids' using errcode = '22023';
      end if;
    end loop;
    v_stacks := p_stacks;
    v_ids := array(select (e #>> '{}')::uuid
                   from jsonb_array_elements(v_stacks) with ordinality s(st, i),
                        jsonb_array_elements(st) with ordinality p(e, j)
                   order by i, j);
    if cardinality(v_ids) <> (select count(distinct x) from unnest(v_ids) x) then
      raise exception 'A photo is in more than one stack' using errcode = '22023';
    end if;
  else
    -- Distinct ids, in the order given; each its own job.
    v_ids := array(select x from unnest(p_photo_ids) with ordinality t(x, n) where x is not null group by x order by min(n));
    v_stacks := coalesce((select jsonb_agg(jsonb_build_array(x) order by n)
                          from unnest(v_ids) with ordinality t(x, n)), '[]');
  end if;
  if coalesce(cardinality(v_ids), 0) not between 1 and 50 then
    raise exception 'Send between 1 and 50 photos' using errcode = '22023';
  end if;

  if p_barcode is not null and (p_mode <> 'single' or jsonb_array_length(v_stacks) <> 1) then
    raise exception 'A barcode goes with one photo of one item' using errcode = '22023';
  end if;
  if p_barcode is not null and not public.gtin_valid(p_barcode) then
    raise exception 'That barcode does not pass its check digit' using errcode = '22023';
  end if;

  -- Codes read off the photos: one per stack or null, in the order of the stacks.
  if p_stack_barcodes is not null then
    if p_stacks is null then
      raise exception 'Barcodes read off photos go with stacks' using errcode = '22023';
    end if;
    if p_barcode is not null then
      raise exception 'Send a scanned barcode or barcodes read off photos, not both' using errcode = '22023';
    end if;
    if jsonb_typeof(p_stack_barcodes) <> 'array' or jsonb_array_length(p_stack_barcodes) <> jsonb_array_length(v_stacks) then
      raise exception 'Send one barcode or null for each stack' using errcode = '22023';
    end if;
    if exists (select 1 from jsonb_array_elements(p_stack_barcodes) e where jsonb_typeof(e) not in ('string', 'null')) then
      raise exception 'A barcode is a string of digits' using errcode = '22023';
    end if;
    v_codes := array(select e #>> '{}' from jsonb_array_elements(p_stack_barcodes) with ordinality t(e, n) order by n);
    if p_mode <> 'single' and exists (select 1 from unnest(v_codes) c where c is not null) then
      raise exception 'Only a photo of one item takes a barcode; a shelf photo never does' using errcode = '22023';
    end if;
    foreach v_code in array v_codes loop
      if v_code is not null and (v_code !~ '^([0-9]{8}|[0-9]{13}|[0-9]{14})$' or not public.gtin_valid(v_code)) then
        raise exception 'That barcode does not pass its check digit' using errcode = '22023';
      end if;
    end loop;
    if (select count(c) from unnest(v_codes) c) <> (select count(distinct c) from unnest(v_codes) c) then
      raise exception 'A barcode goes with one stack' using errcode = '22023';
    end if;
  end if;

  if p_occasion_id is not null
     and not exists (select 1 from public.occasions where id = p_occasion_id and owner_id = v_owner) then
    raise exception 'Occasion not found' using errcode = 'PT404';
  end if;

  -- One request per user at a time, so two parallel requests cannot both slip under the daily limit.
  perform pg_advisory_xact_lock(hashtextextended('intake_jobs:' || v_owner::text, 0));

  -- Lock the caller's photos. Someone else's photo is "not found", never "not yours".
  select count(*) into v_found from (
    select 1 from public.photos where id = any(v_ids) and owner_id = v_owner for update
  ) mine;
  if v_found < cardinality(v_ids) then
    raise exception 'Photo not found' using errcode = 'PT404';
  end if;
  if exists (select 1 from public.photos
             where id = any(v_ids) and (item_id is not null or intake_job_id is not null)) then
    raise exception 'A photo is already on an item or in intake' using errcode = 'PT409';
  end if;

  v_used := public.intake_photos_today(v_owner);
  if v_used + cardinality(v_ids) > c_daily then
    raise exception 'Daily limit of % photos reached; % left today', c_daily, greatest(c_daily - v_used, 0)
      using errcode = 'PT429';
  end if;

  for v_stack, v_i in select st, i from jsonb_array_elements(v_stacks) with ordinality s(st, i) order by i loop
    v_code := coalesce(p_barcode, v_codes[v_i]);
    insert into public.intake_jobs (owner_id, mode, occasion_id, barcode, barcode_source, photo_count)
    values (v_owner, p_mode, p_occasion_id, v_code,
            case when p_barcode is not null then 'scan_miss' when v_code is not null then 'photo' end,
            jsonb_array_length(v_stack))
    returning * into v_job;
    -- The order given is the order kept: position 0 is the main photo, the one the AI is told is photo 1.
    update public.photos p set intake_job_id = v_job.id, position = o.n - 1
    from (select (e #>> '{}')::uuid as id, n from jsonb_array_elements(v_stack) with ordinality t(e, n)) o
    where p.id = o.id and p.owner_id = v_owner;
    return next v_job;
  end loop;
end;
$$;
revoke execute on function public.create_intake_jobs(uuid[], text, uuid, text, jsonb, jsonb) from public, anon;
grant execute on function public.create_intake_jobs(uuid[], text, uuid, text, jsonb, jsonb) to authenticated;

-- 4 ------------------------------------------------------------------------------------------------------------
-- The caller's own counters; there is no parameter, so nobody can ask for someone else's. `*_next_at`: when the oldest
-- counted photo or lookup leaves the 24-hour window (null when none counts), which is when one at the limit frees up.
-- The photo limit is the 200 that create_intake_jobs() and retry_intake_job() hold; the lookup limit is the backend's
-- setting (upc_per_user_daily), so the API adds it.
create function public.intake_limits_today()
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
       select j.retried_at from public.intake_jobs j
       where j.owner_id = v_owner and j.retried_at > now() - interval '1 day') counted),
    (select count(*)::integer from public.catalog_calls c
     where c.user_id = v_owner and c.provider = 'upcitemdb' and c.called_at > now() - interval '1 day'),
    (select min(c.called_at) + interval '1 day' from public.catalog_calls c
     where c.user_id = v_owner and c.provider = 'upcitemdb' and c.called_at > now() - interval '1 day');
end;
$$;
revoke execute on function public.intake_limits_today() from public, anon;
grant execute on function public.intake_limits_today() to authenticated;
