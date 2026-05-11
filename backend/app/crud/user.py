"""
User CRUD service module.

Provides ``UserService``, which encapsulates all database operations related
to user accounts, authentication, and role management.

Key design decisions:
  - **First-user-as-admin pattern**: The router layer calls ``get_user_count()``
    to detect an empty user table and delegates to ``create_admin_user()``
    instead of ``create_user()`` for the very first registration, ensuring
    the system always has at least one admin.
  - **Role tracking**: Each user has a many-to-many ``roles`` relationship
    via the ``user_roles`` association table. ``change_user_role()`` replaces
    the user's role list.
  - **Password hashing**: Plaintext passwords are hashed via bcrypt
    (``get_password_hash``) before storage. The raw password never reaches
    the database.
"""

from typing import List, Optional

from sqlalchemy.orm import Session

from ..core.operation_scope import require_operation_id
from ..core.security import (
    get_password_hash,
    verify_password,
)
from ..models import Role, User
from ..models.user import MembershipStatus
from ..schemas import User as UserSchema
from ..schemas import UserCreate, UserUpdate


class UserService:
    """Service class for user-related database operations.

    Follows the service-object pattern: instantiate with a SQLAlchemy
    ``Session`` (typically via FastAPI's ``get_db`` dependency), then
    call methods to query or mutate user records.

    Attributes:
        db: The active SQLAlchemy session used for all queries.
    """

    def __init__(self, db: Session):
        self.db = db

    def get_user(self, user_id: int) -> Optional[UserSchema]:
        """Get a user by ID."""
        return self.db.query(User).filter(User.id == user_id).first()

    def get_user_by_email(self, email: str) -> Optional[UserSchema]:
        """Get a user by email.

        Email is the unique login identifier in AgriFlow (no separate
        username field exists on the User model).
        """
        return self.db.query(User).filter(User.email == email).first()

    def get_users(self, skip: int = 0, limit: int = 100) -> List[UserSchema]:
        """Get a list of users with pagination, scoped to the current operation."""
        op_id = require_operation_id()
        return self.db.query(User).filter(User.operation_id == op_id).offset(skip).limit(limit).all()

    def get_user_count(self) -> int:
        """Get the total number of users.

        Used by the registration endpoint to implement the
        first-user-as-admin pattern: when count is 0 the caller
        promotes the new user to admin automatically.
        """
        return self.db.query(User).count()

    def get_user_roles(self, user_or_id: int | User) -> List[str]:
        """Get a list of role names for a user.

        Accepts either a user ID (int) or a User ORM instance.
        If a User object is passed, the roles relationship is read
        directly without an extra DB query.
        """
        if isinstance(user_or_id, User):
            return [role.name for role in user_or_id.roles]

        user = self.get_user(user_or_id)
        if user:
            return [role.name for role in user.roles]
        return []

    def get_unverified_users(self) -> List[UserSchema]:
        """Get a list of unverified users, ordered by ID.

        Note: Uses Python ``not`` on the column attribute, which may not
        produce the intended SQL filter. Consider ``User.is_verified == False``
        for a correct SQLAlchemy boolean filter.
        """
        return self.db.query(User).filter(User.is_verified == False).order_by(User.id).all()

    def create_user(self, user: UserCreate, operation_id: int) -> UserSchema:
        """Create a new manager-role user in PENDING state for an existing Operation."""
        hashed_password = get_password_hash(user.password)
        default_role = self.db.query(Role).filter(Role.name == "manager").first()
        if not default_role:
            raise ValueError("Default 'manager' role not found in database")
        db_user = User(
            email=user.email,
            full_name=user.full_name,
            hashed_password=hashed_password,
            operation_id=operation_id,
            membership_status=MembershipStatus.PENDING,
        )
        db_user.roles.append(default_role)
        self.db.add(db_user)
        self.db.commit()
        self.db.refresh(db_user)
        return db_user

    def create_admin_user(self, user: UserCreate, operation_id: int) -> UserSchema:
        """Create the founding admin for an Operation — ACTIVE immediately."""
        hashed_password = get_password_hash(user.password)
        admin_role = self.db.query(Role).filter(Role.name == "admin").first()
        if not admin_role:
            raise ValueError("'admin' role not found in database")
        db_user = User(
            email=user.email,
            hashed_password=hashed_password,
            full_name=user.full_name,
            is_active=True,
            is_verified=True,
            operation_id=operation_id,
            membership_status=MembershipStatus.ACTIVE,
        )
        db_user.roles.append(admin_role)
        self.db.add(db_user)
        self.db.commit()
        self.db.refresh(db_user)
        return db_user

    def _get_user_in_operation(self, user_id: int) -> Optional[User]:
        """Get a user by ID scoped to the current operation. Used by admin mutation methods."""
        op_id = require_operation_id()
        return self.db.query(User).filter(User.id == user_id, User.operation_id == op_id).first()

    def update_user(self, user_id: int, user: UserUpdate) -> Optional[UserSchema]:
        """Update a user's mutable fields.

        Only fields explicitly set in the ``UserUpdate`` payload are
        applied (``exclude_unset=True``). If the payload includes a
        ``password`` field, it is hashed before storage and mapped to
        the ``hashed_password`` column.
        """
        db_user = self._get_user_in_operation(user_id)
        if not db_user:
            return None

        update_data = user.model_dump(exclude_unset=True)

        # Hash password if it's being updated
        if "password" in update_data:
            update_data["hashed_password"] = get_password_hash(
                update_data.pop("password")
            )

        for field, value in update_data.items():
            setattr(db_user, field, value)

        self.db.commit()
        self.db.refresh(db_user)
        return db_user

    def delete_user(self, user_id: int) -> bool:
        """Delete a user by ID. Returns True on success, False if not found."""
        db_user = self._get_user_in_operation(user_id)
        if not db_user:
            return False

        self.db.delete(db_user)
        self.db.commit()
        return True

    def change_user_role(self, user_id: int, role_name: str):
        """Change a user's role by replacing their current roles with the new one.

        Replaces the user's many-to-many ``roles`` list with a single-element
        list containing the new role. Returns the updated User, or None if
        the user or role is not found.
        """
        db_user = self._get_user_in_operation(user_id)
        if not db_user:
            return None
        new_role = self.db.query(Role).filter(Role.name == role_name).first()
        if not new_role:
            return None
        db_user.roles = [new_role]
        self.db.commit()
        self.db.refresh(db_user)
        return db_user

    def get_pending_users(self) -> List[UserSchema]:
        """Return all PENDING users in the current Operation."""
        op_id = require_operation_id()
        return (
            self.db.query(User)
            .filter(
                User.membership_status == MembershipStatus.PENDING,
                User.operation_id == op_id,
            )
            .order_by(User.created_at.asc())
            .all()
        )

    def approve_user(self, user_id: int) -> Optional[str] | UserSchema:
        """Approve a PENDING user — sets membership_status, is_active, and is_verified to ACTIVE/True."""
        user = self._get_user_in_operation(user_id)
        if not user:
            return "not_found"
        if user.membership_status != MembershipStatus.PENDING:
            return "not_pending"
        user.membership_status = MembershipStatus.ACTIVE
        user.is_active = True
        user.is_verified = True
        self.db.commit()
        self.db.refresh(user)
        return user

    def reject_user(self, user_id: int) -> Optional[str] | UserSchema:
        """Reject a PENDING user — sets membership_status to REJECTED."""
        user = self._get_user_in_operation(user_id)
        if not user:
            return "not_found"
        if user.membership_status != MembershipStatus.PENDING:
            return "not_pending"
        user.membership_status = MembershipStatus.REJECTED
        self.db.commit()
        self.db.refresh(user)
        return user

    def revoke_user(self, user_id: int) -> Optional[str] | UserSchema:
        """Revoke an ACTIVE user's access."""
        user = self._get_user_in_operation(user_id)
        if not user:
            return "not_found"
        if user.membership_status != MembershipStatus.ACTIVE:
            return "not_active"
        user.membership_status = MembershipStatus.REVOKED
        self.db.commit()
        self.db.refresh(user)
        return user

    def authenticate_user(self, email: str, password: str) -> Optional[UserSchema]:
        """Authenticate a user by email and plaintext password.

        Looks up the user by email, then verifies the provided plaintext
        password against the stored bcrypt hash. Uses membership_status as
        the single source of truth for account access — the legacy is_active
        and is_verified flags are set in sync by approve_user but are no
        longer the auth gate.

        Returns a tuple of (User | None, error_reason | None).
        Error reasons: "invalid_credentials", "not_active".
        """
        user = self.get_user_by_email(email)
        if not user:
            return None, "invalid_credentials"
        if not verify_password(password, user.hashed_password):
            return None, "invalid_credentials"
        if user.membership_status != MembershipStatus.ACTIVE:
            return None, "not_active"
        return user, None
