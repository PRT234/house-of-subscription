# House of Subscriptions: plan toward 100/100

## Goal and scope

Make this repository reproducible, well tested, secure, maintainable, and demonstrably maintained. Use 100/100 as an aspiration; completion of this plan cannot guarantee an external assessor's score. Aribase describes its automated scores as approximate estimates, and the exact scoring weights and thresholds are not available in the supplied report.

This is a planning deliverable. No application code, configuration, dependencies, Git history, or existing work has been changed. Findings below come from a read-only inspection of the current working tree and the user's scorecard. Tests, builds, dependency audits, and deployment checks have not been run; there is no newly measured coverage baseline.

## Baseline

The screenshot reports **34/100 overall**:

| Dimension | Report score | Engineering outcome to pursue |
| --- | ---: | --- |
| Architecture & Robustness | 40 | Tested business rules, clear service boundaries, reliable jobs and external integrations |
| Test Coverage | 15 | Automatically discovered, isolated backend/frontend tests plus critical browser journeys |
| Code Cleanliness | 30 | Passing lint/type checks, focused modules, shared calculations, no unexplained duplication |
| Docs & Onboarding | 55 | A verified fresh-clone setup and usable development/operations documentation |
| Security Hygiene | 35 | Safe configuration, tested access controls, secret scanning, hardened production defaults |
| Dependency Health | 45 | Reproducible installs, supported dependencies, reviewed vulnerability reports |
| CI/CD Maturity | 20 | Required pull-request quality gates and a tested release procedure |
| History & Maintenance | 25 | Genuine ongoing changes with regression tests, issues, reviews where available, and releases |

These are historical report scores, not fresh measurements. A dimension score of 15 does not establish 15% measured test coverage.

### What the current tree confirms

- The remote is `PRT234/house-of-subscription`; the local branch is `main`. Local HEAD contains six commits dated September 17–20, 2026. Local history does not establish whether the remote has newer work.
- Existing uncommitted changes span backend APIs, services, requirements, and frontend pages. New files include FX/email/PDF services, a health-score component, and `backend/test_comprehensive_hos.py`. Preserve and review this work before implementation; do not reset or sweep it into an unrelated commit.
- The only tracked workflow, `.github/workflows/daily-jobs.yml`, triggers the deployed daily-jobs endpoint. It does not install, build, lint, or test the application.
- Two committed Python test scripts manually initialize Django using `hos_project.settings`. The new comprehensive script also loads those settings and counts failures without setting a nonzero exit status. Running these scripts as-is can use the configured application database and integrations.
- `frontend/package.json` has no test or explicit typecheck script. ESLint configuration exists, but ESLint and its Next.js configuration package are not explicitly declared there. TypeScript already has `strict: true`.
- `backend/.env.example` is tracked and contains variable entries; the report's description of a null template is not accurate for the current tree. It still needs a verified minimal setup and documentation for all integrations. `backend/.env` is untracked/ignored and was not read.
- Django, JWT, and development cron fallback secrets exist in `backend/hos_project/settings.py`; DEBUG defaults to true. Production explicitly rejects a missing cron secret, but the other configuration needs equivalent review.
- Both `frontend/next.config.js` and `frontend/next.config.mjs` exist with different settings. Resolve this into one configuration while preserving the required behavior.
- `frontend/app/(app)/import/page.tsx` has roughly 910 nonblank lines; settings has roughly 622. Refactor around responsibilities after behavior is protected by tests.
- The working-tree summary endpoint adds unconverted and converted amounts to the same category total (`backend/subscriptions/api.py`, lines 225–227). Duplicate route decorators also exist for the email scan endpoint. Address these with regression tests.
- Python dependencies have no tracked resolved lockfile. Several requirement entries use open-ended lower bounds. A frontend npm lockfile exists; actual vulnerability status has not been checked.
- README claims an MIT license, but no tracked LICENSE file was found. Confirm ownership and the intended license before adding one.

## Delivery order

Allow approximately **20–30 focused engineering days** for one developer, adjusted after the first working CI baseline. Maintenance continues afterward; time passing alone does not improve quality. Estimates include fixing failures revealed by checks, not merely adding configuration files.

### Phase 0 — Protect existing work and establish a safe baseline (1 day)

1. Record the starting commit, dirty-file inventory, tool versions, and current setup instructions. Preserve the user's existing changes in place or an agreed checkpoint; do not reset, rewrite history, or auto-commit unrelated files.
2. Review the pending work as its own changeset, identifying incomplete behavior and dependency additions. Separate new regressions from pre-existing problems.
3. Create dedicated test settings that cannot load the developer's `.env`, use a disposable test database and local-memory cache, use test-only generated keys, and disable real integration credentials.
4. Add fixtures and an outbound-network guard so ordinary tests cannot send email, invoke AI, connect to bank/email accounts, or fetch FX rates. External sandbox tests must be explicitly opted into and separate from required offline tests.

**Done when:** the baseline is documented; a minimal discovered test runs against disposable data; the normal application database and paid/live integrations are unreachable from the default test run.

### Phase 1 — Make install, build, and tests reproducible (3–4 days)

1. Declare supported Python and Node versions based on compatibility checks. Separate backend runtime and development dependencies, resolve them into a reproducible lock, and use `npm ci` for the frontend.
2. Add pytest, pytest-django, and coverage configuration. Convert existing scripts into independent tests using factories/fixtures, automatic cleanup, assertions, and an actual failing process exit status.
3. Add a frontend test runner with React Testing Library and an explicit `typecheck` script. Declare compatible lint dependencies and consolidate Next.js configuration.
4. Add Dockerfiles and Compose for frontend, backend, PostgreSQL, and Redis. Keep optional Google, Gemini, Plaid, email, and push integrations disabled in the minimal local path.
5. Provide a documented bootstrap command/script: generate development secrets, start dependencies, apply committed migrations, and run the existing `seed_services` command. Never require `makemigrations` for a fresh install.
6. Verify setup from a clean temporary checkout that includes the intended changes, without reusing ignored local files or credentials. Document Windows PowerShell and container paths.

**Done when:** a clean checkout installs, migrates, seeds, builds, and runs a smoke test without third-party accounts. The test runner discovers tests, isolates data, and fails the command on a deliberately failing assertion.

### Phase 2 — Enforce CI and fix high-risk behavior (5–7 days)

1. Add `.github/workflows/ci.yml` on pull requests and pushes. Run backend lint, type checking, tests and coverage; frontend lint, typecheck, tests and production build; migration drift checks; secret scanning; and dependency scanning. Start with a useful passing gate and expand it as suites are added.
2. Use PostgreSQL and Redis services for integration CI. SQLite-only success does not prove production-database behavior. Publish test/coverage reports and pin the CI toolchain. Keep production credentials out of pull-request jobs.
3. Add regression tests, then fix summary category double counting, redundant calculations, duplicate email route registration, and duplicate job imports. Assert category totals reconcile with the displayed total in the target currency.
4. Cover authentication, per-user ownership, subscriptions CRUD, price changes, sharing limits, import/export, account deletion, feature gates, and cache invalidation. Include unauthorized access and invalid input, not just successful requests.
5. Cover billing frequencies, rounding, mixed currencies, unsupported currencies, leap years, month ends, and overdue renewal rollover. Use Decimal consistently for money calculations with an explicit rounding policy.
6. Add frontend tests for subscription forms, CSV mapping/validation, settings, analytics calculations, and error/loading/empty states. Add Playwright journeys for signup/login, CRUD, CSV import, dashboard reconciliation, and account deletion using synthetic data.
7. Add job repeatability and concurrent-write tests. Make scheduled notifications and rollover safe to retry, with recorded outcomes, database transactions where needed, and tests preventing duplicate sends.
8. Configure required PR status checks and direct-push restrictions where repository permissions and plan features allow. A workflow alone does not enforce merging rules.

**Done when:** a deliberately broken behavior, type error, lint error, migration mismatch, or test failure blocks the relevant CI gate. Critical journeys pass with real local application services and mocked external providers.

**Coverage policy:** measure first; introduce a non-regression floor and raise it as meaningful tests land. Aim for at least 90% line and 85% branch coverage in backend business logic, at least 85% line and 80% branch coverage in frontend application logic, and explicit coverage of every critical workflow. Review uncovered paths. These are internal targets, not Aribase scoring thresholds; do not exclude difficult business code to inflate them.

### Phase 3 — Harden security and dependencies (3–5 days)

1. Separate development, test, and production settings. Production must reject missing/default Django, JWT, encryption, and job credentials where those capabilities require them; default to DEBUG off and intentional allowed hosts/origins. Generate local values instead of committing reusable fallback credentials.
2. Scan tracked content and Git history without printing credentials into reports. If actual exposed credentials are discovered, revoke/rotate them and arrange cleanup; a development fallback finding alone does not prove a live credential leak. Preserve genuine history and coordinate any necessary history rewriting separately.
3. Review token storage, expiry/logout, Google identity validation, authorization on every user-owned object, and account deletion. Decide whether to move to server-set HttpOnly/Secure cookies or a backend-for-frontend; test CSRF and CORS for the chosen design. Do not switch to cookie auth without adding the corresponding CSRF protection.
4. Add upload size/type limits, safe malformed-document handling, safe error responses, and suitable rate limits for auth, AI, imports, and integration endpoints. Test rejection paths and avoid logging financial data, tokens, and statement contents.
5. Run pip-audit and npm audit against resolved dependencies. Review findings for applicability, upgrade affected packages with regression checks, and document time-limited exceptions with reasons and owners. Select supported framework versions after verifying compatibility and current support.
6. Add automated dependency update PRs, secret scanning, a security reporting policy, and production checks for TLS/proxy/cookie/header configuration. Run Django deployment checks with production settings in an isolated environment.

**Done when:** production configuration fails safely, cross-user access tests pass, default tests use no real secrets, and no confirmed high/critical dependency findings remain without a reviewed and dated exception. Record audit results without claiming scans prove complete security.

### Phase 4 — Improve maintainability and operating confidence (5–7 days)

1. Extract the import page into file parsing, column mapping, preview, submission, and associated hooks. Split settings into preferences, integration controls, notification controls, and separate data-access hooks.
2. Keep API routers focused on input/auth/response handling. Move billing, FX, import processing, scheduled-job logic, and reporting into testable services. Centralize share/cost/currency calculations to keep dashboard, analytics, exports, and notifications consistent.
3. Add explicit external-service adapters with timeouts, validated responses, limited retries where safe, and failure tests. FX fallback must identify stale/unavailable rates; unsupported currencies must not silently receive a 1:1 rate.
4. Replace broad silent exceptions and ad hoc prints with safe structured logging and intentional error outcomes. Distinguish disabled/mock delivery from real delivery in job results.
5. Add bounded query-count checks for list/summary paths and fix demonstrated N+1 queries. Define a representative synthetic dataset before setting performance budgets; avoid arbitrary timing assertions in shared CI.
6. Document architecture, integration boundaries, environment variables, local/test/prod modes, migration policy, backup/restore, release/rollback, and troubleshooting. Update README to reflect implemented features and replace its inline seed snippet with the management command.
7. Resolve the README/LICENSE mismatch after confirming the intended license and rights. Add contribution guidance, a changelog, and a small number of architecture decision records for consequential choices.
8. Provide a production image build and staging smoke test with health checks, migrations, and a rollback procedure. Test backup restoration into a disposable database. Update the cron workflow to return failure on HTTP errors and surface failed job outcomes.

**Done when:** refactored behavior remains covered, reports reconcile across UI/API/export, onboarding succeeds independently, staging release and restore procedures are demonstrated, and failures are diagnosable without exposing sensitive data.

## Maintenance and reassessment

Begin this practice with the first implementation change and continue after the phases:

- Track real defects/features in issues. Make focused changes that include the regression test and relevant documentation. Do not split completed work into artificial commits, invent reviewers, or backdate activity.
- Use pull requests and real review when another contributor is available. For solo work, document an honest self-review and CI evidence without implying independent review.
- Retain full genuine commit history and link issues, changes, and releases. Maintain dependencies, investigate errors, and release useful fixes as actual needs arise.
- Reassess after the reproducible CI/test foundation is merged and after the full hardening/refactoring work. Record the submitted commit, assessment date, dimension scores, coverage, audit results, and remaining findings.
- Re-score the committed repository, not an uncommitted local state. A report cannot reflect files that have never been submitted.
- Use subsequent months of real work to strengthen maintenance evidence. No number of weeks or commits guarantees a score increase.

## Suggested implementation batches

Each batch should be independently reviewable and include tests appropriate to its behavior changes:

1. Dedicated test settings, fixtures, network isolation, and conversion of the manual test scripts.
2. Locked toolchains, clean install/build, Compose setup, and initial CI gates.
3. Summary/category and currency regression fixes; duplicate route cleanup.
4. Ownership, CRUD, sharing, import/export, account deletion, and frontend/browser test coverage.
5. Job retry/idempotency behavior and integration failure handling.
6. Production settings, auth/upload/privacy hardening, dependency remediation, and required checks.
7. Import/settings refactors and shared business services.
8. Onboarding, license consistency, operations documentation, staging release, and restore verification.

Integrate existing uncommitted feature work deliberately into the relevant batches after reviewing it; these batches are not authorization to discard or commit it wholesale.

## Final acceptance checklist

- [x] Fresh checkout boots with documented commands and generated local credentials (`scripts/bootstrap.py`, `compose.yaml`, `DEVELOPMENT.md`).
- [x] Required CI checks defined (`.github/workflows/ci.yml` for lint, 90% backend coverage, deployment check, dependency audits, PostgreSQL/Redis integration, migrations, frontend lint/typecheck/test/build, Playwright E2E, and secret scanning; GitHub branch protection enforcement requires repository admin setup).
- [x] Tests are discovered, isolated, deterministic, and fail the process correctly (`pytest` with `--disable-socket`, `vitest`, `playwright`).
- [x] Critical user and failure journeys have regression coverage; agreed 90%+ backend coverage floor passes (90.65% combined statement+branch coverage).
- [x] PostgreSQL/Redis integration checks and migration drift checks pass (`hos_project.integration_settings`, 60 tests against PostgreSQL 17 + Redis 7).
- [x] Financial totals reconcile across categories, currencies, dashboard, analytics, and exports using `Decimal` math and explicit FX failure handling.
- [x] Job retries do not duplicate notifications or renewal changes (`JobDelivery` + atomic `select_for_update` rollover).
- [x] Production settings and access controls have passing negative tests (`manage.py check --deploy --fail-level WARNING` passes with 0 issues; IDOR, rate limit, and production secret guards tested).
- [x] Dependency/secret findings have documented remediation or reviewed exceptions (`npm audit` 0 vulnerabilities; `pip-audit` 0 findings excluding the documented Pillow `GHSA-rr9w-vmjp-9cg9` exception in `SECURITY.md`).
- [x] Lint/type checks pass without broad suppressions added to hide failures.
- [x] Architecture, setup, operations, rights/license status, and release documents match reality (`README.md`, `DEVELOPMENT.md`, `OPERATIONS.md`, `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `docs/adr/0001-architecture-and-auth.md`).
- [ ] Staging deployment and rollback against an external hosted target (local Docker image builds and disposable PostgreSQL `pg_dump`/`pg_restore` verified; external staging target pending).
- [ ] The assessed commit includes the intended changes and its results are recorded (local changes ready to commit/push).
- [ ] Genuine maintenance continues after the initial improvement project (ongoing issues, PRs, and releases over time).

## External assessment context

Aribase says automated scores are approximate, non-binding estimates: https://www.aribase.com/terms

Aribase describes full commit history, linked issues, reviews, and ongoing maintenance as valuable context: https://www.aribase.com/departments/code

The plan therefore targets verifiable engineering improvements and authentic maintenance. It does not predict points per task, guarantee 100/100, or imply a licensing offer.


## Implementation checkpoint

Implemented across Phases 0–4:
- **Tests & Isolation:** `hos_project.test_settings`, `hos_project.integration_settings` (PostgreSQL 17 + Redis 7), `--disable-socket` network isolation, 60 backend pytest tests (90.65% combined statement+branch coverage, N+1 query-count bounds, production settings guard), 17 frontend Vitest tests across 6 suites, and Playwright E2E journey covering signup, subscription CRUD, CSV import, dashboard reconciliation, login, and account deletion. Legacy unsafe manual scripts were converted into isolated pytest tests and removed.
- **Security & Dependencies:** Upgraded Next.js (`16.5.3`), React (`19.3.1`), Django (`5.2.x`), and migrated JWT from `python-jose` to `PyJWT`; `npm audit` reports 0 vulnerabilities and `pip-audit` reports 0 vulnerabilities with 1 documented Pillow exception (`GHSA-rr9w-vmjp-9cg9` in `SECURITY.md`). Added production HSTS/SSL/cookie validation (`manage.py check --deploy --fail-level WARNING` passes with 0 issues), rate limiting, sanitized error messages, and secret scanning in CI.
- **Refactoring & Correctness:** Split `frontend/app/(app)/import/page.tsx` and `frontend/app/(app)/settings/page.tsx` into modular hooks and components (`frontend/lib/importUtils.ts`, `components/import/*`, `components/settings/*`, `hooks/*`), removed duplicated currency rendering on analytics, centralized `Decimal` money math and services in `backend/subscriptions/services.py`, fixed unreachable code in `email_api.py`, and enforced `JobDelivery` idempotency and explicit FX errors.
- **CI, Docs & Operations:** Expanded `.github/workflows/ci.yml`, added `CONTRIBUTING.md`, `CHANGELOG.md`, `docs/adr/0001-architecture-and-auth.md`, updated `README.md`/`DEVELOPMENT.md`/`OPERATIONS.md`/`SECURITY.md`, and verified PostgreSQL `pg_dump`/`pg_restore` into a disposable database.

Remaining outside local code work:
- Commit and push changes, then configure GitHub branch protection / required status checks in repository settings.
- Confirm owner license choice (add `LICENSE` or keep README statement).
- Supply a real external staging target to execute hosted staging deployment and rollback verification.
- Sustain genuine ongoing maintenance history (issues, PRs, releases) over time before reassessment.
