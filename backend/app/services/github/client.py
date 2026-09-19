"""GitHubClient interface.

Implemented today by OAuthGitHubClient (per-user OAuth token). A future
AppGitHubClient (installation-token based) can implement the same interface
without touching any caller — see docs/github-app-migration.md.
"""
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class GitHubUser:
    github_user_id: int
    login: str
    email: str | None
    avatar_url: str | None


@dataclass(frozen=True)
class GitHubRepo:
    github_repo_id: int
    owner: str
    name: str
    default_branch: str
    private: bool


class GitHubClient(Protocol):
    async def exchange_code_for_token(self, code: str) -> str:
        """Exchange an OAuth authorization code for an access token."""
        ...

    async def get_authenticated_user(self, access_token: str) -> GitHubUser:
        ...

    async def list_repositories(self, access_token: str) -> list[GitHubRepo]:
        """Repositories the authenticated user has access to."""
        ...

    async def get_repository(self, access_token: str, github_repo_id: int) -> GitHubRepo:
        ...

    async def get_file_contents(self, access_token: str, owner: str, repo: str, path: str) -> str | None:
        """Return a file's decoded text content, or None if it doesn't exist."""
        ...

    async def download_repository_archive(self, access_token: str, owner: str, repo: str, ref: str) -> bytes:
        """Return the gzipped tarball of the repository at `ref`."""
        ...
