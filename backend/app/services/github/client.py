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


@dataclass(frozen=True)
class GitHubPullRequest:
    number: int
    url: str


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

    async def create_branch(self, access_token: str, owner: str, repo: str, base_branch: str, new_branch: str) -> None:
        """Create `new_branch` pointing at the tip of `base_branch`. A no-op
        (not an error) if the branch already exists."""
        ...

    async def create_or_update_file(
        self,
        access_token: str,
        owner: str,
        repo: str,
        branch: str,
        path: str,
        content: str,
        commit_message: str,
    ) -> None:
        ...

    async def delete_branch(self, access_token: str, owner: str, repo: str, branch: str) -> None:
        """Delete a branch. Used to revert a fix whose sandbox test failed."""
        ...

    async def create_pull_request(
        self,
        access_token: str,
        owner: str,
        repo: str,
        title: str,
        body: str,
        head_branch: str,
        base_branch: str,
    ) -> GitHubPullRequest:
        ...
