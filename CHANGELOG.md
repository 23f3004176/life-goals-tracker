# Changelog

All notable changes to **Sankalp (संकल्प) — Life Goals Tracker** are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

## [2.2.0] — 2026-12-24

### Added
- **Full Account Lifecycle** — `Forgot Password` / `Reset Password` (hashed single-use `ActionToken` with optional Resend email delivery), email verification request/confirm flow, session invalidation across devices on password change (`token_version`), and password-confirmed self-serve account deletion (`DELETE /api/auth/me`).
- **Retention & Sharing** — 365-day Sadhana contribution heatmap (`GET /api/habits/heatmap` + `SadhanaHeatmap.vue`), configurable streak grace days (`0–2`), opt-in daily digest toggle (`digestEnabled`), shareable PNG achievement honor cards in Drishti Analytics, and read-only Sangha share links (`/share/:token`, `POST/DELETE /api/goals/:id/share`, zero PII exposed).
- **Power-User UX & PWA** — Installable web manifest (`manifest.webmanifest`), PNG icons (`192`/`512`), offline-ready service worker (`sw.js`), themed `NotFoundView` (404), global `Cmd/Ctrl+K` `CommandPalette`, drag-and-drop Kanban board transitions, and bulk JSON/CSV goal import (`POST /api/goals/import`).
- **Observability, Pagination & Testing** — `X-Request-ID` correlation headers, structured JSON access logs in production, optional Sentry SDK hook (`SENTRY_DSN`), backward-compatible `?page=&per_page=` pagination across goals/journal/users/admin goals/logs, automated `security-audit` CI job (`pip-audit` + `npm audit --omit=dev`), and Playwright E2E smoke test (`scripts/e2e_smoke.py`).

### Changed
- **Cold-Start & Render Free-Tier Resilience** — Raised Axios timeout to `60s` with a themed *"Waking up Sankalp server…"* banner and single GET retry; switched `render.yaml` Gunicorn to `--workers 1 --threads 4 --timeout 120` to unify `SimpleCache`/rate limits and cut memory usage.
- **Persistent Exports & Cleanup** — Stored async CSV exports in Postgres (`export_jobs.csv_content`) so downloads survive container restarts; deduplicated daily digest/overdue notifications (`dedupe_key`); eliminated N+1 queries in `execute_sadhana_digest()`; scheduled daily `purge_expired_tokens` cleanup in both Celery Beat and GitHub Actions.

## [2.1.0] — 2026-12-24

### Added
- **Alembic Database Migrations** (`backend/migrations/`) via `Flask-Migrate`, plus `psycopg[binary]` (v3 for SQLAlchemy 2.1) and `postgres://` URI normalization.
- **Server-Side JWT Logout Revocation** — `RevokedToken` table + cache-backed blocklist loader and `POST /api/auth/logout` wired into the Pinia auth store.
- **Frontend Tooling & Tests** — ESLint 10 flat config (`eslint-plugin-vue`), Vitest + `@vue/test-utils` + `happy-dom` unit test suite, and `npm ci` lockfile enforcement in CI/Docker.
- **Zero-Cost Cloud Deployment** — `render.yaml` Blueprint (pre-fork migrations & seeding, `SimpleCache`/sync fallback), hardened `vercel.json` headers, and free GitHub Actions cron workflow (`.github/workflows/scheduled-jobs.yml`) authenticated via constant-time `X-Cron-Secret`.

### Changed
- **Media Optimization** — Converted hero, auth courtyard, and mandala images from JPEG (`2.71 MB`) to WebP (`485 KB`, 82.1% smaller) with lazy/priority loading hints.
- **Nginx & Auth Hardening** — Enabled gzip, immutable asset caching, `no-cache` SPA entrypoint, and consistent security headers across all Nginx location blocks; `ENABLE_DEMO_LOGIN` now defaults to `false` in production and suspended demo accounts return `403`.
- **Docker & CI Reliability** — Added `backend/.dockerignore` and `frontend/.dockerignore`, fail-fast production secret checks, `IntegrityError`-safe pre-fork seeding, grouped Dependabot configs, and upgraded GitHub Actions to `v7` (Node 24 runtime) and Docker images (`node:26-alpine`, `nginx:1.31-alpine`).
- **Error Handling** — Attached `{ cause: err }` on re-thrown auth errors and skipped refresh interception on `/auth/demo-login` and `/auth/logout`; normalized trailing slashes on `VITE_API_URL`.

### Security
- Resolved all 21 `pip-audit` advisories (`Flask 3.1.3`, `Flask-CORS 6.0.5`, `Werkzeug 3.1.9`, `python-dotenv 1.2.4`, `pytest 9.2.0`) and the critical `happy-dom 21.0.4` advisory (`npm audit --omit=dev` reports 0 vulnerabilities).
- Upgraded `vite 8`, `@vitejs/plugin-vue 6`, `vitest 5`, `pinia 4`, `vue-router 5`, `eslint 10`, `globals 17`, `Flask-JWT-Extended 4.7.4`, `Flask-Caching 2.5.1`, and `psycopg[binary] 3.3.11` (with `prepare_threshold=None` for Neon PgBouncer pooling).

## [2.0.0] — 2026-12-23

### Added
- **Classical Indian Heritage UI** — Dual themes (**Royal Parchment** light & **Night Darbar** dark), `Cinzel`, `Cormorant Garamond`, `Noto Serif Devanagari`, and `Plus Jakarta Sans` typography, bespoke *jharokha*, lotus mandala, and gurukul courtyard illustrations.
- **Purushartha Framework** — Organize goals across *Dharma*, *Artha*, *Kama*, and *Moksha*.
- **Vue.js 3 Frontend** (`frontend/`) — Vite 6, Pinia state stores, Vue Router 4 with auth/admin RBAC guards, custom SVG charts, toast notifications, and confirmation modals.
- **Python Flask Backend** (`backend/`) — App factory pattern, SQLAlchemy ORM, Flask-JWT-Extended (access + refresh tokens), Flask-Limiter, Flask-Caching, and full REST API suite.
- **Redis & Celery Integration** — Auto-upgrades caching and task brokerage to Redis when reachable; Celery Worker & Beat scheduled jobs (`morning-sadhana-digest`, `overdue-goal-sweep`, `analytics-cache-refresh`) and async CSV exports with graceful standalone fallback.
- **Aspirant Modules** — Samiksha Dashboard, Sankalp Patra (Grid / List / Kanban + milestones + CSV/JSON/Celery exports + print view), Daily Sadhana 7-day habit tracker, Swadhyaya reflection journal, 8 curated Blueprints, Drishti analytics + Sanskrit badges, and Settings.
- **Admin Sabha Console** — Overview analytics, User RBAC (role & suspend management), global goal moderation, live *Subhashita* quote & blueprint curation, audit logs, and manual Celery job triggers.
- **DevOps & Quality** — `pytest` API suite, multi-stage Dockerfiles, `docker-compose.yml`, Nginx SPA config, GitHub Actions CI, Dependabot, and community health files.

### Removed
- Replaced legacy React/Firebase prototype stub files (including corrupted `GoalItem.js`).

## [1.1.0] — 2025-10-18

### Added
- Initial README documentation and SVG branding assets.

## [1.0.0] — 2025-09-15

### Added
- Initial React + Firebase prototype release.
