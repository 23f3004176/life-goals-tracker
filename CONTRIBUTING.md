# Contributing to Sankalp (संकल्प) — Life Goals Tracker

Thank you for helping aspirants around the world turn noble intentions into enduring achievements!

## Repository Layout

```text
life-goals-tracker/
├── backend/       # Python 3.12 + Flask 3 + SQLAlchemy + JWT + Redis + Celery
├── frontend/      # Vue 3 + Vite 6 + Pinia + Vue Router 4 + Axios
├── docs/          # Documentation assets & screenshots
├── .github/       # CI workflows, Dependabot, PR & issue templates
└── docker-compose.yml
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
   pytest -v
   python run.py
   ```
3. **Frontend** (new terminal):
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## Pull Request Checklist

- Branch from `main` using a descriptive name (`feat/...`, `fix/...`, `docs/...`).
- Keep backend route tests passing (`cd backend && pytest -v`).
- Ensure the Vue production build succeeds (`cd frontend && npm run build`).
- Follow the Royal Parchment & Night Darbar CSS tokens in `frontend/src/styles/theme.css`.
- Write clear commit messages (e.g., `feat(goals): add milestone reordering`).
- Respect our [Code of Conduct](CODE_OF_CONDUCT.md).
