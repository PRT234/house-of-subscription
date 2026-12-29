# 🏠 House of Subscriptions

> A free, privacy-first subscription manager — track, analyze, and optimize every recurring payment.

House of Subscriptions gives you absolute visibility over recurring expenses, impending renewals, hidden subscription creeping, and monthly financial run-rates without invasive bank linking or proprietary data lock-in.

---

## 🛠️ Tech Stack

- **Frontend:** Next.js 16 (App Router), React 19, TypeScript (`strict: true`), Tailwind CSS, Recharts, Lucide Icons
- **Backend:** Django 5.2, Django Ninja (Pydantic v2 OpenAPI endpoints)
- **Database:** PostgreSQL 17 (Neon Serverless compatible) / SQLite (local dev fallback)
- **Caching:** Redis 7 (Upstash Redis compatible) / LocMemCache (local dev fallback)
- **Authentication:** HS256 JWT (`PyJWT`) with custom bearer authorization, Google OAuth support, bcrypt password hashing

---

## 🏛️ Architecture Overview

```text
┌─────────────────────────────────────────────────────────┐
│              Next.js 14 Frontend (Port 3000)            │
│  - App Router (layout, dashboard, subs, calendar, etc.) │
│  - Recharts Visualizations & Glassmorphism UI          │
│  - LocalStorage + Cookie Auth Bearer Token             │
└────────────────────────────┬────────────────────────────┘
                             │ HTTP / JSON (REST API)
                             ▼
┌─────────────────────────────────────────────────────────┐
│             Django 5.1 + Django Ninja (Port 8000)       │
│  - /api/auth/ (signup, login, google, me)               │
│  - /api/subscriptions/ (CRUD, summary metrics, events)  │
│  - JWT Bearer Authentication                            │
│  - 2-Minute In-Memory / Redis Summary Caching           │
└──────────────┬────────────────────────────┬─────────────┘
               │                            │
               ▼                            ▼
┌───────────────────────────┐  ┌───────────────────────────┐
│   PostgreSQL / SQLite     │  │   Redis / LocMemCache     │
│  - Users, Subscriptions   │  │  - Fast metric summaries  │
│  - Audit Events, Services │  │  - Cache invalidation on  │
│  - User Settings          │  │    write mutations        │
└───────────────────────────┘  └───────────────────────────┘
```

---

## 🚀 Getting Started

### 1. Backend Setup

```bash
# Navigate to backend folder
cd backend

# Create and activate virtual environment
python -m venv venv

# On Windows:
venv\Scripts\activate
# On macOS / Linux:
source venv/bin/activate

# Install locked dependencies
pip install -r requirements-dev.lock

# Configure environment variables
cp .env.example .env

# Apply committed migrations (never run makemigrations for a fresh install)
python manage.py migrate

# Seed popular subscription services (Netflix, Spotify, ChatGPT, etc.)
python manage.py seed_services

# Start the Django development server
python manage.py runserver 8000
```

The Django Ninja interactive API documentation will be available at:
`http://localhost:8000/api/docs`

---

### 2. Frontend Setup

```bash
# Navigate to frontend folder
cd frontend

# Install npm dependencies
npm ci

# Start development server
npm run dev
```

Open `http://localhost:3000` in your browser. See [DEVELOPMENT.md](./DEVELOPMENT.md), [OPERATIONS.md](./OPERATIONS.md), [SECURITY.md](./SECURITY.md), and [CONTRIBUTING.md](./CONTRIBUTING.md) for container setup, test suites, deployment checks, and security policies.

---

## 🔐 Environment Variables

### Backend (`backend/.env`)

| Variable | Description | Default |
| :--- | :--- | :--- |
| `DJANGO_SECRET_KEY` | Django secret key for cryptographic signing | change-me-in-production |
| `DEBUG` | Django debug mode | `True` |
| `ALLOWED_HOSTS` | Comma-separated allowed hostnames | `localhost,127.0.0.1` |
| `DB_NAME` | PostgreSQL database name (if using Postgres) | `hos` |
| `DB_USER` | PostgreSQL user | |
| `DB_PASSWORD` | PostgreSQL password | |
| `DB_HOST` | Direct Neon PostgreSQL host (leave blank for local SQLite) | |
| `DB_PORT` | PostgreSQL port | `5432` |
| `REDIS_URL` | Redis connection URL (leave blank for local memory cache) | |
| `JWT_SECRET` | Secret key for signing HS256 JWT tokens | 64+ char random string |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID | |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret | |
| `FRONTEND_URL` | Frontend URL for CORS configuration | `http://localhost:3000` |
| `GEMINI_API_KEY` | Gemini API key for future AI features | |
| `ENCRYPTION_KEY` | Fernet key for encrypting sensitive user credentials | |
| `RESEND_API_KEY` | Resend API key for email alerts | |
| `CRON_SECRET_KEY` | Secret key for authenticating cron jobs | |

### Frontend (`frontend/.env.local`)

| Variable | Description | Default |
| :--- | :--- | :--- |
| `NEXT_PUBLIC_API_URL` | Base URL of Django API | `http://localhost:8000` |

---

## ✅ Features Checklist

### Pass 1: Core Architecture & Fundamentals
- [x] Full-stack architecture with App Router Next.js 14 & Django 5.1 Ninja
- [x] Custom User model with UUID primary keys and auth providers
- [x] Secure JWT authentication with HS256 algorithm and bcrypt password hashers
- [x] Subscription models with complete lifecycle auditing (`SubscriptionEvent`)
- [x] Full CRUD endpoints with user-scoped isolation
- [x] 2-minute cached summary calculation with write-invalidation
- [x] Glassmorphic dark theme with smooth micro-interactions
- [x] Dashboard with 4 stat cards, upcoming list, and category distribution pie chart
- [x] Interactive renewal calendar with day inspection side-panel
- [x] Financial analytics with category bar charts and 6-month projections
- [x] PWA manifest and service worker configuration

### Pass 2: Import System, BYOK & Known Services
- [x] 150+ Known Services catalog with Clearbit logos, categories, and cancel URLs
- [x] Service search endpoint (`GET /api/services/search?q=`) and database indexing
- [x] Real-time debounced autocomplete in subscription form with autofill
- [x] Client-side CSV import with PapaParse, column mapping, and 3-row preview
- [x] Bank & credit card statement import with PyMuPDF (fitz) and Gemini 2.0 Flash
- [x] Bring-Your-Own-Key (BYOK) settings with Fernet 128-bit AES encryption
- [x] User preferences configuration (currency, alert thresholds, notifications)
- [x] Data export to JSON and CSV formats

### Pass 3: Intelligence, Automation & Scheduled Jobs
- [x] Price-increase detection with ORM Prefetch (`SubscriptionEvent`) avoiding N+1 queries
- [x] Orange badge indicator (`↑ +₹X/mo`) on subscription cards highlighting price changes
- [x] Dashboard recent price hike detection alert banner
- [x] Scheduled daily jobs API endpoint (`POST /api/jobs/run-daily`) secured via HMAC `compare_digest`
- [x] Automated trial expiration alerts (3 days prior) via Resend API integration
- [x] Scheduled renewal reminders based on customized user alert thresholds
- [x] Automated Sunday weekly digest summarizing upcoming renewals, ending trials, and unreviewed services
- [x] 1st-of-month financial spending reports with month-over-month price changes
- [x] GitHub Actions workflow (`.github/workflows/daily-jobs.yml`) for serverless daily cron execution
- [x] Needs-review stale subscription detection (90+ days without review) with interactive `🔍 Review?` action
- [x] Duplicate & redundancy detection across Cloud, Entertainment, AI, Software, and Music categories
- [x] Dismissible dashboard duplicate banners with `localStorage` state persistence
- [x] Natural-language subscription search powered by Gemini (`POST /api/subscriptions/search`)
- [x] Subscriptions page AI search bar with debounced input, ✨ indicator, and instant catalog restoration

### Pass 4: Collaboration, Wishlist & Web Push Notifications
- [x] Subscription splitting model (`SubscriptionShare`) with CASCADE relationships
- [x] Computed net share calculation (`your_share = max(0, amount - sum(shares))`) with N+1 prefetch optimization
- [x] Subscription form dynamic split participants builder with live running net share and over-split validation
- [x] Subscription card `"👥 Split ({count})"` badge, `"Your share: ₹X"` price display, and breakdown chips
- [x] Dashboard and summary metrics aggregation based on user's net share rather than gross amounts
- [x] Discrete share management endpoints (`POST`, `GET`, `DELETE` at `/api/subscriptions/{id}/shares`)
- [x] Dedicated Considering / Wishlist page (`/app/(app)/considering/page.tsx`) with status filtering
- [x] Prospective cashflow impact banner (`"If added: +₹X/month"`, `"+₹Y/year"`)
- [x] One-click "Add to Subscriptions" activation with automated renewal cycle scheduling
- [x] Wishlist navigation integration across desktop and mobile Navbar
- [x] Web Push notifications system via `pywebpush` with RFC 8291 / 8292 standard compliance
- [x] VAPID keys generation, storage, and public key endpoint (`GET /api/notifications/vapid-public-key`)
- [x] Browser push subscription registration and pruning endpoints (`/api/notifications/subscribe`, `/unsubscribe`)
- [x] Automated 24h renewal push alert dispatch integrated into daily scheduled cron jobs
- [x] Service worker push (`push`) and notification click (`notificationclick`) listeners in `public/sw.js`
- [x] Settings page native browser push notifications management card with real-time permissions check

### Pass 5: Gated Features & Privacy System
- [x] Feature flags integration (`FEATURE_EMAIL_SCAN`, `FEATURE_BANK_LINK`) configurable via environment variables
- [x] Gated API endpoints exposing functionality strictly when flags are active (`/api/config/features`)
- [x] Privacy & Data settings page (`/settings/privacy`) orchestrating external connections and feature toggles
- [x] Complete cascading account deletion system (`DELETE /api/auth/delete-account`) wiping all user traces

### Future Roadmap
- [ ] Cancellation assistant with one-click direct automation
- [ ] Multi-currency conversion via real-time exchange rates
- [ ] Real Gmail inbox scanning and receipt parsing with Gemini 2.0 (`POST /api/email/scan/{account_id}`)
- [ ] Real Plaid transaction fetching and extraction pipeline (`POST /api/plaid/transactions`)

---

## 📄 License

License selection is pending owner confirmation; no LICENSE file has been added.
