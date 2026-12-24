# Sankalp Architecture & Operations

This document covers the system design, data model, authentication lifecycle, and zero-cost production deployment of **Sankalp (संकल्प) v2.2**.

## 1. High-Level Topology

```mermaid
flowchart LR
    Browser["Browser / Installable PWA"] --> Vercel["Vercel Edge (Vue 3 SPA + SW)"]
    Vercel -->|"HTTPS / CORS + X-Request-ID"| Render["Render Web Service (Flask + Gunicorn 1w×4t)"]
    Render -->|"psycopg v3 (prepare_threshold=None)"| Neon[("Neon PostgreSQL (Pooled)")]
    GHA["GitHub Actions Cron (IST Schedules)"] -->|"X-Cron-Secret"| Render
    Render -.->|"Optional when RESEND_API_KEY set"| Resend["Resend Email API"]
    Render -.->|"Optional when SENTRY_DSN set"| Sentry["Sentry Error Tracking"]
```

In **Docker Compose** mode, Flask automatically upgrades from `SimpleCache` / sync-fallback to **Redis 7** caching, Redis rate-limit storage, **Celery Worker** async CSV exports, and **Celery Beat** periodic jobs.

## 2. Database Schema (Alembic Managed)

```mermaid
erDiagram
    users ||--o{ goals : owns
    users ||--o{ habits : tracks
    users ||--o{ journal_entries : writes
    users ||--o{ notifications : receives
    users ||--o{ export_jobs : requests
    users ||--o{ action_tokens : uses
    goals ||--o{ milestones : contains
    goals o|--o{ journal_entries : links
    habits ||--o{ habit_logs : records
```

- **Migrations:** `backend/migrations/versions/` managed with `Flask-Migrate` / Alembic (`flask --app run.py db upgrade`).
- **Ephemeral-disk resilience:** Async CSV exports are persisted directly inside `export_jobs.csv_content` so downloads remain available across restarts/redeploys.
- **Automated hygiene:** Daily `purge_expired_tokens` removes expired `revoked_tokens`, used/expired `action_tokens`, and 30+ day old `export_jobs.csv_content` blobs.

## 3. Authentication & Security Model

- **JWT access & refresh tokens** (`Flask-JWT-Extended`) carry a `tv` (`token_version`) claim.
- **Logout revocation:** `POST /api/auth/logout` stores token JTIs in `revoked_tokens` (accelerated by cache lookup).
- **Password change & reset:** Increment `users.token_version`, immediately invalidating prior access/refresh tokens across all other devices.
- **Forgot password & email verification:** Single-use SHA-256 hashed tokens stored in `action_tokens` with expiry (`30m` reset / `24h` verify).
- **Production fail-fast guard:** `create_app("production")` refuses to boot if `SECRET_KEY` or `JWT_SECRET_KEY` is weak or contains placeholder text.
- **CSV injection protection:** `sanitize_csv_cell()` neutralizes leading formula characters (`=`, `+`, `-`, `@`, `\t`, `\r`).
- **Public Sangha share links:** `GET /api/public/goals/<token>` returns a minimal read-only projection (`to_public_dict()`) excluding email and private notes.
- **CI Security Gates:** `.github/workflows/ci.yml` runs `pip-audit -r backend/requirements.txt` and `npm --prefix frontend audit --omit=dev` on every push and PR.

## 4. Environment Variables Reference

| Variable | Scope | Default | Purpose |
| :--- | :--- | :--- | :--- |
| `FLASK_ENV` | Backend | `development` | `development`, `testing`, or `production` |
| `SECRET_KEY` | Backend | dev placeholder | Required strong random string in production |
| `JWT_SECRET_KEY` | Backend | dev placeholder | Required strong random string in production |
| `DATABASE_URL` | Backend | SQLite (`instance/sankalp.db`) | PostgreSQL connection string (`postgres://` normalized) |
| `CORS_ORIGINS` | Backend | localhost ports | Comma-separated allowed frontend origins |
| `AUTO_CREATE_TABLES` | Backend | `true` | Set `false` when managing schema via Alembic |
| `AUTO_SEED` | Backend | `true` | Pre-fork demo data seeding (safe/idempotent) |
| `ENABLE_DEMO_LOGIN` | Backend | `true` dev / `false` prod | Toggle one-click demo sign-in |
| `CRON_JOB_SECRET` | Backend + GH Secret | *(empty)* | Authorizes `X-Cron-Secret` calls to `/api/admin/jobs/run/*` |
| `REDIS_URL` | Backend | `redis://localhost:6379/0` | Optional Redis cache, limiter & Celery broker |
| `CACHE_TYPE` | Backend | `SimpleCache` | Auto-upgrades to `RedisCache` when Redis responds |
| `RESEND_API_KEY` | Backend | *(optional)* | Enables password reset, verification & digest emails |
| `EMAIL_FROM` | Backend | *(optional)* | Verified sender email for Resend |
| `APP_BASE_URL` | Backend | `http://localhost:5173` | Public frontend base URL for email links |
| `SENTRY_DSN` | Backend | *(optional)* | Enables Sentry Flask error monitoring |
| `VITE_API_URL` | Frontend | `/api` | Public API base URL (must include `/api`) |
| `VITE_ERROR_REPORT_URL` | Frontend | *(optional)* | Beacon endpoint for client runtime error reporting |

## 5. Scheduled Maintenance Jobs

Configured in both Celery Beat (`backend/app/celery_app.py`) and GitHub Actions (`.github/workflows/scheduled-jobs.yml`):

| Schedule (IST / UTC) | Job Key | Behavior |
| :--- | :--- | :--- |
| `06:00 IST` / `00:30 UTC` | `sadhana_digest` | Deduplicated morning notification + optional email respecting `digest_enabled` & `daily_focus_time` |
| `08:30 IST` / `03:00 UTC` | `overdue_sweep` | Deduplicated gentle reminder for goals past `target_date` |
| `09:00 IST` / `03:30 UTC` | `purge_expired_tokens` | Deletes expired `revoked_tokens`, used/expired `action_tokens`, and 30d+ CSV blobs |
| Manual / Every 30m (Beat) | `analytics_refresh` | Refreshes cached platform overview snapshot |
