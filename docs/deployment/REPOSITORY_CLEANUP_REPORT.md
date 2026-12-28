# TZ Orbit final repository cleanup

Date: 10 December 2026. **Ready for manual upload to a fresh private GitHub
repository. Public production acceptance is still pending.** No Git repository
was initialized, no history/remotes changed, and nothing was pushed or deployed.

## Before and after

| Measure | Before | After |
| --- | ---: | ---: |
| Source ZIP files | 574 | 557 |
| ZIP size | 3,941,398 bytes (3.76 MiB) | approximately 2.41 MiB (about 36% smaller) |
| Retained test/support/fixture files | 233 | 233 |
| Passing tests | 1,286 | 1,286 |
| Skipped / documented live deselections | 17 / 2 | 17 / 2 |
| Production dependency pins | 110 | 110 |

The request used the older count of 573 files. The actual input ZIP had 574 after
the independence report was added. This pass removed 21 files, moved one changelog
without changing file count, and added four audit/attribution documents. Exact
final ZIP bytes and SHA256 are recorded outside the ZIP in
`test-results/release/release-metrics.json` and `TZ-Orbit-source.zip.sha256`, so
reporting the artifact's size does not create a self-referential archive hash.

Recovery checkpoint: `.migration/final-cleanup/TZ-Orbit-source-before.zip`.
It contains the entire prior release, including every removed file. Private
.env, research, uploads, exports, credentials and runtime data were not deleted
or changed. Excluded local areas are classified without exposing their contents.

## File classification and dependency review

[RELEASE_FILE_INVENTORY.json](RELEASE_FILE_INVENTORY.json) classifies every input
ZIP entry and every final source candidate, with retention/removal reasons,
direct import evidence where available, test categories and local exclusions.
All file bytes were read for the inventory; Python source was parsed with BOM
support. Dependency searches also checked literal asset paths, configuration,
entry points and removal candidates. Dynamic integrations were retained rather
than declared unused from static imports alone.

Classification covers production/engine/Orbit, development/tests, legal,
documentation, obsolete files, duplicate files and local-only areas. No optional
integration was proven safely removable. No test was demonstrated obsolete or
redundant. No translated READMEs, Terraform files, Dockerfiles, publishing
workflows, CODEOWNERS or funding files were present in the input release.

## Removed files and reasons

- `docs/history/CINEMATIC_REFINEMENT_REPORT.md`: Superseded implementation/UI requirements or phase report; current final report, readiness, setup and status are retained. Recoverable in pre-cleanup ZIP.
- `docs/history/IMPLEMENTATION_PROGRESS.md`: Superseded implementation/UI requirements or phase report; current final report, readiness, setup and status are retained. Recoverable in pre-cleanup ZIP.
- `docs/history/NEXUS_ADMIN.md`: Superseded implementation/UI requirements or phase report; current final report, readiness, setup and status are retained. Recoverable in pre-cleanup ZIP.
- `docs/history/NEXUS_UPGRADE_REPORT.md`: Superseded implementation/UI requirements or phase report; current final report, readiness, setup and status are retained. Recoverable in pre-cleanup ZIP.
- `docs/history/PRD.md`: Superseded implementation/UI requirements or phase report; current final report, readiness, setup and status are retained. Recoverable in pre-cleanup ZIP.
- `docs/history/SYSTEMPROMPT.md`: Superseded implementation/UI requirements or phase report; current final report, readiness, setup and status are retained. Recoverable in pre-cleanup ZIP.
- `docs/history/TEST_REPORT.md`: Superseded implementation/UI requirements or phase report; current final report, readiness, setup and status are retained. Recoverable in pre-cleanup ZIP.
- `docs/history/TZ_ORBIT_IMPLEMENTATION_REPORT.md`: Superseded implementation/UI requirements or phase report; current final report, readiness, setup and status are retained. Recoverable in pre-cleanup ZIP.
- `docs/history/UI_REFINEMENT_REPORT.md`: Superseded implementation/UI requirements or phase report; current final report, readiness, setup and status are retained. Recoverable in pre-cleanup ZIP.
- `docs/history/UI_REFINEMENT_RESULTS.md`: Superseded implementation/UI requirements or phase report; current final report, readiness, setup and status are retained. Recoverable in pre-cleanup ZIP.
- `docs/history/UI_REFINEMENT_STATUS.md`: Superseded implementation/UI requirements or phase report; current final report, readiness, setup and status are retained. Recoverable in pre-cleanup ZIP.
- `.github/ISSUE_TEMPLATE/bug_report.md`: Generic inherited upstream issue template; no runtime, CI or test dependency. Independent repository can use its own issue forms later.
- `.github/ISSUE_TEMPLATE/feature_request.md`: Generic inherited upstream issue template; no runtime, CI or test dependency. Independent repository can use its own issue forms later.
- `frontend/static/academicResearchAgentAvatar.png`: Unused legacy avatar: no basename/path references in released source; legacy client now uses the Orbit icon. No dynamic avatar path construction in frontend scripts.
- `frontend/static/businessAnalystAgentAvatar.png`: Unused legacy avatar: no basename/path references in released source; legacy client now uses the Orbit icon. No dynamic avatar path construction in frontend scripts.
- `frontend/static/computerSecurityanalystAvatar.png`: Unused legacy avatar: no basename/path references in released source; legacy client now uses the Orbit icon. No dynamic avatar path construction in frontend scripts.
- `frontend/static/defaultAgentAvatar.JPG`: Unused legacy avatar: no basename/path references in released source; legacy client now uses the Orbit icon. No dynamic avatar path construction in frontend scripts.
- `frontend/static/financeAgentAvatar.png`: Unused legacy avatar: no basename/path references in released source; legacy client now uses the Orbit icon. No dynamic avatar path construction in frontend scripts.
- `frontend/static/mathAgentAvatar.png`: Unused legacy avatar: no basename/path references in released source; legacy client now uses the Orbit icon. No dynamic avatar path construction in frontend scripts.
- `frontend/static/travelAgentAvatar.png`: Unused legacy avatar: no basename/path references in released source; legacy client now uses the Orbit icon. No dynamic avatar path construction in frontend scripts.
- `frontend/pdf_styles.css`: Unreferenced duplicate: byte-identical to multi_agents/agents/utils/pdf_styles.css. Active exporters use backend/styles/pdf_styles.css or the retained multi-agent stylesheet; no frontend/test reference uses this copy.

## Retained files and reasons

- All backend/research Python, active frontend/orbit and evaluation files are
  byte-identical to the checkpoint. The frozen UI/styles were not redesigned.
- All 233 tests/support/fixtures remain byte-identical. The inventory groups
  Orbit, engine, security, authentication and deployment/integration coverage.
  Optional provider tests remain relevant to configured SDK integrations. No
  failure was removed or suppressed and there is no test-count reduction.
- AG2 is retained because backend/server/multi_agent_runner.py explicitly imports
  it as a fallback. agent.py/langgraph.json remain graph compatibility entry
  points with regression coverage. Removing them as apparent examples would
  weaken compatibility. The application still starts through run.py.
- Provider/retriever/scraper/MCP modules support dynamic configuration, tests or
  documented SDK compatibility. Unconfigured providers were not enabled or billed.
- The old gptr-logo.png is still referenced by protected legacy frontend CSS;
  favicon.ico is retained conservatively for compatibility. Used Orbit, vendor,
  font and export assets remain. Active exporters retain their backend or
  multi-agent PDF stylesheet; only the unused duplicate frontend copy was removed.
- Compatibility modules, Nexus API/asset/preference identifiers and report
  formats remain. Displayed Orbit branding is distinct from technical aliases.
- Historical migrations, current implementation status, prior file audit,
  discontinued-credit installation history and upstream citation provenance
  remain. Superseded UI/phase documents are recoverable from the checkpoint.
- Current setup, security, architecture, deployment and acceptance documentation
  remains. The TZ Orbit changelog moved to docs/CHANGELOG.md; links were updated.
  Generic upstream issue templates were not replaced with new features/forms.
- Root .env/.git, local environments, user data, reports, logs, checkpoints,
  personal editor settings and generated artifacts remain local and excluded.
  .dockerignore stays as a context-safety guard even though Docker deployment
  configuration is not included.

## Production optimization and legal inventory

Render still installs only `requirements-production.txt` with its existing
constraint file and starts `python run.py`. No production dependency/pin changed.
No pytest, Playwright, pip-audit or evaluation tooling was added to that runtime
manifest. Full optional engine development requirements and test extras remain
separate. A duplicate json5 line in the optional multi-agent requirements was
removed without changing its unique dependencies; the broad requirements header
now identifies the development/integration role and correct Python baseline.

Release preparation now prunes additional editor/build/test/Terraform caches,
egg-info and local databases, and generates a standalone ZIP SHA256 checksum
beside the file manifest. Only allowlisted source roots/root files are packaged.
The source inventory and reports do not include secret values or private data.

Root Apache LICENSE and all four vendor license files are byte-identical to the
checkpoint; embedded notices and copyright attribution remain. The new
[attribution guide](../security/ATTRIBUTION.md) distinguishes Orbit changes from
inherited engine code. The [dependency declaration inventory](../security/DEPENDENCY_LICENSE_INVENTORY.json)
records all 110 production pins, matching installed metadata and declared license
information with no missing declaration. These declarations are not a legal
compatibility opinion or a substitute for the original terms. Full licenses
remain with installed dependencies; optional integrations were not newly installed.

## Verification after cleanup

- Final full offline suite: **1,286 passed, 17 skipped, 2 deselected, 7 warnings,
  51.55 seconds**. Existing .venv, GPTR_BLOCK_NETWORK=1 and the two documented
  live logging exclusions were used. This matches the baseline exactly.
- All four guest and authenticated research-mode fixture cases, report
  persistence/export/ownership, cancellation, provider errors and security
  boundaries pass within that suite. Supabase transport is mocked in those
  tests; it does not prove live account/RLS/Storage success.
- Academic, mission and auth/preservation browser harnesses passed **15 / 10 / 4
  groups**, serially against an isolated guest QA process, with no runtime errors.
  Six auth pages passed both themes at desktop/tablet/mobile; both frozen styles
  and geometry match the pre-cleanup checkpoint. Research/auth browser transports
  use fixtures rather than live providers/accounts.
- Actual launcher startup on isolated port 18089 passed; guest homepage and health
  returned 200 without login redirect, guest cookie was HttpOnly, and anonymous
  account and /outputs requests returned 401. **24 required asset references**
  loaded with no failures. Local --port 8002 diagnostics passed provider/auth
  configuration checks without consuming research quota.
- Revalidated the production requirements in the previously clean, isolated
  production-only Windows environment: pip installation/check and application,
  agent and document imports passed. This was not a new Linux runtime test.
- Render configuration still uses Free, Python 3.12.16, one process/active
  operation, assigned PORT, same-origin frontend/API and /api/health. No paid
  service, publication workflow or automatic deploy was introduced.
- Retained Python source has no parse errors; current Markdown links resolve.
  No runtime/test/evaluation source was removed. Required frontend/export assets
  are retained and earlier actual four-mode research results remain documented
  in the [implementation report](FINAL_IMPLEMENTATION_REPORT.md).
- Dependency advisory scan was repeated: **110 pinned packages, zero known
  advisories**. Credential scanning checks both recognized key patterns and
  configured private values without printing them. The final ZIP/manifest scan
  and independent source checks are recorded in release metrics.

The earlier live Quick/Deep/Professional/Multi-Agent runs were not repeated in
this file-only cleanup. Their runtime and UI source bytes are unchanged; fresh
mode/export/ownership fixture tests and browser checks passed. No live provider,
account, SQL, Storage write or archive import was needed or performed this pass.

## Final structure

```text
run.py / main.py / cli.py     application launcher, ASGI and SDK compatibility
backend/                     API, private workspaces, workers, exports, profiles
gpt_researcher/               compatible research engine and dynamic integrations
multi_agents/                 active workflow and referenced graph/AG2 compatibility
frontend/{orbit,vendor,static} active UI, licensed dependencies and retained assets
supabase/migrations/          active and preserved historical SQL
scripts/                      QA, explicit archive import and source release guard
tests/ / evals/               retained regressions, fixtures and evaluation source
docs/CHANGELOG.md             current TZ Orbit changelog
docs/{deployment,setup,security,architecture,testing,history}/
requirements-production*.txt runtime dependencies and constraint pins
requirements.txt / pyproject.toml optional engine development/test installation
LICENSE / README.md / SECURITY.md / AGENTS.md / render.yaml
```

## Remaining deployment gates

Source upload readiness is separate from public production approval. Existing
blockers remain: actual Supabase email/Google/recovery/refresh/logout and
cross-account RLS/Storage; signed-in cloud research persistence; hosted Linux,
HTTPS/WSS, long-mode CPU/memory, active shutdown/restart and backup restoration.
Citation-quality review also remains open: the latest Professional/Multi-Agent
runs flagged 27/1 uncollected links, which were neutralized. Earlier sampled
Windows long-mode RSS reached 443.5 MiB; this does not establish reliability on
Render Free's resource ceiling. Live acceptance follows deployment.

Use the [deployment runbook](DEPLOYMENT.md) to create an empty private GitHub
TZ-Orbit repository, extract this source-only archive to a new directory, run
git init and create a fresh first commit. No inherited history/remotes/fork
configuration is included. Review staged files before pushing. This cleanup
performs no GitHub, Render or Supabase mutation.
