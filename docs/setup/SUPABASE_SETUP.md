# TZ Orbit â€” Supabase setup

The code is implemented locally. SQL, real accounts, email, OAuth and Storage have **not** been live verified. Existing `.env` was preserved. Never expose service credentials in browser code or logs.

## Server configuration

The active app uses Auth, private workspace tables, Storage and usage auditing.
There is no direct PostgreSQL connection requirement. Preserve migrations 0005
and 0007 as history wherever they were applied. Current academic profile photos
and extended fields require 0006 on projects that use those features.

1. Open your intended Supabase project; back up existing database and Storage first.
2. Project Settings â†’ API/Data API: obtain its HTTPS project URL and publishable key (legacy anon key supported). Set `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` in the server environment or carefully add missing entries to the existing `.env`. Do not replace `.env` with the example.
3. Set `ORBIT_AUTH_MODE=supabase`, `APP_ENV=development`, `APP_URL=http://127.0.0.1:8002` for port 8002. Use that exact hostname in the browser. Without an explicitly configured APP_URL the launcher sets it to the requested port.
4. Supply `ORBIT_COOKIE_SECRET`, a random server-only secret of at least 32 characters. Loopback development can automatically persist one in ignored `data/orbit-cookie-secret`; production requires explicit configuration and HTTPS.
5. Set `SUPABASE_SERVICE_ROLE_KEY` on the backend only. It is required for server-authored research usage and explicit administrator import. Ordinary user data uses verified user JWTs and RLS. Research fails closed when auditing is unconfigured. Never use a service key as the publishable key.
6. Preserve existing Gemini, Groq, Tavily and GPT Researcher configuration.

## Apply reviewed migrations manually

Verify the existing project inventory first. Apply only missing, reviewed migrations manually in SQL Editor, in order; do not reapply files solely because they appear in this list:

1. `supabase/migrations/0001_private_workspaces.sql`
2. `supabase/migrations/0002_private_storage.sql`
3. `supabase/migrations/0003_atomic_report_persistence.sql`
4. `supabase/migrations/0004_usage_summary.sql`

No SQL runs at application startup. Review conflicts against any existing schema first. Verify RLS on all nine tables, immutable owners, composite owner/report relationships, and no authenticated writes to subscriptions/usage. Existing Auth users receive empty profile/preferences/free subscription rows; signup never claims legacy research.

## Email and recovery

1. Authentication â†’ Providers/Sign In â†’ Email: enable password authentication and **Confirm email**; disable anonymous sign-ins.
2. Authentication â†’ URL Configuration: Site URL `http://127.0.0.1:8002` locally, or the real HTTPS production origin.
3. Add `http://127.0.0.1:8002/auth/callback**` to development redirect URLs. The callback includes signed flow state. In production restrict both host and callback path to the actual deployment; do not allow arbitrary hosts.
4. Keep email verification/recovery templates using Supabase's confirmation URL. Configure SMTP and appropriate Auth rate limits before production.
5. Register a test account and open its verification link in the **same browser** that initiated signup. PKCE verifier cookies deliberately prevent completing a link from another browser/device. Complete or skip onboarding, sign out/in, then test recovery and password reset.

## Google

1. Google Cloud: configure consent screen/test users and a Web application OAuth client.
2. Copy the exact callback URL displayed in Supabase's Google provider into Google's authorized redirect URIs (normally `https://<project-ref>.supabase.co/auth/v1/callback`).
3. Authentication â†’ Providers â†’ Google: enable and enter client ID/secret there, never in frontend code.
4. Retain the application callback allowlist above. Test success, denial, expired state and logout from `/auth/login` using a real test account.

## Storage and two-account acceptance

Confirm **private** buckets `orbit-documents` (10 MB/object) and `orbit-artifacts` (50 MB/object). Policies require the first path segment to equal `auth.uid()`. Do not make buckets public. Exports go through authenticated proxy endpoints; `/outputs` is blocked.

Create verified accounts A and B. As A upload a small text document, run one bounded Quick report, chat and download exports. As B try A's report, chat, cancellation, exports, document path and direct Storage REST access using B's JWT. All must be denied/missing. Repeat unauthenticated and expired. Attempt spoofed owner fields and subscription/usage writes. Use anon/user credentials for RLS tests, **never** service credentials. Repeat after refresh and reconnect.

```powershell
Set-Location C:\Users\moham\research_agent\gpt-researcher
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-orbit.txt
python run.py --diagnose
python run.py --port 8002
# Separate window:
Invoke-RestMethod http://127.0.0.1:8002/api/health
Start-Process http://127.0.0.1:8002/auth/login
```

Default startup remains `python run.py` (8002). A healthy process does not establish database, email, OAuth or research readiness.

Official references: [PKCE](https://supabase.com/docs/guides/auth/sessions/pkce-flow), [sessions](https://supabase.com/docs/guides/auth/server-side/advanced-guide), [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security), [Storage](https://supabase.com/docs/guides/storage/security/access-control).
