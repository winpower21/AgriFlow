"""
Operation scoping infrastructure.

How it works:
    1. `current_operation_id` is a `ContextVar[int | None]` set by the
       `get_current_user` dependency on every authenticated request.
    2. SQLAlchemy's `do_orm_execute` event fires for every ORM query.
    3. We inspect the query, and for each entity inheriting
       OperationScopedMixin we inject `WHERE operation_id = :ctx_op_id`.
    4. If the context var is unset (e.g., during startup seeding,
       Alembic migrations, or tests that opt out), the hook is a no-op.

Why a session-level hook (vs. manual `.filter()` everywhere):
    Manual filtering is one missed call away from a tenant data leak.
    A central hook is bulletproof: every ORM read passes through it.
    Writes are guarded by the dependency layer setting operation_id on
    new rows; the hook only affects reads.

Bypass for trusted code:
    Use the `unscoped()` context manager when you genuinely need a
    cross-Operation query (e.g., the demo sweeper deletes by expires_at).
"""

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Optional

from sqlalchemy import event
from sqlalchemy.orm import Session, with_loader_criteria

from app.models.mixins import OperationScopedMixin

current_operation_id: ContextVar[Optional[int]] = ContextVar(
    "current_operation_id", default=None
)
_bypass_scoping: ContextVar[bool] = ContextVar("_bypass_scoping", default=False)


@contextmanager
def unscoped():
    """Temporarily disable Operation scoping for the current task.

    Use sparingly — this is the only sanctioned escape hatch."""
    token = _bypass_scoping.set(True)
    try:
        yield
    finally:
        _bypass_scoping.reset(token)


def require_operation_id() -> int:
    """Return the current request's operation_id, or raise if not set.

    Called inside CRUD create paths that construct scoped ORM objects.
    The ContextVar is always set by get_current_user before any DB work,
    so this raises only if called outside an authenticated request.
    """
    op_id = current_operation_id.get()
    if op_id is None:
        raise RuntimeError(
            "require_operation_id called with no operation context — "
            "this function must be called from an authenticated request"
        )
    return op_id


def install_scoping_hook() -> None:
    """Register the do_orm_execute listener on the global Session class.

    Idempotent: safe to call multiple times (event.listen dedupes).
    """

    @event.listens_for(Session, "do_orm_execute")
    def _apply_operation_filter(orm_execute_state):
        if _bypass_scoping.get():
            return
        op_id = current_operation_id.get()
        if op_id is None:
            return
        if not orm_execute_state.is_select:
            return

        orm_execute_state.statement = orm_execute_state.statement.options(
            with_loader_criteria(
                OperationScopedMixin,
                lambda cls: cls.operation_id == op_id,
                include_aliases=True,
            )
        )
