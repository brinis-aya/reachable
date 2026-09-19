from fastapi import APIRouter

from app.api.v1 import auth, health, repositories

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(repositories.router)

# Routers for scans, vulnerabilities, fixes and webhooks are added
# milestone-by-milestone (see docs/ and the project plan) rather than
# stubbed out ahead of their real implementation.
