import secrets
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from ..database import Base
from .mixins import OperationScopedMixin

if TYPE_CHECKING:
    from .user import User


def _default_expires_at() -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=7)


class OperationInvite(Base, OperationScopedMixin):
    __tablename__ = "operation_invites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    used_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    created_by: Mapped["User"] = relationship(foreign_keys=[created_by_id])
    used_by: Mapped[Optional["User"]] = relationship(foreign_keys=[used_by_id])

    @property
    def status(self) -> str:
        if self.used_at is not None:
            return "used"
        if not self.is_active:
            return "revoked"
        if datetime.now(timezone.utc) > self.expires_at:
            return "expired"
        return "active"

    @staticmethod
    def generate_code() -> str:
        return secrets.token_urlsafe(12)
