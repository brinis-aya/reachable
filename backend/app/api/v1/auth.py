import secrets

from fastapi import APIRouter, Cookie, Depends, HTTPException, Query, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.api.deps import SESSION_COOKIE_NAME, get_current_user, get_db, get_github_client
from app.core.config import Settings, get_settings
from app.core.security import create_session_token, encrypt_token
from app.models.user import User
from app.schemas.user import UserRead
from app.services.github.client import GitHubClient
from app.services.github.errors import GitHubApiError

router = APIRouter(prefix="/auth", tags=["auth"])

STATE_COOKIE_NAME = "reachable_oauth_state"


@router.get("/github/login")
def github_login(
    settings: Settings = Depends(get_settings),
    github: GitHubClient = Depends(get_github_client),
):
    if not settings.github_oauth_client_id:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "GitHub OAuth is not configured")

    state = secrets.token_urlsafe(24)
    redirect = RedirectResponse(github.build_authorize_url(state))
    redirect.set_cookie(
        STATE_COOKIE_NAME,
        state,
        max_age=600,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
    )
    return redirect


@router.get("/github/callback")
async def github_callback(
    code: str = Query(...),
    state: str = Query(...),
    oauth_state_cookie: str | None = Cookie(default=None, alias=STATE_COOKIE_NAME),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    github: GitHubClient = Depends(get_github_client),
):
    if not oauth_state_cookie or not secrets.compare_digest(oauth_state_cookie, state):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid OAuth state")

    try:
        access_token = await github.exchange_code_for_token(code)
        github_user = await github.get_authenticated_user(access_token)
    except GitHubApiError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc

    user = db.query(User).filter(User.github_user_id == github_user.github_user_id).one_or_none()
    if user is None:
        user = User(github_user_id=github_user.github_user_id, github_login=github_user.login)
        db.add(user)

    user.github_login = github_user.login
    user.email = github_user.email
    user.avatar_url = github_user.avatar_url
    user.access_token_encrypted = encrypt_token(access_token)
    db.commit()
    db.refresh(user)

    session_token = create_session_token(user.id)
    redirect = RedirectResponse(settings.frontend_base_url)
    redirect.delete_cookie(STATE_COOKIE_NAME)
    redirect.set_cookie(
        SESSION_COOKIE_NAME,
        session_token,
        max_age=settings.session_token_expire_minutes * 60,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
    )
    return redirect


@router.get("/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/logout")
def logout(settings: Settings = Depends(get_settings)):
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response
