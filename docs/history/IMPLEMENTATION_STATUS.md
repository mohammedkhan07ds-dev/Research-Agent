# TZ Orbit implementation status

## Local diagnosis and sign-in repair — 12 December 2026

- Started Orbit on `http://127.0.0.1:8002`. Health and guest homepage returned
  200. The private account and direct output routes returned 401 for a guest.
- Sign-in cannot reach the configured Supabase project. Windows DNS failed
  with 11001 and both public DNS checks returned NXDOMAIN. Gemini and Tavily
  resolved and negotiated TLS. The Supabase project status remains unknown.
  The existing project must be verified or resumed in its dashboard before
  live sign-in and private archive checks.
- Launcher diagnostics now check Supabase DNS. Email sign-in reports the DNS
  failure without exposing resolver details. Google sign-in checks Supabase
  before redirecting, so it can display the same error on the sign-in page.
  Live local HTTP and Edge checks confirmed the behavior.
- One new live guest Quick run completed with 853 words and 3 sources.
  Reopening and Assistant returned 200, PDF/Word/Markdown signatures passed,
  and a separate guest received 404 for the report. This run used isolated
  local storage. Older live results cover the other research modes.
- Final offline regression passed 1,287 tests, with 17 skipped and 2 documented
  live tests deselected. The local production-mode probe confirmed
  `0.0.0.0:$PORT`, HTTPS guest access, secure cookies, WSS and rejection of a
  foreign origin. Linux Python 3.12 resolved 109 packages and the wheel built.
- The release packager now excludes nested private configuration and backups.
  It archives the same bytes it scans and verifies ZIP integrity before
  replacing the candidate. A fixture confirmed that a flagged file blocks
  packaging and leaves the previous candidate intact.

Hosted Render acceptance and live Supabase sign-in and two-account isolation
remain external verification steps.

## GitHub push preparation, 12 December 2026

- User explicitly requested GitHub publication. Revalidated the 557-file source
  archive, SHA256 manifest, credentials exclusions and absence of Git history.
  Current approved source matched the previously reviewed release before this
  status-only update. No application or provider configuration changed.
- Prepared a separate clean main-branch checkout under the user's releases
  directory, with no inherited remotes or commits. Original Git metadata and
  private working data remain untouched.
- GitHub CLI has no authenticated account. Browser authorization was started;
  account verification and the private repository destination are required
  before creating a commit/remote and pushing. No secrets are recorded here.
- No repository was created on GitHub, no push/deployment/SQL/account/import or
  provider research request was performed. Existing production acceptance gates
  remain unchanged. This is a publication preparation result, not a fresh test run.

## Final inherited-file cleanup, 10 December 2026

- Actual input: 574 files, 3,941,398-byte ZIP. Removed 21 proven obsolete,
  unreferenced or duplicate files; moved the changelog to docs/CHANGELOG.md and
  added file/license inventories, attribution and a cleanup report. Final source
  candidates: 557. Recovery ZIP is in .migration/final-cleanup/.
- No runtime/backend/engine/active Orbit UI/evaluation or test source changed.
  All 233 test/support/fixture files retained; optional AG2 remains because the
  backend explicitly imports its fallback. No production dependency pins changed.
- Fresh final offline suite: **1,286 passed, 17 skipped, 2 deselected, 7 warnings
  in 51.55 seconds**. No reduction from baseline. Serial browser groups 15/10/4
  passed. Guest startup, authorization denials and 24 required assets passed.
- Isolated production-only Windows installation/imports and pip check passed.
  Refreshed advisory scan: 110 packages, zero known advisories. Required licenses
  preserved byte for byte. Release scan/manifest/checksum regenerated.
- [Cleanup report](../deployment/REPOSITORY_CLEANUP_REPORT.md) and per-file inventory
  distinguish manual GitHub upload readiness from the unchanged live production
  acceptance gates. No live providers/accounts/SQL/import/Git push/deployment used.

## Final source independence audit, 10 December 2026

- Audited and regenerated the actual release ZIP. Removed legacy frontend
  product/social branding, obsolete frontend setup/demo documentation, inherited
  Code of Conduct contact and unused Docker/Next.js maintenance configuration.
  Product metadata now also credits TZ Orbit contributors.
- No Git history/remotes/submodules, CODEOWNERS, funding/promotional links or
  publishing workflows in the archive. Test-only CI retained. README contains
  no obsolete badges, donations or contributor roll.
- Root/vendor licenses and copyrights preserved; backend, research-engine,
  multi-agent and active Orbit UI bytes unchanged. Engine attribution and
  compatibility identifiers intentionally retained.
- Targeted offline security/discovery tests: **46 passed, 1 warning, 10.05 s**.
  Release credential scan and ZIP/manifest/independence checks passed.
- [Audit report](../deployment/REPOSITORY_INDEPENDENCE_AUDIT.md). This is source
  independence verification, not closure of production acceptance gates. No Git
  initialization, push, deployment, account, SQL or provider actions performed.

## Final release preparation, 10 December 2026

Current evidence supersedes the earlier same-day audit below. See
[final implementation report](../deployment/FINAL_IMPLEMENTATION_REPORT.md) and
[current readiness gates](../deployment/PRODUCTION_READINESS.md).

- Restored missing evaluation source and LICENSE; repaired PDF placeholder title,
  TLS verification/download cleanup, credential redaction, empty-source status,
  Assistant connection-reset retry and release documentation/CI.
- Final offline suite: **1,286 passed, 17 skipped, 2 deselected, 7 warnings in
  43.26 seconds**, network guard enabled. Clean production-only Windows install,
  locked dependencies/imports and pip check passed. Patched MCP/Pillow audit:
  no known advisories in 110 pinned packages. Actual Linux runtime unverified.
- Live guest Quick/Deep/Professional/Multi-Agent completed with reopening,
  second-guest denial and valid PDF/Word/Markdown downloads. Final patched-dependency
  Quick through local production HTTPS/WSS also passed. Deep Assistant returned a
  ClientOSError connection reset; bounded pre-output retry is now tested offline.
- Academic/mission/auth-preservation browser groups passed 15/10/4. Frozen styles
  and geometry match the checkpoint taken before this pass. Older pre-guest
  geometry differs and remains documented.
- Citation acceptance remains open: Professional and Multi-Agent outputs had
  28/24 links absent from collected sources, flagged/neutralized by the sanitizer.
  Runtime completion is not semantic citation-quality acceptance.
- Source-only release archive/manifest/secret scan prepared; Git state unavailable.
  No accounts, SQL, imports, publication or deployment. Existing environment and
  user data were preserved; only isolated quota-consuming QA/provider probes ran.
- Follow-up local work after the user confirmed staging is not yet deployed:
  read-only existing-project Auth settings/JWKS returned 200, email/Google enabled;
  no accounts or data changed. Fixed Professional child-source retention and
  explicit Multi-Agent evidence events before synthesis. Final offline rerun:
  **1,286 passed, 17 skipped, 2 deselected, 7 warnings in 43.26 seconds**.
  Conservative-budget Professional retest: 4,219 words, 33 sources, 102.3 seconds,
  14 model/13 search requests; reopen/exports/isolation/Assistant passed. Citation
  sanitizer still flagged 27 links; metadata propagation is not semantic proof.
- Multi-Agent evidence-repair retest under the same conservative budgets:
  4,680 words, 46 reported sources, 163.6 seconds, 16 model/17 search requests;
  reopen/exports/isolation/Assistant passed, one uncollected link flagged.
  Sampled summed Windows server/worker RSS peaked at 443.5 MiB during the
  long-mode retest window; Linux/Render resource acceptance remains unverified.
  Actual guest upload isolation, unsupported-file denial, global capacity,
  cancellation and duplicate-request denial also passed.
- Public production sign-off remains blocked on actual Supabase/two-account
  acceptance, authenticated persistence, hosted Linux/resource/recovery tests,
  citation quality and live verification of the Assistant reset repair.

## Deployment readiness audit, 10 December 2026

Production readiness is **not established**. This audit does not authorize or
perform publication or deployment.

- Fresh launcher diagnostics using the existing `.venv` and
  `run.py --port 8002 --diagnose` passed. Frontend assets, backend imports and
  credential configuration were present; live sessions, audit writes, database
  schema/RLS, private Storage and persistence remain unverified.
- `pip check` passed with no broken requirements.
- Full offline regression used `GPTR_BLOCK_NETWORK=1` and both documented live
  logging exclusions. It stopped during collection because
  `tests/test_quality_metrics.py` cannot import `evals.quality_eval.metrics`
  (`ModuleNotFoundError: No module named 'evals'`). Result: one collection
  error, two skipped and two deselected; no full-suite pass.
- Targeted offline security regression: **43 passed, 1 warning, 4.76 seconds**.
  Mocked Supabase transport does not prove live Auth, RLS or Storage isolation.
- Current `render.yaml` installs `requirements-production.txt`, starts
  `python run.py`, checks `/api/health` and disables automatic deployment.
  This directory is not a discoverable Git repository, so release tracking and
  publication state cannot be verified here.
- Before production sign-off: repair regression collection; establish a clean,
  reviewed release source; verify live schema/private buckets, real account
  flows and two-account isolation; complete authenticated research through
  persistence/reopening/exports; validate hosted Linux, HTTPS/WSS, memory,
  shutdown/restart behavior and backup restoration. Historical successful
  provider/browser/scanner checks were not repeated in this audit.
- No application/UI code, `.env`, provider settings, saved research, uploads or
  exports were changed. No SQL, accounts, imports, provider requests or
  deployments were performed.

## Progress audit, 7 December 2026

- Current audit: [work progress audit](../../WORK_PROGRESS_AUDIT_2026-12-07.md).
- Fresh full offline regression used the existing `.venv`, network guard and
  both documented live logging exclusions. Collection stopped because
  `tests/test_quality_metrics.py` cannot import `evals.quality_eval.metrics`
  (`ModuleNotFoundError: No module named 'evals'`). No full-suite pass today.
- Fresh targeted security regression: **43 passed, 1 warning, 4.56 seconds**.
  Mocked transport does not verify live Supabase Auth, RLS or Storage.
- This directory has no discoverable Git repository; branch/tracking/release
  publication state cannot be confirmed. Root README links to moved documents
  need reconciliation. Current Render configuration starts `python run.py`,
  installs `requirements-production.txt` and checks `/api/health`.
- Live account/two-account isolation, authenticated research persistence and
  hosted Linux/Render acceptance remain external gates. Historical successful
  guest/provider/browser checks below were not repeated today. No SQL, account,
  import, deployment, provider, environment or application-code changes made.

## Independent release preparation

- Updated the root README, operator guide, architecture and release metadata.
  Moved prior implementation notes to `docs/history/`. Active routes and assets
  use Orbit names. Existing browser preference keys, report IDs, HTTP aliases
  and `backend/server/nexus.py` retain compatibility for earlier users.
- Retained the upstream Apache License and third-party notices. The built wheel
  retained both the `gpt-researcher` distribution and `gpt_researcher` imports
  with the updated description and license file. Linux x86-64 resolved 109
  production packages for Python 3.12.
- The offline suite passed 1,274 tests, with 17 skipped and 2 live tests
  deselected. The local production-mode HTTPS test verified `0.0.0.0:$PORT`,
  secure guest cookies, WSS, protected routes, and canonical and legacy asset
  URLs. Guest research and authenticated report isolation were tested locally
  with fixtures. Real Supabase account acceptance and hosted Render tests
  still require the deployed service and existing test accounts.
- Gitleaks found an old SSH private key file and credential-shaped strings in
  commits inherited from upstream. The current benchmark inputs redact the
  flagged strings. Generated benchmark logs were relocated under ignored
  `test-results/`. The reviewed source archive excludes inherited Git history,
  ignored local configuration, and private working files. The Terraform
  access-point identifier is a resource ID.
- GitHub publication and Render deployment are manual. Follow [the release
  guide](../deployment/DEPLOYMENT.md) from a clean directory containing the reviewed files.

## Render Free preview and optional sign-in

- The workspace opens to a signed temporary guest session when guests are
  enabled. Each session has its own reports, uploads, isolated worker
  directory, and authenticated-by-cookie downloads. Workspaces expire after
  24 hours and can be lost sooner when an ephemeral host restarts. Verified
  users can explicitly copy report content into their Supabase archive via
  their JWT. Legacy routes and account data retain the existing auth boundary.
- The Blueprint selects Free, binds the single launcher process to Render's
  port, and uses the assigned HTTPS origin. The production install omits
  unused local document, browser and PDF dependencies. The wheel-only
  resolver found 109 compatible dependency pins for Linux x86-64 and Python
  3.12. The advisory scan found no known vulnerabilities in that resolution.
  A clean production-only Windows install passed backend/agent imports and
  Markdown, DOCX, table and PDF extraction. The Linux runtime and Render
  memory ceiling need hosted verification.
- A local production-mode test through a TLS reverse proxy confirmed
  0.0.0.0 binding from PORT, health and guest homepage HTTP 200, secure
  cookie flags, successful WSS upgrade, and HTTP 403 on a foreign origin.
  Edge at 1440 and 390 pixels passed the guest shell, four research dropdowns,
  partial completion controls and a fixture download. The final offline
  suite passed 1,274 tests, skipped 17, and deselected 2 live logging tests.
- Read-only Supabase Auth Settings and JWKS both returned 200. Email and
  Google were enabled. Live sign-in, mail links, two-account isolation and
  authenticated report writes are pending acceptance with existing accounts.
- Initial live Quick retrieved 5 sources and saved a 234-word partial after
  Gemini returned HTTP 503 while writing. The report reopened and both PDF
  and Word downloads passed. Quick now buffers final synthesis and can retry
  before publishing text. The live retest completed with 5 sources and 786
  words in 67.2 seconds and passed reopening, PDF, and Word downloads.
  Guest Orbit Assistant returned HTTP 200 with a nonempty live answer about
  the saved Quick report.
  Live Deep completed with 44 sources and 1,634 words.
  Professional completed with 38 sources and 4,541 words. Multi-Agent
  completed with 47 sources and 4,749 words in 320.9 seconds. All three
  reopened in the original guest session and returned 404 in a second
  guest session. Multi-Agent PDF and Word downloads returned 200 with valid
  file signatures. The prior historical Multi-Agent request trace was unavailable.
  The Windows process tree peaked at about 374 MiB during Professional.
  Render Free CPU limits and Linux memory behavior need a hosted measurement.

Changed files for this phase:

- Guest access, workspaces and workers: `backend/server/{app,orbit,orbit_auth,orbit_guest,orbit_workspace,orbit_runner,orbit_worker,provider_failure}.py`.
- Research and documents: `backend/report_type/basic_report/basic_report.py`,
  `backend/utils.py`, `gpt_researcher/document/document.py`,
  `gpt_researcher/llm_provider/generic/base.py`, `gpt_researcher/utils/llm.py`,
  and `multi_agents/main.py`.
- Workspace UI and regression coverage: `frontend/orbit/{index.html,account.js,account.css,workspace.js}`
  and `tests/test_orbit_security.py`.
- Release setup: `run.py`, `render.yaml`, `Procfile`, `.python-version`,
  `requirements-production.txt`, `requirements-orbit.txt`, `.env.example`,
  `.gitignore`, `.dockerignore`, `README.md`, `SECURITY.md`, and `DEPLOYMENT.md`.

## Deployment readiness check, December 5, 2026

- Production release is blocked. Orbit source, including `run.py`, the
  workspace frontend, the Orbit backend router and the Supabase migrations,
  is still untracked on the local `main` branch.
- `render.yaml` and `Procfile` invoke Uvicorn directly. Render and both Docker
  recipes omit explicit installation of `requirements-orbit.txt`. Render
  checks `/` while the protected workspace redirects anonymous requests to
  sign-in. The Docker build copies the workspace and `.dockerignore` leaves
  existing `outputs/`, `data/`, `my-docs/`, `.venv/` and `logs/` in the context.
  The GitHub Docker workflow publishes on pushes to `main` and version tags.
- The Windows launcher diagnostics and `pip check` passed. A fresh loopback
  startup returned health HTTP 200 with authentication configured and local
  development disabled. The workspace redirected to sign-in with HTTP 303,
  the login page returned 200, and anonymous report and output requests both
  returned 401.
- The offline regression suite finished with **1,268 passed, 17 skipped and
  2 live logging tests deselected** in 38.67 seconds. Docker and a Linux runtime
  were unavailable locally. The dependency advisory and release secret scans
  remain open.
- Before production, validate a clean single-instance Linux build and HTTPS
  WebSocket operation in staging. Verify real Supabase sign-in and recovery,
  the live schema and private buckets, isolation between two accounts, and a
  signed-in research run through persistence, reopening, export and audit.

## Emergency demonstration repair

- Reproduced the four broken research controls in Edge. All four entered
  the same option renderer, which referenced the deleted `details` variable.
  The repair uses the option description directly and refreshes supported
  tones from the backend. Edge verified every supported option, scroll,
  Escape, focus, and the submitted Professional/hybrid/Formal/domain settings
  on the actual isolated server at desktop and mobile widths.
- Minimal live probes passed for Gemini `gemini-3.5-flash-lite` (generation
  and JSON parsed successfully) and Tavily (HTTP 200 and real search result).
  Fast, smart and strategic roles use the same configured Gemini model.
  Assistant uses the smart model. Lens reads stored sources. Groq fallback
  is unselected. Keyword-mode report writing no longer loads the upstream
  default OpenAI embedding provider.
- Reference `5f6b5319f8c94112bd8c19df69d4759f` and its original exception
  were unavailable in local records and logs. The old worker mapped broad
  authentication/access symptoms to a fabricated 401. New diagnostics
  distinguish authentication, access, missing model, quota and transient
  unavailability without passing upstream exception text to the browser.
- First live isolated pass used the actual worker and local QA archive.
  Quick completed (5 sources, 977 words, 33.8 s). Professional saved an
  honest partial (58, 3,368, 168.6 s) after a section failed. Multi-Agent
  saved a partial (19, 1,072, 45.3 s) after Gemini HTTP 503 in
  `initial_research`, reference `2324bf0b07174aecaa0614e5f8a75908`.
  Deep saved a partial (58, 33, 223.2 s) after Gemini HTTP 503 while writing,
  reference `a5d7554092e340d9b275f27084f655fa`.
- Transient streams retry once before any report text was delivered.
  Multi-Agent drafts, Professional sections and the Deep final write now
  use buffered calls, allowing bounded retry without repeating evidence
  searches or duplicating streamed text. Professional and Deep checkpoint
  available work. The compatible role-format retry no longer retries
  unrelated credential, quota or transport failures.
- Completion controls use one scoped size, radius and weight. Six Edge
  desktop/mobile state checks verified computed styles and report, download,
  Retry and New Research handlers. Reference IDs are in a collapsed
  troubleshooting disclosure.
- Artifact inspection found generated URLs absent from the gathered source
  set. Orbit now flags unmatched links before final persistence and exports.
  This verifies link provenance against stored sources, not factual support.
- The second live pass saved a full Professional report (59 sources,
  4,483 words, 147.7 s). It also saved a longer Multi-Agent partial
  (73 sources, 3,142 words, 313.7 s) after one section failed. Both report
  reads returned HTTP 200 and matched WebSocket text. Both PDF and DOCX
  downloads returned HTTP 200 with nonempty bodies.
- The Deep rerun completed (55 sources, 1,958 words, 248.8 s). Evidence
  checkpointing, buffered synthesis and the final citation check ran.
  Reopening the saved report returned HTTP 200 with matching text. PDF
  and DOCX both downloaded successfully. Counts above are from the final
  WebSocket payloads; archive source enrichment can add entries later.
- Protected isolated startup returned health 200, workspace login redirect
  303 and anonymous archive denial 401. Final offline regression:
  **1,268 passed, 17 skipped, 2 live tests deselected**.
- Live validation uses isolated loopback development with a separate local
  archive and no database or account writes. Supabase authenticated
  persistence remains a separate acceptance gate.

Files changed for this repair:

- Backend: `backend/server/orbit.py`, `orbit_runner.py`,
  `orbit_worker.py`, `provider_failure.py` and the Basic and Detailed
  report implementations under `backend/report_type/`.
- Engine: `gpt_researcher/agent.py`, `utils/llm.py`,
  `actions/report_generation.py`, `skills/context_manager.py`,
  `skills/writer.py`, and `multi_agents/agents/{researcher,editor}.py`.
- Frontend: `frontend/orbit/{workspace.js,app.js,index.html,launch.css}`.
- Regressions: `tests/test_orbit_integration.py`,
  `test_orbit_provider_retry.py`, `test_written_context_ranking.py`,
  `test_report_generation_error_handling.py` and
  `test_detailed_report_child_inputs.py`.

## Credit removal, Orbit naming and stability

- Active credit accounting and membership pricing were removed. Research
  still requires the verified private workspace, server audit logging and
  existing per-user throttling and concurrency limits. Request replays in
  the same process or against an existing report are rejected. The process
  limits are not a shared multi-instance semaphore.
- The active workspace is `frontend/orbit/`, with routes in
  `backend/server/orbit.py`. The canonical API and socket are
  `/api/orbit/` and `/ws/orbit`. Compatibility aliases preserve older clients
  and report identifiers. See docs/history/FILE_AUDIT.md for files moved and removed,
  remaining historical identifiers and the source checkpoint.
- Professional previously propagated a failing subtopic into cancellation
  of independent work. The pipeline now retains usable siblings and saves
  them before final assembly, marking the result partial when a section is
  missing. Existing Multi-Agent checkpoints and stage tracking remain.
  The historical partials cannot be conclusively attributed without traces.
- Final offline run: 1,257 passed, 17 skipped and two live tests deselected.
  Four isolated Edge cases checked computed 46px button heights and 12px
  corners, no horizontal overflow and retired credit routes. A loopback
  instance started with an empty credit DSN. All four authenticated
  WebSocket fixtures passed on the canonical route.
- No authenticated live Professional or Multi-Agent run was available.
  No database objects, migration files, credentials or saved research
  were changed for this removal. No database cleanup is required to run it.

## Multi-Agent stage tracing and membership refinement

- Live, read-only credit diagnostics passed against the configured session
  pooler. TLS is active and the configured daily allowance is 100. The probe
  did not reserve or settle credits. No migration or credential change made.
- Inspected the WebSocket entry point, worker process protocol, LangGraph
  orchestrator, editor/writer/publisher, report persistence, and existing
  account/completion UI. The prior worker failure protocol discarded the
  graph node and exception type, making the recorded generic message
  insufficient to attribute either historical partial run.
- The graph now emits actual stage transitions. The worker and parent preserve
  sanitized failing stage, category and exception type with a session ID.
  Completed sections are saved to the current report before synthesis.
  The writer retries one malformed result and filters generated reference
  entries against URLs present in its input drafts. This URL check does not
  verify whether a citation supports each claim. Section execution defaults to
  two concurrent jobs per run under the existing per-section timeout.
- Scoped UI updates in credits.js, account.js, workspace.js, app.js, index.html
  and launch.css add a clickable composer balance and selected-mode cost, an
  orbital balance display and mode cards, expandable history, and completion
  action priority and failure references.
- No authenticated browser session was accessible to the agent. A bounded
  live Multi-Agent completion, end-to-end citation correctness, authenticated
  report reopening, and live credit settlement remain acceptance gates.
  Saved sections are recoverable in Archive. Resuming a saved synthesis
  checkpoint as a new workflow is not implemented.
- Final audit for this pass: 1,259 offline tests passed, 18 skipped, and two
  live tests were deselected. Edge passed four credit/membership fixtures
  across light and dark and desktop and mobile, and six completion-state
  fixtures against an isolated Windows launcher. Tests used provider fixtures
  and consumed no live provider quota.

## Credit database and research recovery

- `.env` loads, but the configured credit hostname contains a placeholder and
  fails DNS. The live read-only probe could not reach PostgreSQL. The launcher
  now reports `credits_invalid_host`; the configured connection string remains
  untouched. Existing migrations are unchanged. See ORBIT_CREDITS.md for the
  dedicated TLS runtime connection and schema checks.
- The disposable database test also reproduced a Windows psycopg async event
  loop incompatibility. Credit transactions now run off the event loop with
  pooler-compatible transaction settings and bounded timeouts. The same test
  passed on PostgreSQL 16 after the repair, using a dedicated runtime login
  for the readiness and balance checks.
- Multi-Agent keeps successful sections when a sibling fails, marks the result
  partial, and retains synthesized text when an export renderer fails. Optional
  standby Gemini/Groq configuration is used only after a transient model error.
  The historical 195-word run could not be attributed without its trace or a
  working authenticated live run.
- Verification: 1,257 offline tests passed, 18 skipped, two live test exclusions.
  The PostgreSQL integration test passed separately. Authenticated WebSocket
  fixtures passed for all four modes. Edge confirmed that a credit 503 resolves
  to a setup message in both existing credit views. No live provider calls ran.

## Daily IST credits and stabilization

- Migration 0007 supersedes weekly and monthly launch policies with 100 shared
  credits per Asia/Kolkata day. Legacy ledger history is retained. An in-flight
  reservation settles on its admission date. Signed-in research now requires
  the configured daily credit database.
- The ledger serializes user and global admission, prevents replay and duplicate
  settlement, and enforces configurable global capacity, model/search
  allocations and optional emergency mode limits. The allocation and the
  user's credit refund are separate.
- Multi-Agent planning now rejects unusable outlines explicitly. Model-call
  exceptions used to be swallowed, allowing the planner to dereference a missing
  result. This path was reproduced with mocks. The original reported incident
  remains unconfirmed without its live trace. Worker startup failure now releases
  the credit reservation. Retry is a new operation, not agent-state resumption.
- The completion card now aligns existing action buttons, labels partial
  downloads, and hides unavailable report/export actions. The public and
  account credit copy shows the daily budget, and server time drives the IST
  countdown.
- Full offline suite: 1,250 passed, 18 skipped and two documented live test
  exclusions. A follow-up run of 87 security, integration, credit and Multi-Agent
  tests passed. The optional PostgreSQL 16 test passed on a disposable loopback
  instance and covered concurrent reservations, refund replay, IST reset
  calculation, prior-day settlement, insufficient balance, and unauthorized
  writes. Four Edge light/dark and mobile/desktop checks and a mocked IST
  countdown passed. Neither Supabase nor live research providers were tested.
- Apply only unapplied files in sequence using ORBIT_CREDITS.md. No Supabase
  migration was executed by this session.

## Weekly Explorer and academic profile update

- The latest brief's 100 credits per week is authoritative. Migration 0005
  now uses Monday 00:00 UTC boundaries. The composer and public pages show
  weekly renewal. The existing project reports only 0001ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Â¦ÃƒÂ¢Ã¢â€šÂ¬Ã…â€œ0004 applied.
- Migration 0005 includes a separate operator role for audited adjustments,
  suspension and resumption. Migration 0006 adds ORCID, biography and an
  owner-only private avatar bucket. Neither migration was applied.
- Offline suite: 1,248 passed, 17 skipped, two live test exclusions. The
  profile tests verify rejection of invalid/oversized images, owner-scoped
  upload, JPEG normalization, ORCID and legacy profile saves. A targeted
  security/credit rerun and git diff check passed.
- Edge QA: 12 public renders across three widths and two color modes, six
  login redirects, six anonymous avatar API denials and one mocked profile
  edit/upload UI check passed. An earlier harness run failed because the
  shell replaced a separator in its assertion. Updated screenshots are in
  `test-results/orbit-launch-qa/`.
- Live SQL concurrency, staging Auth/Storage, bounded provider acceptance,
  web administrator controls, automatic post-start refunds, cross-instance
  quotas, retry IDs and approved legal/support pages remain open.

## Free Explorer launch phase

The opt-in credit foundation adds migration 0005, a private Postgres ledger,
authenticated balance/history, a pre-engine reservation, and worker/assistant
guards. The workspace remains at `/`. Public pages are at `/discover` and
`/membership`. See [ORBIT_CREDITS.md](ORBIT_CREDITS.md) for installation,
charge rules, and acceptance checks. The migration has not been applied,
and this is not a live launch sign-off.

Validation: 1,246 offline tests passed, 17 skipped, and the two documented
live tests were deselected (71.58 seconds). The Windows launcher diagnostics
passed. Edge rendered both public routes in light and dark at 390, 820, and
1440 pixels with no horizontal overflow or page errors. Six signed-out
CTA login redirects and six anonymous credit API denials passed. Screenshots
are in the ignored `test-results/orbit-launch-qa/` directory. These checks
did not exercise the PostgreSQL migration or signed-in research.

## Repair session: 4 December 2026 (latest evidence)

This section supersedes older environment/readiness claims below. The broader SaaS
enhancement request is **not complete**, and the reported live research interruption
has not yet been reproduced with a verified user session.

Confirmed defects repaired:

- `backend/server/orbit_workspace.py`: artifact upload previously preceded the report
  RPC. A Storage failure could prevent new findings from being committed. Save an
  owner/JWT-scoped recovery checkpoint first, omitting local export paths; then upload
  and persist private artifact references. Upload failures still propagate. This adds
  a second RPC when export references change; it is not a transaction across Storage
  and Postgres. Export regeneration remains available from retained report text.
- `backend/server/orbit_auth.py`: REST missing-function/table errors PGRST202,
  PGRST205, 42P01 and 42883 previously became misleading resource-not-found errors.
  They now return sanitized HTTP 503 `migration_required`. Storage/private-resource
  404 behavior remains unchanged. This does not prove the live schema is missing.
- `run.py`: default port was 8001; it is now 8002. Diagnostics distinguish configured
  credentials from unverified live services and explicitly report the audit gate.
- `pyproject.toml`: corrected the unrecognized asyncio fixture-loop option.
- `tests/test_orbit_security.py`: added report recovery and schema-error regressions.

Actual validation:

- Existing `.venv` is healthy: Python 3.12.10. Sandbox access initially produced a
  misleading missing-interpreter error; approved execution outside it succeeded.
- `run.py --port 8002 --diagnose` passed without provider requests. Effective Gemini,
  Tavily, authentication and server audit credentials are present (values not printed).
  Earlier claims that the audit credential is absent are obsolete.
- Full offline suite with `GPTR_BLOCK_NETWORK=1` and the two documented live-test
  exclusions: **1,244 passed, 17 skipped, 2 deselected, 7 warnings in 30.70 seconds**.
  Security tests use mocked transport; they do not verify live RLS/Auth/Storage.
- `git diff --check` passed; existing CRLF normalization notices remain.
- No UI/styles, `.env`, saved research, uploads, exports, provider settings or applied
  migrations were changed. No live accounts, SQL, imports or provider calls performed.

Live gates and remaining scope:

- User reports migrations 0001ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€¦Ã‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡Ãƒâ€šÃ‚Â¬ÃƒÆ’Ã¢â‚¬Â¦ÃƒÂ¢Ã¢â€šÂ¬Ã…â€œ0004 are applied. Do not reapply them based on historical
  checklist text below. Verify actual tables, RPCs, RLS and buckets with authenticated
  access before recommending additional SQL. No new migration proposed this session.
- A signed-in existing application session is needed to reproduce the original
  interruption, inspect actionable backend responses and run one bounded Quick report.
  Never send passwords or tokens in chat. Two existing accounts are needed for live
  cross-user acceptance. OAuth/mail flows and private Storage remain live gates.
- Account/dashboard/library/admin enhancements in the new request remain outstanding;
  earlier checked phases describe previous scope, not completion of the new request.
- Existing single-process locks, crash reconciliation and cache retention limitations
  remain. Browser/theme checks were not rerun because no frontend assets changed.

Start and verify in PowerShell:

```powershell
python run.py --port 8002
# If Python is not on PATH:
.\.venv\Scripts\python.exe run.py --port 8002
.\.venv\Scripts\python.exe run.py --port 8002 --diagnose
Invoke-RestMethod http://127.0.0.1:8002/api/health
```

Public health proves only backend/configuration availability. Acceptance still requires:
sign in; load profile/preferences/library/usage; run bounded Quick research; observe
progress, sources and duration; reopen saved findings; download MD/PDF/DOCX; test cancel
and reconnect; verify export failure retains findings; repeat ownership checks with a
second account. Then validate Deep/Professional and account enhancements independently.

## Scope and recovery

Existing UI design is frozen. Changes to existing pages are limited to branding,
logos and the permitted compact account controls. Internal `nexus` identifiers,
API routes and legacy archives remain compatible.

Source-only recovery checkpoint: `.migration/tz-orbit-20261204-170400/`.
No `.env`, credentials, uploads or private archive files are included in that ZIP.

## Phases

- [x] 1. Inspect active entrypoints, engine, archive, exports and security; establish baseline.
- [x] 2. Apply targeted branding and theme-aware SVG logos.
- [x] 3. Add versioned Supabase schema, RLS and private storage policies.
- [x] 4. Add JWT/session authentication and resource authorization.
- [x] 5. Add auth, verification, recovery and callback pages.
- [x] 6. Add optional academic profile and compact account menu.
- [x] 7. Connect private persistence, documents and isolated research execution.
- [x] 8. Add explicit verified-account archive import with backup/dry-run/validation.
- [x] 9. Add server-controlled entitlements and idempotent observed usage.
- [x] 10. Validate authentication/isolation and failure boundaries.
- [x] 11. Run regressions and UI preservation comparisons.
- [x] 12. Complete setup/security/testing documentation and final report.

## Baseline

Offline Python suite: **1,212 passed, 17 skipped, 2 live-research tests deselected**.
No provider calls were permitted (`GPTR_BLOCK_NETWORK=1`).

## External configuration

The effective server environment supplies a Supabase URL and publishable key; neither
value was printed. Loopback development generates a private persistent cookie-signing
secret outside `.env`. The server audit credential is absent. Live Auth, SQL and Storage
verification remain blocked until the project configuration and reviewed migrations
are completed. Initial inspection checked `.env` alone; effective environment variables
were subsequently checked as well.


## Final local validation ? 4 December 2026

- Full offline suite: **1,239 passed, 17 skipped, 2 live-provider tests deselected**, 8 upstream/config warnings, 28.13 seconds. Network guard enabled.
- Browser regression: 15 refinement groups, 10 cinematic groups and 4 Orbit auth/preservation groups passed. No runtime errors. Auth/research transports are fixtures, not live account/provider proof.
- All six auth/onboarding pages checked dark/light at 1440/820/390 widths. Original styles.css and integration.css remain byte-identical; settled hero/composer/horizon/navigation geometry matches the source checkpoint.
- Protected runtime redirects to login and denies anonymous reports, exports and alternate HTML. Actual login page, configuration, CSP and theme/logo rendering passed without submitting credentials.
- Read-only project JWKS retrieval succeeded. No account, SQL, Storage, OAuth, mail, import or authenticated provider workflow was live verified.

Checked phases indicate code/documentation completion locally, not dashboard configuration or production acceptance. Full delivery: TZ_ORBIT_IMPLEMENTATION_REPORT.md; exact setup/launch/manual verification: SUPABASE_SETUP.md and TESTING.md.

## Open external gates and next action

1. Administrator reviews/backups/applies four SQL migrations, private buckets and policies.
2. Configure the backend-only audit credential and actual email/Google redirects; use HTTPS and explicit cookie signing secret in production.
3. Exercise real registration/confirmation/login/OAuth/recovery/refresh/logout and two-account direct REST/Storage isolation tests.
4. Only then run a bounded Quick authenticated research request and verify worker/checkpoint/export/usage behavior.
5. Legacy import remains explicitly opt-in to a verified, deliberately selected account; first perform the documented dry run.

No live-account or production multi-user security claim is made. Single-process in-memory throttles/locks, crash usage reconciliation, private cache retention and storage garbage collection remain documented limitations. The existing .env, local archives and original uploads/exports were preserved.

Final runtime: protected server on http://127.0.0.1:8002 (PID 18420); isolated local QA server stopped. Health is online/authentication_configured=true/configured=false because the server audit credential is missing; SQL/Auth/Storage readiness remains unverified. Launch diagnostics completed without provider calls.

## Pre-production audit, 4 December 2026

Verdict: NOT READY. See PRODUCTION_READINESS.md for priority and evidence. The launcher supports platform PORT, explicit --port precedence and production wildcard binding. A configurable process-wide research cap defaults to two. Windows smoke: PORT=18082, health 200 with configured=true, anonymous reports and exports 401. Idle working set 122.7 MiB, private memory 103.0 MiB. Ctrl+C stopped the test process, but graceful shutdown with an active job was not verified. Linux, signed-in Supabase and provider acceptance remain outstanding.

Final offline run: 1,244 passed, 17 skipped, two documented live tests deselected, seven warnings, 30.79 seconds. pip check found no broken requirements. No SQL or deployment was performed.
