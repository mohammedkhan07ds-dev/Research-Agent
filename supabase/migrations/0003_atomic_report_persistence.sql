-- TZ Orbit 0003: one transaction for compatible reports, sources and conversations.
begin;
create function public.orbit_save_report(p_record jsonb,p_owner uuid default null) returns uuid
language plpgsql security invoker set search_path='' as $$
declare v_owner uuid; v_id uuid; v_project uuid; v_legacy text; s record;
begin
 v_owner=auth.uid();
 if current_user='service_role' then v_owner=coalesce(p_owner,v_owner);
 elsif p_owner is not null and p_owner is distinct from v_owner then raise exception 'ownership mismatch'; end if;
 if v_owner is null then raise exception 'authentication required'; end if;
 v_legacy=p_record->>'id';
 if v_legacy is null or length(v_legacy)>160 then raise exception 'invalid report id'; end if;
 v_id=md5(v_owner::text||':report:'||v_legacy)::uuid;
 v_project=md5(v_owner::text||':project:'||v_legacy)::uuid;
 insert into public.research_projects(id,owner_id,title,status) values(v_project,v_owner,left(coalesce(p_record->>'question','Research'),500),coalesce(p_record->>'status','draft'))
 on conflict(id) do update set title=excluded.title,status=excluded.status;
 insert into public.research_reports(id,owner_id,project_id,legacy_id,content,version,status,payload,original_timestamp)
 values(v_id,v_owner,v_project,v_legacy,coalesce(p_record->>'answer',''),greatest(coalesce((p_record->>'revision')::int,1),1),coalesce(p_record->>'status','draft'),p_record,
 case when (p_record->>'timestamp') ~ '^[0-9]{1,16}$' then (p_record->>'timestamp')::bigint else null end)
 on conflict(owner_id,legacy_id) do update set content=excluded.content,version=excluded.version,status=excluded.status,payload=excluded.payload,original_timestamp=excluded.original_timestamp;
 insert into public.research_conversations(owner_id,report_id,messages) values(v_owner,v_id,
 case when jsonb_typeof(p_record->'chatMessages')='array' then p_record->'chatMessages' else '[]'::jsonb end)
 on conflict(report_id) do update set messages=excluded.messages;
 if jsonb_typeof(p_record->'sources')='object' then
  for s in select key,value from jsonb_each(p_record->'sources') loop
   insert into public.research_sources(owner_id,report_id,url,title,excerpt,citation_metadata)
   values(v_owner,v_id,s.key,left(coalesce(s.value->>'title',''),1000),left(coalesce(s.value->>'content',''),10000),s.value)
   on conflict(report_id,url_hash) do update set title=excluded.title,excerpt=excluded.excerpt,citation_metadata=excluded.citation_metadata;
  end loop;
 end if;
 return v_id;
end$$;
revoke all on function public.orbit_save_report(jsonb,uuid) from public,anon;
grant execute on function public.orbit_save_report(jsonb,uuid) to authenticated,service_role;
grant all on public.profiles,public.research_projects,public.research_reports,public.research_sources,public.research_conversations,public.user_documents,public.user_preferences,public.subscriptions,public.usage_events to service_role;
commit;
