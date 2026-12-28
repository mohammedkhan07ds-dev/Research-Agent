-- TZ Orbit 0004: owner-only aggregates; no user-writable billing records.
begin;
create function public.orbit_usage_summary() returns jsonb language sql stable security invoker set search_path='' as $$
 select jsonb_build_object(
  'research_sessions',count(*) filter(where event_type='research_started'),
  'successful_reports',count(*) filter(where event_type='research_finished' and metrics->>'status'='complete'),
  'failed_sessions',count(*) filter(where event_type='research_finished' and metrics->>'status' in ('failed','partial','cancelled')),
  'input_tokens_observed',sum(case when jsonb_typeof(metrics->'input_tokens')='number' then (metrics->>'input_tokens')::numeric end),
  'output_tokens_observed',sum(case when jsonb_typeof(metrics->'output_tokens')='number' then (metrics->>'output_tokens')::numeric end),
  'search_requests_observed',sum(case when jsonb_typeof(metrics->'search_requests_observed')='number' then (metrics->>'search_requests_observed')::numeric end)
 ) from public.usage_events where owner_id=(select auth.uid());
$$;
revoke all on function public.orbit_usage_summary() from public,anon;
grant execute on function public.orbit_usage_summary() to authenticated;
commit;
