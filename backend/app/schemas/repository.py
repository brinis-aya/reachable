from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RepositoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner: str
    name: str
    default_branch: str
    last_scanned_at: datetime | None


class AvailableGitHubRepo(BaseModel):
    """A repo from the user's GitHub account, for the 'connect' picker."""

    github_repo_id: int
    owner: str
    name: str
    default_branch: str
    private: bool
    already_connected: bool


class RepositoryConnectRequest(BaseModel):
    github_repo_id: int
