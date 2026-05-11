"""Tests for the two-path registration flow."""

import pytest

from app.models import Role, User
from app.models.invite import OperationInvite
from app.models.operation import Operation
from app.models.user import MembershipStatus


@pytest.fixture
def roles(db_session):
    admin = Role(name="admin", description="Administrator")
    manager = Role(name="manager", description="Manager")
    db_session.add_all([admin, manager])
    db_session.commit()
    return {"admin": admin, "manager": manager}


def test_new_operation_registration_creates_operation_and_admin(client, roles, db_session):
    r = client.post(
        "/users/register",
        json={
            "email": "owner@example.com",
            "password": "secret123",
            "full_name": "Farm Owner",
            "operation_name": "Green Acres",
            "operation_slug": "green-acres",
        },
    )
    assert r.status_code == 201
    user = db_session.query(User).filter_by(email="owner@example.com").one()
    op = db_session.query(Operation).filter_by(slug="green-acres").one()
    assert user.operation_id == op.id
    assert op.name == "Green Acres"
    assert any(role.name == "admin" for role in user.roles)
    assert user.membership_status == MembershipStatus.ACTIVE


def test_duplicate_slug_returns_409(client, roles, db_session):
    client.post(
        "/users/register",
        json={
            "email": "first@example.com",
            "password": "secret123",
            "full_name": "First",
            "operation_name": "Green Acres",
            "operation_slug": "green-acres",
        },
    )
    r = client.post(
        "/users/register",
        json={
            "email": "second@example.com",
            "password": "secret123",
            "full_name": "Second",
            "operation_name": "Green Acres Too",
            "operation_slug": "green-acres",
        },
    )
    assert r.status_code == 409
    assert "slug" in r.json()["detail"].lower()


def test_duplicate_email_returns_400(client, roles, db_session):
    client.post(
        "/users/register",
        json={
            "email": "dup@example.com",
            "password": "secret123",
            "full_name": "First",
            "operation_name": "Farm A",
            "operation_slug": "farm-a",
        },
    )
    r = client.post(
        "/users/register",
        json={
            "email": "dup@example.com",
            "password": "secret123",
            "full_name": "Dup",
            "operation_name": "Farm B",
            "operation_slug": "farm-b",
        },
    )
    assert r.status_code == 400


def test_invalid_slug_format_returns_422(client, roles, db_session):
    for bad_slug in ["-bad-start", "bad-end-", "Has Spaces", "UPPERCASE", "special!"]:
        r = client.post(
            "/users/register",
            json={
                "email": "valid@example.com",
                "password": "secret123",
                "full_name": "Test",
                "operation_name": "Test Farm",
                "operation_slug": bad_slug,
            },
        )
        assert r.status_code == 422, f"Expected 422 for slug {bad_slug!r}, got {r.status_code}"


def test_join_with_invalid_code_returns_404(client, db_session):
    r = client.post(
        "/users/join",
        json={
            "email": "joiner@example.com",
            "password": "secret123",
            "full_name": "Joiner",
            "invite_code": "DOES-NOT-EXIST",
        },
    )
    assert r.status_code == 404


def test_join_with_valid_invite_creates_pending_user(client, roles, db_session):
    # Create an operation and a valid invite directly in the DB
    from datetime import datetime, timedelta, timezone
    op = Operation(name="Test Farm", slug="test-farm-join", is_demo=False)
    db_session.add(op)
    db_session.flush()

    # Create a founding admin user so the invite has a valid created_by_id
    from app.core.security import get_password_hash
    admin = User(
        email="admin-join@example.com",
        hashed_password=get_password_hash("secret"),
        full_name="Admin",
        operation_id=op.id,
        membership_status=MembershipStatus.ACTIVE,
        is_active=True,
    )
    db_session.add(admin)
    db_session.flush()

    invite = OperationInvite(
        code="VALID-INVITE-CODE-123",
        created_by_id=admin.id,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        operation_id=op.id,
    )
    db_session.add(invite)
    db_session.commit()

    r = client.post(
        "/users/join",
        json={
            "email": "joiner@example.com",
            "password": "secret123",
            "full_name": "Joiner",
            "invite_code": "VALID-INVITE-CODE-123",
        },
    )
    assert r.status_code == 201
    joiner = db_session.query(User).filter_by(email="joiner@example.com").one()
    assert joiner.operation_id == op.id
    assert joiner.membership_status == MembershipStatus.PENDING

    # Invite should be marked as used
    db_session.refresh(invite)
    assert invite.used_at is not None
    assert invite.used_by_id == joiner.id


def test_join_with_used_invite_returns_409(client, roles, db_session):
    from datetime import datetime, timedelta, timezone
    op = Operation(name="Farm Used", slug="farm-used", is_demo=False)
    db_session.add(op)
    db_session.flush()

    from app.core.security import get_password_hash
    admin = User(
        email="admin-used@example.com",
        hashed_password=get_password_hash("secret"),
        full_name="Admin",
        operation_id=op.id,
        membership_status=MembershipStatus.ACTIVE,
        is_active=True,
    )
    db_session.add(admin)
    db_session.flush()

    invite = OperationInvite(
        code="ALREADY-USED-CODE",
        created_by_id=admin.id,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        used_at=datetime.now(timezone.utc),  # already consumed
        operation_id=op.id,
    )
    db_session.add(invite)
    db_session.commit()

    r = client.post(
        "/users/join",
        json={
            "email": "late@example.com",
            "password": "secret123",
            "full_name": "Late",
            "invite_code": "ALREADY-USED-CODE",
        },
    )
    assert r.status_code == 409
