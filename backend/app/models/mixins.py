"""
Reusable mixins for domain models.

OperationScopedMixin:
    Adds an `operation_id` FK to every model that participates in
    multi-tenancy. The session-level scoping hook in
    `app.core.operation_scope` filters all queries on these models by
    the current request's Operation.
"""

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column


class OperationScopedMixin:
    """Mixin that tags a model as Operation-scoped.

    Every concrete domain table (Plantation, Batch, Personnel, ...) inherits
    this mixin to receive the `operation_id` FK. Child tables (e.g.,
    BatchParent, TransformationInput) ALSO inherit it so the scoping hook
    can filter them directly without traversing the parent FK chain.
    """

    operation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("operations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
