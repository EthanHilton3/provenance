-- G1 review fixes (progress/g1-givers.md "Review"). 20261204220000_givers_and_groups.sql is not edited.
--
-- 1. save_item(item, version, values, givers): an item's own columns and its givers in ONE transaction, so an edit (or
--    an add) that names a deleted person or group saves nothing, never the columns alone. Null item: a new one.
-- 2. merge_people: where only the merged person's thank-you was sent, their row is re-keyed rather than the kept one
--    flipped to sent (which dated an undated one today).
-- 4. set_item_givers: a group with no one in it is refused (PT422 empty-group) instead of saving no one.
-- 7. set_item_givers: a group pick's people are its members now, or people this gift already had with it.
-- 8. delete_group, and delete_person() (new, for the API's delete): the things whose givers change get a new version.
-- 10. mark_thank_yous: marking one already sent keeps its date.
-- 11. merge_occasions: its things are locked in id order before they move (as merge_people's), so the two can't
--     deadlock.

-- 1 ------------------------------------------------------------------------------------------------------------
-- Saves an item's own columns (p_values: only the keys given, from the editable list) and, when p_givers is not null,
-- its givers (as set_item_givers() takes them), all or nothing. p_item_id null makes a new item (the columns' defaults
-- fill what isn't given; the owner is auth.uid()); otherwise the item's version must be p_version (PT409, detail
-- {id, name, version}). Lock order as set_item_givers(): the owner's people lock, then the item. Returns the item's row
-- with its "givers" (givers_of()).
create function public.save_item(p_item_id uuid, p_version integer, p_values jsonb, p_givers jsonb)
returns jsonb
language plpgsql security invoker set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_cols constant text[] := array['name', 'category_id', 'release_id', 'parent_item_id', 'occasion_id', 'source',
    'acquired_on', 'date_is_approximate', 'condition_grade', 'sealed', 'intent', 'thank_you_needed', 'price_paid',
    'location', 'notes', 'franchise', 'brand', 'signed_by', 'attributes'];
  v_keys text[];
  v_cur record;
  v_id uuid;
  v_version integer;
begin
  if v_owner is null then
    raise exception 'No such thing' using errcode = 'PT404';
  end if;
  if jsonb_typeof(p_values) is distinct from 'object' then
    raise exception 'The item''s values are an object.' using errcode = 'PT422', detail = 'values';
  end if;
  select coalesce(array_agg(k order by k), '{}') into v_keys from jsonb_object_keys(p_values) k;
  if not (v_keys <@ v_cols) then
    raise exception 'That can''t be set on an item.' using errcode = 'PT422', detail = 'values';
  end if;

  perform pg_advisory_xact_lock(hashtextextended('provenance.people.' || v_owner::text, 0));
  if p_item_id is null then
    if cardinality(v_keys) = 0 then
      raise exception 'A new item needs its name and category.' using errcode = 'PT422', detail = 'values';
    end if;
    execute format('insert into public.items (%s) select %s from jsonb_populate_record(null::public.items, $1) r '
                   'returning id, version',
                   (select string_agg(format('%I', k), ', ') from unnest(v_keys) k),
                   (select string_agg(format('r.%I', k), ', ') from unnest(v_keys) k))
      using p_values into v_id, v_version;
  else
    select i.id, i.name, i.version into v_cur
    from public.items i where i.id = p_item_id and i.owner_id = v_owner for no key update;
    if not found then
      raise exception 'No such thing' using errcode = 'PT404', detail = 'item';
    end if;
    if p_version is null or v_cur.version <> p_version then
      raise exception 'Changed since you loaded it' using errcode = 'PT409',
        detail = jsonb_build_object('id', v_cur.id, 'name', v_cur.name, 'version', v_cur.version)::text;
    end if;
    v_id := p_item_id;
    v_version := v_cur.version;
    if cardinality(v_keys) > 0 then
      execute format('update public.items i set %s from jsonb_populate_record(null::public.items, $1) r '
                     'where i.id = $2 and i.owner_id = $3 returning i.version',
                     (select string_agg(format('%1$I = r.%1$I', k), ', ') from unnest(v_keys) k))
        using p_values, p_item_id, v_owner into v_version;
    end if;
  end if;
  if p_givers is not null then
    perform public.set_item_givers(v_id, v_version, p_givers);
  end if;
  return (select to_jsonb(i) from public.items i where i.id = v_id and i.owner_id = v_owner)
         || jsonb_build_object('givers', public.givers_of(v_id));
end;
$$;
revoke execute on function public.save_item(uuid, integer, jsonb, jsonb) from public, anon;
grant execute on function public.save_item(uuid, integer, jsonb, jsonb) to authenticated;

-- 4 and 7 --------------------------------------------------------------------------------------------------------
create or replace function public.set_item_givers(p_item_id uuid, p_version integer, p_givers jsonb)
returns jsonb
language plpgsql security invoker set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_item record;
  v_e jsonb;
  v_x jsonb;
  v_group uuid;
  v_list uuid[];
  v_person uuid;
  v_persons uuid[] := '{}';
  v_groups uuid[] := '{}';
  v_at integer;
  v_version integer;
begin
  if v_owner is null then
    raise exception 'No such thing' using errcode = 'PT404';
  end if;
  if jsonb_typeof(p_givers) is distinct from 'array' or jsonb_array_length(p_givers) > 50 then
    raise exception 'At most 50 givers.' using errcode = 'PT422', detail = 'count';
  end if;
  -- Shape first, one entry at a time (a WHERE's ORs may run in any order).
  for v_e in select e from jsonb_array_elements(p_givers) e loop
    if jsonb_typeof(v_e) <> 'object'
       or (v_e ? 'person') = (v_e ? 'group')
       or exists (select 1 from jsonb_object_keys(v_e) k where k not in ('person', 'group', 'people')) then
      raise exception 'Each giver is a person or a group.' using errcode = 'PT422', detail = 'shape';
    end if;
    if (v_e ? 'person' and jsonb_typeof(v_e -> 'person') <> 'string')
       or (v_e ? 'group' and jsonb_typeof(v_e -> 'group') <> 'string')
       or (v_e ? 'people' and (v_e ? 'person' or jsonb_typeof(v_e -> 'people') <> 'array')) then
      raise exception 'Each giver is a person or a group.' using errcode = 'PT422', detail = 'shape';
    end if;
    if v_e ? 'people' then
      if jsonb_array_length(v_e -> 'people') not between 1 and 100 then
        raise exception 'Pick at least one person who was in it.' using errcode = 'PT422', detail = 'empty';
      end if;
      for v_x in select x from jsonb_array_elements(v_e -> 'people') x loop
        if jsonb_typeof(v_x) <> 'string' then
          raise exception 'Each giver is a person or a group.' using errcode = 'PT422', detail = 'shape';
        end if;
      end loop;
    end if;
  end loop;

  perform pg_advisory_xact_lock(hashtextextended('provenance.people.' || v_owner::text, 0));
  select i.id, i.name, i.version into v_item
  from public.items i where i.id = p_item_id and i.owner_id = v_owner for no key update;
  if not found then
    raise exception 'No such thing' using errcode = 'PT404', detail = 'item';
  end if;
  if p_version is null or v_item.version <> p_version then
    raise exception 'Changed since you loaded it' using errcode = 'PT409',
      detail = jsonb_build_object('id', v_item.id, 'name', v_item.name, 'version', v_item.version)::text;
  end if;

  -- Who, in order: v_persons[n] gave it, with v_groups[n] (or alone, null).
  for v_e in select e from jsonb_array_elements(p_givers) e loop
    if v_e ? 'person' then
      v_group := null;
      v_list := array[(v_e ->> 'person')::uuid];
    else
      v_group := (v_e ->> 'group')::uuid;
      perform 1 from public.people_groups g where g.id = v_group and g.owner_id = v_owner;
      if not found then
        raise exception 'No such group' using errcode = 'PT404', detail = 'group';
      end if;
      if v_e ? 'people' then
        v_list := array(select (x #>> '{}')::uuid from jsonb_array_elements(v_e -> 'people') x);
        -- Someone not mine (or gone) is "no such person", as before; then the group check.
        if exists (select 1 from unnest(v_list) p(id)
                   where not exists (select 1 from public.people pp where pp.id = p.id and pp.owner_id = v_owner)) then
          raise exception 'No such person' using errcode = 'PT404', detail = 'person';
        end if;
        -- Review: only someone in the group now, or someone this gift already had with it (who was in it then).
        if exists (select 1 from unnest(v_list) p(id)
                   where not exists (select 1 from public.people_group_members m
                                     where m.group_id = v_group and m.person_id = p.id and m.owner_id = v_owner)
                     and not exists (select 1 from public.item_givers g
                                     where g.item_id = p_item_id and g.person_id = p.id and g.via_group_id = v_group
                                       and g.owner_id = v_owner)) then
          raise exception 'Someone picked for a group isn''t in it.' using errcode = 'PT422', detail = 'not-in-group';
        end if;
      else
        v_list := array(select m.person_id from public.people_group_members m
                        where m.group_id = v_group and m.owner_id = v_owner order by m.position);
        -- Review: a group with no one in it gives nothing; say so rather than save no one.
        if cardinality(v_list) = 0 then
          raise exception 'That group has no one in it yet.' using errcode = 'PT422', detail = 'empty-group';
        end if;
      end if;
    end if;
    foreach v_person in array v_list loop
      v_at := array_position(v_persons, v_person);
      if v_at is null then
        v_persons := v_persons || v_person;
        v_groups := v_groups || v_group;
      elsif v_groups[v_at] is null and v_group is not null then
        v_groups[v_at] := v_group;        -- alone and in a group: one row, with the group
      end if;
    end loop;
  end loop;
  if cardinality(v_persons) > 100 then
    raise exception 'At most 100 people gave one thing.' using errcode = 'PT422', detail = 'too-many';
  end if;
  if (select count(*) from (select p.id from public.people p
                            where p.id = any(v_persons) and p.owner_id = v_owner
                            order by p.id for key share) locked) <> cardinality(v_persons) then
    raise exception 'No such person' using errcode = 'PT404', detail = 'person';
  end if;

  delete from public.item_givers g
  where g.item_id = p_item_id and g.owner_id = v_owner and not (g.person_id = any(v_persons));
  insert into public.item_givers (owner_id, item_id, person_id, via_group_id, position)
  select v_owner, p_item_id, t.person, t.grp, t.n - 1
  from unnest(v_persons, v_groups) with ordinality t(person, grp, n)
  on conflict (item_id, person_id) do update
    set via_group_id = excluded.via_group_id, position = excluded.position;

  update public.items set updated_at = now() where id = p_item_id and owner_id = v_owner
  returning version into v_version;
  return jsonb_build_object('id', p_item_id, 'version', v_version, 'givers', public.givers_of(p_item_id));
end;
$$;

-- 8 ------------------------------------------------------------------------------------------------------------
create or replace function public.delete_group(p_group_id uuid)
returns integer
language plpgsql security invoker set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_things integer;
  v_items uuid[];
begin
  if v_owner is null then
    raise exception 'No such group' using errcode = 'PT404';
  end if;
  perform pg_advisory_xact_lock(hashtextextended('provenance.people.' || v_owner::text, 0));
  perform 1 from public.people_groups g where g.id = p_group_id and g.owner_id = v_owner for update;
  if not found then
    raise exception 'No such group' using errcode = 'PT404', detail = 'group';
  end if;
  select coalesce(array_agg(distinct g.item_id), '{}') into v_items
  from public.item_givers g where g.via_group_id = p_group_id and g.owner_id = v_owner;
  v_things := cardinality(v_items);
  -- Review: its gifts' givers change (no longer with the group), so each gets a new version; items in id order.
  perform 1 from (select i.id from public.items i where i.id = any(v_items) and i.owner_id = v_owner
                  order by i.id for no key update) locked;
  update public.items set updated_at = now() where id = any(v_items) and owner_id = v_owner;
  delete from public.people_groups where id = p_group_id and owner_id = v_owner;
  return v_things;
end;
$$;

-- 8 ------------------------------------------------------------------------------------------------------------
-- Deletes a person; their things stay (their giver rows and places in groups go with them). Each thing they gave gets
-- a new version, under the people lock, items in id order. PT404 when not there.
create function public.delete_person(p_person_id uuid)
returns void
language plpgsql security invoker set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_items uuid[];
begin
  if v_owner is null then
    raise exception 'No such person' using errcode = 'PT404';
  end if;
  perform pg_advisory_xact_lock(hashtextextended('provenance.people.' || v_owner::text, 0));
  perform 1 from public.people p where p.id = p_person_id and p.owner_id = v_owner for update;
  if not found then
    raise exception 'No such person' using errcode = 'PT404', detail = 'person';
  end if;
  select coalesce(array_agg(g.item_id), '{}') into v_items
  from public.item_givers g where g.person_id = p_person_id and g.owner_id = v_owner;
  perform 1 from (select i.id from public.items i where i.id = any(v_items) and i.owner_id = v_owner
                  order by i.id for no key update) locked;
  update public.items set updated_at = now() where id = any(v_items) and owner_id = v_owner;
  delete from public.people where id = p_person_id and owner_id = v_owner;
end;
$$;
revoke execute on function public.delete_person(uuid) from public, anon;
grant execute on function public.delete_person(uuid) to authenticated;

-- 10 -----------------------------------------------------------------------------------------------------------
create or replace function public.mark_thank_yous(p_rows jsonb, p_sent boolean, p_on date default null)
returns jsonb
language plpgsql security invoker set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_e jsonb;
  v_items uuid[];
  v_count integer;
  v_found integer;
  v_problem jsonb;
  v_out jsonb;
begin
  if v_owner is null then
    raise exception 'No such thing' using errcode = 'PT404';
  end if;
  if p_sent is null then
    raise exception 'Say whether they were sent.' using errcode = 'PT422', detail = 'sent';
  end if;
  if jsonb_typeof(p_rows) is distinct from 'array' or jsonb_array_length(p_rows) not between 1 and 500 then
    raise exception 'Between 1 and 500 thank-yous at a time.' using errcode = 'PT422', detail = 'count';
  end if;
  for v_e in select e from jsonb_array_elements(p_rows) e loop
    if jsonb_typeof(v_e) <> 'object' or jsonb_typeof(v_e -> 'item') is distinct from 'string'
       or jsonb_typeof(v_e -> 'person') is distinct from 'string'
       or jsonb_typeof(v_e -> 'version') is distinct from 'number' then
      raise exception 'Each thank-you needs its thing, its person and the thing''s version.'
        using errcode = 'PT422', detail = 'shape';
    end if;
  end loop;
  v_count := jsonb_array_length(p_rows);
  if (select count(distinct ((e ->> 'item')::uuid, (e ->> 'person')::uuid)) from jsonb_array_elements(p_rows) e)
     <> v_count then
    raise exception 'A thank-you is there twice.' using errcode = 'PT422', detail = 'repeated';
  end if;
  if exists (select 1 from jsonb_array_elements(p_rows) e group by (e ->> 'item')::uuid
             having count(distinct (e ->> 'version')::numeric) > 1) then
    raise exception 'One thing with two versions.' using errcode = 'PT422', detail = 'versions';
  end if;
  if p_sent and p_on is not null and (p_on > current_date + 1 or p_on < date '1900-01-01') then
    raise exception 'That date can''t be right.' using errcode = 'PT422', detail = 'date';
  end if;
  select array_agg(distinct (e ->> 'item')::uuid) into v_items from jsonb_array_elements(p_rows) e;

  perform pg_advisory_xact_lock(hashtextextended('provenance.occasions.' || v_owner::text, 0));
  perform pg_advisory_xact_lock(hashtextextended('provenance.people.' || v_owner::text, 0));
  perform 1 from (select i.id from public.items i
                  where i.id = any(v_items) and i.owner_id = v_owner
                  order by i.id for no key update) locked;

  -- Every row there and mine (RLS hides another owner's).
  select jsonb_agg(jsonb_build_object('item', e ->> 'item', 'person', e ->> 'person')
                   order by e ->> 'item', e ->> 'person')
  into v_problem
  from jsonb_array_elements(p_rows) e
  where not exists (select 1 from public.item_givers g
                    where g.item_id = (e ->> 'item')::uuid and g.person_id = (e ->> 'person')::uuid
                      and g.owner_id = v_owner);
  if v_problem is not null then
    raise exception 'No such thank-you' using errcode = 'PT404', detail = v_problem::text;
  end if;

  select jsonb_agg(jsonb_build_object('id', i.id, 'name', i.name, 'version', i.version) order by lower(i.name), i.id)
  into v_problem
  from public.items i
  where i.id = any(v_items) and i.owner_id = v_owner
    and i.version <> (select (e ->> 'version')::numeric from jsonb_array_elements(p_rows) e
                      where (e ->> 'item')::uuid = i.id limit 1);
  if v_problem is not null then
    raise exception 'Changed since you loaded it' using errcode = 'PT409', detail = v_problem::text;
  end if;

  update public.item_givers g
  set thank_you_sent = p_sent,
      -- Review: one already sent keeps its date (marking it again never moves it, nor dates an undated one).
      thank_you_sent_on = case when p_sent and g.thank_you_sent then g.thank_you_sent_on
                               when p_sent then coalesce(p_on, current_date) end
  from jsonb_array_elements(p_rows) e
  where g.item_id = (e ->> 'item')::uuid and g.person_id = (e ->> 'person')::uuid and g.owner_id = v_owner;
  update public.items set updated_at = now() where id = any(v_items) and owner_id = v_owner;

  select jsonb_agg(jsonb_build_object('item', g.item_id, 'person', g.person_id, 'version', i.version,
                                      'sent', g.thank_you_sent, 'sent_on', g.thank_you_sent_on)
                   order by g.item_id, g.person_id)
  into v_out
  from public.item_givers g
  join public.items i on i.id = g.item_id
  join jsonb_array_elements(p_rows) e on (e ->> 'item')::uuid = g.item_id and (e ->> 'person')::uuid = g.person_id
  where g.owner_id = v_owner;
  return v_out;
end;
$$;

-- 2 ------------------------------------------------------------------------------------------------------------
create or replace function public.merge_people(p_keep uuid, p_merged uuid)
returns integer
language plpgsql security invoker set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_items uuid[];
  v_row record;
begin
  if v_owner is null then
    raise exception 'No such person' using errcode = 'PT404';
  end if;
  if p_keep = p_merged then
    raise exception 'A person can''t be merged into themselves.' using errcode = 'PT422', detail = 'same';
  end if;
  perform pg_advisory_xact_lock(hashtextextended('provenance.people.' || v_owner::text, 0));
  if (select count(*) from (select p.id from public.people p
                            where p.id in (p_keep, p_merged) and p.owner_id = v_owner
                            order by p.id for no key update) locked) <> 2 then
    raise exception 'No such person' using errcode = 'PT404';
  end if;

  select coalesce(array_agg(g.item_id order by g.item_id), '{}') into v_items
  from public.item_givers g where g.person_id = p_merged and g.owner_id = v_owner;
  -- The things in id order, before their rows (an item save or a mark takes the item first, too).
  perform 1 from (select i.id from public.items i where i.id = any(v_items) and i.owner_id = v_owner
                  order by i.id for no key update) locked;

  -- Review: where only the merged one's was sent, their row is the one kept (re-keyed), so its date stays as it was
  -- (an undated one stays undated; flipping the kept row to sent would have dated it today).
  for v_row in select k.item_id, k.via_group_id, k.position
               from public.item_givers k join public.item_givers m on m.item_id = k.item_id
               where k.person_id = p_keep and m.person_id = p_merged and k.owner_id = v_owner and m.owner_id = v_owner
                 and m.thank_you_sent and not k.thank_you_sent
               order by k.item_id loop
    delete from public.item_givers where item_id = v_row.item_id and person_id = p_keep and owner_id = v_owner;
    update public.item_givers m
    set person_id = p_keep, via_group_id = coalesce(v_row.via_group_id, m.via_group_id),
        position = least(v_row.position, m.position)
    where m.item_id = v_row.item_id and m.person_id = p_merged and m.owner_id = v_owner;
  end loop;

  -- Both gave it: fold the merged one's row into the kept one's.
  update public.item_givers k
  set thank_you_sent = k.thank_you_sent or m.thank_you_sent,
      thank_you_sent_on = case when k.thank_you_sent and m.thank_you_sent then least(k.thank_you_sent_on, m.thank_you_sent_on)
                               when k.thank_you_sent then k.thank_you_sent_on
                               when m.thank_you_sent then m.thank_you_sent_on end,
      via_group_id = coalesce(k.via_group_id, m.via_group_id),
      position = least(k.position, m.position)
  from public.item_givers m
  where k.person_id = p_keep and m.person_id = p_merged and k.item_id = m.item_id
    and k.owner_id = v_owner and m.owner_id = v_owner;
  delete from public.item_givers m
  where m.person_id = p_merged and m.owner_id = v_owner
    and exists (select 1 from public.item_givers k where k.item_id = m.item_id and k.person_id = p_keep);
  update public.item_givers set person_id = p_keep where person_id = p_merged and owner_id = v_owner;

  -- Groups: the same.
  delete from public.people_group_members m
  where m.person_id = p_merged and m.owner_id = v_owner
    and exists (select 1 from public.people_group_members k where k.group_id = m.group_id and k.person_id = p_keep);
  update public.people_group_members set person_id = p_keep where person_id = p_merged and owner_id = v_owner;

  update public.items set updated_at = now() where id = any(v_items) and owner_id = v_owner;
  delete from public.people where id = p_merged and owner_id = v_owner;
  return cardinality(v_items);
end;
$$;

-- 11 -----------------------------------------------------------------------------------------------------------
create or replace function public.merge_occasions(p_keep uuid, p_merged uuid)
returns integer
language plpgsql security invoker set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_moved integer;
begin
  if v_owner is null then
    raise exception 'No such occasion' using errcode = 'PT404';
  end if;
  if p_keep = p_merged then
    raise exception 'An occasion can''t be merged into itself.' using errcode = 'PT422', detail = 'same';
  end if;
  perform pg_advisory_xact_lock(hashtextextended('provenance.occasions.' || v_owner::text, 0));
  -- Both rows in id order. NO KEY UPDATE: a foreign key check (FOR KEY SHARE) doesn't wait for it; a rename or a delete does.
  if (select count(*) from (select o.id from public.occasions o
                            where o.id in (p_keep, p_merged) and o.owner_id = v_owner
                            order by o.id for no key update) locked) <> 2 then
    raise exception 'No such occasion' using errcode = 'PT404';
  end if;
  perform set_config('provenance.merging', p_merged::text, true);
  perform public.move_intake_occasion(p_merged, p_keep);
  perform set_config('provenance.merging', '', true);
  -- Review (G1): its things in id order before they move, as merge_people() and mark_thank_yous() take them.
  perform 1 from (select i.id from public.items i where i.occasion_id = p_merged and i.owner_id = v_owner
                  order by i.id for no key update) locked;
  update public.items set occasion_id = p_keep where occasion_id = p_merged and owner_id = v_owner;
  get diagnostics v_moved = row_count;
  delete from public.occasions where id = p_merged and owner_id = v_owner;
  return v_moved;
end;
$$;
