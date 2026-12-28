# TZ Orbit security policy

TZ Orbit serves public guest research and verified Supabase accounts. Report any
suspected cross-session access, credential disclosure, unsafe rendering, SSRF,
file traversal, quota bypass or authorization bypass privately to the owner of
the independent TZ-Orbit repository. Enable GitHub private vulnerability
reporting before inviting users; no Orbit security contact has been configured
in this workspace. Do not send private data or credentials in public issues.

## Application boundary

Guests receive signed, expiring HttpOnly cookies and isolated temporary files.
Private accounts require verified sessions; ordinary database and Storage access
uses the user's JWT and RLS. Service credentials remain server-only for reviewed
operational audit writes and explicit verified-destination administrator imports.
Legacy routes and /outputs remain protected. Authentication fails closed;
loopback development bypass is explicit and must never be enabled in production.

Production requires HTTPS, a unique cookie signing secret, private buckets,
reviewed migrations, real two-account isolation tests and provider hard quotas.
Single-process counters reset on restart and cannot enforce cross-instance limits.
Research content and model output are untrusted; preserve URL guards, CSP,
DOMPurify, ownership checks, upload limits and bounded execution.

See [authentication](docs/security/AUTHENTICATION_GUIDE.md),
[database policies](docs/architecture/DATABASE_SCHEMA.md),
[Supabase acceptance](docs/setup/SUPABASE_SETUP.md) and
[current readiness](docs/deployment/PRODUCTION_READINESS.md).
Mocked tests do not establish live RLS/Auth/Storage success.

## Secrets and release handling

Keep .env, local data, reports, uploads, logs, backups and credentials out of Git.
Use `python scripts/prepare_orbit_release.py` to create a filtered archive and
path-only secret scan report. This scan is a release guard, not proof that every
possible secret format is detected; manually review intended release files.
Rotate any credential known to have been published, committed or disclosed.
The cookie secret used in local production QA is a fixture, never a deployment
secret. Generate the real secret through Render's Blueprint.

## Upstream attribution

The GPT Researcher engine retains its Apache-2.0 license and compatibility
imports. Upstream engine vulnerabilities may also be reported through
[upstream private reporting](https://github.com/assafelovic/gpt-researcher/security/advisories/new).
The upstream local-server threat model does not exempt Orbit public endpoints
from the authorization and isolation requirements above.
