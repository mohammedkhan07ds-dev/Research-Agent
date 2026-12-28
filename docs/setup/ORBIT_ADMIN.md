# TZ Orbit operator guide

Use `python run.py --port 8002` for local startup. The [Render guide](../deployment/DEPLOYMENT.md) covers the production origin, provider settings and account setup.

## Approved MCP integrations

For signed-in research, the operator can register approved HTTPS MCP endpoints in a local `orbit_mcp.json` file. An empty array disables the integrations.

~~~json
[
  {
    "name": "approved-research",
    "enabled": true,
    "connection_url": "https://research.example.org/mcp",
    "header_env": {"Authorization": "ORBIT_RESEARCH_AUTH_HEADER"}
  }
]
~~~

Keep the complete authorization header value in the named server environment variable. Keep personal tokens, endpoint configuration, and user data out of Git. The workspace can test an approved connection from Settings. Guests can use web and uploaded sources. Multi-Agent currently supports web research.

## Compatibility

The active API is `/api/orbit` and the research WebSocket is `/ws/orbit`. Earlier signed-in clients can still use `/api/nexus` and `/ws/nexus` under the same authentication checks. The old asset URLs map to the matching Orbit assets, and the old Python module path remains an import alias. Keep existing report IDs and local preference keys when moving workspaces. The loader reads `nexus_mcp.json` when `orbit_mcp.json` is absent.

Historical implementation notes are in [docs/history](../history). For existing data exports or imports, follow [the archive migration guide](MIGRATION_GUIDE.md).
