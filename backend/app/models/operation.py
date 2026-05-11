"""
Operation model — top-level multi-tenancy boundary.

An Operation owns all domain data (plantations, batches, transformations, etc.)
for a single agricultural enterprise. Every domain table carries an
`operation_id` FK to enforce data isolation between Operations.

Lifecycle states:
    - Active production Operations: is_demo=False, expires_at=None.
    - Demo Operations (set in a future plan): is_demo=True, expires_at=NOW()+45min.
"""

from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from ..database import Base

if TYPE_CHECKING:
    from .user import User


class Operation(Base):
    __tablename__ = "operations"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    onboarding_step: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, default=0)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now(), nullable=False
    )

    users: Mapped[List["User"]] = relationship(back_populates="operation")

    def __repr__(self) -> str:
        return f"<Operation(id={self.id}, slug={self.slug!r}, is_demo={self.is_demo})>"
