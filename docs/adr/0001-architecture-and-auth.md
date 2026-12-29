# ADR 0001: Runtime Architecture, Auth, and Financial Calculation Policy

- **Status:** Accepted
- **Date:** 2026-12-29

## Context

House of Subscriptions is a privacy-focused personal finance application with a Next.js App Router frontend and a Django + Django Ninja REST backend. Prior iterations mixed development fallbacks with production settings, used floating-point arithmetic in summary endpoints, and lacked isolated test environments.

## Decisions

1. **Separated Settings Modules:**
   - `hos_project.settings`: development/production runtime configuration. Enforces explicit `DJANGO_SECRET_KEY`, `JWT_SECRET`, `ENCRYPTION_KEY`, `CRON_SECRET_KEY`, and TLS/HSTS headers whenever `DEBUG=False`.
   - `hos_project.test_settings`: disposable in-memory SQLite + `LocMemCache` with `RATE_LIMIT_ENABLED=False` and `--disable-socket` in `pytest.ini`. Never loads `.env`.
   - `hos_project.integration_settings`: disposable PostgreSQL 17 + Redis 7 configuration for CI and container integration verification.

2. **Decimal Monetary Policy & Explicit FX Failure:**
   - Backend subscription amounts, split shares (`net_user_share`), and normalized monthly/annual aggregates use `decimal.Decimal` with `ROUND_HALF_UP` to 2 decimal places.
   - Missing or unreachable exchange rates fail explicitly (`422` / `503`) rather than silently defaulting to a `1:1` rate.

3. **Idempotent Scheduled Deliveries:**
   - Daily notification sends (`email`, `push`) claim a deterministic SHA-256 identity key in `subscriptions_jobdelivery` (`JobDelivery`) before invoking the external provider. Ambiguous failures remain `pending` so retries do not duplicate user alerts.

4. **JWT Authentication:**
   - `PyJWT` (`HS256`) replaces `python-jose`, removing the unmaintained `ecdsa` dependency. Auth endpoints apply cache-backed rate limiting when `RATE_LIMIT_ENABLED=True`.

## Consequences

- Tests cannot touch live developer databases or external third-party APIs by accident.
- Production deployments fail fast at startup if required cryptographic keys or TLS settings are missing.
- Financial totals reconcile deterministically across summaries, category breakdowns, PDF exports, and monthly reports.
