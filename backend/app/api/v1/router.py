from fastapi import APIRouter

from app.api.v1 import auth, fixes, health, repositories, scans

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(repositories.router)
api_router.include_router(scans.router)
api_router.include_router(fixes.router)

# Webhooks router is added once the GitHub App migration happens (see
# docs/github-app-migration.md) rather than stubbed out ahead of it.
