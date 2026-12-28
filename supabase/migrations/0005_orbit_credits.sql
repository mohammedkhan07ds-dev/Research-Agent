begin;
create schema orbit_credit;
revoke all on schema orbit_credit from public, anon, authenticated;
create table orbit_credit.policy (
 mode text primary key, cost integer not null check (cost > 0),
 daily_limit integer not null check (daily_limit > 0)
);
insert into orbit_credit.policy values ('quick',1,10),('deep',5,3),('professional',10,2),('multi_agent',20,1);
create table orbit_credit.settings (
 singleton boolean primary key check (singleton),
 allowance integer not null check (allowance > 0)
);
insert into orbit_credit.settings values (true,100);
create table orbit_credit.periods (
 owner uuid not null references auth.users(id), period date not null,
 allowance integer not null check (allowance > 0), primary key(owner,period)
);
create table orbit_credit.ledger (
 session_id text not null, event text not null check(event in ('reserve','settle','release')),
 owner uuid not null references auth.users(id), period date not null,
 mode text not null references orbit_credit.policy(mode), cost integer not null check(cost > 0),
 created_at timestamptz not null default now(), primary key(session_id,event)
);
create table orbit_credit.admin_audit (
 id bigint generated always as identity primary key,
 actor name not null default session_user,
 owner uuid not null references auth.users(id),
 period date not null,
 action text not null check (action in ('adjust','suspend','resume')),
 amount integer not null,
 reason text not null check (char_length(btrim(reason)) between 1 and 500),
 created_at timestamptz not null default now()
);
create index orbit_credit_owner_period on orbit_credit.ledger(owner,period);
create index orbit_credit_audit_owner on orbit_credit.admin_audit(owner,period,id desc);
create unique index orbit_credit_one_terminal on orbit_credit.ledger(session_id) where event <> 'reserve';
alter table orbit_credit.policy enable row level security;
alter table orbit_credit.settings enable row level security;
alter table orbit_credit.periods enable row level security;
alter table orbit_credit.ledger enable row level security;
alter table orbit_credit.admin_audit enable row level security;

create function orbit_credit.summary(p_owner uuid) returns jsonb
language sql stable security definer set search_path='' as $$
 with clock as (select date_trunc('week', now() at time zone 'UTC')::date as period),
 totals as (
  select coalesce(sum(r.cost) filter(where t.event='settle'),0) consumed,
         coalesce(sum(r.cost) filter(where t.event is null and r.created_at > now()-interval '1 hour'),0) reserved,
         coalesce(sum(r.cost) filter(where t.event is null and r.created_at <= now()-interval '1 hour'),0) expired
  from orbit_credit.ledger r left join orbit_credit.ledger t on t.session_id=r.session_id and t.event<>'reserve'
  where r.owner=p_owner and r.period=(select period from clock) and r.event='reserve'
 )
 select jsonb_build_object(
 'allowance', coalesce(p.allowance,s.allowance), 'consumed',totals.consumed+totals.expired,
 'reserved',totals.reserved, 'remaining',greatest(0,coalesce(p.allowance,s.allowance)+a.adjustment-totals.consumed-totals.reserved-totals.expired),
 'adjustment',a.adjustment,
 'renews_on',clock.period+7,
 'history',coalesce((select jsonb_agg(to_jsonb(h) order by h.created_at desc)
   from (select session_id,event,mode,cost,created_at from orbit_credit.ledger
         where owner=p_owner order by created_at desc limit 50) h),'[]'::jsonb),
 'modes',(select jsonb_object_agg(mode,jsonb_build_object('cost',cost,'daily_limit',daily_limit)) from orbit_credit.policy),
 'consumed_by_mode',coalesce((select jsonb_object_agg(m.mode,m.cost)
   from (select r.mode, sum(r.cost) as cost
         from orbit_credit.ledger r
         left join orbit_credit.ledger t on t.session_id=r.session_id and t.event<>'reserve'
         where r.owner=p_owner and r.period=clock.period and r.event='reserve'
           and (t.event='settle' or (t.event is null and r.created_at <= now()-interval '1 hour'))
         group by r.mode) m),'{}'::jsonb))
 from clock cross join orbit_credit.settings s cross join totals
 cross join lateral (
  select coalesce(sum(amount),0) as adjustment from orbit_credit.admin_audit
  where owner=p_owner and period=clock.period and action='adjust'
 ) a
 left join orbit_credit.periods p on p.owner=p_owner and p.period=clock.period;
$$;

create function orbit_credit.reserve(p_owner uuid,p_session text,p_mode text) returns jsonb
language plpgsql security definer set search_path='' as $$
declare
 v_day date := (now() at time zone 'UTC')::date;
 v_period date := date_trunc('week',now() at time zone 'UTC')::date;
 v_policy orbit_credit.policy%rowtype;
 v_balance jsonb;
begin
 perform pg_advisory_xact_lock(hashtextextended(p_owner::text,0));
 if not exists(select 1 from auth.users where id=p_owner and email_confirmed_at is not null) then
  return jsonb_build_object('error','verification_required');
 end if;
 if (select action from orbit_credit.admin_audit
     where owner=p_owner and action in ('suspend','resume') order by id desc limit 1) = 'suspend' then
  return jsonb_build_object('error','research_suspended');
 end if;
 if exists(select 1 from orbit_credit.ledger where session_id=p_session) then
  return jsonb_build_object('error','duplicate_research');
 end if;
 select * into v_policy from orbit_credit.policy where mode=p_mode;
 if not found then return jsonb_build_object('error','mode_not_available'); end if;
 if exists(select 1 from orbit_credit.ledger r where r.owner=p_owner and r.event='reserve'
   and r.created_at > now()-interval '1 hour'
   and not exists(select 1 from orbit_credit.ledger t where t.session_id=r.session_id and t.event<>'reserve')) then
  return jsonb_build_object('error','research_busy');
 end if;
 if (select count(*) from orbit_credit.ledger where owner=p_owner and mode=p_mode and event='reserve'
   and created_at >= (v_day::timestamp at time zone 'UTC')) >= v_policy.daily_limit then
  return jsonb_build_object('error','daily_limit');
 end if;
 insert into orbit_credit.periods select p_owner,v_period,allowance from orbit_credit.settings
 on conflict do nothing;
 v_balance := orbit_credit.summary(p_owner);
 if (v_balance->>'remaining')::integer < v_policy.cost then
  return v_balance || '{"error":"insufficient_credits"}'::jsonb;
 end if;
 insert into orbit_credit.ledger(session_id,event,owner,period,mode,cost)
 values(p_session,'reserve',p_owner,v_period,p_mode,v_policy.cost);
 return orbit_credit.summary(p_owner);
end;
$$;

create function orbit_credit.finish(p_owner uuid,p_session text,p_release boolean) returns void
language plpgsql security definer set search_path='' as $$
begin
 perform pg_advisory_xact_lock(hashtextextended(p_owner::text,0));
 insert into orbit_credit.ledger(session_id,event,owner,period,mode,cost)
 select session_id,case when p_release then 'release' else 'settle' end,owner,period,mode,cost
 from orbit_credit.ledger where owner=p_owner and session_id=p_session and event='reserve'
 and created_at > now()-interval '1 hour'
 on conflict do nothing;
end;
$$;
create function orbit_credit.admin_record(p_owner uuid,p_action text,p_amount integer,p_reason text) returns bigint
language plpgsql security definer set search_path='' as $$
declare v_id bigint;
begin
 perform pg_advisory_xact_lock(hashtextextended(p_owner::text,0));
 if p_action is null or p_action not in ('adjust','suspend','resume')
    or p_amount is null or (p_action='adjust' and (p_amount=0 or p_amount not between -10000 and 10000))
    or (p_action<>'adjust' and p_amount<>0) then
  raise exception 'Invalid credit administration action';
 end if;
 insert into orbit_credit.admin_audit(owner,period,action,amount,reason)
 values (p_owner,date_trunc('week',now() at time zone 'UTC')::date,p_action,p_amount,btrim(p_reason))
 returning id into v_id;
 return v_id;
end;
$$;
revoke all on all tables in schema orbit_credit from public, anon, authenticated;
revoke all on all functions in schema orbit_credit from public, anon, authenticated;
create role orbit_credit_runtime nologin;
grant usage on schema orbit_credit to orbit_credit_runtime;
grant execute on function orbit_credit.summary(uuid), orbit_credit.reserve(uuid,text,text),
 orbit_credit.finish(uuid,text,boolean) to orbit_credit_runtime;
create role orbit_credit_admin nologin;
grant usage on schema orbit_credit to orbit_credit_admin;
grant execute on function orbit_credit.summary(uuid), orbit_credit.admin_record(uuid,text,integer,text) to orbit_credit_admin;
create policy credit_admin_audit_read on orbit_credit.admin_audit for select to orbit_credit_admin using (true);
grant select on orbit_credit.admin_audit to orbit_credit_admin;
commit;
