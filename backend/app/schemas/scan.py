from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.scan import ScanStatus


class ScanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    repository_id: int
    status: ScanStatus
    commit_sha: str | None
    triggered_by: str
    started_at: datetime | None
    completed_at: datetime | None
    error_message: str | None
