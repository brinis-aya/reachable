import respx
from httpx import Response

from app.core.config import Settings
from app.services.github.oauth_client import (
    GITHUB_API_BASE,
    GITHUB_TOKEN_URL,
    OAuthGitHubClient,
)


def _settings() -> Settings:
    return Settings(
        github_oauth_client_id="test-client-id",
        github_oauth_client_secret="test-client-secret",
        github_oauth_redirect_uri="http://localhost:8000/api/v1/auth/github/callback",
    )


def test_build_authorize_url_includes_state_and_scope():
    client = OAuthGitHubClient(_settings())
    url = client.build_authorize_url("abc123")

    assert url.startswith("https://github.com/login/oauth/authorize?")
    assert "client_id=test-client-id" in url
    assert "state=abc123" in url
    assert "scope=" in url


@respx.mock
async def test_exchange_code_for_token():
    respx.post(GITHUB_TOKEN_URL).mock(return_value=Response(200, json={"access_token": "gho_abc"}))
    client = OAuthGitHubClient(_settings())

    token = await client.exchange_code_for_token("some-code")

    assert token == "gho_abc"


@respx.mock
async def test_get_authenticated_user_falls_back_to_email_endpoint():
    respx.get(f"{GITHUB_API_BASE}/user").mock(
        return_value=Response(200, json={"id": 1, "login": "octocat", "email": None, "avatar_url": "a.png"})
    )
    respx.get(f"{GITHUB_API_BASE}/user/emails").mock(
        return_value=Response(200, json=[{"email": "octo@cat.dev", "primary": True}])
    )
    client = OAuthGitHubClient(_settings())

    user = await client.get_authenticated_user("gho_abc")

    assert user.github_user_id == 1
    assert user.login == "octocat"
    assert user.email == "octo@cat.dev"


@respx.mock
async def test_list_repositories_follows_pagination():
    responses = [
        Response(
            200,
            json=[{"id": 1, "name": "repo-a", "owner": {"login": "octocat"}, "default_branch": "main", "private": False}],
            headers={"Link": f'<{GITHUB_API_BASE}/user/repos?page=2>; rel="next"'},
        ),
        Response(
            200,
            json=[{"id": 2, "name": "repo-b", "owner": {"login": "octocat"}, "default_branch": "main", "private": True}],
        ),
    ]
    route = respx.get(url__regex=rf"{GITHUB_API_BASE}/user/repos.*").mock(side_effect=responses)
    client = OAuthGitHubClient(_settings())

    repos = await client.list_repositories("gho_abc")

    assert [r.github_repo_id for r in repos] == [1, 2]
    assert route.call_count == 2
