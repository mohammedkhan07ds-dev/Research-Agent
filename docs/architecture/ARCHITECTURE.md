# TZ Orbit architecture

FastAPI serves the browser workspace, API, and research WebSocket on one origin. `run.py` binds to loopback for development and reads Render's `PORT` for production. TLS terminates at the hosting proxy.

## Access and storage

- `orbit_auth.py` verifies Supabase sessions, and enforces origin checks and CSRF protection. Guest sessions use signed, expiring HttpOnly cookies. Each guest's reports and uploads are held in an isolated temporary directory.
- `orbit_workspace.py` uses the verified user's JWT with Supabase RLS and private Storage. The server audit credential is confined to operational writes. A signed-in user can explicitly import reports from their own guest session.
- `orbit.py` serves research, reports, downloads and report chat. Orbit Lens reads sources attached to the current report. The [operator guide](../setup/ORBIT_ADMIN.md) describes earlier client aliases.

## Research execution

`orbit_runner.py` and `orbit_worker.py` run GPT Researcher in a per-job process using bounded provider requests and isolated document inputs. Actual engine events drive the WebSocket. Cancellation terminates that worker, and saved checkpoints support partial report recovery.

Supabase persists authenticated reports and private exports. Guest files expire after 24 hours and may be removed earlier on a host restart. Research admission and request budgets apply within one server process. Before opening the hosted service, validate hosted WSS, provider budgets, and two-account access to private reports and files. [Deployment guide](../deployment/DEPLOYMENT.md)
