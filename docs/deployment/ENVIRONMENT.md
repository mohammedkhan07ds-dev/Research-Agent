# Production environment

Set the following on Render; never commit values. APP_NAME is not read by the
active launcher and is not required. .env is local and is never rewritten.

| Name | Requirement |
| --- | --- |
| GOOGLE_API_KEY, TAVILY_API_KEY | Required provider credentials |
| FAST_LLM, SMART_LLM, STRATEGIC_LLM | Required `google_genai:gemini-3.5-flash-lite` launcher profile |
| CONTEXT_FILTER, RETRIEVER | `keyword`, `tavily`; no embedding/OpenAI key needed |
| APP_ENV | `production` |
| APP_URL | Exact HTTPS origin, or omit to use Render's RENDER_EXTERNAL_URL |
| PORT | Supplied by Render; explicit --port takes precedence locally |
| ORBIT_AUTH_MODE | `supabase`; local bypass is development loopback only |
| ORBIT_ALLOW_GUESTS | `true` for optional sign-in/public research |
| ORBIT_COOKIE_SECRET | Required unique random secret, 32+ characters; Blueprint generates it |
| SUPABASE_URL | Required HTTPS project origin |
| SUPABASE_PUBLISHABLE_KEY | Required public key; legacy SUPABASE_ANON_KEY alias supported |
| SUPABASE_SERVICE_ROLE_KEY | Required backend-only operational audit credential |
| LOG_TO_FILE | `false` for Render logs |

## Optional safeguards and integrations

Blueprint defaults: ORBIT_MAX_ACTIVE_RESEARCH=1,
ORBIT_MULTI_AGENT_SECTION_CONCURRENCY=1, MAX_SCRAPER_WORKERS=4,
ORBIT_GUEST_RUNS_HOURLY=4, ORBIT_GLOBAL_RUNS_HOURLY=12,
ORBIT_GLOBAL_ASSISTANT_HOURLY=20, ORBIT_WORKER_MODEL_BUDGET=65,
ORBIT_WORKER_SEARCH_BUDGET=70. These limits bound requests, not credits or billing.
A lower budget may produce an honest partial report; measure hosted completion.

ORBIT_ASSISTANT_HOURLY_LIMIT bounds account Assistant usage; guest caps are stricter.
ORBIT_MULTI_AGENT_SECTION_TIMEOUT and LLM_TIMEOUT bound model work. Keep bounded
retries enabled by the launcher. GROQ_API_KEY alone does not select a fallback;
ORBIT_MULTI_AGENT_FALLBACK_LLM must name a separately verified `groq:model`.
No unconfigured fallback or OpenAI provider is enabled by this profile.

ORBIT_TRUSTED_PROXIES is optional and must contain verified IPs/CIDRs only.
DOC_PATH and ORBIT_GUEST_DATA_DIR select local temporary directories, not permanent
cloud archives. ALLOW_PRIVATE_URLS must remain unset/false in production.
The launcher sets RESTRICT_CLIENT_MCP_STDIO=true and ORBIT_BOUND_PROVIDER_RETRIES=1.
Do not add ORBIT_CREDIT_DATABASE_URL or any credit configuration.

Rotate any provider, Supabase, OAuth or signing credential known to have been
exposed. A fresh release archive excludes local secrets and inherited Git history;
this does not establish historical non-disclosure. Store deployed secrets solely
in service settings, and do not reuse local QA fixture signing secrets.
