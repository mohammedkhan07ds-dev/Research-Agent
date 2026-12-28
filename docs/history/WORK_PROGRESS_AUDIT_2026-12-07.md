# TZ Orbit work progress audit

Date: 7 December 2026 (Asia/Calcutta)

## Current position

The main application is implemented and has documented local research demonstrations. Work is at release preparation and live acceptance. Production readiness is **not established**. There is no reliable completion percentage because the remaining account/dashboard/library/admin scope has not been fully itemized or accepted.

This audit combines current source/configuration inspection, earlier recorded results, and fresh offline checks. Earlier live and browser results below were not repeated today.

## Work completed or present

| Area | Progress and evidence | Remaining verification |
| --- | --- | --- |
| Orbit workspace | Active frontend under `frontend/orbit/`; backend under `backend/server/`; canonical Orbit routes with documented compatibility aliases. | Repeat hosted browser acceptance after deployment. |
| Research workflows | Quick, Deep, Professional and Multi-Agent implemented. Prior status records successful live guest runs in all four modes, report reopening and exports. | Hosted performance and authenticated account persistence. Provider failures can still produce partial reports. |
| Research recovery | Buffered synthesis/retries, stage diagnostics and partial checkpoints documented. Current private persistence saves report text through the user's JWT before uploading export artifacts. | Verify failure/cancel/reconnect/restart recovery with an existing signed-in account. |
| Guest workspace | Signed temporary sessions, isolated reports/uploads, 24-hour expiry and explicit account-copy workflow implemented. Guests are opt-in in auth configuration; the Render Blueprint enables them. | Hosted expiry, restart behavior and cross-session denial checks. |
| Accounts and private data | Auth/profile/preferences/archive code, SQL migrations and private Storage policies are present. Current code uses user tokens for report persistence. | Real email/Google login, recovery, refresh/logout, applied schema and two-account REST/Storage isolation. Offline mocks do not prove live RLS. |
| Lens, Assistant and exports | Source review, saved-report Assistant and MD/PDF/DOCX features documented. Earlier status records a live guest Assistant answer and valid downloads. | Hosted and signed-in end-to-end acceptance. |
| Credits and membership | Latest implementation notes say active credit accounting/pricing were removed. Historical credit migrations and notes remain. | Do not treat old daily/weekly allowances as the current product contract or apply historical SQL automatically. |
| Release configuration | Current `render.yaml` installs `requirements-production.txt`, starts `python run.py`, checks `/api/health` and disables automatic deploys. Local startup remains `python run.py --port 8002`. | Clean Linux build, actual deployment and HTTPS/WSS acceptance. |
| Branding and UI | Prior records report cinematic UI preservation and scoped account styles. | No new visual comparison was performed in this audit. |

## Fresh checks performed today

- Read workspace instructions, implementation history, testing/security/readiness/deployment documents and selected auth/guest/persistence code.
- Full offline regression attempted using the existing `.venv`, `GPTR_BLOCK_NETWORK=1` and both documented live logging test exclusions. **Blocked during collection:** `tests/test_quality_metrics.py` imports `evals.quality_eval.metrics`, but `evals` is unavailable. Output reported 1 collection error, 2 skipped and 2 deselected. No full-suite pass can be claimed today.
- Targeted offline security suite: **43 passed, 1 warning, 4.56 seconds**. These tests use mocked Supabase transport and do not establish live account/RLS/Storage success.
- `git status --short` failed because this directory is **not a Git repository**. Current branch, tracked files, differences and publication state cannot be verified here.
- No browser, live provider, live account, SQL, deployment or import action was performed. No credentials were printed. Application code, UI assets, environment settings and saved research were not changed by this audit.

## Earlier recorded evidence

The latest sections of `docs/history/IMPLEMENTATION_STATUS.md` record 1,274 offline tests passed, 17 skipped and 2 live tests deselected; local production-mode TLS/WSS checks; desktop/mobile guest checks; successful live guest research in four modes; and read-only Supabase Auth settings/JWKS responses. Those are historical results, not fresh verification of this workspace snapshot. Today's collection failure supersedes any assumption that the full suite currently passes here.

## Open issues and next work

1. Restore or resolve the missing `evals` dependency/source required by the quality-metrics test, then rerun the documented offline suite. Do not silently omit the failing test to claim a clean result.
2. Establish the clean release source and Git repository. Previous notes about a local `main` branch/untracked files cannot be confirmed in this directory.
3. Reconcile moved documentation links. Root `README.md` still points to root `TESTING.md`, `IMPLEMENTATION_STATUS.md`, `DEPLOYMENT.md`, `SUPABASE_SETUP.md` and `ORBIT_ADMIN.md`, while these files are now under `docs/`. Historical status also mentions a `Procfile` that is absent here. Relative links in moved documents need review.
4. Consolidate stale readiness notes: older entries describe direct-Uvicorn Render startup and unfinished scans, while newer records describe launcher startup and completed scans. Current Render configuration confirms launcher startup; scans were not repeated today. Preserve history but make current evidence clear.
5. Complete live Supabase acceptance with existing accounts: confirm actual applied schema/buckets, email/Google/recovery flows, private writes/exports and two-account isolation through both application and direct authenticated access. Do not reapply migrations based only on old checklists.
6. Run a bounded authenticated Quick report through persistence, reopening, downloads and observed usage; then validate other modes and guest-to-account copying.
7. Validate the clean Linux/hosted runtime: HTTPS/WSS, peak memory, long runs, worker shutdown/restart, ephemeral guest data and backup restoration. Process-local throttles/counters are not shared across instances.
8. Define and accept the remaining account/dashboard/library/admin enhancements. Earlier checked implementation phases do not prove this broader scope is complete. Saved synthesis resumption is documented as unimplemented.

## Handoff

Continue with regression collection repair and documentation reconciliation, then live account acceptance and hosted staging. Publication and production sign-off remain pending verification. Preserve `.env`, provider settings, research, uploads and exports throughout.

Primary records: [implementation history](docs/history/IMPLEMENTATION_STATUS.md), [test instructions](docs/testing/TESTING.md), [deployment guide](docs/deployment/DEPLOYMENT.md), [readiness gates](docs/deployment/PRODUCTION_READINESS.md), [Supabase setup](docs/setup/SUPABASE_SETUP.md).
