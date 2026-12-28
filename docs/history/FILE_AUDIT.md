# TZ Orbit source and compatibility audit

The pre-change local source checkpoint is `.migration/orbit-stability-before-20261204-224914.zip`.
It excludes actual environment files, saved research, uploads, exports and Git
data. The Git tip is upstream GPT Researcher. It does not contain a known-good
committed copy of the uncommitted TZ Orbit application, so no rollback was made.

| Class | Decision |
| --- | --- |
| Application entrypoint and configuration | Keep `run.py`, `main.py`, `.env.example` and `requirements-orbit.txt`. The last file replaces `requirements-nexus.txt`; psycopg is no longer required by the app. The local interpreter was not modified. |
| Application production modules | Move the main routes to `backend/server/orbit.py`, prompts to `backend/chat/orbit_prompts.py`, PDF rendering to `backend/orbit_pdf.py` and research modes to `backend/orbit_profiles/`. |
| UI and required assets | Move the active HTML, JS, CSS and dynamic media to `frontend/orbit/`. Keep the original theme styles byte-for-byte. Remove the credit widget and membership page. |
| Compatibility | Preserve the legacy API and WebSocket paths as aliases, the old static mount, the Python route-module alias and existing archive/session identifier formats. This lets old clients and saved reports continue to work through the same auth boundary. |
| Removed code | Remove `backend/server/orbit_credits.py`, `frontend/nexus/credits.js` and `frontend/nexus/membership.html`; the active routes, admission calls and diagnostics no longer depend on them. |
| Tests and tooling | Rename Orbit-specific test files and browser harnesses. Remove two tests for the retired credit service and `scripts/migrate_nexus_frontend.py`, which rebuilt the former workspace from the old design source and had no callers. Retain auth, worker, route, export, upstream and archive tests. |
| Database history | Preserve all seven SQL files and existing data. No live SQL was executed and no cleanup migration was added. The legacy credit setup guide moved to `docs/history/` and is historical. |
| Other material | Keep upstream engine packages, licenses, alternate provider implementations, model assets, plugin entry points, design references, old evidence and developer utilities whose consumers were not established. No broad untracked-file deletion. |

```text
run.py / main.py
backend/
  server/orbit.py, orbit_auth.py, orbit_workspace.py, orbit_runner.py, orbit_worker.py
  chat/orbit_prompts.py
  orbit_profiles/
  orbit_pdf.py
  report_type/
frontend/orbit/
gpt_researcher/
multi_agents/
supabase/migrations/
tests/
scripts/
docs/history/
```

This audit covers the removed and renamed application components and known
runtime references. It does not certify that every upstream, historical or
uncommitted file in the repository is unused or safe to remove.
