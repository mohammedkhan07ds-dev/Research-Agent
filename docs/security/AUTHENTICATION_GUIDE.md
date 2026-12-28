# TZ Orbit authentication

FastAPI is a backend-for-frontend. Supabase access/refresh tokens remain in HttpOnly SameSite=Lax cookies; HTTPS uses Secure `__Host-` names. JavaScript receives safe identity metadata, expiry and a CSRF token, never auth/service tokens. Remember-me controls persistent cookies; normal login uses session cookies.

Email/password login, signup/verification, Google OAuth and recovery use Supabase Auth REST. OAuth/signup/recovery use PKCE S256 with signed expiring state in an HttpOnly cookie. The fixed callback exchanges codes server-side. Recovery changes require signed recovery proof; ordinary password changes require current-password reauthentication. Generic signup/recovery responses avoid account enumeration. There is no client-selected redirect URL. Confirmation links must open in the initiating browser.

Every private HTTP request and WebSocket handshake verifies signature, issuer, audience, expiry, UUID subject, authenticated role and nonanonymous identity, then remotely verifies the current user and confirmed email. ES256/RS256 use project JWKS. Legacy HS256 requires remote Auth validation before local claims checks. Decoding alone is never authentication. Owner identity comes from the verified request ContextVar, never a client field.

Same-origin and double-submit CSRF protect mutations including login/refresh/logout. WebSockets require exact APP_URL Origin and valid session. Expiry interrupts research and retains saved checkpoints. Refresh is single-flight in the browser and briefly coordinated server-side. Logout clears local cookies even if remote revocation fails and reports that limitation. Callback query strings are suppressed in uvicorn access logs. Public health/config omit credentials.

Unconfigured auth fails closed. Legacy APIs, `/outputs`, alternate static HTML entrances and legacy WebSockets are blocked even for signed-in users. Explicit `ORBIT_AUTH_MODE=local` works only with loopback APP_URL and APP_ENV=development; it is a legacy QA bypass, not private SaaS security.

Profiles, preferences, reports, conversations and Storage use user JWT + RLS. Service credentials are restricted to server usage writes and explicit admin import. In-memory throttles/active-job locks assume one trusted backend process; distributed operation and crash accounting need further work. See SUPABASE_SETUP.md for external acceptance. Mocked tests do not prove live Auth or RLS.
