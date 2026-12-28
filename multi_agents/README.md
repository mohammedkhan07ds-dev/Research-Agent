# TZ Orbit Multi-Agent workflow

The active Orbit server calls the LangGraph workflow in `main.py` through
`backend/server/multi_agent_runner.py`. Start the application with `python run.py`;
select Multi-Agent from the existing workspace. This is not a separate web service.

The workflow plans sections, researches evidence, reviews/revises drafts, synthesizes
and exports the report. Failed sections retain honest partial results. Collected
source metadata is forwarded before synthesis; citation checking does not establish
semantic truth. Model/search budgets, timeouts and bounded section concurrency
limit resource consumption. Multi-Agent supports web sources in the Orbit UI.

`task.json` and the agent modules are runtime dependencies. `agent.py` and
`langgraph.json` remain for the compatible graph entry point and regression coverage.
The optional [AG2 compatibility workflow](ag2/README.md) remains because the backend
resolver references it as a fallback import. Its dependency extra is not installed
by the production requirements. Do not delete these modules solely because they
are unused in a typical successful LangGraph run.

The engine is inherited from GPT Researcher, with TZ Orbit reliability/isolation
changes. See [attribution](../docs/security/ATTRIBUTION.md),
[production environment](../docs/deployment/ENVIRONMENT.md) and
[test instructions](../docs/testing/TESTING.md). The preserved standalone entry
points are technical compatibility tools; the application entry point is run.py.
