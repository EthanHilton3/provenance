-- Ethan (2026-12-04): a review card takes up to 15 added photos ("Add photo"), up from 10. The card's hint says so.
-- confirm_intake_job() is otherwise exactly 20261203193000_multi_photo_stacks.sql's (same signature, so its grants are
-- kept). The API's MAX_EXTRA (backend/app/intake.py) and the card's MAX_ADDED (frontend/src/lib/stacks.js) are 15 too.

create or replace function public.confirm_intake_job(p_job_id uuid, p_items jsonb, p_copies jsonb default '[]',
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
  if cardinality(v_extras) > 15 then
    raise exception 'Add at most 15 photos on the card' using errcode = '22023';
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
