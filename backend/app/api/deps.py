import jwt
from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import decode_session_token
from app.database.session import get_db
from app.models.user import User
from app.services.github.client import GitHubClient
from app.services.github.oauth_client import OAuthGitHubClient
from app.services.scanner.osv_client import OSVClient

SESSION_COOKIE_NAME = "reachable_session"

__all__ = ["get_db", "get_current_user", "get_github_client", "get_osv_client", "SESSION_COOKIE_NAME"]


def get_github_client(settings: Settings = Depends(get_settings)) -> GitHubClient:
    return OAuthGitHubClient(settings)


def get_osv_client(settings: Settings = Depends(get_settings)) -> OSVClient:
    return OSVClient(settings.osv_api_base_url)


def get_current_user(
    db: Session = Depends(get_db),
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
) -> User:
    if session_token is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    try:
        user_id = decode_session_token(session_token)
    except jwt.PyJWTError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid session") from exc

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")
    return user
