# Final local release preparation ? 10 December 2026

## Verdict

**Not signed off for public production.** A source-only staging candidate is
prepared. Local implementation and verification are complete for this pass;
real Supabase acceptance, hosted runtime/recovery and citation-quality review
remain release gates. No GitHub repository, push or Render deployment was made.

## Repairs and findings

- Restored the missing upstream evaluation modules at documented commit
  5734057442a625145bebec50e0314126e57c544d, fixing test collection without
  suppressing the test. Restored the missing upstream Apache LICENSE.
- PDF title metadata used ReportLab's `untitled` placeholder instead of the
  filename. Placeholder titles now fall back correctly. Remote PDF downloads
  retain TLS verification, stop at 20 MiB and clean partial files on failure.
- Provider events redacted API keys but could expose service-role/signing or
  database credentials embedded in strings. Recursive redaction now covers them.
- Web reports with no collected sources could be marked complete. They now
  retain the synthesis as partial with `empty_source_results`. Existing ownership
  test fixtures now supply explicit source evidence for successful web reports.
- The Deep report's live Assistant HTTP 502 was traced to ClientOSError, a network
  connection reset. Transient connection errors are classified consistently and
  Assistant retries once within its existing total 120-second deadline, only
  before text is delivered. Streamed text is never replayed. Raw Assistant output
  and exception bodies are no longer logged at those generation call sites.
  Offline tests verify recovery and no replay; the exact Deep request was not
  repeated with the repaired handler.
- Previous historical partial runs were recorded as Gemini HTTP 503 during
  synthesis/section work. Existing buffered synthesis, bounded retry, stage
  errors and partial checkpoints remain. No current provider authentication
  failure was reproduced. Missing old traces cannot be reconstructed.
- Candidate dependency scanning found advisories in MCP 1.10.1 and Pillow 12.2.0.
  The final production constraints use MCP 1.30.0 and Pillow 13.0.0; final audit
  reports no known advisories across the 110 pinned packages. Advisory results
  are time-dependent, not a security certification.
- Fixed moved Markdown links, stale port documentation and misleading inherited
  security guidance. The active environment example documents the Orbit profile,
  optional Groq and conservative preview safeguards without credit requirements.
- CI now targets deployed Python 3.12 and installs the Orbit provider dependencies.
  Existing offline network guard and live-test exclusions remain. GitHub CI was
  not run because this directory has no discoverable repository/remote.
- Launcher diagnostics check additional actual assets, vendored scripts, Python
  version and binding. Startup remains `python run.py`, local default port 8002,
  production `0.0.0.0:$PORT`, explicit --port precedence.

Professional/Multi-Agent evidence propagation was also repaired: Professional
now retains child source records and sends them before section writing;
Multi-Agent explicitly emits actual collected sources before synthesis because
its workflow otherwise returns only text. Regression tests verify retention
across synthesis failure. No generated citation URL is promoted into evidence.
A conservative-budget Professional retest completed with 4,219 words, 33 sources
and 14 model/13 search requests in 102.3 seconds; Assistant, reopening, exports
and guest isolation passed. It still flagged 27 uncollected links, so the metadata
repair does not establish semantic citation quality. The subsequent Multi-Agent
retest completed with 4,680 words, 46 reported sources, 16 model/17 search requests
in 163.6 seconds; reopening, Assistant, all three exports and guest isolation
passed. It had one flagged uncollected link. These are new model generations,
not a controlled measurement of how much the propagation repair changed quality.

Read-only probes of the existing Supabase project's Auth settings and JWKS both
returned 200; email and Google were enabled and one signing key was available.
No account was authenticated or created and no data/SQL was changed. The user
confirmed no staging deployment exists; local work proceeded independently.

## Existing guest/security behavior verified

Guest homepage, all four research modes, owned report reopening and downloads
work locally. Accounts remain optional; private account/legacy output APIs remain
protected. Guest sessions use signed expiring cookies, isolated directories and
ownership checks. Existing upload/body limits, URL/redirect guards, CSRF, exact
WebSocket origin checks, rate limits, duplicate prevention and process-wide
capacity remain covered by offline security/integration tests. Credits are absent
from active backend/frontend requirements; historical migrations are preserved.
Ordinary private data still uses verified user JWTs and RLS. No global auth bypass,
public bucket or browser service key was introduced. DNS validation still has the
documented DNS-rebinding TOCTOU limitation; it is not a network sandbox.

No frontend product files or frozen styles were changed. Browser harness repairs
handle production CSP polling, renamed asset paths, current menu wording and an
explicit pre-change UI checkpoint. No redesign or feature expansion was made.
Compatibility aliases, report IDs, preference keys and upstream package names
remain; historical Nexus identifiers were retained where clients/styles use them.
No unproven-unused integrations, historical migrations or saved research were
removed. No files were deleted.

## Automated and browser evidence

- Existing .venv, GPTR_BLOCK_NETWORK=1, documented two live logging exclusions:
  **1,286 passed, 17 skipped, 2 deselected, 7 warnings; 43.26 seconds**.
- Launcher diagnostics and pip check passed. The working environment was updated
  to MCP 1.30.0/Pillow 13.0.0 and the final tests ran afterward.
- Fresh isolated production-only Windows environment installed the constrained
  requirements, passed pip check and app/agent/document imports. Linux CPython
  3.12 wheels resolved for the candidate; patched MCP/Pillow wheels downloaded
  for modern manylinux. This is not an actual Linux runtime acceptance test.
  Docker is unavailable; WSL reports that Linux is not installed.
- Edge academic harness: 15 groups. Mission harness: 10 groups, no page errors.
  Auth/preservation harness: 4 groups, six auth pages in two themes at three
  widths, mocked login/recovery/profile/usage, no page errors. Both frozen
  stylesheets are byte-identical to the pre-work checkpoint and geometry matches
  that checkpoint within 1 px. An older pre-guest checkpoint produced vertical
  differences; those are retained in earlier evidence, not hidden as a pass.
- Actual backend upload checks: temporary text upload/owner retrieval 200,
  another guest 404 and executable upload 400. Actual WebSocket capacity/cancel
  checks returned `research_capacity_reached`, saved `cancelled` and rejected
  replay with `duplicate_research`. No second provider job was admitted.
- Final local production process started through run.py on PORT=18086. A
  separately generated isolated TLS proxy at 18087 verified HTTPS homepage and
  health 200, secure HttpOnly __Host- guest cookies, successful WSS, foreign
  Origin 403, anonymous account 401 and /outputs 401. This is local proxy evidence,
  not Render ingress acceptance. QA processes were stopped after checks.

## Actual live provider/research evidence

Gemini `gemini-3.5-flash-lite` generation and Tavily minimal search returned HTTP
200. Fast/smart/strategic use Gemini. Groq has a configured key but no selected
fallback model, so it was not called or enabled. Keyword filtering requires no
OpenAI key or embedding service. Lens reads saved sources; it adds no LLM provider.

| Mode | Words | Sources | Duration | Runtime status |
| --- | ---: | ---: | ---: | --- |
| Quick, initial | 763 | 3 | 25.9 s | complete |
| Deep | 1,770 | 56 | 223.7 s | complete |
| Professional | 3,210 | 32 | 106.5 s | complete |
| Multi-Agent | 4,954 | 43 | 133.0 s | complete |
| Quick, patched dependencies over HTTPS/WSS | 645 | 3 | 19.7 s | complete |
| Professional, evidence repair and conservative budgets | 4,219 | 33 | 102.3 s | complete |
| Multi-Agent, evidence repair and conservative budgets | 4,680 | 46 | 163.6 s | complete |

Every row reopened and returned PDF/Word/Markdown HTTP 200 with valid basic file
signatures; a second guest received 404 for its report. Assistant returned a
nonempty HTTP 200 for all except the Deep request, which returned the connection
reset 502 described above. The four-mode runs preceded final dependency/Assistant
patches; final Quick and the final offline suite verify the updated dependency
candidate. No signed-in cloud research was performed.

Source counts are collected URLs, not independently verified claims. Structural
checks found 28 flagged uncollected links in Professional and 24 in Multi-Agent;
the existing sanitizer replaced their clickable destinations with unverified
markers. Quick/Deep had zero flagged links. Domain-level reference/body overlap
was 1.0 Quick, .789 Deep, .545 Professional and 1.0 Multi-Agent; this heuristic is
not semantic citation faithfulness. Complete runtime status does not mean the
citation-quality gate passed. Review evidence propagation and generated citations
before public sign-off; never fabricate or silently promote those links.

## Resource and recovery limits

Final Quick sampling observed 310.7 MiB summed Windows server/descendant RSS.
The Professional/Multi-Agent retest window sampled 443.5 MiB at its maximum;
monitoring began after Professional started, so this is not a guaranteed full-run
peak. Both used one active operation; long-mode calls stayed below the 65 model /
70 search budgets. The 443.5 MiB sample leaves little margin against 512 MB and
must not be used to certify Render Free operation. For both measurements,
shared pages may be counted twice and startup/early samples can be missed.
These are not Linux/container sizing measurements. Render Free
currently documents 512 MB and 0.1 CPU, sleeping and ephemeral local storage.
Professional/Multi-Agent reliability within that host remains unverified. Keep
one server process/active operation and provider hard quotas. Counters reset on
restart; do not scale to multiple instances without shared enforcement.
Idle QA processes were terminated after testing; graceful shutdown during a job,
actual host restart recovery, backup restoration and guest expiry on Render were
not live accepted. Signed-in archives must remain in Supabase; guest data is temporary.

## Remaining gates and manual actions

1. Create/review the fresh private TZ-Orbit repository from the filtered source
   archive; review staged contents and configure an Orbit security contact.
2. Configure Render manually using the included Blueprint, secrets and exact
   HTTPS origin; no paid infrastructure or automatic deployment is enabled.
3. With existing accounts, verify actual schema/RPCs, private buckets, email,
   Google, recovery, refresh/logout, profile/preferences, cloud persistence and
   two-account application/direct REST/Storage isolation. Passwords/tokens must
   never be sent in chat. Do not automatically reapply SQL or import archives.
4. Complete authenticated research, reopen/export/cancel/reconnect and explicit
   guest copying. Apply only reviewed missing active migrations; preserve 0005/0007.
5. Validate hosted Linux build, ingress WSS, long-mode memory/CPU, interrupted
   jobs, restart behavior, quotas and backup restoration. Review source/citation
   quality and retest the Deep Assistant connection-reset path.

Exact private GitHub commands, Render settings, Supabase redirects, smoke tests
and rollback are in [DEPLOYMENT.md](DEPLOYMENT.md). Environment names are in
[ENVIRONMENT.md](ENVIRONMENT.md). Local raw test evidence is under ignored
`test-results/readiness/`, `test-results/orbit-workspace/`, `test-results/orbit/`,
`test-results/cinematic/` and `test-results/refinement/`. Source recovery checkpoint:
`.migration/readiness-20261210-171913/source.zip`. No credentials are included in
this report. .env, provider settings and saved user data were preserved.

## Final source structure

```text
run.py / main.py             launcher and ASGI entry
frontend/orbit/              frozen Orbit UI; vendor/static assets retained
backend/server/             API, Auth, guests, workspace, isolated workers
backend/chat/               report-only Assistant
gpt_researcher/              compatible upstream engine
multi_agents/               orchestrated research
supabase/migrations/        active and preserved historical migrations
evals/quality_eval/          restored offline evaluation source
scripts/                    browser/live QA and source release guard
tests/                      offline regression and security contracts
docs/{deployment,setup,security,architecture,history,testing}/
requirements-production*.txt production manifest and constraints
LICENSE / SECURITY.md        attribution and Orbit security boundary
```

## File inventory for this pass

### Added

- `LICENSE`
- `docs/deployment/ENVIRONMENT.md`
- `docs/deployment/FINAL_IMPLEMENTATION_REPORT.md`
- `evals/README.md`
- `evals/__init__.py`
- `evals/quality_eval/__init__.py`
- `evals/quality_eval/base.py`
- `evals/quality_eval/metrics.py`
- `evals/quality_eval/suite.py`
- `requirements-production-lock.txt`
- `scripts/prepare_orbit_release.py`
- `tests/test_orbit_redaction.py`
- `tests/test_multi_agents_evidence.py`

### Modified

- `docs/architecture/ASSISTANT_PROMPTS.md`

- `backend/report_type/detailed_report/detailed_report.py`
- `multi_agents/agents/researcher.py`
- `tests/test_detailed_report_draft_section_titles.py`

- `.dockerignore`
- `.env.example`
- `.github/workflows/tests.yml`
- `.gitignore`
- `AGENTS.md`
- `README.md`
- `SECURITY.md`
- `backend/chat/chat.py`
- `backend/server/orbit.py`
- `backend/server/orbit_auth.py`
- `backend/server/provider_failure.py`
- `docs/architecture/ARCHITECTURE.md`
- `docs/deployment/DEPLOYMENT.md`
- `docs/deployment/PRODUCTION_READINESS.md`
- `docs/history/IMPLEMENTATION_STATUS.md`
- `docs/history/README.md`
- `docs/history/TZ_ORBIT_IMPLEMENTATION_REPORT.md`
- `docs/setup/ORBIT_ADMIN.md`
- `docs/setup/SUPABASE_SETUP.md`
- `docs/testing/TESTING.md`
- `gpt_researcher/scraper/pdf/pdf.py`
- `requirements-orbit.txt`
- `requirements-production.txt`
- `run.py`
- `scripts/orbit_browser_check.py`
- `scripts/orbit_live_check.py`
- `scripts/orbit_mission_browser_check.py`
- `tests/test_orbit_integration.py`
- `tests/test_orbit_security.py`
- `tests/test_pdf_scraper_tempfile_cleanup.py`

### Removed

None.

