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
