from fastapi import APIRouter

from app.api.v1 import health

api_router = APIRouter()
api_router.include_router(health.router)

# Routers for auth, repositories, scans, vulnerabilities, fixes and webhooks
# are added milestone-by-milestone (see docs/ and the project plan) rather
# than stubbed out ahead of their real implementation.
