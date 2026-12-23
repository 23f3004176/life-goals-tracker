# Changelog

All notable changes to **Sankalp (संकल्प) — Life Goals Tracker** are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/).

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
