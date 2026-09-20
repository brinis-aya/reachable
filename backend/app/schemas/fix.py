from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.fix import FixStatus


class PullRequestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    github_pr_number: int
    url: str
    status: str


class FixRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vulnerability_id: int
    scan_id: int
    branch_name: str
    from_version: str
    to_version: str
    status: FixStatus
    failure_reason: str | None
    pull_request: PullRequestRead | None


class FixHistoryEntry(BaseModel):
    """A fix, with enough dependency context to show in a history list
    without a separate lookup per row."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_name: str
    from_version: str
    to_version: str
    status: FixStatus
    failure_reason: str | None
    created_at: datetime
    dependency_name: str
    osv_id: str
    pull_request: PullRequestRead | None
