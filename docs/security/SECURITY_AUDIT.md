# Security audit

Git index checks found no entries in the root .env, .venv, outputs or data paths. Representative paths under them are ignored. This check does not cover historical commits or arbitrary secret locations. Keep a secret scan and dependency advisory scan in the deployment gate.

The Windows smoke test returned 401 for anonymous report and export requests. Offline tests exercise JWT, session, origin, ownership and private access boundaries using mocked transport. Verify real RLS, Storage and ownership with two existing staging accounts. Include application and direct authenticated Supabase access in acceptance. Existing service credentials remain limited to server audit writes and reviewed imports.

Review CSP/XSS, upload processing, outbound URL and MCP controls, and subscription privileges as part of release acceptance. The process-wide research cap supplements the existing same-user guard. It does not impose a monthly budget, cap each provider request category or coordinate multiple processes.
