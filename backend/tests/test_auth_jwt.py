"""Verify the JWT issued at login carries operation_id."""

import pytest
from jose import jwt

from app.config import settings
from app.models import Role, User
from app.models.operation import Operation
from app.core.security import get_password_hash


@pytest.fixture
def seeded_user(db_session):
    op = Operation(name="Test Op", slug="test-op")
    db_session.add(op)
    db_session.flush()
    role = Role(name="admin", description="Administrator")
    db_session.add(role)
    db_session.flush()
    user = User(
        email="alice@example.com",
        hashed_password=get_password_hash("secret123"),
        full_name="Alice",
        is_active=True,
        is_verified=True,
        operation_id=op.id,
        membership_status="ACTIVE",
    )
    user.roles.append(role)
    db_session.add(user)
    db_session.commit()
    return user, op


def test_login_jwt_contains_operation_id(client, seeded_user):
    user, op = seeded_user
    r = client.post(
        "/auth/login",
        data={"username": "alice@example.com", "password": "secret123"},
    )
    assert r.status_code == 200
    token = r.json()["access_token"]
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    assert payload["user"] == user.id
    assert payload["operation_id"] == op.id
