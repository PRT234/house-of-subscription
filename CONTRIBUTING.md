# Contributing

Thank you for contributing to House of Subscriptions.

## Workflow

1. Create a focused branch from `main`.
2. Add or update regression tests for every bug fix or behavior change.
3. Keep business logic in backend services (`backend/subscriptions/services.py`, `fx_service.py`) and frontend hooks/components rather than large monolithic pages.
4. Never commit `.env`, credentials, API keys, or local SQLite databases.

## Required Checks Before Opening a PR

### Backend (from `backend/`)

```bash
ruff check accounts subscriptions hos_project tests --select E9,F63,F7,F82,F401
python -m pytest --cov=accounts --cov=subscriptions --cov-branch --cov-fail-under=90
python manage.py makemigrations --check --dry-run --skip-checks --settings=hos_project.test_settings
```

### Frontend (from `frontend/`)

```bash
npm ci
npm run lint
npm run typecheck
npm test
npm run build
```

### Browser E2E (from `frontend/`)

```bash
npm run test:e2e
```
