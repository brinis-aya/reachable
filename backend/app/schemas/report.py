from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    scan_id: int
    content: str
    generated_at: datetime
    model_used: str
