# Optional AG2 compatibility workflow

This inherited GPT Researcher integration uses AG2 as an alternative orchestration
layer. The backend import resolver still references `multi_agents.ag2.main` if the
primary workflow cannot be imported, so this source is retained for compatibility.
It is not the standard TZ Orbit deployment path and has not received live acceptance
in the current release. Its optional dependencies are not installed by Render's
production requirements; retaining code does not enable a fallback provider or
create a paid service. Do not use it to bypass production readiness errors.

Its local modules and task.json are dependencies of that entry point. For normal
operation use `python run.py` and the existing LangGraph Multi-Agent mode. See the
[parent workflow guide](../README.md) and [attribution](../../docs/security/ATTRIBUTION.md).
