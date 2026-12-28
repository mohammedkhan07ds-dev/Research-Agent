-- TZ Orbit 0001: private academic workspaces. Apply explicitly in Supabase SQL Editor.
begin;
create table public.profiles (
 id uuid primary key references auth.users(id) on delete cascade,
 full_name text not null default '' check(length(full_name)<=120), institution text not null default '' check(length(institution)<=200),
 department text not null default '' check(length(department)<=100), subject text not null default '' check(length(subject)<=120),
 designation text not null default '' check(designation in ('','Professor','Associate Professor','Assistant Professor','Lecturer','Research Scholar','Independent Researcher','Other')),
 research_interests text not null default '' check(length(research_interests)<=2000), onboarding_complete boolean not null default false,
 created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create table public.research_projects (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users(id) on delete cascade,
 title text not null default '' check(length(title)<=500), status text not null default 'draft', metadata jsonb not null default '{}',
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(), unique(id,owner_id)
);
create table public.research_reports (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users(id) on delete cascade,
 project_id uuid, legacy_id text not null check(length(legacy_id)<=160), content text not null default '', version integer not null default 1 check(version>0),
 status text not null default 'draft', payload jsonb not null default '{}', original_timestamp bigint,
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 unique(owner_id,legacy_id), unique(id,owner_id), foreign key(project_id,owner_id) references public.research_projects(id,owner_id) on delete cascade
);
create table public.research_sources (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users(id) on delete cascade, report_id uuid not null,
 url text not null check(length(url)<=8192), url_hash text generated always as (md5(url)) stored,
 title text, excerpt text, citation_metadata jsonb not null default '{}', created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 unique(report_id,url_hash), foreign key(report_id,owner_id) references public.research_reports(id,owner_id) on delete cascade
);
create table public.research_conversations (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users(id) on delete cascade, report_id uuid not null unique,
 messages jsonb not null default '[]' check(jsonb_typeof(messages)='array'), created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 foreign key(report_id,owner_id) references public.research_reports(id,owner_id) on delete cascade
);
create table public.user_documents (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users(id) on delete cascade,
 filename text not null check(length(filename)<=160), storage_path text not null, size_bytes bigint not null check(size_bytes>0 and size_bytes<=10485760),
 mime_type text not null, sha256 text, metadata jsonb not null default '{}', created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 unique(owner_id,filename), unique(storage_path), check(split_part(storage_path,'/',1)=owner_id::text)
);
create table public.user_preferences (
 id uuid primary key references auth.users(id) on delete cascade, settings jsonb not null default '{}' check(jsonb_typeof(settings)='object'),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create table public.subscriptions (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null unique references auth.users(id) on delete cascade,
 plan text not null default 'free' check(plan in ('free','researcher','professional','institution')),
 status text not null default 'active' check(status in ('active','trialing','paused','expired','cancelled')),
 entitlements jsonb not null default '{}' check(jsonb_typeof(entitlements)='object'),
 created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create table public.usage_events (
 id uuid primary key default gen_random_uuid(), owner_id uuid not null references auth.users(id) on delete cascade, report_id uuid,
 event_key text not null check(length(event_key)<=200), event_type text not null, metrics jsonb not null default '{}' check(jsonb_typeof(metrics)='object'),
 created_at timestamptz not null default now(), unique(owner_id,event_key),
 foreign key(report_id,owner_id) references public.research_reports(id,owner_id) on delete set null (report_id)
);
create index projects_owner on public.research_projects(owner_id,created_at desc);
create index reports_owner on public.research_reports(owner_id,created_at desc);
create index sources_owner on public.research_sources(owner_id,report_id);
create index conversations_owner on public.research_conversations(owner_id,report_id);
create index documents_owner on public.user_documents(owner_id,created_at desc);
create index usage_owner on public.usage_events(owner_id,created_at desc);
create function public.orbit_touch() returns trigger language plpgsql set search_path='' as $$begin new.updated_at=now(); return new; end$$;
create function public.orbit_immutable_owner() returns trigger language plpgsql set search_path='' as $$begin
 if new.owner_id<>old.owner_id then raise exception 'ownership cannot change'; end if; return new; end$$;
do $$declare t text; begin
 foreach t in array array['profiles','research_projects','research_reports','research_sources','research_conversations','user_documents','user_preferences','subscriptions'] loop
 execute format('create trigger orbit_touch before update on public.%I for each row execute function public.orbit_touch()',t);
 end loop;
 foreach t in array array['research_projects','research_reports','research_sources','research_conversations','user_documents','subscriptions','usage_events'] loop
 execute format('create trigger orbit_owner before update on public.%I for each row execute function public.orbit_immutable_owner()',t);
 end loop;
 foreach t in array array['profiles','user_preferences'] loop
 execute format('alter table public.%I enable row level security',t);
 execute format('create policy own_read on public.%I for select to authenticated using (id=(select auth.uid()))',t);
 execute format('create policy own_insert on public.%I for insert to authenticated with check (id=(select auth.uid()))',t);
 execute format('create policy own_update on public.%I for update to authenticated using (id=(select auth.uid())) with check (id=(select auth.uid()))',t);
 execute format('grant select,insert,update on public.%I to authenticated',t);
 end loop;
 foreach t in array array['research_projects','research_reports','research_sources','research_conversations','user_documents'] loop
 execute format('alter table public.%I enable row level security',t);
 execute format('create policy own_read on public.%I for select to authenticated using (owner_id=(select auth.uid()))',t);
 execute format('create policy own_insert on public.%I for insert to authenticated with check (owner_id=(select auth.uid()))',t);
 execute format('create policy own_update on public.%I for update to authenticated using (owner_id=(select auth.uid())) with check (owner_id=(select auth.uid()))',t);
 execute format('create policy own_delete on public.%I for delete to authenticated using (owner_id=(select auth.uid()))',t);
 execute format('grant select,insert,update,delete on public.%I to authenticated',t);
 end loop;
 foreach t in array array['subscriptions','usage_events'] loop
 execute format('alter table public.%I enable row level security',t);
 execute format('revoke all on public.%I from anon,authenticated',t);
 execute format('grant select on public.%I to authenticated',t);
 execute format('create policy own_read on public.%I for select to authenticated using (owner_id=(select auth.uid()))',t);
 end loop;
end$$;
create function public.orbit_new_account() returns trigger language plpgsql security definer set search_path='' as $$begin
 insert into public.profiles(id,full_name) values(new.id,left(coalesce(new.raw_user_meta_data->>'full_name',''),120));
 insert into public.user_preferences(id) values(new.id);
 insert into public.subscriptions(owner_id) values(new.id);
 return new;
end$$;
revoke all on function public.orbit_new_account() from public,anon,authenticated;
create trigger orbit_new_account after insert on auth.users for each row execute function public.orbit_new_account();
-- Existing Auth users receive only their own empty profile. No legacy archive is assigned.
insert into public.profiles(id) select id from auth.users on conflict do nothing;
insert into public.user_preferences(id) select id from auth.users on conflict do nothing;
insert into public.subscriptions(owner_id) select id from auth.users on conflict do nothing;
commit;
