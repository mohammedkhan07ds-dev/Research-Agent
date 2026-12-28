# Explicit legacy import

Startup, signup and first login never claim legacy records. Existing reports, uploads and exports remain untouched. Do not assign a mixed-owner archive to the first account.

1. Independently back up archive, documents, exports and database. Source checkpoint `.migration/tz-orbit-20261204-170400/source-checkpoint.zip` excludes credentials and research data.
2. Complete Supabase setup. Verify the intended destination email and copy its Auth UUID. Confirm the destination is entitled to every report in the selected source; split mixed-owner archives deliberately.
3. Run a dry run, replacing the UUID below with the approved destination:

```powershell
Set-Location C:\Users\moham\research_agent\gpt-researcher
.\.venv\Scripts\python.exe scripts/import_orbit_archive.py --source data/reports.json --destination-user 11111111-1111-4111-8111-111111111111 --dry-run
```

Dry-run validates local structure and creates a timestamp/UUID backup and SHA256 manifest under ignored `.migration/private-imports`. It makes no cloud writes or destination lookup and cannot prove cloud readiness.

4. Review count/hash/destination. With the server-only service credential configured, explicitly run the same command without `--dry-run`. The CLI checks the destination through Auth admin API and requires confirmed email before writes.
5. Optionally add `--preferences-json <path>` for explicitly exported validated preferences. Browser settings and a shared legacy documents folder are never automatically assigned; re-upload selected original documents as the intended owner.
6. Inspect validation.json. Equal-content destination IDs are skipped; changed-content conflicts are not overwritten. Atomic report saves preserve timestamps/conversations, copy eligible exports to private Storage, record provenance hashes and verify report/chat read-back. Failures return nonzero with per-record codes. Original files are never deleted.
7. Check counts/text/chat/citations/exports as destination, then cross-account denial as another account. Keep backups until acceptance. No actual cloud import was run during implementation.

Each report is transactional; the whole archive plus Storage uploads is not. Failed attempts may leave private unreferenced objects requiring reviewed administrator cleanup. Successful records skip on rerun; inspect conflicts before manual correction. No automatic destructive rollback exists; restore independently retained backups when required.
