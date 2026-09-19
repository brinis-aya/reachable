from fastapi import APIRouter

from app.api.v1 import auth, health, repositories, scans

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(repositories.router)
api_router.include_router(scans.router)

# Routers for fixes and webhooks are added milestone-by-milestone (see
# docs/ and the project plan) rather than stubbed out ahead of their real
# implementation.
