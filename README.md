# TZ Orbit

**Intelligence without limits. Discover the unknown.**

TZ Orbit is a web workspace for source-based academic research. Ask a question, choose a research mode, and review the resulting report and citations. Its FastAPI backend runs the open-source GPT Researcher engine.

## Features

- Quick, Deep, Professional, and Multi-Agent research. Multi-Agent currently uses web sources.
- Guest research with temporary reports, document uploads, and PDF, Word, or Markdown downloads.
- Optional Supabase sign-in for a private archive, cloud documents, profile, and preferences.
- Orbit Lens for reviewing sources and Orbit Assistant for asking questions about a saved report.

Research reports can contain errors. Check important claims against the cited sources.

## Architecture

| Component | Responsibility |
| --- | --- |
| `frontend/orbit/` | Browser workspace served directly by FastAPI |
| `backend/server/` | Same-origin API and WebSocket, guest sessions, and Supabase-backed private access |
| `gpt_researcher/` and `multi_agents/` | Research engine and report workflows |
| Gemini and Tavily | Generation and search with the default keyword-based configuration |
| Supabase Auth, Postgres, and Storage | Verified accounts, row-level access, and durable private data |

Guest data expires after 24 hours and can disappear sooner if the host restarts. Users can explicitly copy reports from their current guest session into their verified account. Guest file uploads remain temporary.

## Run locally

Use Python 3.12. From the repository root in PowerShell, create a virtual environment if needed and install the deployment dependencies.

~~~powershell
if (-not (Test-Path .venv\Scripts\python.exe)) { py -3.12 -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements-production.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
~~~

Set `GOOGLE_API_KEY`, `TAVILY_API_KEY`, and the settings for your existing Supabase project in `.env`. Use the model settings in `.env.example`. See [Supabase setup](docs/setup/SUPABASE_SETUP.md) for the account and private workspace configuration.

~~~powershell
.\.venv\Scripts\python.exe run.py --port 8002 --diagnose
.\.venv\Scripts\python.exe run.py --port 8002
~~~

Open `http://127.0.0.1:8002`. From another terminal, check the service with `Invoke-RestMethod http://127.0.0.1:8002/api/health`.

## Deploy to Render

Use the `tz-orbit` Blueprint in [render.yaml](render.yaml), which sets a single Python 3.12.16 web service, an HTTPS origin, and health checks at `/api/health`.

~~~sh
# Build
python -m pip install -r requirements-production.txt

# Start
python run.py
~~~

Follow the [deployment guide](docs/deployment/DEPLOYMENT.md) for the GitHub release branch, Render environment variables, and Supabase redirects. Verify hosted research and private report access before publishing the preview URL. See [testing](docs/testing/TESTING.md) for regression commands and [implementation status](docs/history/IMPLEMENTATION_STATUS.md) for completed checks and open gates.

## Compatibility and attribution


See the [TZ Orbit changelog](docs/CHANGELOG.md), [attribution](docs/security/ATTRIBUTION.md) and [repository cleanup report](docs/deployment/REPOSITORY_CLEANUP_REPORT.md).
# Research-Agent
