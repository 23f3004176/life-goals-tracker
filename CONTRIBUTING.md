# Contributing to Sankalp (संकल्प) — Life Goals Tracker

Thank you for helping aspirants around the world turn noble intentions into enduring achievements!

## Repository Layout

```text
life-goals-tracker/
├── backend/              # Python 3.12 + Flask 3.1 + SQLAlchemy 2.1 + psycopg 3 + Redis + Celery
│   ├── app/              # App factory, models, routes, tasks, email_service, validators
│   ├── migrations/       # Flask-Migrate / Alembic schema migrations
│   └── tests/            # pytest API test suite
├── frontend/             # Vue 3.5 + Vite 8 + Pinia 4 + Vue Router 5 + Vitest 5 + ESLint 10
│   ├── public/           # WebP artwork, SVG brand assets, PWA manifest, sw.js & PNG icons
│   └── src/              # Views, stores, components, styles & unit tests
├── docs/                 # Architecture guide & screenshots
├── scripts/              # End-to-end Playwright smoke test (e2e_smoke.py)
├── .github/              # CI + security-audit + cron workflows, Dependabot, templates
├── docker-compose.yml    # Full local 5-service stack (Redis, Flask, Worker, Beat, Nginx)
├── render.yaml           # Free-tier Render Blueprint (Flask API + migrations + pre-fork seed)
└── vercel.json           # Vercel SPA hosting headers & immutable caching
```

## Local Setup

1. **Fork & clone** the repository:
   ```bash
   git clone https://github.com/<your-username>/life-goals-tracker.git
   cd life-goals-tracker
   ```
2. **Backend**:
   ```bash
   cd backend
   python3 -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   AUTO_CREATE_TABLES=false AUTO_SEED=false flask --app run.py db upgrade
   pytest -v
   python run.py
   ```
3. **Frontend** (new terminal):
   ```bash
   cd frontend
   npm ci
   npm run dev
   ```

## Pull Request Checklist

- Branch from `main` using a descriptive name (`feat/...`, `fix/...`, `docs/...`, `chore/...`).
- Keep backend tests and migrations clean (`cd backend && flask --app run.py db upgrade && pytest -v`).
- Ensure frontend lint, unit tests, and build pass (`cd frontend && npm run lint && npm run test && npm run build`).
- For major UI/flow changes, run `python3 scripts/e2e_smoke.py` after building `frontend/dist`.
- Follow the Royal Parchment & Night Darbar CSS tokens in `frontend/src/styles/theme.css`.
- Update `CHANGELOG.md` and `docs/` when changing user-facing features or environment variables.
- Respect our [Code of Conduct](CODE_OF_CONDUCT.md) and [Security Policy](SECURITY.md).
