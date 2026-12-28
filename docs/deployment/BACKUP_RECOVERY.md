# Backup and recovery

Before a release, verify backup coverage for Postgres and separately copy private Storage objects and their metadata to approved encrypted storage. Include owner mappings and verify object counts and checksums. Keep configuration and secrets in the host's secret store and record the release revision and migration inventory.

Test restoration in an isolated project. Check user-to-owner mapping, RLS, private buckets, report reopening and exports with existing staging accounts. Treat local research cache as temporary. Preserve legacy files and use only the documented, explicit dry run and verified-account import in MIGRATION_GUIDE.md. Restore testing remains outstanding.
