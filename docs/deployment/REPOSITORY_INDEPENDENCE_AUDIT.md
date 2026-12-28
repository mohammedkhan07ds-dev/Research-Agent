# TZ Orbit repository independence audit

Date: 10 December 2026. Result: **PASS for source repository independence**.
This does not replace the separate production readiness gates.

This records the prior branding/independence pass. The subsequent
[file cleanup report](REPOSITORY_CLEANUP_REPORT.md) documents safe removals and
fresh validation for the current archive.

## Scope and changes

Inspected the actual source ZIP and compared it with the local pre-audit copy:
`.migration/independence-audit/TZ-Orbit-source-before.zip`.

- Rebranded the protected legacy static client's title, description, hero,
  favicon, auto-agent image and MCP help text as TZ Orbit. Removed its upstream
  homepage/GitHub/Discord promotion block. Kept its upstream engine attribution
  and copyright notice. Internal JavaScript symbols are unchanged.
- Replaced the obsolete frontend README's upstream demos, missing Next.js setup
  and direct-Uvicorn instructions with the actual TZ Orbit single-service setup.
- Updated vendored-asset documentation to name the application while preserving
  asset provenance, versions and all license texts.
- Added TZ Orbit contributors to package authorship; kept the original engine
  author and compatibility distribution/import names. No upstream maintainer
  is appointed as an Orbit maintainer or code owner.
- Removed the upstream maintainer's email as the Orbit Code of Conduct reporting
  destination. Independent repository administrators must configure their own
  private reporting contact. Preserved Contributor Covenant attribution.
- Labeled archived upstream citation metadata as historical engine attribution,
  not the citation identity of TZ Orbit.
- Removed obsolete Docker Dependabot configuration and a nonexistent Next.js
  asset entry from .gitattributes. Kept the existing test-only CI workflow.

No files were deleted. No working research logic, auth boundary, provider settings,
user data, active cinematic UI files or frozen styles were changed.

## Archive verification

The regenerated ZIP contains no .git directory/file, Git objects/history bundles,
remote config, submodule config, CODEOWNERS, FUNDING file or inherited owner rules.
The only workflow is `.github/workflows/tests.yml`; it runs checks and does not
publish packages, images or releases. There is no inherited package publisher
configuration. The Python build system and project metadata remain because they
are required for package installation and compatibility.

README.md has TZ Orbit branding and no obsolete upstream badges, sponsorship,
donation, social/community promotions or contributor roll. Promotion-link
scanning across released HTML, Markdown, YAML and TOML found no upstream promotion
links. Social/video URLs in search-parser test fixtures are technical test inputs;
vendor license/provenance URLs are legal/technical references, not promotions.

Retained upstream references are intentional:

- Root LICENSE, vendor licenses, copyright notices and README attribution.
- gpt_researcher imports, gpt-researcher distribution/build metadata, engine
  classes/prompts, CLI/SDK compatibility and technical tests.
- Historical implementation/citation records and documented source provenance.
- The Orbit About/attribution surface and upstream engine vulnerability channel.
- Existing Nexus compatibility routes, DOM/style names and browser preference
  keys; these are technical identifiers rather than displayed product branding.

All original root/vendor license files are byte-identical to the pre-audit ZIP.
Every backend, research-engine, multi-agent and active frontend/orbit file is
byte-identical to that ZIP. TZ Orbit explicitly acknowledges the open-source
GPT Researcher foundation; it does not claim the engine was built from scratch.

## Security and regression evidence

The release guard was rerun after changes. It scans allowed source files against
known secret patterns and configured private credential values, excludes runtime
configuration/data/history, then generates a manifest and ZIP. Final artifact
verification also scans the ZIP's contents and compares them with the manifest.
No credential values are printed. This does not prove historical non-disclosure
or detect every possible secret format.

Offline targeted regression used the existing .venv and GPTR_BLOCK_NETWORK=1:
**46 passed, 1 warning in 10.05 seconds** (Orbit security and agent discovery).
No live provider, account, database or cloud actions were needed for this audit.

Final evidence is in ignored `test-results/release/scan.json`, `manifest.json`,
`independence-audit.json` and `independence-tests.txt`. The machine audit includes
the final ZIP SHA256. Full-suite and live application results remain separately
recorded in the [implementation report](FINAL_IMPLEMENTATION_REPORT.md).

## Independent GitHub repository

This is a source-only archive. Extract it to a new empty directory, run `git init`,
and create the first commit there. Add only your fresh private TZ-Orbit remote.
Use GitHub's **New repository**, not Fork or an upstream history import. This
produces an independent history and does not request a fork relationship. Such
relationships are GitHub-side metadata; no GitHub repository was created here.
Do not copy any existing .git directory. The exact commands are in the
[deployment runbook](DEPLOYMENT.md).

No repository was initialized, no Git history/remotes were modified, and nothing
was pushed, published or deployed by this audit.
