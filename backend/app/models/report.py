from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    scan_id: Mapped[int] = mapped_column(ForeignKey("scans.id", ondelete="CASCADE"), unique=True, index=True)

    content: Mapped[str] = mapped_column(Text)  # markdown
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    model_used: Mapped[str] = mapped_column(String(128))

    scan: Mapped["Scan"] = relationship(back_populates="report")
