-- G1: several givers on one thing, and groups that give (docs/G1_PLAN.md). Builds on S14b (20261204140000,
-- 20261204150000) and CK2 (20261204200000).
--
-- One idea carries it: an item's givers are rows of people, and a row may say which group it came with. A group gift
-- writes one row per member at the time; those rows are both the record of who was in it and each person's thank-you.
-- Changing the group later never touches them.
--
-- 1. people_groups, people_group_members, item_givers: private (owner-only RLS), same-owner composite keys.
-- 2. The data move: every items.giver_id becomes an item_givers row carrying thank_you_sent and thank_you_sent_on.
-- 3. needs_thank_you(needed, occasion's switch, sent): THE rule, now per (item, person) row: the item's own choice,
--    else its occasion's switch, is on, and that person's thank-you is not sent. Everything that counts or lists
--    thank-yous calls it. The date trigger moves from items to item_givers.
-- 4. givers_of(item): the item's givers in order, [{person, name, group, group_name, sent, sent_on, to_send}].
-- 5. Writes. Every one takes the owner's people lock first (the one merge_people takes), then rows in id order, so
--    none can deadlock with a merge:
--    save_group(group, name, members), delete_group(group), set_item_givers(item, version, givers),
--    mark_thank_yous(rows, sent, on) (keyed by item and person; it also takes the occasions lock first, as CK2's did),
--    merge_people(keep, merged) (moves rows and memberships), confirm_intake_job() (a review card's givers).
-- 6. Reads: people_summaries(), group_summaries(), and the page rows occasion_things(), person_things(),
--    group_things(), each thing with its givers.
-- 7. Then items.giver_id, items.thank_you_sent, items.thank_you_sent_on and items_giver_idx go.
--
-- Givers are private: the shared link (shared_collection_tree()), shared releases and every catalog function never read
-- these tables.

-- 1 ------------------------------------------------------------------------------------------------------------
create table public.people_groups (
  id          uuid primary key default gen_random_uuid(),
  owner_id    uuid not null default auth.uid() references auth.users (id) on delete cascade,
  name        text not null check (name = btrim(name) and char_length(name) between 1 and 60),
  created_at  timestamptz not null default now(),
  unique (owner_id, id)                                  -- target for same-owner composite FKs
);
create unique index people_groups_owner_name_idx on public.people_groups (owner_id, lower(name));

create table public.people_group_members (
  owner_id   uuid not null default auth.uid() references auth.users (id) on delete cascade,
  group_id   uuid not null,
  person_id  uuid not null,
  position   smallint not null check (position between 0 and 29),
  primary key (group_id, person_id),
  unique (group_id, position),
  foreign key (owner_id, group_id)  references public.people_groups (owner_id, id) on delete cascade,
  foreign key (owner_id, person_id) references public.people (owner_id, id) on delete cascade
);
create index people_group_members_person_idx on public.people_group_members (owner_id, person_id);

create table public.item_givers (
  owner_id           uuid not null default auth.uid() references auth.users (id) on delete cascade,
  item_id            uuid not null,
  person_id          uuid not null,
  via_group_id       uuid,
  position           smallint not null default 0 check (position between 0 and 99),
  thank_you_sent     boolean not null default false,
  thank_you_sent_on  date,
  created_at         timestamptz not null default now(),
  primary key (item_id, person_id),
  constraint item_givers_thank_you_sent_on_check check (thank_you_sent_on is null or thank_you_sent),
  foreign key (owner_id, item_id)      references public.items (owner_id, id) on delete cascade,
  foreign key (owner_id, person_id)    references public.people (owner_id, id) on delete cascade,
  -- Deleting a group keeps its gifts, as gifts from each person who was in it.
  foreign key (owner_id, via_group_id) references public.people_groups (owner_id, id) on delete set null (via_group_id)
);
create index item_givers_person_idx on public.item_givers (owner_id, person_id);
create index item_givers_group_idx  on public.item_givers (owner_id, via_group_id) where via_group_id is not null;

alter table public.people_groups        enable row level security;
alter table public.people_group_members enable row level security;
alter table public.item_givers          enable row level security;
create policy people_groups_owner on public.people_groups for all to authenticated
  using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy people_group_members_owner on public.people_group_members for all to authenticated
  using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
create policy item_givers_owner on public.item_givers for all to authenticated
  using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
revoke all on public.people_groups, public.people_group_members, public.item_givers from anon;

-- 2 ------------------------------------------------------------------------------------------------------------
-- Before the date trigger exists, so a thank-you marked before CK2 keeps its null date.
insert into public.item_givers (owner_id, item_id, person_id, via_group_id, position, thank_you_sent,
                                thank_you_sent_on, created_at)
select i.owner_id, i.id, i.giver_id, null, 0, i.thank_you_sent, i.thank_you_sent_on, i.created_at
from public.items i
where i.giver_id is not null;

-- 3 ------------------------------------------------------------------------------------------------------------
-- The date follows the tick, as CK2's did on items: cleared when not sent; today when it becomes sent without one.
create function public.item_givers_thank_you_date()
returns trigger
language plpgsql set search_path = '' as $$
begin
  if not new.thank_you_sent then
    new.thank_you_sent_on := null;
  elsif new.thank_you_sent_on is null and (tg_op = 'INSERT' or not old.thank_you_sent) then
    new.thank_you_sent_on := current_date;
  end if;
  return new;
end;
$$;
revoke execute on function public.item_givers_thank_you_date() from public, anon, authenticated;
create trigger item_givers_thank_you_date before insert or update of thank_you_sent, thank_you_sent_on
  on public.item_givers for each row execute function public.item_givers_thank_you_date();

-- The rule. One (item, person) row needs a thank-you sent when the item's own choice, else its occasion's switch, is
-- on, and that person's is not sent. Asked with p_sent false, it says whether the thing wants thank-yous at all.
drop function public.needs_thank_you(uuid, boolean, boolean);
create function public.needs_thank_you(p_needed boolean, p_occasion_thank_yous boolean, p_sent boolean)
returns boolean
language sql immutable parallel safe set search_path = '' as $$
  select coalesce(p_needed, p_occasion_thank_yous, false) and not coalesce(p_sent, false);
$$;
revoke execute on function public.needs_thank_you(boolean, boolean, boolean) from public, anon;
grant execute on function public.needs_thank_you(boolean, boolean, boolean) to authenticated;

-- 4 ------------------------------------------------------------------------------------------------------------
-- An item's givers in their order (a group's people together, in the group's order when it was picked). Security
-- invoker: RLS keeps it to my own rows.
create function public.givers_of(p_item_id uuid)
returns jsonb
language sql stable security invoker set search_path = '' as $$
  select coalesce(jsonb_agg(jsonb_build_object(
           'person', g.person_id, 'name', p.name, 'group', g.via_group_id, 'group_name', gr.name,
           'sent', g.thank_you_sent, 'sent_on', g.thank_you_sent_on,
           'to_send', public.needs_thank_you(i.thank_you_needed, o.thank_yous, g.thank_you_sent))
         order by g.position, lower(p.name), g.person_id), '[]'::jsonb)
  from public.item_givers g
  join public.items i on i.id = g.item_id
  join public.people p on p.id = g.person_id
  left join public.people_groups gr on gr.id = g.via_group_id
  left join public.occasions o on o.id = i.occasion_id
  where g.item_id = p_item_id;
$$;
revoke execute on function public.givers_of(uuid) from public, anon;
grant execute on function public.givers_of(uuid) to authenticated;

-- 5 ------------------------------------------------------------------------------------------------------------
-- Makes a group (p_group_id null; both a name and people) or changes one: its name, who is in it (1 to 30 people, in
-- order), or both (a null one stays as it is). Never touches item_givers: the gifts so far stay as they were.
-- Returns {id, name, members: [{person, name}]}.
create function public.save_group(p_group_id uuid, p_name text, p_members uuid[])
returns jsonb
language plpgsql security invoker set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_name text := btrim(p_name);
  v_id uuid := p_group_id;
begin
  if v_owner is null then
    raise exception 'No such group' using errcode = 'PT404';
  end if;
  if (v_id is null or p_name is not null) and char_length(coalesce(v_name, '')) not between 1 and 60 then
    raise exception 'A group''s name is 1 to 60 characters.' using errcode = 'PT422', detail = 'name';
  end if;
  if (v_id is null or p_members is not null)
     and (p_members is null or cardinality(p_members) not between 1 and 30 or array_position(p_members, null) is not null) then
    raise exception 'A group has 1 to 30 people.' using errcode = 'PT422', detail = 'members';
  end if;
  if (select count(distinct m) from unnest(p_members) m) <> cardinality(p_members) then
    raise exception 'Someone is there twice.' using errcode = 'PT422', detail = 'repeated';
  end if;

  perform pg_advisory_xact_lock(hashtextextended('provenance.people.' || v_owner::text, 0));
  if v_id is not null then
    perform 1 from public.people_groups g where g.id = v_id and g.owner_id = v_owner for no key update;
    if not found then
      raise exception 'No such group' using errcode = 'PT404', detail = 'group';
    end if;
  end if;
  if v_name is not null and exists (select 1 from public.people_groups g
             where g.owner_id = v_owner and lower(g.name) = lower(v_name) and g.id is distinct from v_id) then
    raise exception 'There is already a group called that.' using errcode = 'PT422', detail = 'taken';
  end if;
  -- The people, in id order (the merge's order). RLS hides another owner's, so a count short means one isn't mine.
  if p_members is not null
     and (select count(*) from (select p.id from public.people p
                                where p.id = any(p_members) and p.owner_id = v_owner
                                order by p.id for key share) locked) <> cardinality(p_members) then
    raise exception 'No such person' using errcode = 'PT404', detail = 'person';
  end if;

  if v_id is null then
    insert into public.people_groups (owner_id, name) values (v_owner, v_name) returning id into v_id;
  elsif v_name is not null then
    update public.people_groups set name = v_name where id = v_id and owner_id = v_owner and name <> v_name;
  end if;
  if p_members is not null then
    delete from public.people_group_members where group_id = v_id and owner_id = v_owner;
    insert into public.people_group_members (owner_id, group_id, person_id, position)
    select v_owner, v_id, m.person, m.n - 1 from unnest(p_members) with ordinality m(person, n);
  end if;

  return jsonb_build_object('id', v_id,
    'name', (select g.name from public.people_groups g where g.id = v_id and g.owner_id = v_owner), 'members',
    (select jsonb_agg(jsonb_build_object('person', m.person_id, 'name', p.name) order by m.position)
     from public.people_group_members m join public.people p on p.id = m.person_id
     where m.group_id = v_id and m.owner_id = v_owner));
end;
$$;
revoke execute on function public.save_group(uuid, text, uuid[]) from public, anon;
grant execute on function public.save_group(uuid, text, uuid[]) to authenticated;

-- Deletes a group. Its gifts stay, as gifts from each person who was in it (their rows lose via_group_id through the
-- key's ON DELETE SET NULL). Returns how many things it had given.
create function public.delete_group(p_group_id uuid)
returns integer
language plpgsql security invoker set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_things integer;
begin
  if v_owner is null then
    raise exception 'No such group' using errcode = 'PT404';
  end if;
  perform pg_advisory_xact_lock(hashtextextended('provenance.people.' || v_owner::text, 0));
  perform 1 from public.people_groups g where g.id = p_group_id and g.owner_id = v_owner for update;
  if not found then
    raise exception 'No such group' using errcode = 'PT404', detail = 'group';
  end if;
  select count(distinct g.item_id) into v_things
  from public.item_givers g where g.via_group_id = p_group_id and g.owner_id = v_owner;
  delete from public.people_groups where id = p_group_id and owner_id = v_owner;
  return v_things;
end;
$$;
revoke execute on function public.delete_group(uuid) from public, anon;
grant execute on function public.delete_group(uuid) to authenticated;

-- Replaces an item's givers. p_givers: [{"person": id} | {"group": id} | {"group": id, "people": [id, ...]}], at most 50
-- entries and 100 people in all. A group with no "people" gives its members now; with "people", just those (who was
-- in it for this gift; past members may stay). A person picked alone and inside a picked group too is one row, with
-- the group. A person who stays keeps their thank-you; one taken off loses theirs. Refuses a stale version (PT409,
-- detail {id, name, version}), and bumps the item's version. Returns {id, version, givers}.
--
-- Security invoker: RLS keeps it to my own rows. confirm_intake_job() (security definer) calls it too, so every read
-- and write here names the owner itself as well.
create function public.set_item_givers(p_item_id uuid, p_version integer, p_givers jsonb)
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
      else
        v_list := array(select m.person_id from public.people_group_members m
                        where m.group_id = v_group and m.owner_id = v_owner order by m.position);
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
revoke execute on function public.set_item_givers(uuid, integer, jsonb) from public, anon;
grant execute on function public.set_item_givers(uuid, integer, jsonb) to authenticated;

-- Thank-yous marked sent (on p_on, today when null) or undone, several at once, in one transaction. p_rows:
-- [{"item": id, "person": id, "version": int}], 1 to 500, each (item, person) once; rows of one item carry the same
-- version. A stale version on any saves none (PT409, detail [{id, name, version}] of the items); a row that isn't mine
-- or is gone saves none (PT404, detail [{item, person}]). Each item's version is bumped once. Returns
-- [{item, person, version, sent, sent_on}] by item then person.
-- Lock order: the owner's occasions lock, then the people lock (the ones the merges take), then the items FOR NO KEY
-- UPDATE in id order, then the rows.
drop function public.mark_thank_yous(jsonb, boolean, date);
create function public.mark_thank_yous(p_rows jsonb, p_sent boolean, p_on date default null)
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
      thank_you_sent_on = case when p_sent then coalesce(p_on, current_date) end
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
revoke execute on function public.mark_thank_yous(jsonb, boolean, date) from public, anon;
grant execute on function public.mark_thank_yous(jsonb, boolean, date) to authenticated;

-- Merges one person into another: their gifts and their places in groups move to the one kept, then they go. Where
-- both gave the same thing, one row stays: sent if either was (the earlier date), with a group if either came with
-- one, at the earlier place. Where both are in one group, the kept one's place stays. Each thing whose givers changed
-- gets a new version. Returns how many things moved.
create or replace function public.merge_people(p_keep uuid, p_merged uuid)
returns integer
language plpgsql security invoker set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_items uuid[];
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

-- A review card's givers. confirm_intake_job() is 20261204080000_added_photos_15.sql's, but the item no longer has
-- giver_id or thank_you_sent: each item object may carry "givers" (as set_item_givers() takes them, from the user's
-- card; the model never writes them), saved in the same transaction. thank_you_needed is saved too.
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
      owner_id, intake_job_id, name, category_id, release_id, parent_item_id, occasion_id, source,
      acquired_on, date_is_approximate, condition_grade, sealed, intent, thank_you_needed, price_paid, location, notes,
      franchise, brand, signed_by, attributes)
    values (
      v_owner, v_job.id, v_obj ->> 'name', v_cat, (v_obj ->> 'release_id')::uuid, (v_obj ->> 'parent_item_id')::uuid,
      (v_obj ->> 'occasion_id')::uuid, v_obj ->> 'source',
      (v_obj ->> 'acquired_on')::date, coalesce((v_obj ->> 'date_is_approximate')::boolean, false),
      v_obj ->> 'condition_grade', (v_obj ->> 'sealed')::boolean, coalesce(v_obj ->> 'intent', 'keep'),
      (v_obj ->> 'thank_you_needed')::boolean, (v_obj ->> 'price_paid')::numeric,
      v_obj ->> 'location', v_obj ->> 'notes', v_obj ->> 'franchise', v_obj ->> 'brand', v_obj ->> 'signed_by',
      coalesce(v_obj -> 'attributes', '{}'))
    returning * into v_item;
    -- The card's givers, checked as an edit's are (my own people and groups only; a refusal undoes the whole confirm).
    if jsonb_typeof(v_obj -> 'givers') = 'array' and jsonb_array_length(v_obj -> 'givers') > 0 then
      perform public.set_item_givers(v_item.id, v_item.version, v_obj -> 'givers');
      select * into v_item from public.items where id = v_item.id;
    elsif v_obj ? 'givers' and jsonb_typeof(v_obj -> 'givers') not in ('array', 'null') then
      raise exception 'Item %: givers must be a list', i + 1 using errcode = '22023';
    end if;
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

-- 6 ------------------------------------------------------------------------------------------------------------
-- Each person: things (every gift they are a giver of), from_them (alone, or beside other people), with_group (as one
-- of a group), and the thank-yous still to send to them.
drop function public.people_summaries();
create function public.people_summaries()
returns table (id uuid, name text, relationship text, created_at timestamptz, things bigint, from_them bigint,
               with_group bigint, thanks_to_send bigint)
language sql stable security invoker set search_path = '' as $$
  select p.id, p.name, p.relationship, p.created_at,
         count(g.item_id),
         count(g.item_id) filter (where g.via_group_id is null),
         count(g.item_id) filter (where g.via_group_id is not null),
         count(g.item_id) filter (where public.needs_thank_you(i.thank_you_needed, o.thank_yous, g.thank_you_sent))
  from public.people p
  left join public.item_givers g on g.person_id = p.id and g.owner_id = p.owner_id
  left join public.items i on i.id = g.item_id
  left join public.occasions o on o.id = i.occasion_id
  group by p.id
  order by lower(p.name), p.created_at;
$$;
revoke execute on function public.people_summaries() from public, anon;
grant execute on function public.people_summaries() to authenticated;

-- Each group: who is in it now (in order), how many, the things given with it, and its thank-yous still to send.
create function public.group_summaries()
returns table (id uuid, name text, created_at timestamptz, members jsonb, people bigint, things bigint,
               thanks_to_send bigint)
language sql stable security invoker set search_path = '' as $$
  select gr.id, gr.name, gr.created_at,
         coalesce((select jsonb_agg(jsonb_build_object('person', m.person_id, 'name', p.name) order by m.position)
                   from public.people_group_members m join public.people p on p.id = m.person_id
                   where m.group_id = gr.id), '[]'::jsonb),
         (select count(*) from public.people_group_members m where m.group_id = gr.id),
         (select count(distinct g.item_id) from public.item_givers g where g.via_group_id = gr.id),
         (select count(*) from public.item_givers g
          join public.items i on i.id = g.item_id
          left join public.occasions o on o.id = i.occasion_id
          where g.via_group_id = gr.id and public.needs_thank_you(i.thank_you_needed, o.thank_yous, g.thank_you_sent))
  from public.people_groups gr
  order by lower(gr.name), gr.created_at;
$$;
revoke execute on function public.group_summaries() from public, anon;
grant execute on function public.group_summaries() to authenticated;

-- The page rows. Each thing with its givers (givers_of()), and needs_thank_you: whether it wants thank-yous at all
-- (it has a giver, and its own choice, else its occasion's switch, is on). Each giver's own to_send says whether
-- theirs is still to send.
drop function public.occasion_things(uuid);
drop function public.person_things(uuid);
drop function public.grouping_things(uuid, uuid);

create function public.grouping_things(p_occasion_id uuid, p_person_id uuid, p_group_id uuid)
returns table (item_id uuid, name text, category_id uuid, release_id uuid, created_at timestamptz, version integer,
               occasion_id uuid, occasion_name text, occasion_kind text, thank_you_needed boolean,
               needs_thank_you boolean, givers jsonb, storage_path text)
language sql stable security invoker set search_path = '' as $$
  select i.id, i.name, i.category_id, i.release_id, i.created_at, i.version,
         i.occasion_id, o.name, o.kind, i.thank_you_needed,
         exists (select 1 from public.item_givers g where g.item_id = i.id)
           and public.needs_thank_you(i.thank_you_needed, o.thank_yous, false),
         public.givers_of(i.id),
         (select p.storage_path from public.photos p where p.item_id = i.id order by p.position, p.created_at limit 1)
  from public.items i
  left join public.occasions o on o.id = i.occasion_id
  where num_nonnulls(p_occasion_id, p_person_id, p_group_id) = 1
    and (p_occasion_id is null or i.occasion_id = p_occasion_id)
    and (p_person_id is null
         or exists (select 1 from public.item_givers g where g.item_id = i.id and g.person_id = p_person_id))
    and (p_group_id is null
         or exists (select 1 from public.item_givers g where g.item_id = i.id and g.via_group_id = p_group_id))
  order by i.created_at desc, i.id desc;
$$;
revoke execute on function public.grouping_things(uuid, uuid, uuid) from public, anon;
grant execute on function public.grouping_things(uuid, uuid, uuid) to authenticated;

create function public.occasion_things(p_occasion_id uuid)
returns table (item_id uuid, name text, category_id uuid, release_id uuid, created_at timestamptz, version integer,
               occasion_id uuid, occasion_name text, occasion_kind text, thank_you_needed boolean,
               needs_thank_you boolean, givers jsonb, storage_path text)
language sql stable security invoker set search_path = '' as $$
  select * from public.grouping_things(p_occasion_id, null, null) where p_occasion_id is not null;
$$;
create function public.person_things(p_person_id uuid)
returns table (item_id uuid, name text, category_id uuid, release_id uuid, created_at timestamptz, version integer,
               occasion_id uuid, occasion_name text, occasion_kind text, thank_you_needed boolean,
               needs_thank_you boolean, givers jsonb, storage_path text)
language sql stable security invoker set search_path = '' as $$
  select * from public.grouping_things(null, p_person_id, null) where p_person_id is not null;
$$;
create function public.group_things(p_group_id uuid)
returns table (item_id uuid, name text, category_id uuid, release_id uuid, created_at timestamptz, version integer,
               occasion_id uuid, occasion_name text, occasion_kind text, thank_you_needed boolean,
               needs_thank_you boolean, givers jsonb, storage_path text)
language sql stable security invoker set search_path = '' as $$
  select * from public.grouping_things(null, null, p_group_id) where p_group_id is not null;
$$;
revoke execute on function public.occasion_things(uuid), public.person_things(uuid), public.group_things(uuid)
  from public, anon;
grant execute on function public.occasion_things(uuid), public.person_things(uuid), public.group_things(uuid)
  to authenticated;

-- 7 ------------------------------------------------------------------------------------------------------------
-- Every reader above is replaced, and the rows are moved: the item's own giver and thank-you go.
drop trigger items_thank_you_date on public.items;
drop function public.items_thank_you_date();
drop index public.items_giver_idx;
alter table public.items drop constraint items_thank_you_sent_on_check;
alter table public.items drop column giver_id, drop column thank_you_sent, drop column thank_you_sent_on;
