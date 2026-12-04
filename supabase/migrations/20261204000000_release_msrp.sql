-- R1: full price (MSRP) on the shared release.
--
-- Full price is a fact about the product, not about my copy, so it lives on the shared release: filled once, and
-- everyone who owns that release sees it. What I paid stays on my private item (items.price_paid, unchanged), as do
-- who gave it and the occasion; RLS on items, people and occasions is unchanged.
--
-- 1. releases.msrp numeric(10,2), not negative, and releases.msrp_currency, an ISO 4217 code (three capital letters).
--    Both null or both set. The column has no default, because a default on a nullable pair would give every existing
--    release a currency with no price; 'USD' is the default of the functions below instead.
--    Signed-in users read both, as they read the other release facts (column grants, as in S12: created_by and the
--    embedding stay hidden). Anon reads nothing of releases, as before. Users still cannot write releases at all.
-- 2. set_release_msrp(release, amount, currency): fills the full price only when the release has none, like
--    link_release_works() keeps the films a release already has. The UPDATE's own "msrp is null" check under the row
--    lock decides: two people filling it at once give it one price (the second waits for the first, re-reads the row
--    and finds it filled), and a filled price is never changed. The answer says which: {msrp, msrp_currency, set}.
-- 3. create_user_release() takes p_msrp and p_msrp_currency: a new release starts with it; a barcode release that
--    already exists gets it only if it has none (through set_release_msrp()).
-- Both functions are for the backend's service role only, like the S12 and F5 functions.

-- 1 ------------------------------------------------------------------------------------------------------------
alter table public.releases
  add column msrp          numeric(10, 2) check (msrp >= 0),
  add column msrp_currency char(3) check (msrp_currency ~ '^[A-Z]{3}$'),
  add constraint releases_msrp_with_currency check ((msrp is null) = (msrp_currency is null));

grant select (msrp, msrp_currency) on public.releases to authenticated;

-- 2 ------------------------------------------------------------------------------------------------------------
create function public.set_release_msrp(p_release_id uuid, p_amount numeric, p_currency text default 'USD')
returns jsonb
language plpgsql volatile set search_path = '' as $$
declare
  v_currency text := upper(btrim(coalesce(p_currency, 'USD')));
  v_rel      public.releases;
begin
  if p_amount is null or p_amount < 0 or p_amount >= 100000000 or p_amount <> round(p_amount, 2) then
    raise exception 'A full price is 0 or more, with at most two decimals' using errcode = '22023';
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
revoke execute on function public.set_release_msrp(uuid, numeric, text) from public, anon, authenticated;
grant execute on function public.set_release_msrp(uuid, numeric, text) to service_role;

-- 3 ------------------------------------------------------------------------------------------------------------
drop function public.create_user_release(text, text, text, text, text, uuid, jsonb, uuid, double precision, uuid[], uuid[]);

-- As in F5, plus p_msrp and p_msrp_currency (default 'USD'). Returns {status, release, similar}; 'similar' creates
-- nothing. The release in the answer has its full price as it stands after this call (an existing one keeps its own).
create function public.create_user_release(p_title text, p_format text, p_edition text, p_barcode text,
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
  if p_msrp is not null and (p_msrp < 0 or p_msrp >= 100000000 or p_msrp <> round(p_msrp, 2)
     or upper(btrim(coalesce(p_msrp_currency, 'USD'))) !~ '^[A-Z]{3}$') then
    raise exception 'A full price is 0 or more, with at most two decimals, and a three-letter currency' using errcode = '22023';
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
revoke execute on function public.create_user_release(text, text, text, text, text, uuid, jsonb, uuid, double precision, uuid[], uuid[], numeric, text)
  from public, anon, authenticated;
grant execute on function public.create_user_release(text, text, text, text, text, uuid, jsonb, uuid, double precision, uuid[], uuid[], numeric, text)
  to service_role;
