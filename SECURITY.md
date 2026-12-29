# Security

Report suspected vulnerabilities privately through GitHub security advisories for this repository. Do not post credentials, financial statements, or personal data in public issues.

Run `npm audit` in frontend and `uvx pip-audit -r backend/requirements.lock --no-deps --disable-pip` after dependency changes. Never use production credentials or databases for tests.

## Reviewed dependency exception

CVE-2026-137940 / GHSA-rr9w-vmjp-9cg9 affects Pillow 13.0.0 ImageMath integer division/modulo. No patched version was available at the 2026-12-29 audit. This application does not call ImageMath or accept TIFF/image arithmetic inputs; Pillow is required by PDF rendering dependencies. Retain the finding in audit output. Repository maintainers must review by 2027-01-29 or immediately when a fix is published. This exception does not cover other Pillow findings.
