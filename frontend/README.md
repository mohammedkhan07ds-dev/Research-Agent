# TZ Orbit frontend

The active cinematic workspace is in `orbit/`. FastAPI serves it alongside the
API and WebSocket from one origin. Browser dependencies and their licenses are
in `vendor/`. The legacy static client remains for protected compatibility;
it is not a separate public deployment or an authentication bypass.

Use `python run.py --port 8002` locally and `python run.py` in production.
There is no Node build or separate frontend hosting step for this release.
See the [project README](../README.md), [deployment runbook](../docs/deployment/DEPLOYMENT.md)
and [test instructions](../docs/testing/TESTING.md).

TZ Orbit builds on the open-source GPT Researcher engine; the root README and
LICENSE retain upstream attribution. Internal names and compatibility aliases
are not claims that the engine was developed from scratch.
