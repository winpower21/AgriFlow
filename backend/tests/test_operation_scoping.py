"""Verify the session-level scoping hook isolates rows between Operations."""

import pytest

from app.core.operation_scope import current_operation_id, unscoped
from app.models import Plantation
from app.models.operation import Operation


def test_queries_only_return_current_operation_rows(db_session):
    op_a = Operation(name="A", slug="a")
    op_b = Operation(name="B", slug="b")
    db_session.add_all([op_a, op_b])
    db_session.flush()

    db_session.add(Plantation(name="A1", operation_id=op_a.id))
    db_session.add(Plantation(name="A2", operation_id=op_a.id))
    db_session.add(Plantation(name="B1", operation_id=op_b.id))
    db_session.commit()

    token = current_operation_id.set(op_a.id)
    try:
        rows = db_session.query(Plantation).all()
        names = sorted(p.name for p in rows)
        assert names == ["A1", "A2"], f"Expected only op_a rows, got {names}"
    finally:
        current_operation_id.reset(token)


def test_unscoped_bypasses_filter(db_session):
    op_a = Operation(name="A", slug="a")
    op_b = Operation(name="B", slug="b")
    db_session.add_all([op_a, op_b])
    db_session.flush()

    db_session.add(Plantation(name="A1", operation_id=op_a.id))
    db_session.add(Plantation(name="B1", operation_id=op_b.id))
    db_session.commit()

    token = current_operation_id.set(op_a.id)
    try:
        with unscoped():
            rows = db_session.query(Plantation).all()
        assert {p.name for p in rows} == {"A1", "B1"}
    finally:
        current_operation_id.reset(token)


def test_no_context_returns_all_rows(db_session):
    """When no operation_id is in context (e.g. startup), the hook is a no-op."""
    op_a = Operation(name="A", slug="a")
    db_session.add(op_a)
    db_session.flush()
    db_session.add(Plantation(name="A1", operation_id=op_a.id))
    db_session.commit()

    rows = db_session.query(Plantation).all()
    assert any(p.name == "A1" for p in rows)
