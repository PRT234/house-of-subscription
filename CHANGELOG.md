# Changelog

All notable changes to this project will be documented in this file.

## Unreleased

### Added
- Isolated `hos_project.test_settings` and `hos_project.integration_settings` (PostgreSQL 17 + Redis 7) with outbound network blocking (`--disable-socket`) in unit tests.
- Comprehensive backend pytest suite covering authentication, IDOR/access controls, billing calendar cycles, FX conversion, job delivery idempotency (`JobDelivery`), N+1 query bounds, imports/exports, and production settings guards (90%+ branch/statement coverage).
- Frontend Vitest + React Testing Library test suite covering billing helpers, CSV import mapping/normalization, `SubscriptionForm`, settings sections, and `HealthScoreGauge`.
- Playwright end-to-end journey covering signup, subscription CRUD, CSV import, dashboard reconciliation, login, and cascading account deletion.
- Dockerfiles, `compose.yaml`, `compose.test.yaml`, `scripts/bootstrap.py`, `DEVELOPMENT.md`, `OPERATIONS.md`, `SECURITY.md`, `CONTRIBUTING.md`, and ADRs.
- GitHub Actions CI workflow (`.github/workflows/ci.yml`) and Dependabot configuration (`.github/dependabot.yml`).

### Changed
- Upgraded Next.js (`16.5.3`), React (`19.3.1`), Django (`5.2.x`), and migrated JWT handling from `python-jose` to `PyJWT` (`>=2.10,<3`).
- Refactored `frontend/app/(app)/import/page.tsx` and `frontend/app/(app)/settings/page.tsx` into modular hooks and components.
- Centralized backend `Decimal` money calculations, rate limiting, health score, duplicates, and summary aggregation in `backend/subscriptions/services.py`.
- Hardened production settings (`SECURE_HSTS_SECONDS`, `SECURE_HSTS_PRELOAD`, `SECURE_SSL_REDIRECT`, proxy SSL header, `HttpOnly` cookies, Fernet/JWT secret validation) and sanitized error responses.

### Fixed
- Category double counting and redundant summary math in `GET /api/subscriptions/summary`.
- Unreachable scan code in `POST /api/email/scan/{account_id}` and duplicate route registrations.
- Month-end renewal clamping (January 31 -> February 28/29) in frontend date helpers.
- Duplicated currency rendering on `frontend/app/(app)/analytics/page.tsx`.
- Daily cron workflow failure propagation via `curl --fail-with-body`.
