import enum
from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class ReachabilityStatus(str, enum.Enum):
    REACHABLE = "reachable"
    NOT_REACHABLE = "not_reachable"
    UNKNOWN = "unknown"


class ReachabilityResult(Base):
    __tablename__ = "reachability_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    vulnerability_id: Mapped[int] = mapped_column(
        ForeignKey("vulnerabilities.id", ondelete="CASCADE"), unique=True, index=True
    )

    status: Mapped[ReachabilityStatus] = mapped_column(
        Enum(ReachabilityStatus, native_enum=False), default=ReachabilityStatus.UNKNOWN
    )
    # Uncertainty must never be silently collapsed into a "safe" claim, so a
    # low-confidence analysis stays UNKNOWN rather than NOT_REACHABLE.
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    evidence: Mapped[dict] = mapped_column(JSON, default=dict)  # matched files/symbols/line numbers
    analyzed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    vulnerability: Mapped["Vulnerability"] = relationship(back_populates="reachability_result")
