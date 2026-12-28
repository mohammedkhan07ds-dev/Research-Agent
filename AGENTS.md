# TZ Orbit workspace instructions

- Preserve finalized cinematic UI. Existing pages permit approved branding and compact account controls only. New account/auth styles must be scoped; preserve styles.css and integration.css.
- Preserve .env, research files, uploads, exports and provider settings. Never print credentials. Do not automatically apply SQL, create live accounts, import archives or enable paid services.
- Supabase auth defaults to fail closed. Local bypass is explicit development/loopback only. Never open legacy routes or /outputs around the auth boundary.
- Derive owners from verified backend sessions. Ordinary data uses user JWT + RLS; service credentials are restricted to reviewed server audit writes and explicit verified-destination imports.
- Preserve GPT Researcher and saved research formats. Use Orbit naming for active code and retain documented compatibility aliases for existing clients. Unknown usage stays unknown; do not invent plan limits, prices or billing metrics.
- Use existing .venv. Set GPTR_BLOCK_NETWORK=1 for regression tests and exclude the two live logging tests documented in TESTING.md. Run browser harnesses serially with isolated QA data. Mocked tests do not establish live RLS/Auth success.
- Update IMPLEMENTATION_STATUS.md with actual results and external gates. Startup remains python run.py, including --port 8002. Do not delete saved research to resolve a test.

- Credits are discontinued. Preserve historical SQL; never require a credit database or reintroduce billing.
- Prepare releases with `python scripts/prepare_orbit_release.py`; review its archive/manifest before publication. Do not initialize, push or deploy without explicit authorization.
