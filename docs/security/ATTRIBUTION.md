# TZ Orbit attribution and license inventory

TZ Orbit customizes the open-source GPT Researcher engine with its own workspace,
account/guest isolation, private persistence, operating safeguards and release
configuration. It does not claim the inherited research engine was developed
from scratch. Preserve `gpt_researcher` imports and compatible distribution names.

| Included component | License/notice retained |
| --- | --- |
| GPT Researcher engine and inherited source | Root Apache-2.0 LICENSE; original author/copyright and source provenance retained |
| Bootstrap 4.5.2 | MIT; Twitter and Bootstrap Authors notices in frontend/vendor/LICENSE.bootstrap |
| DOMPurify 3.2.6 | Apache-2.0 or MPL-2.0 alternatives; full supplied notice in frontend/vendor/LICENSE.dompurify |
| Showdown 1.9.1 | Supplied three-clause BSD-style notice, including Markdown attribution; frontend/vendor/LICENSE.showdown |
| Font Awesome Free 6.5.1 | Supplied icon CC BY 4.0, font SIL OFL 1.1 and code MIT notices; frontend/vendor/LICENSE.fontawesome |
| Contributor Covenant text | Attribution retained in CODE_OF_CONDUCT.md |

Vendor licenses, embedded asset notices and the root LICENSE are preserved byte
for byte during cleanup. Historical upstream citation metadata remains explicitly
labeled as engine attribution, not the TZ Orbit product identity.

[Production dependency declarations](DEPENDENCY_LICENSE_INVENTORY.json) cover all
110 pinned production packages using installed distribution metadata. Each record
states the pin, inspected metadata version, license declaration and license-file
names. No declaration was missing in this inventory. These are package-maintainer
declarations, not a legal compatibility opinion or a replacement for full terms.
Dependencies are installed by pip rather than bundled in the source ZIP; their
license files remain in their installed distributions. Recheck obligations when
redistributing dependency binaries or modifying vendored code. The root project's
license does not replace third-party licenses.

Required upstream repository/license links and technical integration references
are retained. Sponsorship promotions, contributor rolls and inherited ownership
configuration are not required for product identity and are not part of this release.
