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

Feature-complete MVP. GitHub OAuth connect, OSV.dev scanning, reachability
analysis (Python + npm), the full fix pipeline (branch + manifest patch →
sandboxed test run → keep-and-PR or revert), and AI-generated per-scan
reports (needs your own free `GEMINI_API_KEY` in `backend/.env` — get one
at [aistudio.google.com/apikey](https://aistudio.google.com/apikey)) are
all
built and working end to end. Remaining follow-up work is the GitHub App
migration (currently a standard OAuth App — see
[docs/github-app-migration.md](docs/github-app-migration.md)).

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

The sandbox test runner needs its Docker images built once before its
first use (they're not built automatically):

```bash
docker build -t reachable-sandbox-python:latest -f docker/sandbox/python.Dockerfile docker/sandbox
docker build -t reachable-sandbox-node:latest -f docker/sandbox/node.Dockerfile docker/sandbox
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

## Deploying (a real URL to share)

See [docs/deployment.md](docs/deployment.md) for a free, permanent
deployment (Oracle Cloud's Always Free tier + a free DuckDNS domain,
served over real HTTPS via Caddy) -- `docker-compose.prod.yml` and the
`Caddyfile` at the repo root are the production counterparts of the local
dev setup above.

## Requirements

- Python 3.11+
- Node.js 20+
- Docker (required at runtime for the test sandbox; also usable for local
  dev via docker-compose)
- PostgreSQL (or use the `postgres` service in docker-compose)
