# TZ Orbit verification

```powershell
Set-Location C:\Users\moham\research_agent\gpt-researcher
$env:GPTR_BLOCK_NETWORK='1'
.\.venv\Scripts\python.exe -m pytest -q --deselect tests/test_logging_output.py::test_log_output_file --deselect tests/test_researcher_logging.py::test_researcher_logging
.\.venv\Scripts\python.exe -m pytest -q tests/test_orbit_security.py
```

The two excluded tests invoke real research. Security tests use genuine ES256 signatures but mock Supabase transport and RLS. They exercise forged/expired/wrong-issuer/audience/role tokens, CSRF/origin, blocked legacy paths, cookies, report/export/document/chat ownership, PKCE, password reauthentication and worker isolation. They are not live database-policy verification.

Browser tests use Playwright. If Chromium is missing, install it with `.\.venv\Scripts\python.exe -m playwright install chromium`. Run harnesses serially against an isolated loopback QA process, not a production workspace:

```powershell
# Separate QA shell, process-local environment:
$env:ORBIT_AUTH_MODE='local'
$env:APP_ENV='development'
$env:APP_URL='http://127.0.0.1:8003'
$env:REPORT_STORE_PATH='test-results/orbit-qa/reports.json'
$env:DOC_PATH='test-results/orbit-qa/documents'
python run.py --port 8003 --no-browser
# Another shell:
$env:ORBIT_TEST_BASE='http://127.0.0.1:8003'
.\.venv\Scripts\python.exe scripts/orbit_academic_browser_check.py
.\.venv\Scripts\python.exe scripts/orbit_mission_browser_check.py
.\.venv\Scripts\python.exe scripts/orbit_browser_check.py
```

Orbit browser checks intercept Auth transport and create no accounts. They cover six auth/onboarding pages in both themes at desktop/tablet/mobile, login errors/duplicate prevention/visibility, registration/recovery/reset and profile/usage controls. Hero/composer/horizon/navigation geometry is compared against the source checkpoint; original styles are byte-compared. Evidence lives in test-results/orbit.

Live acceptance follows SUPABASE_SETUP.md: two confirmed accounts, four reviewed migrations, private buckets and a server audit credential. Test actual email/Google/recovery/refresh/logout, direct REST/Storage cross-account access, then one explicitly bounded Quick report if quota permits. Verify checkpoint/cancel/reconnect/export and observed usage. No live account, cloud import or research request was made during the TZ Orbit authentication task. Real microphone hardware/permission and production deployment acceptance remain manual gates.


## Release preparation verification, 10 December 2026

Current results and external gates: [final report](../deployment/FINAL_IMPLEMENTATION_REPORT.md).
Use `ORBIT_TEST_MODE=quick|deep|professional|multi_agent` with
`scripts/orbit_live_check.py` for one explicitly quota-consuming check. Run modes
serially against isolated QA data. Multi-Agent does not accept domain restrictions.
The harness asserts completion, reopening, other-guest denial and export signatures;
its Assistant status is recorded separately and must be reviewed. Completion does
not establish semantic citation quality.

The preservation harness accepts `ORBIT_UI_CHECKPOINT` pointing to a source ZIP
created before the change. This pass used
`.migration/readiness-20261210-171913/source.zip`. That ignored local checkpoint is
not part of a release. The older pre-guest checkpoint is expected to differ in
vertical layout due to the guest disclosure. Both comparisons record geometry;
failed comparisons retain nonzero status. Never disable CSP to run a harness.

Production requirements are constrained by `requirements-production-lock.txt`.
Validate updates in a disposable clean environment before changing the working
.venv. Advisory scans must cover every pinned package; do not suppress findings
to obtain a clean result. A Linux wheel resolution is not a Linux runtime test.
