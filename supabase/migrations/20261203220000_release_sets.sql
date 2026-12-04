-- F5 (S13 fix 3): a box set links all its films.
--
-- 1. release_works is already the join table for several works on one release (initial schema: release_id, work_id,
--    position; signed-in users read it, nobody but the service role writes it, anon reads nothing; there is no
--    releases.work_id to migrate). Until now every function linked one work at position 1. This adds what a set needs:
--    positions are 1, 2, 3... and unique within a release, so the films of a box keep their order.
-- 2. link_release_works(): give a release its works, in order, when it has none yet. Like link_release_work() (kept,
--    unchanged), it locks the release row first, so two people linking the same release at once give it one list; a
--    release that already has works keeps them, and the answer says which.
-- 3. create_user_release() takes p_work_ids: the works of a set, in order (the films the owner kept ticked on the card,
--    each made from the catalog's own facts by work_from_catalog() first). They are linked in the same transaction as
--    the release, under the same advisory lock and similarity re-check as one work today. p_work_id (one work) and
--    p_new_work ("none of these") are unchanged; a set takes neither.
-- 4. similar_releases() also returns every work title of a suggested release, in order (work_titles), so "use it?"
--    shows a box set's films and not only its first.
-- All still for the backend's service role only; users cannot write works, releases or release_works. created_by stays
-- hidden (release_works has none; works and releases keep their column grants).

-- 1 ------------------------------------------------------------------------------------------------------------
alter table public.release_works
  add constraint release_works_position_positive check (position is null or position >= 1),
  add constraint release_works_position_unique unique (release_id, position);

-- 2 ------------------------------------------------------------------------------------------------------------
create function public.link_release_works(p_release_id uuid, p_work_ids uuid[])
returns jsonb
language plpgsql volatile set search_path = '' as $$
declare
  v_existing uuid[];
begin
  if p_work_ids is null or cardinality(p_work_ids) not between 1 and 50 or array_position(p_work_ids, null) is not null
     or (select count(distinct w) from unnest(p_work_ids) w) <> cardinality(p_work_ids) then
    raise exception 'A release takes 1 to 50 different works' using errcode = '22023';
  end if;
  perform 1 from public.releases where id = p_release_id for update;
  if not found then
    raise exception 'No such release' using errcode = 'PT404';
  end if;
  select array_agg(work_id order by position nulls last, work_id) into v_existing
  from public.release_works where release_id = p_release_id;
  if v_existing is not null then
    return jsonb_build_object('work_ids', to_jsonb(v_existing), 'linked', false);
  end if;
  insert into public.release_works (release_id, work_id, position)
  select p_release_id, t.w, t.n from unnest(p_work_ids) with ordinality as t(w, n);
  return jsonb_build_object('work_ids', to_jsonb(p_work_ids), 'linked', true);
end;
$$;
revoke execute on function public.link_release_works(uuid, uuid[]) from public, anon, authenticated;
grant execute on function public.link_release_works(uuid, uuid[]) to service_role;

-- 4 (used by 3) --------------------------------------------------------------------------------------------------
drop function public.similar_releases(text, text, double precision, integer);
create function public.similar_releases(p_embedding text, p_format text, p_max_distance double precision,
                                        p_limit integer default 3)
returns table (id uuid, title text, edition text, format text, release_year integer, barcode text,
               work_title text, work_year integer, distance double precision, work_titles text[])
language sql stable set search_path = '' as $$
  with near as (   -- nearest first, from the HNSW index; filtered afterwards
    select r.*, r.embedding operator(extensions.<=>) p_embedding::extensions.vector(512) as distance
    from public.releases r
    where r.embedding is not null
    order by r.embedding operator(extensions.<=>) p_embedding::extensions.vector(512)
    limit 20
  )
  select n.id, n.title, n.edition, n.format, n.release_year, n.barcode, w.titles[1], w.first_year, n.distance,
         coalesce(w.titles, '{}')
  from near n
  left join lateral (
    select array_agg(w.title order by rw.position nulls last, w.title) as titles,
           (array_agg(w.year order by rw.position nulls last, w.title))[1] as first_year
    from public.release_works rw join public.works w on w.id = rw.work_id
    where rw.release_id = n.id
  ) w on true
  where n.distance <= p_max_distance
    and (n.format is null or nullif(btrim(p_format), '') is null or lower(n.format) = lower(btrim(p_format)))
  order by n.distance
  limit greatest(p_limit, 1);
$$;
revoke execute on function public.similar_releases(text, text, double precision, integer) from public, anon, authenticated;
grant execute on function public.similar_releases(text, text, double precision, integer) to service_role;

-- 3 ------------------------------------------------------------------------------------------------------------
drop function public.create_user_release(text, text, text, text, text, uuid, jsonb, uuid, double precision, uuid[]);

-- As in S12, plus p_work_ids: the works of a box set, in order. Returns {status, release, similar}; 'similar' creates
-- nothing (no release, no work, no link).
create function public.create_user_release(p_title text, p_format text, p_edition text, p_barcode text,
                                           p_embedding text, p_work_id uuid, p_new_work jsonb, p_created_by uuid,
                                           p_max_distance double precision, p_declined uuid[] default '{}',
                                           p_work_ids uuid[] default null)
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
  return jsonb_build_object('status', v_status, 'release', to_jsonb(v_rel) - 'embedding' - 'created_by',
                            'similar', '[]'::jsonb);
end;
$$;
revoke execute on function public.create_user_release(text, text, text, text, text, uuid, jsonb, uuid, double precision, uuid[], uuid[])
  from public, anon, authenticated;
grant execute on function public.create_user_release(text, text, text, text, text, uuid, jsonb, uuid, double precision, uuid[], uuid[])
  to service_role;
