from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.test_run import TestRunStatus


class TestRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    fix_id: int
    status: TestRunStatus
    logs: str
    started_at: datetime
    completed_at: datetime | None
