-- Preserve earlier rows as historical, even when a legacy period shares today's date.
begin;
alter table orbit_credit.periods add column cadence text not null default 'legacy' check(cadence in ('legacy','daily'));
alter table orbit_credit.periods drop constraint periods_pkey;
alter table orbit_credit.periods add primary key(owner,period,cadence);
alter table orbit_credit.ledger add column cadence text not null default 'legacy' check(cadence in ('legacy','daily'));
alter table orbit_credit.admin_audit add column cadence text not null default 'legacy' check(cadence in ('legacy','daily'));
create index orbit_credit_daily_admissions on orbit_credit.ledger(period) where cadence='daily' and event='reserve';
alter table orbit_credit.policy alter column daily_limit drop not null;
update orbit_credit.policy set daily_limit=null;
update orbit_credit.settings set allowance=100;
alter table orbit_credit.settings
 add column model_budget integer not null default 10000 check(model_budget >= 0),
 add column search_budget integer not null default 10000 check(search_budget >= 0),
 add column max_active integer not null default 2 check(max_active > 0);

create or replace function orbit_credit.summary(p_owner uuid) returns jsonb
language sql stable security definer set search_path='' as $$
 with clock as (select (now() at time zone 'Asia/Kolkata')::date as period),
 totals as (
  select coalesce(sum(r.cost) filter(where t.event='settle'),0) consumed,
         coalesce(sum(r.cost) filter(where t.event is null and r.created_at > now()-interval '1 hour'),0) reserved,
         coalesce(sum(r.cost) filter(where t.event is null and r.created_at <= now()-interval '1 hour'),0) expired
  from orbit_credit.ledger r left join orbit_credit.ledger t on t.session_id=r.session_id and t.event<>'reserve'
  where r.owner=p_owner and r.period=(select period from clock) and r.cadence='daily' and r.event='reserve'
 )
 select jsonb_build_object(
 'allowance', coalesce(p.allowance,s.allowance), 'consumed',totals.consumed+totals.expired,
 'reserved',totals.reserved, 'remaining',greatest(0,coalesce(p.allowance,s.allowance)+a.adjustment-totals.consumed-totals.reserved-totals.expired),
 'adjustment',a.adjustment,
 'server_time',now(), 'resets_at',((clock.period+1)::timestamp at time zone 'Asia/Kolkata'),
 'history',coalesce((select jsonb_agg(to_jsonb(h) order by h.created_at desc)
   from (select session_id,event,mode,cost,created_at from orbit_credit.ledger
         where owner=p_owner order by created_at desc limit 50) h),'[]'::jsonb),
 'modes',(select jsonb_object_agg(mode,jsonb_build_object('cost',cost,'daily_limit',daily_limit)) from orbit_credit.policy),
 'consumed_by_mode',coalesce((select jsonb_object_agg(m.mode,m.cost)
   from (select r.mode, sum(r.cost) as cost
         from orbit_credit.ledger r
         left join orbit_credit.ledger t on t.session_id=r.session_id and t.event<>'reserve'
         where r.owner=p_owner and r.period=clock.period and r.cadence='daily' and r.event='reserve'
           and (t.event='settle' or (t.event is null and r.created_at <= now()-interval '1 hour'))
         group by r.mode) m),'{}'::jsonb))
 from clock cross join orbit_credit.settings s cross join totals
 cross join lateral (
  select coalesce(sum(amount),0) as adjustment from orbit_credit.admin_audit
  where owner=p_owner and period=clock.period and cadence='daily' and action='adjust'
 ) a
 left join orbit_credit.periods p on p.owner=p_owner and p.period=clock.period and p.cadence='daily';
$$;

create or replace function orbit_credit.reserve(p_owner uuid,p_session text,p_mode text) returns jsonb
language plpgsql security definer set search_path='' as $$
declare
 v_period date := (now() at time zone 'Asia/Kolkata')::date;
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
 if v_policy.daily_limit is not null and (select count(*) from orbit_credit.ledger where owner=p_owner and mode=p_mode and event='reserve'
   and cadence='daily' and period=v_period) >= v_policy.daily_limit then
  return jsonb_build_object('error','daily_limit');
 end if;
 insert into orbit_credit.periods(owner,period,allowance,cadence)
 select p_owner,v_period,allowance,'daily' from orbit_credit.settings
 on conflict do nothing;
 v_balance := orbit_credit.summary(p_owner);
 if (v_balance->>'remaining')::integer < v_policy.cost then
  return v_balance || '{"error":"insufficient_credits"}'::jsonb;
 end if;
 -- Reserve worst-case worker capacity independently from user credit settlement.
 perform pg_advisory_xact_lock(720704, 1);
 if (select count(*) from orbit_credit.ledger r
     where r.event='reserve' and r.created_at > now()-interval '1 hour'
       and not exists(select 1 from orbit_credit.ledger t where t.session_id=r.session_id and t.event<>'reserve')) >=
    (select max_active from orbit_credit.settings) then
  return jsonb_build_object('error','research_capacity_reached');
 end if;
 if (select count(*) from orbit_credit.ledger
     where cadence='daily' and period=v_period and event='reserve') >=
    (select least(model_budget,search_budget) / 100 from orbit_credit.settings) then
  return jsonb_build_object('error','provider_budget');
 end if;
 insert into orbit_credit.ledger(session_id,event,owner,period,mode,cost,cadence)
 values(p_session,'reserve',p_owner,v_period,p_mode,v_policy.cost,'daily');
 return orbit_credit.summary(p_owner);
end;
$$;

create or replace function orbit_credit.finish(p_owner uuid,p_session text,p_release boolean) returns void
language plpgsql security definer set search_path='' as $$
begin
 perform pg_advisory_xact_lock(hashtextextended(p_owner::text,0));
 insert into orbit_credit.ledger(session_id,event,owner,period,mode,cost,cadence)
 select session_id,case when p_release then 'release' else 'settle' end,owner,period,mode,cost,cadence
 from orbit_credit.ledger where owner=p_owner and session_id=p_session and event='reserve'
 and created_at > now()-interval '1 hour'
 on conflict do nothing;
end;
$$;
create or replace function orbit_credit.admin_record(p_owner uuid,p_action text,p_amount integer,p_reason text) returns bigint
language plpgsql security definer set search_path='' as $$
declare v_id bigint;
begin
 perform pg_advisory_xact_lock(hashtextextended(p_owner::text,0));
 if p_action is null or p_action not in ('adjust','suspend','resume')
    or p_amount is null or (p_action='adjust' and (p_amount=0 or p_amount not between -10000 and 10000))
    or (p_action<>'adjust' and p_amount<>0) then
  raise exception 'Invalid credit administration action';
 end if;
 insert into orbit_credit.admin_audit(owner,period,action,amount,reason,cadence)
 values (p_owner,(now() at time zone 'Asia/Kolkata')::date,p_action,p_amount,btrim(p_reason),'daily')
 returning id into v_id;
 return v_id;
end;
$$;

-- A new launcher must not accidentally continue charging the legacy policy.
create function orbit_credit.reserve_daily(p_owner uuid,p_session text,p_mode text) returns jsonb
language sql set search_path='' as $$
 select orbit_credit.reserve(p_owner,p_session,p_mode);
$$;
revoke all on function orbit_credit.reserve_daily(uuid,text,text) from public, anon, authenticated;
grant execute on function orbit_credit.reserve_daily(uuid,text,text) to orbit_credit_runtime;
commit;
