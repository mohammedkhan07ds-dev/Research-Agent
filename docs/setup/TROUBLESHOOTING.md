# Troubleshooting

Run `python run.py --port 8002 --diagnose` and query `http://127.0.0.1:8002/api/health`. Health reports server startup and configuration presence. Launcher diagnostics also check whether Windows or Linux can resolve the configured Supabase host. Successful DNS resolution still requires separate account and storage checks.

If sign-in reports `supabase_dns_unavailable`, open the existing project in Supabase Dashboard. Compare its Project URL with `SUPABASE_URL` and resume that same project if its status is Paused. Update the URL only if the saved configuration points to the wrong project, then restart Orbit. [Supabase DNS troubleshooting](https://supabase.com/kb/troubleshooting/nxdomain-error-connecting-to-a-supabase-project)

Guests without account cookies can use the workspace while the account service is unavailable. A private browser window provides a guest session without clearing existing sign-in cookies.

For migration_required, compare the actual REST schema and RPC signatures against migrations 0001–0004 and inspect the schema cache. Avoid reapplying migrations blindly. If export upload fails, reopen the report and regenerate its exports. Record correlation IDs and sanitized error codes for interrupted research. For research_capacity_reached, let an active run finish or cancel it through the UI.
