-- P1: several photos of one item (docs/MULTI_PHOTO_PLAN.md).
--
-- A "stack" is 2 to 4 photos of one thing (front, back, spine, a detail) that go to the AI in one call and give one
-- card. photos.intake_job_id already lets one job own several photos, so no new table is needed:
--
-- 1. intake_jobs.photo_count: how many photos the job sent to the AI. The daily limit counts photos (each one costs
--    image tokens), so a stack of 3 counts as 3, and a manual retry of it as 3 more.
-- 2. intake_photos_today() sums photo_count instead of counting jobs.
-- 3. create_intake_jobs() takes p_stacks, a list of photo lists: each 1 to 4 photos, more than one only in single
--    mode, every photo in one stack only. Each stack is one job; its photos get position 0, 1, 2... in the order
--    given, so the first is the main one. p_photo_ids still works (one job per photo), so older callers are unchanged.
-- 4. confirm_intake_job() takes p_main_photo (which photo goes first on the item) and p_extra_photos ("Add photo" on
--    the card: photos the AI did not read, uploaded unattached and the caller's own). Every photo of the job and the
--    extras go onto the item in one transaction, the main one at position 0, the rest in order.
-- 5. retry_intake_job() counts the job's photo_count toward the daily limit.
--
-- Grants and the RLS on photos are unchanged. The worker reads a job's photos ordered by (position, created_at).

-- 1 ------------------------------------------------------------------------------------------------------------
alter table public.intake_jobs
  add column photo_count integer not null default 1 check (photo_count between 1 and 4);

-- 2 ------------------------------------------------------------------------------------------------------------
-- Photos sent to the AI in the last day: each job's photos when created, and again when retried by hand.
create or replace function public.intake_photos_today(p_owner uuid) returns integer
language sql stable set search_path = '' as $$
  select (coalesce(sum(photo_count) filter (where created_at > now() - interval '1 day'), 0)
        + coalesce(sum(photo_count) filter (where retried_at > now() - interval '1 day'), 0))::integer
  from public.intake_jobs where owner_id = p_owner;
$$;
revoke execute on function public.intake_photos_today(uuid) from public, anon, authenticated;

-- 3 ------------------------------------------------------------------------------------------------------------
drop function public.create_intake_jobs(uuid[], text, uuid, text);

-- As in S11, plus p_stacks. Send p_photo_ids (one job per photo) or p_stacks (one job per stack), not both.
create function public.create_intake_jobs(p_photo_ids uuid[], p_mode text, p_occasion_id uuid default null,
                                          p_barcode text default null, p_stacks jsonb default null)
returns setof public.intake_jobs
language plpgsql volatile security definer set search_path = '' as $$
declare
  v_owner  uuid := auth.uid();
  v_stacks jsonb;
  v_stack  jsonb;
  v_ids    uuid[];
  v_found  integer;
  v_used   integer;
  v_job    public.intake_jobs;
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

  for v_stack in select st from jsonb_array_elements(v_stacks) with ordinality s(st, i) order by i loop
    insert into public.intake_jobs (owner_id, mode, occasion_id, barcode, photo_count)
    values (v_owner, p_mode, p_occasion_id, p_barcode, jsonb_array_length(v_stack))
    returning * into v_job;
    -- The order given is the order kept: position 0 is the main photo, the one the AI is told is photo 1.
    update public.photos p set intake_job_id = v_job.id, position = o.n - 1
    from (select (e #>> '{}')::uuid as id, n from jsonb_array_elements(v_stack) with ordinality t(e, n)) o
    where p.id = o.id and p.owner_id = v_owner;
    return next v_job;
  end loop;
end;
$$;
revoke execute on function public.create_intake_jobs(uuid[], text, uuid, text, jsonb) from public, anon;
grant execute on function public.create_intake_jobs(uuid[], text, uuid, text, jsonb) to authenticated;

-- 4 ------------------------------------------------------------------------------------------------------------
drop function public.confirm_intake_job(uuid, jsonb, jsonb);

-- As in S10, plus:
-- * p_main_photo: the photo that goes first on the item (a photo of the job, or one of the extras). Null keeps the
--   job's order, so its first photo is the main one.
-- * p_extra_photos: photos the caller uploaded unattached on the card ("Add photo"); the AI never read them. Each must
--   be the caller's, and on no item and in no job. They go after the job's photos, in the order given.
-- Both only when one item is saved: a group photo's items each get their own copy of the one shelf photo instead.
create function public.confirm_intake_job(p_job_id uuid, p_items jsonb, p_copies jsonb default '[]',
                                          p_main_photo uuid default null, p_extra_photos uuid[] default null)
returns setof public.items
language plpgsql volatile security definer set search_path = '' as $$
declare
  v_owner   uuid := auth.uid();
  v_job     public.intake_jobs;
  v_n       integer;
  v_obj     jsonb;
  v_cat     uuid;
  v_item    public.items;
  v_items   uuid[] := '{}';
  v_photo   public.photos;
  v_extras  uuid[];
  v_order   uuid[];
  v_found   integer;
  v_copy    jsonb;
  v_path    text;
  v_expected integer;
  i         integer;
begin
  v_job := public.lock_own_intake_job(p_job_id);
  if v_job.status = 'done' then
    raise exception 'These items are already saved' using errcode = 'PT409';
  elsif v_job.status = 'discarded' then
    raise exception 'This photo was discarded' using errcode = 'PT409';
  elsif v_job.status not in ('needs_review', 'failed') then
    raise exception 'The AI is still reading this photo' using errcode = 'PT409';
  end if;

  if jsonb_typeof(p_items) is distinct from 'array' then
    raise exception 'Send between 1 and 100 items' using errcode = '22023';
  end if;
  v_n := jsonb_array_length(p_items);
  if v_n not between 1 and 100 then
    raise exception 'Send between 1 and 100 items' using errcode = '22023';
  end if;
  p_copies := coalesce(p_copies, '[]');
  if jsonb_typeof(p_copies) <> 'array' then
    raise exception 'copies must be a list' using errcode = '22023';
  end if;

  -- Extra photos: distinct, in the order given.
  v_extras := array(select x from unnest(coalesce(p_extra_photos, '{}')) with ordinality t(x, n)
                    where x is not null group by x order by min(n));
  if cardinality(v_extras) > 10 then
    raise exception 'Add at most 10 photos on the card' using errcode = '22023';
  end if;
  if (cardinality(v_extras) > 0 or p_main_photo is not null) and v_n <> 1 then
    raise exception 'Added photos and a main photo go with one item' using errcode = '22023';
  end if;
  if cardinality(v_extras) > 0 then
    select count(*) into v_found from (
      select 1 from public.photos where id = any(v_extras) and owner_id = v_owner for update
    ) mine;
    if v_found < cardinality(v_extras) then
      raise exception 'Photo not found' using errcode = 'PT404';
    end if;
    if exists (select 1 from public.photos
               where id = any(v_extras) and (item_id is not null or intake_job_id is not null)) then
      raise exception 'An added photo is already on an item or in intake' using errcode = 'PT409';
    end if;
  end if;

  select * into v_photo from public.photos
  where intake_job_id = v_job.id and owner_id = v_owner and item_id is null
  order by position, created_at limit 1;
  v_expected := case when v_photo.id is null then 0 else v_n - 1 end;
  if jsonb_array_length(p_copies) <> v_expected then
    raise exception 'Expected one photo copy for each item after the first' using errcode = '22023';
  end if;

  -- The item's photos in order: the job's (as the AI saw them), then the extras; the main one moved to the front.
  v_order := array(select id from public.photos
                   where intake_job_id = v_job.id and owner_id = v_owner and item_id is null
                   order by position, created_at) || v_extras;
  if p_main_photo is not null then
    if not (p_main_photo = any(v_order)) then
      raise exception 'The main photo is not one of this card''s photos' using errcode = '22023';
    end if;
    v_order := array[p_main_photo] || array_remove(v_order, p_main_photo);
  end if;

  for i in 0 .. v_n - 1 loop
    v_obj := p_items -> i;
    if jsonb_typeof(v_obj) is distinct from 'object' then
      raise exception 'Item % is not an object', i + 1 using errcode = '22023';
    end if;
    v_cat := (v_obj ->> 'category_id')::uuid;
    if not exists (select 1 from public.categories c
                   where c.id = v_cat and (c.owner_id is null or c.owner_id = v_owner)) then
      raise exception 'Item %: no such category', i + 1 using errcode = 'PT422';
    end if;
    insert into public.items (
      owner_id, intake_job_id, name, category_id, release_id, parent_item_id, occasion_id, giver_id, source,
      acquired_on, date_is_approximate, condition_grade, sealed, intent, thank_you_sent, price_paid, location, notes,
      franchise, brand, signed_by, attributes)
    values (
      v_owner, v_job.id, v_obj ->> 'name', v_cat, (v_obj ->> 'release_id')::uuid, (v_obj ->> 'parent_item_id')::uuid,
      (v_obj ->> 'occasion_id')::uuid, (v_obj ->> 'giver_id')::uuid, v_obj ->> 'source',
      (v_obj ->> 'acquired_on')::date, coalesce((v_obj ->> 'date_is_approximate')::boolean, false),
      v_obj ->> 'condition_grade', (v_obj ->> 'sealed')::boolean, coalesce(v_obj ->> 'intent', 'keep'),
      coalesce((v_obj ->> 'thank_you_sent')::boolean, false), (v_obj ->> 'price_paid')::numeric,
      v_obj ->> 'location', v_obj ->> 'notes', v_obj ->> 'franchise', v_obj ->> 'brand', v_obj ->> 'signed_by',
      coalesce(v_obj -> 'attributes', '{}'))
    returning * into v_item;
    v_items := v_items || v_item.id;
    return next v_item;
  end loop;

  -- Every photo of the job, and the extras, go to the first item, positions 0, 1, 2... in v_order.
  update public.photos p set item_id = v_items[1], position = o.n - 1
  from unnest(v_order) with ordinality o(id, n)
  where p.id = o.id and p.owner_id = v_owner;

  if v_photo.id is not null then
    for i in 1 .. v_n - 1 loop
      v_copy := p_copies -> (i - 1);
      v_path := v_copy ->> 'storage_path';
      if v_path is null or v_path not like v_owner::text || '/%' then
        raise exception 'A photo copy is not in your folder' using errcode = '42501';
      end if;
      insert into public.photos (id, owner_id, item_id, intake_job_id, storage_path, taken_at, width, height, position)
      values ((v_copy ->> 'id')::uuid, v_owner, v_items[i + 1], v_job.id, v_path, v_photo.taken_at, v_photo.width,
              v_photo.height, 0);
    end loop;
  end if;

  update public.intake_jobs
  set status = 'done', item_id = v_items[1], error = null, locked_by = null, locked_at = null
  where id = v_job.id;
end;
$$;
revoke execute on function public.confirm_intake_job(uuid, jsonb, jsonb, uuid, uuid[]) from public, anon;
grant execute on function public.confirm_intake_job(uuid, jsonb, jsonb, uuid, uuid[]) to authenticated;

-- 5 ------------------------------------------------------------------------------------------------------------
-- As in S10; a retried stack counts each of its photos again.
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
  return query
    update public.intake_jobs
    set status = 'queued', attempts = 0, run_after = now(), error = null, card = null, locked_by = null,
        locked_at = null, retried_at = now()
    where id = v_job.id
    returning *;
end;
$$;
