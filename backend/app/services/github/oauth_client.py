import base64

import httpx

from app.core.config import Settings
from app.services.github.client import GitHubRepo, GitHubUser
from app.services.github.errors import GitHubApiError

GITHUB_API_BASE = "https://api.github.com"
GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"

# Minimal scope needed to read repo contents and open PRs against
# repositories the user explicitly connects. No org/admin scopes.
OAUTH_SCOPE = "repo read:user user:email"

# Hard cap on paginated repo listing so a pathological response can't loop
# forever or exhaust memory.
MAX_REPO_PAGES = 10

# Repository archives are untrusted content from potentially adversarial
# repos; cap the download so a huge/hostile repo can't exhaust memory.
MAX_ARCHIVE_BYTES = 50 * 1024 * 1024


class OAuthGitHubClient:
    """GitHubClient implementation backed by a standard OAuth App flow."""

    def __init__(self, settings: Settings):
        self._client_id = settings.github_oauth_client_id
        self._client_secret = settings.github_oauth_client_secret
        self._redirect_uri = settings.github_oauth_redirect_uri

    def build_authorize_url(self, state: str) -> str:
        params = httpx.QueryParams(
            {
                "client_id": self._client_id,
                "redirect_uri": self._redirect_uri,
                "scope": OAUTH_SCOPE,
                "state": state,
                "allow_signup": "true",
            }
        )
        return f"{GITHUB_AUTHORIZE_URL}?{params}"

    async def exchange_code_for_token(self, code: str) -> str:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(
                GITHUB_TOKEN_URL,
                headers={"Accept": "application/json"},
                data={
                    "client_id": self._client_id,
                    "client_secret": self._client_secret,
                    "code": code,
                    "redirect_uri": self._redirect_uri,
                },
            )
        if response.status_code != 200:
            raise GitHubApiError("GitHub token exchange failed", response.status_code)
        payload = response.json()
        if "error" in payload:
            raise GitHubApiError(payload.get("error_description", payload["error"]))
        access_token = payload.get("access_token")
        if not access_token:
            raise GitHubApiError("GitHub token exchange returned no access_token")
        return access_token

    async def get_authenticated_user(self, access_token: str) -> GitHubUser:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(f"{GITHUB_API_BASE}/user", headers=self._auth_headers(access_token))
        if response.status_code != 200:
            raise GitHubApiError("Failed to fetch GitHub user", response.status_code)
        data = response.json()

        email = data.get("email")
        if not email:
            email = await self._fetch_primary_email(access_token)

        return GitHubUser(
            github_user_id=data["id"],
            login=data["login"],
            email=email,
            avatar_url=data.get("avatar_url"),
        )

    async def list_repositories(self, access_token: str) -> list[GitHubRepo]:
        repos: list[GitHubRepo] = []
        async with httpx.AsyncClient(timeout=10) as client:
            url = f"{GITHUB_API_BASE}/user/repos"
            params = {"per_page": 100, "sort": "updated", "affiliation": "owner,collaborator"}
            for _ in range(MAX_REPO_PAGES):
                response = await client.get(url, headers=self._auth_headers(access_token), params=params)
                if response.status_code != 200:
                    raise GitHubApiError("Failed to list GitHub repositories", response.status_code)
                for item in response.json():
                    repos.append(
                        GitHubRepo(
                            github_repo_id=item["id"],
                            owner=item["owner"]["login"],
                            name=item["name"],
                            default_branch=item.get("default_branch", "main"),
                            private=item.get("private", False),
                        )
                    )
                next_url = response.links.get("next", {}).get("url")
                if not next_url:
                    break
                url, params = next_url, None
        return repos

    async def get_repository(self, access_token: str, github_repo_id: int) -> GitHubRepo:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                f"{GITHUB_API_BASE}/repositories/{github_repo_id}", headers=self._auth_headers(access_token)
            )
        if response.status_code != 200:
            raise GitHubApiError("Failed to fetch GitHub repository", response.status_code)
        item = response.json()
        return GitHubRepo(
            github_repo_id=item["id"],
            owner=item["owner"]["login"],
            name=item["name"],
            default_branch=item.get("default_branch", "main"),
            private=item.get("private", False),
        )

    async def get_file_contents(self, access_token: str, owner: str, repo: str, path: str) -> str | None:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{path}",
                headers=self._auth_headers(access_token),
            )
        if response.status_code == 404:
            return None
        if response.status_code != 200:
            raise GitHubApiError(f"Failed to fetch {path}", response.status_code)
        data = response.json()
        if data.get("encoding") != "base64":
            raise GitHubApiError(f"Unexpected encoding for {path}: {data.get('encoding')}")
        return base64.b64decode(data["content"]).decode("utf-8", errors="replace")

    async def download_repository_archive(self, access_token: str, owner: str, repo: str, ref: str) -> bytes:
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/tarball/{ref}"
        async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
            async with client.stream("GET", url, headers=self._auth_headers(access_token)) as response:
                if response.status_code != 200:
                    raise GitHubApiError("Failed to download repository archive", response.status_code)
                chunks = bytearray()
                async for chunk in response.aiter_bytes():
                    chunks.extend(chunk)
                    if len(chunks) > MAX_ARCHIVE_BYTES:
                        raise GitHubApiError("Repository archive exceeds the size limit for analysis")
                return bytes(chunks)

    async def _fetch_primary_email(self, access_token: str) -> str | None:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(f"{GITHUB_API_BASE}/user/emails", headers=self._auth_headers(access_token))
        if response.status_code != 200:
            return None
        for entry in response.json():
            if entry.get("primary"):
                return entry.get("email")
        return None

    @staticmethod
    def _auth_headers(access_token: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
