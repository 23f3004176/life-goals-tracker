<div align="center">
  <img src="frontend/public/logo.svg" alt="Sankalp Crest" width="112" />
  <h1>Sankalp (संकल्प) — Life Goals Tracker</h1>
  <p><strong>उद्यमेन हि सिध्यन्ति कार्याणि न मनोरथैः</strong></p>
  <p><em>"Through sincere effort alone are noble tasks accomplished, not by mere wishing." — Hitopadesha</em></p>

  <p>
    <a href="https://life-goals-tracker-gamma.vercel.app">
      <img src="https://img.shields.io/badge/Live_Demo-Vercel_%2B_Render-9b2c2c.svg?style=for-the-badge" alt="Live Demo" />
    </a>
    <a href="https://github.com/23f3004176/life-goals-tracker/releases/tag/v5.5.0">
      <img src="https://img.shields.io/badge/Release-v5.5.0-b68a2d.svg?style=for-the-badge" alt="Release v5.5.0" />
    </a>
  </p>

  <p>
    <a href="https://github.com/23f3004176/life-goals-tracker/actions/workflows/ci.yml">
      <img src="https://github.com/23f3004176/life-goals-tracker/actions/workflows/ci.yml/badge.svg" alt="CI Status" />
    </a>
    <a href="LICENSE">
      <img src="https://img.shields.io/badge/License-MIT-b68a2d.svg" alt="MIT License" />
    </a>
    <img src="https://img.shields.io/badge/Languages-9_Indian_%2B_EN-c86d1f.svg" alt="9 Indian Languages" />
    <img src="https://img.shields.io/badge/Vue.js-3.5-236b4e.svg?logo=vuedotjs&logoColor=white" alt="Vue 3" />
    <img src="https://img.shields.io/badge/Vite-8-646cff.svg?logo=vite&logoColor=white" alt="Vite 8" />
    <img src="https://img.shields.io/badge/Flask-3.1-143b40.svg?logo=flask&logoColor=white" alt="Flask 3" />
    <img src="https://img.shields.io/badge/PostgreSQL-Neon-336791.svg?logo=postgresql&logoColor=white" alt="PostgreSQL" />
    <img src="https://img.shields.io/badge/Redis-7-9b2c2c.svg?logo=redis&logoColor=white" alt="Redis" />
    <img src="https://img.shields.io/badge/Celery-5.7-37814a.svg?logo=celery&logoColor=white" alt="Celery" />
    <img src="https://img.shields.io/badge/PWA-Installable-c86d1f.svg" alt="Installable PWA" />
    <img src="https://img.shields.io/badge/Extension-MV3-174e52.svg" alt="Browser Extension" />
    <img src="https://img.shields.io/badge/Docker-Compose-174e52.svg?logo=docker&logoColor=white" alt="Docker Compose" />
  </p>

  <p>
    <a href="https://life-goals-tracker-gamma.vercel.app"><strong>Open Live App</strong></a> •
    <a href="https://github.com/23f3004176/life-goals-tracker/wiki"><strong>Wiki</strong></a> •
    <a href="#preview">Preview</a> •
    <a href="CHANGELOG.md">What's New (v5.5.0)</a> •
    <a href="CONTRIBUTING.md">Contributing</a> •
    <a href="SECURITY.md">Security</a> •
    <a href="docs/LAUNCH_KIT.md">Launch Kit</a>
  </p>
</div>

---

## Preview

<p align="center">
  <img src="docs/screenshots/landing-hero.png" alt="Sankalp — Royal Parchment Heritage Landing Page" width="900" />
</p>

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/dashboard-light.png" alt="Samiksha Daily Cockpit — Tapasya XP, Rituals & Insights" />
      <br /><sub><strong>Samiksha Daily Cockpit</strong> (Tapasya XP, Rituals &amp; Insights)</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/focus-timer.png" alt="Dhyana Deep Focus Timer Modal" />
      <br /><sub><strong>Dhyana Focus Timer</strong> (Persistent + Goal/Habit Anchoring)</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/screenshots/sadhana-heatmap.png" alt="Daily Sadhana Tracker and 365-Day Consistency Heatmap" />
      <br /><sub><strong>Daily Sadhana</strong> (7-Day Rituals + 365-Day Heatmap)</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/screenshots/analytics-dark.png" alt="Drishti Analytics — Rank Ladder & Weekly Samiksha" />
      <br /><sub><strong>Drishti Analytics</strong> (Rank Ladder, Weekly Samiksha &amp; Dark Theme)</sub>
    </td>
  </tr>
</table>

> Dual-theme heritage experience: **Royal Parchment** (warm ivory *bhojpatra*, sindoor vermilion, temple gold & Mayura peacock teal) and **Night Darbar** (candlelit palace dark mode) — plus **Jaipur Terracotta**, **Varanasi Brass**, and **Kerala Monsoon** palette skins! Installable as a **Progressive Web App (PWA)** with optimistic offline sync and Web Push readiness.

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

## What's New in v3.3.0

- **Live Voice-to-Swadhyaya Fix:** Updated `vercel.json` `Permissions-Policy` to `microphone=(self)` so voice dictation works on the live deployment (and fixed `totalFocusMinutes` on `/u/:id`).
- **Full Skeleton Loading Coverage:** Replaced remaining `.spinner` loaders across `Goals`, `Analytics`, `Challenges`, `Focus Rooms`, `Admin`, `SharedGoal`, and `BlueprintPublic` with `.skeleton` shimmers.
- **9-Language Workspace Localization:** Extended `i18n.js` (`EN`, `हिन्दी`, `Hinglish`, `मराठी`, `தமிழ்`, `తెలుగు`, `বাংলা`, `ಕನ್ನಡ`, `ગુજરાતી`) across all core workspace headings, subtitles, greetings, and primary CTAs.
- **Dynamic 1200×630 SVG OG Cards:** `GET /api/og/share/<token>.svg` and `GET /api/og/blueprint/<slug>.svg` for clean social previews with zero extra image libraries.
- **Obsidian / Notion Markdown Export:** `GET /api/journal/export/markdown` with YAML frontmatter plus a 1-click download button inside **Swadhyaya**.
- **Daily *Dinacharya* Flow, Silent Reactions & Panchang:** Morning → Afternoon → Evening → Night timeline card on Dashboard, floating `🙏` / `🔥` / `🌸` encouragement taps inside **Dhyana Sabha**, and Lunar Rhythm (*Purnima / Amavasya / Ekadashi*) + Vedic *Ritu* season on `/tools/brahma-muhurta-calculator`.
- **Trust & Live Status Pages + Multi-Viewport E2E:** Added `/security`, `/roadmap`, and live `/status`, plus zero-overflow checks at `360×800` (mobile), `768×1024` (tablet), and `1920×1080` (TV/4K).

## What's New in v3.2.0

- **9 Indian Languages + Prominent Switcher:** English, **हिन्दी**, **Hinglish**, **मराठी**, **தமிழ்**, **తెలుగు**, **বাংলা**, **ಕನ್ನಡ**, and **ગુજરાતી** right in the header, topbar, sidebar, Settings, and every public tool.
- **Fast & Non-Blocking UX:** Pure-stdlib `gzip` API compression (`>= 1 KB`), `immutable` caching for `/assets/*`, Vite vendor chunk splitting, top temple-gold **`RouteProgress`** bar, and `.skeleton` shimmer loading states.
- **Cross-Browser & All-Screen Ready:** Polished for Chrome, Edge, Firefox, Safari & iOS Safari (`100dvh`, `16px` mobile inputs, `safe-area-inset-bottom`, Firefox scrollbars, `prefers-reduced-motion`), **5-tab mobile bottom nav bar**, tablet/laptop fluid grids, and TV/4K D-pad focus rings.
- **Akhand Diya & Habit Science:** Living brass diya companion scaling with daily ritual %, plus **2-min busy-day floor** (`microVersion`) and **habit stack cue** (`stackTrigger`) fields (migration `a3c9e1f4b720`).
- **Free SEO Tools, Creator Profiles & Trust Pages:** `/quiz`, offline `/tools/brahma-muhurta-calculator`, zero-login `/tools/pomodoro-tanpura`, privacy-safe `/u/:id` profiles, `/privacy`, `/terms`, `/changelog`, `robots.txt`, and `sitemap.xml`.
- **Portability & Embeddable README Badge:** Full GDPR JSON archive (`GET /api/auth/export-all`), live GitHub README SVG streak badge (`![Sankalp Streak](https://sankalp-api-ytsr.onrender.com/api/analytics/badge/<user_id>.svg)`), optional `POST /api/auth/google`, optional `pywebpush` dispatcher, PWA `shortcuts` + `share_target`, and seamless Guest → Account migration.

## What's New in v3.1.0

- **Dhyana Sabha Co-Focus Rooms (`/app/rooms`):** Camera-free silent study halls (*Brahma Muhurta Dawn*, *Deep Code*, *Exam Prep Sabha*, *Quiet Reading*) with live presence heartbeats and shared focus sprints.
- **Nada Ambient Soundscape Mixer:** Zero-asset Web Audio API synthesizer inside the Focus Timer & Rooms — mix **Tanpura Drone (Sa–Pa)**, **Brown Noise**, **Monsoon Rain**, **Soft Breath Pad**, and a **Temple Singing Bowl** chime 100% offline.
- **1-Tap Mobile Share & WhatsApp Invites:** Native Web Share API (`navigator.share`) for `9:16` Story Cards and **Year in Pixels** posters, plus 1-tap WhatsApp invites on Sangha circles and public blueprints.
- **Zero-Signup Guest Mode (`/guest`) & Magic-Link Auth:** Visitors can track daily habits and goals immediately in `localStorage` with zero account; passwordless **Magic Link** endpoints (`/api/auth/magic-link/*`) reuse hashed single-use `ActionToken` records.
- **Adaptive *Swadhyaya* Coach & Habit × Mood Insights:** Contextual reflection follow-ups (`GET /api/journal/coach-prompt`), deterministic Habit × Mood lift multipliers (`GET /api/analytics/correlations`), best weekday, and a downloadable **365-Day Year in Pixels** poster card.
- **Creator Blueprints (`/b/:slug`):** Any aspirant can publish a shareable blueprint with live adoption count and 1-click **"Clone to My Sankalp"**.
- **Vernacular `EN / हिन्दी / Hinglish` & Seasonal Vratas:** Live locale switcher plus seasonal cohorts (*New Year 2027 Calm Reset*, *Navratri 9-Day Discipline*, *100-Day Exam Mastery*).
- **Tactile Polish, Web Push SW & Launch Kit:** Mobile haptics, **Jaipur Terracotta / Varanasi Brass / Kerala Monsoon** skins, `sw.js` `push` & `notificationclick` handlers with VAPID subscription APIs, zero-cookie telemetry hook, and [`docs/LAUNCH_KIT.md`](docs/LAUNCH_KIT.md).

## What's New in v3.0.0

- **Consumer-First Polish:** Calm, anti-hustle positioning across landing and workspace; developer telemetry (`Redis`, `Celery`, `Flask API`) is now scoped strictly to the Sabha Admin Console.
- **No-Signup Landing Hooks:** Interactive **4-question Purushartha Balance Quiz** with downloadable **`9:16` Story PNG** card (saved in `localStorage`) plus a live **5-minute Pranayama breath preview** right on `/`.
- **Smart Sankalp Decomposer & AI Weekly Samiksha:** `POST /api/ai/decompose` and `GET /api/ai/weekly-narrative` support optional `GEMINI_API_KEY` REST generation with zero extra pip dependencies and smart deterministic domain fallbacks out of the box.
- **Vrata Challenges (21 / 30 / 40 / 108 Days):** Curated challenges that auto-create a linked Sadhana habit, track live progress & participant counts, and generate a printable **Vrata Completion Certificate PNG**.
- **Privacy-Safe Sangha Circles:** Invite-only circles with 8-character codes showing only display name, Tapasya rank, streak, and today's ritual percentage (zero private journals or goals exposed) plus daily **Shubhkamna** nudges.
- **Voice-to-Swadhyaya:** Browser Web Speech API dictation button in the Swadhyaya journal (auto-hidden when unsupported) that routes cues into Gratitude, Wins, and Lessons.
- **9:16 Sankalp Wrapped Story Card:** One-click vertical story export in **Drishti** analytics summarizing your rank, XP, focus time, streaks, and Purushartha bars.
- **Calendar Blocking (`.ics`), New-Tab Extension & Telegram Bot:** Export recurring daily focus blocks + goal deadlines via `/api/calendar/sankalp.ics`, load the zero-build MV3 extension from [`extensions/newtab/`](extensions/newtab/README.md), or connect [`docs/TELEGRAM_BOT.md`](docs/TELEGRAM_BOT.md).

---

## Features

### Customer / Visitor & Public Sharing
- Grand classical Indian landing page with WebP-optimized *jharokha*, lotus mandala & gurukul courtyard artwork (82% lighter payloads)
- Rotating authentic Sanskrit *Subhashitas* (Devanagari, transliteration, English meaning & source)
- **Public Sangha Share Links** (`/share/:token`) — read-only goal progress snapshots with zero PII leaked
- Complete auth UX: sign in, register, **Forgot / Reset Password** (hashed single-use tokens), themed **404** page, and cold-start wake-up banner

### User / Aspirant (`/app/*`)
- **Command Palette (`Cmd/Ctrl+K`)** — Jump between views, launch a new goal, toggle theme, or sign out from anywhere
- **Samiksha Dashboard** — Time-aware greeting (*Suprabhat / Namaste / Shubh Sandhya*), Daily *Subhashita*, live KPIs, Purushartha balance bars, 7-day Sadhana momentum & upcoming deadlines
- **Sankalp Patra (Goals)** — Full CRUD, **Grid / Table / Drag-and-Drop Kanban** views, search/filter/sort, server-side pagination, intention (*"Why"*), milestone checklists, duplicate, print report, **JSON/CSV Import**, instant export, **Postgres-backed async CSV exports** & read-only share links
- **Daily Sadhana (Habits)** — Interactive 7-day ritual tracker with Sanskrit names, configurable **streak grace days (0–2)** & a **365-day consistency heatmap**
- **Swadhyaya Journal** — Reflection entries with *Bhava* mood filter, search, gratitude, wins & lessons
- **Sankalp Blueprints** — 8 curated multi-milestone templates adoptable in a single click
- **Drishti Analytics** — Cached insights, SVG progress donut, category breakdown, 6 unlockable Sanskrit badges & **downloadable PNG achievement share cards**
- **Settings & Account Lifecycle** — Profile, guiding motto, preferred focus hour, opt-in morning digest toggle, email verification, Royal Parchment / Night Darbar toggle, password change (auto-signs out other devices), live stack health & password-confirmed **Delete Account**

### Admin / Sabha Console (`/app/admin`)
- Live platform KPIs & community Purushartha distribution
- **User Directory & RBAC** — Paginated search, promote/demote `user` ↔ `admin`, suspend/activate, delete
- **Global Goals Oversight** — Paginated inspection, flag/unflag, moderate & export platform CSV
- **Wisdom & Blueprint Curation** — Publish live Sanskrit *Subhashitas* & new templates
- **Audit Logs & Telemetry** — Paginated trail (`info`, `success`, `warning`, `admin`), live Redis/Celery status, `X-Request-ID` structured logs, and triggers for `sadhana_digest`, `overdue_sweep`, `analytics_refresh` & `purge_expired_tokens`

---

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the complete ER diagram, authentication/security model, scheduled jobs matrix, and environment variable reference.

```mermaid
flowchart LR
    User["Browser / Installable PWA"] --> Edge["Vercel Edge (Vue 3 SPA + SW)"]
    Edge -->|"HTTPS / CORS + X-Request-ID"| API["Flask 3.1 API (Gunicorn + JWT RBAC)"]
    API --> DB[("PostgreSQL (Neon) / SQLite")]
    API -.->|"Docker Compose mode"| Redis[("Redis 7 (Cache + Broker)")]
    Redis -.-> Worker["Celery Worker & Beat"]
    GHA["GitHub Actions Cron (IST)"] -->|"X-Cron-Secret"| API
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
