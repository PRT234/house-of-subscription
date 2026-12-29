# Development and checks

Use Python 3.12 and Node 22. See [QUALITY_IMPROVEMENT_PLAN.md](./QUALITY_IMPROVEMENT_PLAN.md) for the quality roadmap and status.

## Local containers (minimal profile)

Run `python scripts/bootstrap.py`, then `docker compose up --build` from the repository root. Open `http://localhost:3000`. This local Compose profile uses SQLite and in-memory cache with optional external integrations (Google, Gemini, Plaid, Resend, Web Push) disabled.

## Backend setup & checks (PowerShell / bash)

From `backend/`, create a Python 3.12 virtual environment and install `requirements-dev.lock`:

```bash
python -m pytest --cov=accounts --cov=subscriptions --cov-branch --cov-fail-under=90
ruff check accounts subscriptions hos_project tests --select E9,F63,F7,F82,F401
```

To seed the known services catalog locally without running `makemigrations`:

```bash
python manage.py migrate
python manage.py seed_services
```

Pytest collects only `tests/` and uses `hos_project.test_settings`, which never loads `.env` or the application database and blocks outbound sockets.

## PostgreSQL & Redis integration checks

Start the disposable test services and run the integration settings suite:

```bash
docker compose -p hos-quality -f compose.test.yaml up -d --wait
```

Then run pytest with `hos_project.integration_settings` (`TEST_DB_PASSWORD=disposable-test-only`, `TEST_DB_PORT=15439`, `TEST_REDIS_URL=redis://127.0.0.1:26389/15`, `--allow-hosts=127.0.0.1`).

## Frontend checks & E2E

From `frontend/`, run:

```bash
npm ci
npm run lint
npm run typecheck
npm test
npm run build
```

For browser E2E against a disposable local backend (`scripts/e2e_server.py`), run:

```bash
npx playwright install chromium
npm run test:e2e
```
