-- CK2: thank-yous are opt-in per occasion, dated, and marked several at once. Builds on 20261204140000 and
-- 20261204150000 (S14b).
--
-- 1. Occasion kinds gain graduation and shower.
-- 2. occasions.thank_yous: "Thank-yous for this occasion". On when made for weddings, showers and graduations, off for
--    every other kind (a trigger fills it when the insert leaves it out); existing occasions are set by their kind.
-- 3. items.thank_you_needed: null follows the occasion's switch; true or false is this item's own choice (off for one
--    thing, or on for a gift at any occasion, or with none). items.thank_you_sent_on: the day it was sent. It is set
--    with thank_you_sent (today unless given) and cleared when that is undone; a check keeps it only with
--    thank_you_sent. Thank-yous marked before CK2 keep a null date.
-- 4. needs_thank_you(giver, needed, occasion's switch): THE rule, in one place. A thing needs a thank-you when it has a
--    giver and its own choice, else its occasion's switch, is on. people_summaries(), the page functions and their
--    counts all call it. (G1 moves the giver and the sent state to one row per giver and replaces this function once.)
-- 5. people_summaries() and grouping_things() (with occasion_things() and person_things()) use the rule. The page rows
--    carry thank_you_needed, needs_thank_you, thank_you_sent and thank_you_sent_on; the old needs_thanks column goes.
-- 6. mark_thank_yous(items, sent, on): marks several things sent (on a date) or not sent, in one transaction. Each
--    {id, version} is checked: a stale version on any saves none and names them all (PT409, detail a JSON list of
--    {id, name, version}); a thing that isn't mine or is gone saves none either (PT404). Lock order, the S14b order:
--    the owner's advisory locks (occasions, then people: the ones the merges take, so a merge and this run one after
--    the other and can't deadlock), then the items FOR NO KEY UPDATE in id order, then the update.

-- 1 ------------------------------------------------------------------------------------------------------------
alter table public.occasions drop constraint occasions_kind_check;
alter table public.occasions add constraint occasions_kind_check
  check (kind in ('holiday', 'birthday', 'wedding', 'shower', 'graduation', 'sale', 'trip', 'purchase', 'inherited',
                  'other'));

-- 2 ------------------------------------------------------------------------------------------------------------
alter table public.occasions add column thank_yous boolean;
update public.occasions set thank_yous = kind in ('wedding', 'shower', 'graduation');
alter table public.occasions alter column thank_yous set not null;

-- A column default can't read another column, so the kind's default is filled here when the insert leaves it out.
create function public.occasion_thank_yous_default()
returns trigger
language plpgsql set search_path = '' as $$
begin
  if new.thank_yous is null then
    new.thank_yous := new.kind in ('wedding', 'shower', 'graduation');
  end if;
  return new;
end;
$$;
revoke execute on function public.occasion_thank_yous_default() from public, anon, authenticated;
create trigger occasions_thank_yous_default before insert on public.occasions
  for each row execute function public.occasion_thank_yous_default();

-- 3 ------------------------------------------------------------------------------------------------------------
alter table public.items
  add column thank_you_needed boolean,
  add column thank_you_sent_on date,
  add constraint items_thank_you_sent_on_check check (thank_you_sent_on is null or thank_you_sent);

-- The date follows the tick: cleared when not sent; today when it becomes sent without one (a review card's confirm, or
-- an edit that sends only thank_you_sent). A date already there while it stays sent is kept.
create function public.items_thank_you_date()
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
revoke execute on function public.items_thank_you_date() from public, anon, authenticated;
create trigger items_thank_you_date before insert or update of thank_you_sent, thank_you_sent_on on public.items
  for each row execute function public.items_thank_you_date();

-- 4 ------------------------------------------------------------------------------------------------------------
create function public.needs_thank_you(p_giver_id uuid, p_needed boolean, p_occasion_thank_yous boolean)
returns boolean
language sql immutable parallel safe set search_path = '' as $$
  select p_giver_id is not null and coalesce(p_needed, p_occasion_thank_yous, false);
$$;
revoke execute on function public.needs_thank_you(uuid, boolean, boolean) from public, anon;
grant execute on function public.needs_thank_you(uuid, boolean, boolean) to authenticated;

-- 5 ------------------------------------------------------------------------------------------------------------
create or replace function public.people_summaries()
returns table (id uuid, name text, relationship text, created_at timestamptz, things bigint, thanks_to_send bigint)
language sql stable security invoker set search_path = '' as $$
  select p.id, p.name, p.relationship, p.created_at,
         count(i.id),
         count(i.id) filter (where public.needs_thank_you(i.giver_id, i.thank_you_needed, o.thank_yous)
                               and not i.thank_you_sent)
  from public.people p
  left join public.items i on i.giver_id = p.id and i.owner_id = p.owner_id
  left join public.occasions o on o.id = i.occasion_id
  group by p.id
  order by lower(p.name), p.created_at;
$$;

-- The page rows change shape, so the three functions are made again.
drop function public.occasion_things(uuid);
drop function public.person_things(uuid);
drop function public.grouping_things(uuid, uuid);

create function public.grouping_things(p_occasion_id uuid, p_giver_id uuid)
returns table (item_id uuid, name text, category_id uuid, release_id uuid, created_at timestamptz, version integer,
               occasion_id uuid, occasion_name text, occasion_kind text, giver_id uuid, giver_name text,
               thank_you_needed boolean, needs_thank_you boolean, thank_you_sent boolean, thank_you_sent_on date,
               storage_path text)
language sql stable security invoker set search_path = '' as $$
  select i.id, i.name, i.category_id, i.release_id, i.created_at, i.version,
         i.occasion_id, o.name, o.kind, i.giver_id, g.name,
         i.thank_you_needed,
         public.needs_thank_you(i.giver_id, i.thank_you_needed, o.thank_yous),
         i.thank_you_sent, i.thank_you_sent_on,
         (select p.storage_path from public.photos p where p.item_id = i.id order by p.position, p.created_at limit 1)
  from public.items i
  left join public.occasions o on o.id = i.occasion_id
  left join public.people g on g.id = i.giver_id
  where (p_occasion_id is not null or p_giver_id is not null)
    and (p_occasion_id is null or i.occasion_id = p_occasion_id)
    and (p_giver_id is null or i.giver_id = p_giver_id)
  order by i.created_at desc, i.id desc;
$$;
revoke execute on function public.grouping_things(uuid, uuid) from public, anon;
grant execute on function public.grouping_things(uuid, uuid) to authenticated;

create function public.occasion_things(p_occasion_id uuid)
returns table (item_id uuid, name text, category_id uuid, release_id uuid, created_at timestamptz, version integer,
               occasion_id uuid, occasion_name text, occasion_kind text, giver_id uuid, giver_name text,
               thank_you_needed boolean, needs_thank_you boolean, thank_you_sent boolean, thank_you_sent_on date,
               storage_path text)
language sql stable security invoker set search_path = '' as $$
  select * from public.grouping_things(p_occasion_id, null) where p_occasion_id is not null;
$$;
create function public.person_things(p_person_id uuid)
returns table (item_id uuid, name text, category_id uuid, release_id uuid, created_at timestamptz, version integer,
               occasion_id uuid, occasion_name text, occasion_kind text, giver_id uuid, giver_name text,
               thank_you_needed boolean, needs_thank_you boolean, thank_you_sent boolean, thank_you_sent_on date,
               storage_path text)
language sql stable security invoker set search_path = '' as $$
  select * from public.grouping_things(null, p_person_id) where p_person_id is not null;
$$;
revoke execute on function public.occasion_things(uuid), public.person_things(uuid) from public, anon;
grant execute on function public.occasion_things(uuid), public.person_things(uuid) to authenticated;

-- 6 ------------------------------------------------------------------------------------------------------------
-- p_items: [{"id": uuid, "version": int}, ...], 1 to 500, each id once. p_sent: true marks them sent on p_on (today
-- when null; at most a day ahead, for time zones), false undoes it and clears the date. Returns
-- [{id, version, thank_you_sent, thank_you_sent_on}] in id order. Security invoker: RLS keeps it to my own items.
create function public.mark_thank_yous(p_items jsonb, p_sent boolean, p_on date default null)
returns jsonb
language plpgsql security invoker set search_path = '' as $$
declare
  v_owner uuid := (select auth.uid());
  v_ids uuid[];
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
  if jsonb_typeof(p_items) is distinct from 'array' or jsonb_array_length(p_items) not between 1 and 500 then
    raise exception 'Between 1 and 500 things at a time.' using errcode = 'PT422', detail = 'count';
  end if;
  if exists (select 1 from jsonb_array_elements(p_items) e
             where jsonb_typeof(e) <> 'object' or jsonb_typeof(e -> 'id') is distinct from 'string'
                or jsonb_typeof(e -> 'version') is distinct from 'number') then
    raise exception 'Each thing needs its id and version.' using errcode = 'PT422', detail = 'shape';
  end if;
  v_count := jsonb_array_length(p_items);
  select array_agg(distinct (e ->> 'id')::uuid) into v_ids from jsonb_array_elements(p_items) e;
  if cardinality(v_ids) <> v_count then
    raise exception 'A thing is there twice.' using errcode = 'PT422', detail = 'repeated';
  end if;
  if p_sent and p_on is not null and (p_on > current_date + 1 or p_on < date '1900-01-01') then
    raise exception 'That date can''t be right.' using errcode = 'PT422', detail = 'date';
  end if;

  -- The merges' locks first, so a merge moving these things and this mark run one after the other.
  perform pg_advisory_xact_lock(hashtextextended('provenance.occasions.' || v_owner::text, 0));
  perform pg_advisory_xact_lock(hashtextextended('provenance.people.' || v_owner::text, 0));
  -- Then the things, in id order. RLS hides another owner's, so a count short means one isn't mine (or is gone).
  select count(*) into v_found
  from (select i.id from public.items i
        where i.id = any(v_ids) and i.owner_id = v_owner
        order by i.id for no key update) locked;
  if v_found <> v_count then
    select jsonb_agg(x order by x) into v_problem
    from unnest(v_ids) x where not exists (select 1 from public.items i where i.id = x and i.owner_id = v_owner);
    raise exception 'No such thing' using errcode = 'PT404', detail = v_problem::text;
  end if;

  select jsonb_agg(jsonb_build_object('id', i.id, 'name', i.name, 'version', i.version) order by lower(i.name), i.id)
  into v_problem
  from public.items i
  join jsonb_array_elements(p_items) e on (e ->> 'id')::uuid = i.id
  where i.version <> (e ->> 'version')::numeric;
  if v_problem is not null then
    raise exception 'Changed since you loaded it' using errcode = 'PT409', detail = v_problem::text;
  end if;

  with done as (
    update public.items i
    set thank_you_sent = p_sent,
        thank_you_sent_on = case when p_sent then coalesce(p_on, current_date) end
    where i.id = any(v_ids) and i.owner_id = v_owner
    returning i.id, i.version, i.thank_you_sent, i.thank_you_sent_on
  )
  select jsonb_agg(jsonb_build_object('id', d.id, 'version', d.version, 'thank_you_sent', d.thank_you_sent,
                                      'thank_you_sent_on', d.thank_you_sent_on) order by d.id)
  into v_out from done d;
  return v_out;
end;
$$;
revoke execute on function public.mark_thank_yous(jsonb, boolean, date) from public, anon;
grant execute on function public.mark_thank_yous(jsonb, boolean, date) to authenticated;
