-- R1 review: a full price is more than 0 and at most 1,000,000.
--
-- A release's full price is filled once and nothing in the app can correct it, so a 0 (a gift typed into the wrong
-- field) or a slipped digit would stick for every owner of that release. 20261204000000_release_msrp.sql allowed 0 and
-- up to the column's limit; this narrows it, in the table and in both functions (22023 as before). Same signatures,
-- grants and fill-once rule; nothing else changes. No release has a full price yet outside local databases.

alter table public.releases
  add constraint releases_msrp_range check (msrp > 0 and msrp <= 1000000);

create or replace function public.set_release_msrp(p_release_id uuid, p_amount numeric, p_currency text default 'USD')
returns jsonb
language plpgsql volatile set search_path = '' as $$
declare
  v_currency text := upper(btrim(coalesce(p_currency, 'USD')));
  v_rel      public.releases;
begin
  if p_amount is null or p_amount <= 0 or p_amount > 1000000 or p_amount <> round(p_amount, 2) then
    raise exception 'A full price is more than 0 and at most 1,000,000, with at most two decimals' using errcode = '22023';
  end if;
  if v_currency !~ '^[A-Z]{3}$' then
    raise exception 'A currency is a three-letter code, like USD' using errcode = '22023';
  end if;
  update public.releases set msrp = p_amount, msrp_currency = v_currency, updated_at = now()
  where id = p_release_id and msrp is null
  returning * into v_rel;
  if found then
    return jsonb_build_object('msrp', v_rel.msrp, 'msrp_currency', v_rel.msrp_currency, 'set', true);
  end if;
  select * into v_rel from public.releases where id = p_release_id;   -- a new statement: sees the other's commit
  if not found then
    raise exception 'No such release' using errcode = 'PT404';
  end if;
  return jsonb_build_object('msrp', v_rel.msrp, 'msrp_currency', v_rel.msrp_currency, 'set', false);
end;
$$;

-- As in 20261204000000_release_msrp.sql, with the narrower full price.
create or replace function public.create_user_release(p_title text, p_format text, p_edition text, p_barcode text,
                                           p_embedding text, p_work_id uuid, p_new_work jsonb, p_created_by uuid,
                                           p_max_distance double precision, p_declined uuid[] default '{}',
                                           p_work_ids uuid[] default null, p_msrp numeric default null,
                                           p_msrp_currency text default 'USD')
returns jsonb
language plpgsql volatile set search_path = '' as $$
declare
  v_title   text := left(btrim(coalesce(p_title, '')), 300);
  v_format  text := nullif(left(btrim(coalesce(p_format, '')), 100), '');
  v_edition text := nullif(left(btrim(coalesce(p_edition, '')), 100), '');
  v_similar jsonb;
  v_rel     public.releases;
  v_status  text := 'created';
  v_work    uuid := p_work_id;
  v_wtitle  text;
  v_wyear   integer;
  v_wkind   text;
begin
  if v_title = '' then
    raise exception 'A release needs a title' using errcode = '22023';
  end if;
  if p_work_id is not null and p_new_work is not null then
    raise exception 'Pick a work or describe a new one, not both' using errcode = '22023';
  end if;
  if p_work_ids is not null and (p_work_id is not null or p_new_work is not null) then
    raise exception 'A set takes its list of works only' using errcode = '22023';
  end if;
  if p_work_ids is not null and (cardinality(p_work_ids) not between 1 and 50 or array_position(p_work_ids, null) is not null
     or (select count(distinct w) from unnest(p_work_ids) w) <> cardinality(p_work_ids)) then
    raise exception 'A release takes 1 to 50 different works' using errcode = '22023';
  end if;
  if p_msrp is not null and (p_msrp <= 0 or p_msrp > 1000000 or p_msrp <> round(p_msrp, 2)
     or upper(btrim(coalesce(p_msrp_currency, 'USD'))) !~ '^[A-Z]{3}$') then
    raise exception 'A full price is more than 0 and at most 1,000,000, with at most two decimals, and a three-letter currency'
      using errcode = '22023';
  end if;

  -- One creator at a time. Creating shared rows is rare next to reading them, so one lock is enough at this scale.
  perform pg_advisory_xact_lock(hashtextextended('catalog:user_create', 0));

  if p_barcode is null and p_embedding is not null then
    select coalesce(jsonb_agg(to_jsonb(s) order by s.distance), '[]') into v_similar
    from public.similar_releases(p_embedding, v_format, p_max_distance, 3) s
    where s.id <> all(coalesce(p_declined, '{}'));
    if jsonb_array_length(v_similar) > 0 then
      return jsonb_build_object('status', 'similar', 'release', null, 'similar', v_similar);
    end if;
  end if;

  if p_new_work is not null then
    v_wtitle := left(btrim(coalesce(p_new_work ->> 'title', '')), 300);
    v_wyear  := (p_new_work ->> 'year')::integer;
    v_wkind  := coalesce(p_new_work ->> 'kind', 'other');
    if v_wtitle = '' then
      raise exception 'A work needs a title' using errcode = '22023';
    end if;
    select id into v_work from public.works
    where catalog_ref is null and lower(title) = lower(v_wtitle) and kind = v_wkind and year is not distinct from v_wyear
    order by created_at limit 1;
    if v_work is null then
      insert into public.works (title, year, kind, created_by) values (v_wtitle, v_wyear, v_wkind, p_created_by)
      returning id into v_work;
    end if;
  end if;

  insert into public.releases (barcode, title, format, edition, attributes, created_by, embedding)
  values (p_barcode, v_title, v_format, v_edition, '{"source": "user"}', p_created_by,
          p_embedding::extensions.vector(512))
  on conflict (barcode) do nothing
  returning * into v_rel;
  if v_rel.id is null then      -- a barcode someone else's release already has: theirs stands, unchanged
    v_status := 'existing';
    select * into v_rel from public.releases
    where barcode = case when length(p_barcode) = 12 then '0' || p_barcode else p_barcode end;
  end if;

  if p_work_ids is not null then
    perform public.link_release_works(v_rel.id, p_work_ids);   -- a release that has works keeps them
  elsif v_work is not null then
    perform public.link_release_work(v_rel.id, v_work);
  end if;
  if p_msrp is not null then   -- only when the release has none: an existing release keeps its own
    perform public.set_release_msrp(v_rel.id, p_msrp, p_msrp_currency);
    select * into v_rel from public.releases where id = v_rel.id;
  end if;
  return jsonb_build_object('status', v_status, 'release', to_jsonb(v_rel) - 'embedding' - 'created_by',
                            'similar', '[]'::jsonb);
end;
$$;
