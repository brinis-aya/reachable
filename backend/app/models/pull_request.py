from sqlalchemy import BigInteger, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import TimestampMixin


class PullRequest(TimestampMixin, Base):
    __tablename__ = "pull_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    fix_id: Mapped[int] = mapped_column(ForeignKey("fixes.id", ondelete="CASCADE"), unique=True, index=True)

    github_pr_number: Mapped[int] = mapped_column(BigInteger)
    url: Mapped[str] = mapped_column(String(1024))
    status: Mapped[str] = mapped_column(String(32), default="open")  # open | merged | closed

    fix: Mapped["Fix"] = relationship(back_populates="pull_request")
