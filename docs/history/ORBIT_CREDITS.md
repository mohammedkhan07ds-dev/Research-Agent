# Orbit Credits

Historical reference only. Credit accounting is no longer part of the active
application. Do not follow these provisioning steps for a current deployment.

The database uses Asia/Kolkata calendar days. Each verified user has a shared
100-credit daily allowance. Quick, Deep, Professional and Multi-Agent cost
1, 5, 10 and 20 credits. The optional per-mode emergency limits are off by
default. A daily row is created once on first reservation. Balances reset at
00:00 IST, with no rollover or retroactive charging. A run that crosses midnight
settles against its original reservation date. Migration 0007 preserves earlier
allowances and ledger entries as historical records.

The dedicated login can execute only ledger functions. It has no direct ledger
table grants. The backend supplies the verified session owner and assigns the
session identifier. An owner-scoped transaction lock serializes admission and
settlement. The primary key and unique terminal index prevent duplicate
ledger writes. Existing subscription entitlements and server audit writes
remain separate. No credit is charged for reopening reports or exports.

Once a reservation succeeds, pre-engine preparation failures and failures to
start the worker release it. A release still counts against any emergency cap
and does not restore a provider capacity allocation. Once the engine is
invoked, completion, cancellation and subsequent failures consume the
reservation. After an hour without settlement, a reservation stops blocking
new research and counts as consumed. This conservative policy avoids free
provider use after a crash and does not issue automatic post-invocation refunds.

### Enable in staging

1. In the existing project's Supabase SQL Editor, confirm migrations 0001–0004
   are present and take a backup. Open a new query, paste the complete
   `supabase/migrations/0005_orbit_credits.sql` file, review it, then run it
   once. Keep the older migrations unchanged.
   If 0005 or 0006 already ran, skip the applied file. Migration 0007 expects the
   repository's finalized 0005 with the admin audit table. If a staging instance
   applied an earlier draft without that table, reconcile its schema before
   running 0007.
   Run 0006 for academic profile fields and the private photo bucket, then
   run 0007 to switch admission and settlement to daily credits. Review and
   run each file in its own SQL Editor tab in this order:

   ```powershell
   Get-Content -Raw supabase/migrations/0005_orbit_credits.sql | Set-Clipboard
   Get-Content -Raw supabase/migrations/0006_academic_profiles.sql | Set-Clipboard
   Get-Content -Raw supabase/migrations/0007_daily_ist_credits.sql | Set-Clipboard
   ```

   Copy one file at a time, paste, review and execute before copying the next.
2. Through your approved database administration process, create a dedicated
   login with a generated password. Grant it only membership in the
   `orbit_credit_runtime` role. For an existing dedicated login named
   `orbit_app_credits`, run `GRANT orbit_credit_runtime TO orbit_app_credits;`.
   Keep the password in your secret store. Do not use the database owner,
   Supabase service-role API key, or a browser credential for this connection.
3. Install `requirements-orbit.txt` into the existing virtual environment.
   Supply the dedicated TLS database connection as
   `ORBIT_CREDIT_DATABASE_URL`. An unavailable credit database or missing
   daily migration stops authenticated research at admission.
4. Start with `python run.py --port 8002` and check
   `Invoke-RestMethod http://127.0.0.1:8002/api/health`. Health indicates
   process availability. A signed-in credit balance and reservation check
   are required to prove the credit integration works.

### Repair a credit database 503

Run `python run.py --port 8002 --diagnose`. The credit diagnostic checks
function availability and permissions, daily summary shape, allowance and
TLS over a read-only transaction. It does not print the connection string.
If it reports `credits_invalid_host`, replace the placeholder hostname in
`ORBIT_CREDIT_DATABASE_URL` with the real endpoint for your project.
Use the project's session pooler connection details if the workstation
cannot reach the direct PostgreSQL endpoint. Use the dedicated runtime
login in the pooler's required username format. Use TLS and prefer
`sslmode=verify-full` with the project CA available to the client.
Restart the server after changing its environment. A stale process-level
value takes precedence over `.env` because the launcher loads dotenv without
overriding existing environment variables.

The launcher remains compatible with Windows subprocesses. Credit transactions
use short blocking psycopg connections off the event loop. The driver disables
automatic prepared statements and sets query timeouts within the transaction
so the connection works with poolers that reject libpq startup parameters.

### Acceptance gates

- Use two verified staging accounts. Verify initial balance, owner-scoped
  history, and rejection of direct credit writes from ordinary user roles.
- Race two admissions for one account and check that only one reserves.
  Replay a session ID and settlement. Check insufficient balance, optional
  emergency limits, multiple accounts, the IST boundary and no rollover.
- Test setup failure, cancellation, storage failure, stale reservations and
  process restart. Reopen and export an older report and check the ledger.
- Compare Quick, Deep, Professional and Multi-Agent completion against
  actual provider usage. The worker caps cover generic model calls and Tavily
  search POSTs. Database settings cap active sessions across instances and
  allocate up to 100 calls of each tracked category per admitted run. Default
  daily budgets are 10,000 calls per category, or at most 100 admissions.
  Allocations belong to the admission date even for a run that crosses midnight.
  SDK-internal retries and alternate provider paths are outside these counters.
  Assistant throttling is process-local.
- Verify browser behavior at desktop and mobile sizes and both color schemes.

### Administrator operations

Grant the separate `orbit_credit_admin` database role only to trusted
operator logins. The application runtime role cannot invoke administrative
functions. Operators can query `orbit_credit.summary(user_uuid)` and view
`orbit_credit.admin_audit`. Use
`orbit_credit.admin_record(user_uuid, 'adjust', 10, 'Documented reason')`
to adjust the current day's credits. Use `'suspend'` or `'resume'` with an
amount of zero. These actions append the database login, owner, reason and
timestamp to the audit log. Mode costs, daily caps and allowance are maintained
by the database owner in the policy and settings tables.

Retry Research starts a new operation and can consume credits. Reopen Archive
to review preserved work from an interrupted operation. Replaying the same
request ID is rejected by the ledger. Agent-result resumption, live Supabase
verification and bounded live provider acceptance remain outstanding.
