import respx
from httpx import Response

from app.api.deps import SESSION_COOKIE_NAME
from app.core.security import decrypt_token
from app.models.user import User
from app.services.github.oauth_client import GITHUB_API_BASE, GITHUB_TOKEN_URL


@respx.mock
def test_github_callback_creates_user_and_sets_session_cookie(client, db_session):
    respx.post(GITHUB_TOKEN_URL).mock(return_value=Response(200, json={"access_token": "gho_abc123"}))
    respx.get(f"{GITHUB_API_BASE}/user").mock(
        return_value=Response(
            200, json={"id": 555, "login": "octocat", "email": "octo@cat.dev", "avatar_url": "a.png"}
        )
    )

    response = client.get(
        "/api/v1/auth/github/callback",
        params={"code": "some-code", "state": "matching-state"},
        cookies={"reachable_oauth_state": "matching-state"},
        follow_redirects=False,
    )

    assert response.status_code in (302, 307)
    assert SESSION_COOKIE_NAME in response.cookies

    user = db_session.query(User).filter(User.github_user_id == 555).one()
    assert user.github_login == "octocat"
    assert decrypt_token(user.access_token_encrypted) == "gho_abc123"


def test_github_callback_rejects_mismatched_state(client):
    response = client.get(
        "/api/v1/auth/github/callback",
        params={"code": "some-code", "state": "attacker-state"},
        cookies={"reachable_oauth_state": "real-state"},
        follow_redirects=False,
    )

    assert response.status_code == 400


def test_me_requires_authentication(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_repositories_require_authentication(client):
    response = client.get("/api/v1/repositories")

    assert response.status_code == 401
