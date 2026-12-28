# TZ Orbit database

| Table | Relationship | Access |
|---|---|---|
| profiles | id → auth.users; academic details | own read/insert/update |
| research_projects | UUID, owner → auth.users | own CRUD |
| research_reports | project + owner composite FK; unique owner + legacy_id; canonical payload/version | own CRUD |
| research_sources | report + owner composite FK; URL identity/evidence | own CRUD |
| research_conversations | one owned report; messages | own CRUD |
| user_documents | owner, private path, size, checksum | own CRUD |
| user_preferences | id → auth.users; validated settings | own read/insert/update |
| subscriptions | one owner; plan/status/entitlements | own read, server-only writes |
| usage_events | owner, optional owned report; unique event_key | own read, server-only writes |

All nine tables have RLS. Policies compare ownership to auth.uid(); immutable owner triggers and composite foreign keys prevent cross-account reassignment/references. Authenticated users cannot promote plans or manufacture usage. New-user triggers create empty profile/preferences/free-plan rows, never legacy research.

0001 defines tables, indexes, triggers and owner policies. 0002 defines private buckets and owner-prefix Storage policies. 0003 adds SECURITY INVOKER `orbit_save_report`: project/report/sources/conversation updates are atomic under user RLS. Its optional explicit owner is restricted to service-role admin imports. 0004 adds owner-only observed usage aggregation. None were applied automatically.

Engine-compatible canonical payloads coexist with normalized records. Legacy IDs are scoped per owner; deterministic UUIDs retain import identity. Persistence failure never silently falls back to a shared archive. Artifact paths become `<user-uuid>/reports/<report-hash>/...`; cloud documents are checksummed into private per-job snapshots. Back up database and Storage independently of local caches.

Plan labels are free/researcher/professional/institution foundations without published prices, payments or invented allowances. Nonactive plans are blocked; explicit administrator allowed_modes can restrict research. Usage keys are idempotent. Observed model calls, SDK token counts and Tavily search HTTP requests are recorded when available; unknown quantities/costs remain null. This is operational telemetry, not billing-grade accounting. Crash reconciliation and complete auxiliary-provider metering remain future work.
