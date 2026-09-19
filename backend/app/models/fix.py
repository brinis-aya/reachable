import enum

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import TimestampMixin


class FixStatus(str, enum.Enum):
    PENDING = "pending"
    TESTING = "testing"
    PASSED = "passed"
    FAILED = "failed"
    REVERTED = "reverted"
    PR_CREATED = "pr_created"


class Fix(TimestampMixin, Base):
    __tablename__ = "fixes"

    id: Mapped[int] = mapped_column(primary_key=True)
    vulnerability_id: Mapped[int] = mapped_column(ForeignKey("vulnerabilities.id", ondelete="CASCADE"), index=True)
    scan_id: Mapped[int] = mapped_column(ForeignKey("scans.id", ondelete="CASCADE"), index=True)

    branch_name: Mapped[str] = mapped_column(String(255))
    from_version: Mapped[str] = mapped_column(String(64))
    to_version: Mapped[str] = mapped_column(String(64))
    status: Mapped[FixStatus] = mapped_column(Enum(FixStatus, native_enum=False), default=FixStatus.PENDING)
    failure_reason: Mapped[str | None] = mapped_column(String(2048), nullable=True)

    vulnerability: Mapped["Vulnerability"] = relationship(back_populates="fixes")
    test_run: Mapped["TestRun | None"] = relationship(back_populates="fix", uselist=False, cascade="all, delete-orphan")
    pull_request: Mapped["PullRequest | None"] = relationship(
        back_populates="fix", uselist=False, cascade="all, delete-orphan"
    )
