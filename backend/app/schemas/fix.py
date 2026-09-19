from pydantic import BaseModel, ConfigDict

from app.models.fix import FixStatus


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
