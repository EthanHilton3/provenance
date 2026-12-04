-- P2 review (finding 8): create_intake_jobs() checked p_stack_barcodes with
--   jsonb_typeof(...) <> 'array' or jsonb_array_length(...) <> ...
-- Postgres does not promise to evaluate an OR left to right, so a scalar could reach jsonb_array_length() and fail with
-- its own "cannot get array length of a scalar" instead of this function's message. The length is now behind a CASE.
-- Otherwise the function is exactly 20261203230000_barcode_photos.sql's (same signature, so grants are kept).

create or replace function public.create_intake_jobs(p_photo_ids uuid[], p_mode text, p_occasion_id uuid default null,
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
    -- The CASE keeps jsonb_array_length() off a non-array: Postgres does not promise to evaluate an OR in order.
    if (case when jsonb_typeof(p_stack_barcodes) = 'array'
             then jsonb_array_length(p_stack_barcodes) <> jsonb_array_length(v_stacks) else true end) then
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
