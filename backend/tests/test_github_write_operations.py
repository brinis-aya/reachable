import respx
from httpx import Response

from app.core.config import Settings
from app.services.github.errors import GitHubApiError
from app.services.github.oauth_client import GITHUB_API_BASE, OAuthGitHubClient


def _client() -> OAuthGitHubClient:
    return OAuthGitHubClient(Settings(github_oauth_client_id="x", github_oauth_client_secret="y"))


@respx.mock
async def test_create_branch_resolves_base_sha_and_creates_ref():
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/git/ref/heads/main").mock(
        return_value=Response(200, json={"object": {"sha": "abc123"}})
    )
    create_ref = respx.post(f"{GITHUB_API_BASE}/repos/octocat/demo/git/refs").mock(return_value=Response(201))

    await _client().create_branch("gho_abc", "octocat", "demo", "main", "reachable/fix-1")

    assert create_ref.calls[0].request.content
    import json

    body = json.loads(create_ref.calls[0].request.content)
    assert body == {"ref": "refs/heads/reachable/fix-1", "sha": "abc123"}


@respx.mock
async def test_create_branch_is_idempotent_when_ref_already_exists():
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/git/ref/heads/main").mock(
        return_value=Response(200, json={"object": {"sha": "abc123"}})
    )
    respx.post(f"{GITHUB_API_BASE}/repos/octocat/demo/git/refs").mock(
        return_value=Response(422, json={"message": "Reference already exists"})
    )

    # Should not raise.
    await _client().create_branch("gho_abc", "octocat", "demo", "main", "reachable/fix-1")


@respx.mock
async def test_create_branch_raises_on_other_errors():
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/git/ref/heads/main").mock(return_value=Response(404))

    try:
        await _client().create_branch("gho_abc", "octocat", "demo", "main", "reachable/fix-1")
        assert False, "expected GitHubApiError"
    except GitHubApiError:
        pass


@respx.mock
async def test_create_or_update_file_includes_sha_when_file_exists():
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/contents/requirements.txt").mock(
        return_value=Response(200, json={"sha": "filesha123"})
    )
    put_route = respx.put(f"{GITHUB_API_BASE}/repos/octocat/demo/contents/requirements.txt").mock(
        return_value=Response(200)
    )

    await _client().create_or_update_file(
        "gho_abc", "octocat", "demo", "reachable/fix-1", "requirements.txt", "PyYAML==5.4\n", "Bump PyYAML"
    )

    import json

    body = json.loads(put_route.calls[0].request.content)
    assert body["sha"] == "filesha123"
    assert body["branch"] == "reachable/fix-1"
    assert body["message"] == "Bump PyYAML"


@respx.mock
async def test_create_or_update_file_omits_sha_for_new_file():
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/contents/new.txt").mock(return_value=Response(404))
    put_route = respx.put(f"{GITHUB_API_BASE}/repos/octocat/demo/contents/new.txt").mock(return_value=Response(201))

    await _client().create_or_update_file("gho_abc", "octocat", "demo", "branch", "new.txt", "content", "msg")

    import json

    body = json.loads(put_route.calls[0].request.content)
    assert "sha" not in body


@respx.mock
async def test_create_pull_request_returns_number_and_url():
    respx.post(f"{GITHUB_API_BASE}/repos/octocat/demo/pulls").mock(
        return_value=Response(201, json={"number": 42, "html_url": "https://github.com/octocat/demo/pull/42"})
    )

    pr = await _client().create_pull_request(
        "gho_abc", "octocat", "demo", "Bump PyYAML", "body", "reachable/fix-1", "main"
    )

    assert pr.number == 42
    assert pr.url == "https://github.com/octocat/demo/pull/42"
