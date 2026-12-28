# TZ Orbit changelog

## Unreleased

- Remove superseded phase notes, inherited issue templates and seven unreferenced
  legacy avatar images after dependency checks; preserve all research/auth/security
  tests, compatibility modules, migrations and license notices.
- Inventory release files and pinned dependency license declarations. Keep production
  requirements separate from test tooling and exclude local/generated artifacts.

- Prepare the independent TZ Orbit preview for a manual GitHub and Render release.
- Use Orbit names in the active workspace and operator documentation. Preserve existing report IDs, preferences and integration aliases.
- Document guest research, private Supabase archives, and production setup in the root README.

## 2026-12-04 â€” TZ Orbit V2 refinement

- Added sentence-style research configuration, in-context document management, light/dark/system appearance, and safer MCP preference controls.
- Simplified top-level navigation and retained the original cinematic landing experience.
- Added the workspace marks and favicon.
- Added the Orbit Assistant server-side system prompt and report chat-clear endpoint.
- Added a standalone figures gallery/viewer, source filtering, assistant suggestions, and focused regression tests.
- Recorded the UI work and test results in [the development archive](history).

## 2026-12-04 â€” TZ Orbit V2.1 reliability and polish

- Added viewport-aware glass dropdowns, an accessible document attachment manager, file progress/retry feedback, and activity-linked source pulses.
- Added lifecycle stages, structured WebSocket and research API errors, recovery from corrupted archives, and frontend error notifications.
- Bounded Gemini request retries/timeouts and added a one-retry Tavily policy with jitter and safe Retry-After handling; authentication failures are not retried.
- Expanded offline regression coverage for failures, partial reports, cancellation and archive integrity; no provider retry or provider switch is performed automatically.
