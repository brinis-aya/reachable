# Reachable

Reachable scans a GitHub repository's Python/npm dependencies for known
vulnerabilities (via [OSV.dev](https://osv.dev)), checks whether the
vulnerable code is actually reachable from the project's own source, and —
for vulnerabilities it's confident about — opens a pull request with a
dependency fix that has already been validated by running the project's own
test suite inside an isolated Docker sandbox.

See [docs/security-model.md](docs/security-model.md) and
[docs/github-app-migration.md](docs/github-app-migration.md) for the
security tradeoffs and the path to a full GitHub App integration.

## Status

Early MVP, under active development. Current milestone: **M0 — scaffolding**.
Only the health-check endpoint and dashboard shell exist; scanning,
reachability analysis, the sandbox, and GitHub integration land in the
milestones tracked in the project plan.

## Project layout

```
backend/    FastAPI app, SQLAlchemy models, scanner/reachability/fixer/
            sandbox/ai services, Alembic migrations
frontend/   React + Tailwind dashboard (Vite)
docker/     Sandbox images used to run an untrusted repo's test suite
docs/       Security model, GitHub App migration notes
```

## Local development

### Backend

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate   # Windows; use `source .venv/bin/activate` on macOS/Linux
pip install -r requirements-dev.txt
cp ../.env.example ../.env   # fill in real secrets before using GitHub/AI features
alembic upgrade head
uvicorn app.main:app --reload
```

API is served at `http://localhost:8000`, health check at
`http://localhost:8000/api/v1/health`.

Run tests:

```bash
pytest
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Dev server is at `http://localhost:5173` and proxies `/api` to the backend.

### Everything via Docker Compose

```bash
cp .env.example .env   # fill in real secrets
docker compose up --build
```

## Requirements

- Python 3.11+
- Node.js 20+
- Docker (required at runtime for the test sandbox; also usable for local
  dev via docker-compose)
- PostgreSQL (or use the `postgres` service in docker-compose)
