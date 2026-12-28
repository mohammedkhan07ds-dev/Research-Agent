# TZ Orbit deployment runbook

First complete the gates in [production readiness](PRODUCTION_READINESS.md).
This runbook prepares a private staging preview; it is not production sign-off.
The active frontend, API and research WebSocket share one FastAPI origin.

## 1. Review and publish a fresh private source repository

Do not initialize Git in the working application directory or push upstream.
From this workspace run the source release guard:

```powershell
.\.venv\Scripts\python.exe scripts/prepare_orbit_release.py
Get-Content test-results/release/scan.json
```

Review the archive, scan and SHA256 manifest. The scan checks known key patterns
and configured secret values without displaying them. It cannot identify all
possible private content. The archive allowlist excludes runtime data, .env,
logs, backups, local MCP settings and Git history. No upstream license or
compatibility module may be removed. Keep the private ZIP outside public hosts.

Create an empty **private** GitHub repository named `TZ-Orbit` in your own
account, without an initial README. Then run these commands yourself, replacing
`YOUR_OWNER`. Use a new, empty release directory; do not overwrite an old release.

```powershell
$releaseRoot = 'C:\Users\moham\releases\TZ-Orbit'
if (Test-Path -LiteralPath $releaseRoot) { throw 'Choose a new empty release directory.' }
New-Item -ItemType Directory -Path $releaseRoot
Expand-Archive -LiteralPath .\test-results\release\TZ-Orbit-source.zip -DestinationPath $releaseRoot
Set-Location -LiteralPath $releaseRoot
git init -b main
git add --all
git diff --cached --check
git diff --cached --stat
git diff --cached --name-only -- .env .mcp.json .venv data logs outputs my-docs test-results .migration
# The last command must return no paths. Review staged contents before committing.
git commit -m "Prepare TZ Orbit private staging release"
git remote add origin https://github.com/YOUR_OWNER/TZ-Orbit.git
git remote -v
git push -u origin main
```

Never copy the original `.git` directory or import its history. Rotate credentials
known to have been exposed in any prior repository, log or shared artifact. The
local scan does not prove historic credentials were never exposed.

## 2. Create the Render service manually

Use the repository's `render.yaml` Blueprint, or configure a Native Python Web
Service from the private repository with these values:

| Setting | Value |
| --- | --- |
| Python | `3.12.16` from `.python-version` |
| Build | `python -m pip install -r requirements-production.txt` |
| Start | `python run.py` |
| Health | `/api/health` |
| Instance | Free preview, one server process, one active research/Assistant operation |
| Auto deploy | Off |

The production requirements use `requirements-production-lock.txt` constraints.
Refresh and rescan the dependency resolution deliberately. A Linux wheel
resolution is not a Linux runtime test. GitHub CI targets Python 3.12 and installs
the Orbit provider dependencies alongside the upstream test dependencies.

Render sets `PORT` and `RENDER_EXTERNAL_URL`. Set `APP_ENV=production`; the
launcher binds `0.0.0.0:$PORT`. Leave `APP_URL` unset for the assigned origin,
or set it to the exact custom HTTPS origin without a path. Remove the example's
local APP_URL before copying configuration. See [environment](ENVIRONMENT.md).
Keep all secrets in Render's environment settings; never in Git or browser code.
The Blueprint generates a fresh cookie secret and provisions no paid service.

Free hosting is for previews, with 512 MB RAM and 0.1 CPU. It sleeps and may
restart; local files are ephemeral. Longer modes need hosted measurement before
inviting users. Do not promise permanent guest storage or unlimited usage.
References: [Render Free](https://render.com/docs/free),
[compute plans](https://render.com/docs/compute-plans),
[web services](https://render.com/docs/web-services).

Forwarded headers remain disabled unless ORBIT_TRUSTED_PROXIES names verified
proxy addresses/CIDRs. Never use a wildcard. Without trusted forwarding, guests
behind a proxy share its network throttle. Do not increase limits to bypass this
without reviewing provider quotas. Set provider-side hard quotas independently;
process counters reset on restart and are not shared across instances.

## 3. Configure existing Supabase authentication

Back up the existing project and review its actual applied migration inventory.
Do not reapply migrations based on historical checklist entries. Active private
workspace tables/RPCs/buckets need 0001-0004; extended academic profiles/avatar
features need 0006. Preserve discontinued credit migrations 0005/0007 as history;
they are not required by active research. No credit database URL is used.
See [Supabase setup](../setup/SUPABASE_SETUP.md).

Once Render assigns `https://YOUR_SERVICE.onrender.com`:

1. Supabase Authentication > URL Configuration: set Site URL to that exact origin.
2. Add `https://YOUR_SERVICE.onrender.com/auth/callback**` as an allowed redirect.
   Keep `http://127.0.0.1:8002/auth/callback**` for local development only.
3. Preserve Google's existing Supabase callback, normally
   `https://YOUR_PROJECT.supabase.co/auth/v1/callback`, in Google Cloud. The app
   callback is separate and handles signed PKCE flow state.
4. Keep email confirmation enabled. Configure SMTP/rate limits. Verification and
   password recovery use the application's signed `/auth/callback?flow=...` flow;
   do not replace confirmation URLs with unverified custom token handling.
5. Verify email login, Google, verification, reset, refresh and logout/revocation
   with existing accounts. Keep passwords/tokens out of chat and evidence files.
6. Verify private Storage and direct REST/Storage denial between two accounts.
   Use user JWTs for ordinary data; service credentials are for server audit only.

HTTPS causes __Host- session cookies with Secure, HttpOnly, Path=/ and SameSite=Lax.
Guest access stays enabled with ORBIT_ALLOW_GUESTS=true; do not enable local bypass.

## 4. Post-deployment acceptance

```powershell
$orbitOrigin = 'https://YOUR_SERVICE.onrender.com'
Invoke-RestMethod "$orbitOrigin/api/health"
Invoke-WebRequest "$orbitOrigin/" -UseBasicParsing
```

Health is a configuration/liveness check, not proof of Auth, database policies or
provider connectivity. Run these checks serially using isolated test data:

- Open the homepage without signing in. Confirm secure guest cookies and WSS.
- Run Quick, Deep, Professional and Multi-Agent; inspect complete/partial status,
  source links, report text and actual provider usage. Never count partial as pass.
- Reopen each report; download PDF, Word and Markdown. Check Lens and Assistant.
- With a second guest, confirm report/document/export access is denied.
- Test uploads, dropdown payloads, keyboard access, cancellation, busy/rate-limit
  messages, WebSocket disconnect and retry. Retry creates a new operation.
- With two existing verified accounts, test profile/preferences, private archive,
  cross-device reopening, exports, direct RLS/Storage isolation and explicit
  guest-report copying. Do not automatically import any legacy archive.
- Measure container/server/worker peak memory and duration for longer modes.
  Test shutdown during a job, restart recovery, guest expiration and backup restore.

## 5. Rollback

Keep automatic deployment off. Record the deployed commit and known-good Render
deploy before changes. If acceptance fails, stop public invitations and use
Render's rollback/redeploy controls for that known-good revision. Keep the same
validated environment values and private Supabase project. If there is no
known-good deploy, suspend the preview rather than presenting it as accepted.
No database migration runs at startup; do not reverse SQL or delete user data as
part of code rollback. Restore database/Storage only through a separately reviewed
backup procedure. A suspected credential leak requires rotation and session review.
Guest data can disappear during any restart; authenticated archives remain in
Supabase. After rollback repeat health, ownership, sign-in and bounded research
acceptance. See [backup recovery](BACKUP_RECOVERY.md).
