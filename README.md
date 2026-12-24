<div align="center">
  <img src="frontend/public/logo.svg" alt="Sankalp Crest" width="112" />
  <h1>Sankalp (संकल्प) — Life Goals Tracker</h1>
  <p><strong>उद्यमेन हि सिध्यन्ति कार्याणि न मनोरथैः</strong></p>
  <p><em>"Through sincere effort alone are noble tasks accomplished, not by mere wishing." — Hitopadesha</em></p>

  <p>
    <a href="https://github.com/23f3004176/life-goals-tracker/actions/workflows/ci.yml">
      <img src="https://github.com/23f3004176/life-goals-tracker/actions/workflows/ci.yml/badge.svg" alt="CI Status" />
    </a>
    <a href="LICENSE">
      <img src="https://img.shields.io/badge/License-MIT-b68a2d.svg" alt="MIT License" />
    </a>
    <img src="https://img.shields.io/badge/Vue.js-3.5-236b4e.svg?logo=vuedotjs&logoColor=white" alt="Vue 3" />
    <img src="https://img.shields.io/badge/Flask-3.1-143b40.svg?logo=flask&logoColor=white" alt="Flask 3" />
    <img src="https://img.shields.io/badge/Python-3.12-c86d1f.svg?logo=python&logoColor=white" alt="Python 3.12" />
    <img src="https://img.shields.io/badge/Redis-7-9b2c2c.svg?logo=redis&logoColor=white" alt="Redis" />
    <img src="https://img.shields.io/badge/Celery-5.4-37814a.svg?logo=celery&logoColor=white" alt="Celery" />
    <img src="https://img.shields.io/badge/Docker-Compose-174e52.svg?logo=docker&logoColor=white" alt="Docker Compose" />
    <a href="CONTRIBUTING.md">
      <img src="https://img.shields.io/badge/PRs-welcome-b68a2d.svg" alt="PRs Welcome" />
    </a>
  </p>

  <p>
    <a href="#preview">Preview</a> •
    <a href="#philosophy">Philosophy</a> •
    <a href="#features">Features</a> •
    <a href="#architecture">Architecture</a> •
    <a href="#api-reference">API</a> •
    <a href="#quick-start">Quick Start</a> •
    <a href="#demo-accounts">Demo</a>
  </p>
</div>

---

## Preview

<p align="center">
  <img src="docs/screenshots/landing-hero.png" alt="Sankalp — Royal Parchment Heritage Landing Page" width="900" />
</p>

> Dual-theme heritage experience: **Royal Parchment** (warm ivory *bhojpatra*, sindoor vermilion, temple gold & Mayura peacock teal) and **Night Darbar** (candlelit palace dark mode).

---

## Philosophy

Most productivity apps focus exclusively on relentless hustle. **Sankalp (संकल्प)** is rooted in classical Indian wisdom — harmonizing life ambitions across the **Four Purusharthas**:

| Pillar | Sanskrit | Meaning | Focus Areas |
| :--- | :--- | :--- | :--- |
| **Dharma** | धर्म | Purpose & Duty | Education, mentorship, ethics, contribution |
| **Artha** | अर्थ | Craft & Prosperity | Career mastery, ventures, financial resilience |
| **Kama** | काम | Vitality & Joy | Yoga, health, creative arts, loving bonds |
| **Moksha** | मोक्ष | Wisdom & Stillness | Meditation, *Swadhyaya* reflection, equanimity |

---

## Features

### Customer / Visitor
- Grand classical Indian landing page with bespoke *jharokha*, lotus mandala & gurukul courtyard artwork
- Rotating authentic Sanskrit *Subhashitas* (Devanagari, transliteration, English meaning & source)
- Interactive live milestone preview right on the home page
- Aspirant stories, architecture transparency, FAQ accordion & one-click demo access

### User / Aspirant (`/app/*`)
- **Samiksha Dashboard** — Time-aware greeting (*Suprabhat / Namaste / Shubh Sandhya*), Daily *Subhashita*, live KPIs, Purushartha balance SVG bars, 7-day Sadhana momentum & upcoming deadlines
- **Sankalp Patra (Goals)** — Full CRUD, **Grid / Table / Kanban** views, search/filter/sort, intention (*"Why"*), auto-calculated milestone checklists, duplicate, print report, instant CSV/JSON export & **Celery async CSV exports**
- **Daily Sadhana (Habits)** — Interactive 7-day ritual tracker with Sanskrit names & automatic streak calculation
- **Swadhyaya Journal** — Reflection entries with *Bhava* mood filter, search, gratitude, wins & lessons
- **Sankalp Blueprints** — 8 curated multi-milestone templates adoptable in a single click
- **Drishti Analytics** — Cached Flask insights, SVG progress donut, category breakdown & 6 unlockable Sanskrit badges
- **Settings** — Profile, guiding motto, preferred focus hour, Royal Parchment / Night Darbar toggle, password change & live stack health

### Admin / Sabha Console (`/app/admin`)
- Live platform KPIs & community Purushartha distribution
- **User Directory & RBAC** — Search, promote/demote `user` ↔ `admin`, suspend/activate, delete
- **Global Goals Oversight** — Inspect, flag/unflag, moderate & export platform CSV
- **Wisdom & Blueprint Curation** — Publish live Sanskrit *Subhashitas* & new templates
- **Audit Logs** — Filterable trail (`info`, `success`, `warning`, `admin`)
- **Celery & Health Telemetry** — Live Redis/Celery status and manual triggers for `morning-sadhana-digest`, `overdue-goal-sweep` & `analytics-cache-refresh`

---

## Architecture

```mermaid
flowchart LR
    User["Aspirant / Admin Browser"] --> Nginx["Nginx / Vue 3 SPA (Vite + Pinia)"]
    Nginx --> API["Python Flask 3 REST API (Gunicorn + JWT RBAC)"]
    API --> DB[("SQLAlchemy DB (SQLite / PostgreSQL)")]
    API --> Redis[("Redis 7 (Cache + Broker)")]
    Redis --> Worker["Celery Worker (Async CSV Exports)"]
    Beat["Celery Beat (IST Schedules)"] --> Redis
    Worker --> DB
```

> **Graceful Standalone Mode:** When Redis isn't running locally, Flask automatically falls back to `SimpleCache` and synchronous task execution — so developers can clone and run the full app in seconds. When Redis is started (e.g., via `docker compose up`), it seamlessly upgrades to Redis caching and Celery workers.

---

## API Reference

| Domain | Endpoints | Auth |
| :--- | :--- | :--- |
| **Health** | `GET /api/health` | Public |
| **Content** | `GET /api/quotes`, `GET /api/templates` | Public (Cached) |
| **Auth** | `POST /api/auth/register`, `login`, `demo-login`, `refresh`, `logout`, `forgot-password`, `reset-password`, `verify-email/*` · `GET/DELETE /me` · `PUT /profile`, `password` | Public / JWT |
| **Goals** | `GET/POST /api/goals` (paginated) · `GET/PUT/DELETE /api/goals/:id` · `POST /:id/duplicate`, `/import`, `/:id/share` · milestones CRUD · CSV/JSON/Celery exports | JWT |
| **Sadhana** | `GET/POST /api/habits` · `GET /api/habits/heatmap` (365d) · `PUT/DELETE /api/habits/:id` · `POST /api/habits/:id/toggle` | JWT |
| **Journal** | `GET/POST /api/journal` (paginated) · `PUT/DELETE /api/journal/:id` | JWT |
| **Public Share** | `GET /api/public/goals/:token` (read-only, no PII) | Public |
| **Analytics** | `GET /api/analytics/me` · `POST /api/templates/:id/adopt` · `GET /api/notifications` | JWT |
| **Admin** | `GET /api/admin/overview`, `users`, `goals`, `quotes`, `logs`, `export/platform-csv` · RBAC updates · `POST /jobs/run/:name` | Admin JWT / `X-Cron-Secret` |

---

## Quick Start

### Option 1: Docker Compose (Recommended — Includes Redis, Celery Worker & Beat)
```bash
cp .env.example .env
# Replace SECRET_KEY and JWT_SECRET_KEY in .env with random values:
# python3 -c "import secrets; print(secrets.token_urlsafe(32))"
docker compose up --build
```
- **Frontend (Vue 3 + Nginx):** `http://localhost:8080`
- **Backend API & Health:** `http://localhost:5000/api/health`

### Option 2: Local Development

**1. Backend (Python 3.12 + Flask)**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

**2. Celery Worker & Beat (Optional, requires Redis)**
```bash
cd backend && source .venv/bin/activate
celery -A celery_worker.celery worker --loglevel=info
celery -A celery_worker.celery beat --loglevel=info
```

**3. Frontend (Vue 3 + Vite)**
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### Option 3: Zero-Cost Cloud Deployment (Vercel + Render + Neon + GitHub Actions)
- **Database:** Create a free PostgreSQL database on **Neon** (no credit card, no 30-day expiry).
- **Backend:** Deploy via the included [`render.yaml`](render.yaml) Blueprint on **Render** (free Web Service). Set `DATABASE_URL` (Neon URL) and `CORS_ORIGINS` (your Vercel URL, without trailing slash). Render automatically runs `flask --app run.py db upgrade` on startup and uses graceful `SimpleCache` / sync exports at zero cost.
- **Frontend:** Import the repo on **Vercel** ([`vercel.json`](vercel.json) is preconfigured with security headers & caching) and set `VITE_API_URL=https://<your-render-service>.onrender.com/api` (include `/api`).
- **Daily Cron Jobs (Free):** Add `BACKEND_URL` and `CRON_JOB_SECRET` (copied from Render) to GitHub **Settings → Secrets → Actions** so [`.github/workflows/scheduled-jobs.yml`](.github/workflows/scheduled-jobs.yml) triggers daily digests, overdue sweeps, and expired-token cleanup.

### Running Tests & Checks
```bash
# Backend (pytest + Alembic migration check)
cd backend
source .venv/bin/activate
pytest -v

# Frontend (ESLint + Vitest + Vite production build)
cd frontend
npm run lint
npm run test
npm run build

# End-to-end Playwright smoke test (after building frontend)
python3 scripts/e2e_smoke.py
```

---

## Demo Accounts

Pre-seeded automatically on first launch:

| Role | Email | Password |
| :--- | :--- | :--- |
| **Aspirant** | `aarav@sankalp.in` | `Aspirant@123` |
| **Admin (Sabha)** | `admin@sankalp.in` | `Admin@123` |

---

## Community & Governance

- [Contributing Guide](CONTRIBUTING.md) — Local setup, conventions & PR checklist
- [Code of Conduct](CODE_OF_CONDUCT.md) — Community standards
- [Security Policy](SECURITY.md) — Private vulnerability reporting & hardening guide
- [Changelog](CHANGELOG.md) — Release history following Keep a Changelog
- [MIT License](LICENSE) — Free and open-source

---

<div align="center">
  <p><strong>सर्वे भवन्तु सुखिनः । सर्वे सन्तु निरामयाः ॥</strong></p>
  <p>Maintained with craft by <a href="https://github.com/23f3004176">@23f3004176</a></p>
</div>
