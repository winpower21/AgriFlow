"""
User management router.

Endpoints
---------
POST   /users/register              — Public registration (no auth required).
                                      The very first user registered is
                                      automatically promoted to **admin**.
GET    /users/all                    — List all users.            [admin only]
GET    /users/unverified             — List unverified users.     [admin only]
DELETE /users/delete-user/{id}       — Delete a user by ID.       [admin only]
PUT    /users/update/{id}            — Update user details.       [admin only]
PUT    /users/change-role/{id}       — Replace a user's roles.    [admin only]

Authentication / authorisation
------------------------------
- ``/register`` is **unauthenticated** so new users can sign up.
- Every other endpoint requires the ``admin`` role, enforced via the
  ``roles_required("admin")`` dependency.

Request / response schemas
--------------------------
- ``UserCreate``  — registration payload (email, password, full_name)
- ``UserUpdate``  — partial update payload
- ``RoleChange``  — single-field body ``{ "role": "<role_name>" }``
- ``User``        — standard user response model
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from ..core.dependencies import get_current_user, roles_required
from ..core.operation_scope import unscoped
from ..crud import UserService
from ..crud.invite import InviteService
from ..models.user import User as UserModel
from ..database import get_db
from ..models.expense import ExpenseCategory
from ..models.operation import Operation
from ..models.personnel import WageType
from ..schemas import JoinOperationRegister, NewOperationRegister, RoleChange, User, UserCreate, UserUpdate
from ..schemas.response import ApiResponse


def _seed_operation_defaults(db: Session, operation_id: int) -> None:
    """Seed system-level per-operation defaults when a new Operation is created."""
    system_categories = [
        {"name": "Labour", "description": "Wages and labour costs", "is_system": True},
        {"name": "Lease Cost", "description": "Plantation lease cost payments", "is_system": True},
    ]
    for cat_data in system_categories:
        db.add(ExpenseCategory(operation_id=operation_id, **cat_data))

    wage_types = [
        {"name": "Wage (Daily)", "calculation_method": "DAILY"},
        {"name": "Output (Per KG)", "calculation_method": "OUTPUT"},
        {"name": "Salary (Monthly)", "calculation_method": "MONTHLY"},
    ]
    for wt_data in wage_types:
        db.add(WageType(operation_id=operation_id, **wt_data))

    db.commit()

# NOTE: No router-level auth dependency — individual endpoints opt in via
# ``dependencies=[Depends(roles_required("admin"))]``.  The /register
# endpoint deliberately remains public.
router = APIRouter(
    prefix="/users",
    tags=["users"],
    responses={404: {"description": "Not found"}},
)


# ---------- Admin-only: list all users ----------
@router.get(
    "/all",
    response_model=ApiResponse[list[User]],
    status_code=200,
    dependencies=[Depends(roles_required("admin"))],  # Auth: admin role required
)
def get_all_users(db: Session = Depends(get_db)):
    """
    Get a list of all users.

    **Auth:** admin only (via ``roles_required("admin")`` dependency).
    Returns 404 if no users exist in the database.
    """
    user_service = UserService(db)
    users = user_service.get_users()
    if users:
        return ApiResponse(data=users)
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No users found")


# ---------- Public: new Operation registration ----------
@router.post("/register", response_model=User, status_code=201)
def register_new_operation(payload: NewOperationRegister, db: Session = Depends(get_db)):
    """Create a new Operation and its founding admin user.

    The registrant is immediately ACTIVE with the ``admin`` role.
    Returns 400 if the email is taken, 409 if the slug is already in use.
    """
    user_service = UserService(db)
    if user_service.get_user_by_email(email=payload.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered"
        )
    with unscoped():
        slug_taken = db.query(Operation).filter(Operation.slug == payload.operation_slug).first()
    if slug_taken:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Operation slug is already taken",
        )
    try:
        new_op = Operation(
            name=payload.operation_name,
            slug=payload.operation_slug,
            is_demo=False,
        )
        db.add(new_op)
        db.flush()
        user = user_service.create_admin_user(user=payload, operation_id=new_op.id)
        _seed_operation_defaults(db, new_op.id)
        return user
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Operation slug is already taken",
        )


# ---------- Public: join existing Operation ----------
@router.post("/join", response_model=User, status_code=201)
def join_operation(payload: JoinOperationRegister, db: Session = Depends(get_db)):
    """Join an existing Operation via a single-use invite code.

    Returns 400 if email is already registered.
    Returns 404/410/409 for invalid, expired, or already-used invite codes.
    New user starts with PENDING membership — admin must approve before access.
    """
    user_service = UserService(db)
    if user_service.get_user_by_email(email=payload.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered"
        )

    # Validate invite code (unscoped — no operation context yet)
    with unscoped():
        invite_result = InviteService(db).redeem(payload.invite_code)

    if isinstance(invite_result, str):
        error_map = {
            "not_found": (404, "Invite code not found"),
            "already_used": (409, "Invite code has already been used"),
            "revoked": (410, "Invite code has been revoked"),
            "expired": (410, "Invite code has expired"),
        }
        http_status, detail = error_map.get(invite_result, (400, "Invalid invite code"))
        raise HTTPException(status_code=http_status, detail=detail)

    invite = invite_result
    try:
        user = user_service.create_user(user=payload, operation_id=invite.operation_id)
        with unscoped():
            InviteService(db).mark_used(invite, user_id=user.id)
        return user
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered"
        )


# ---------- Admin-only: list unverified users ----------
@router.get(
    "/unverified",
    response_model=ApiResponse[list[User]],
    status_code=200,
    dependencies=[Depends(roles_required("admin"))],  # Auth: admin role required
)
def get_unverified_users(db: Session = Depends(get_db)):
    """
    Get a list of unverified users.

    **Auth:** admin only.
    Returns 404 when there are no unverified users.
    """
    user_service = UserService(db)
    unverified_users = user_service.get_unverified_users()
    if unverified_users:
        return ApiResponse(data=unverified_users)
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="No unverified users found"
    )


# ---------- Admin-only: delete a user ----------
@router.delete(
    "/delete-user/{id}",
    response_model=ApiResponse[User],
    status_code=200,
    dependencies=[Depends(roles_required("admin"))],  # Auth: admin role required
)
def delete_user(id: int, db: Session = Depends(get_db)):
    """
    Delete a user by ID.

    **Auth:** admin only.
    Returns 404 if the user does not exist.
    """
    user_service = UserService(db)
    user = user_service.delete_user(user_id=id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    return ApiResponse(data=user, message="User deleted successfully", type="success")


# ---------- Admin-only: update a user ----------
@router.put(
    "/update/{id}",
    response_model=ApiResponse[User],
    status_code=200,
    dependencies=[Depends(roles_required("admin"))],  # Auth: admin role required
)
def update_user(id: int, user: UserUpdate, db: Session = Depends(get_db)):
    """
    Update a user's details.

    **Auth:** admin only.
    Accepts a partial ``UserUpdate`` body — only supplied fields are changed.
    Returns 404 if the user does not exist.
    """
    user_service = UserService(db)
    user = user_service.update_user(user_id=id, user=user)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )

    return ApiResponse(data=user, message="User updated successfully", type="success")


# ---------- Admin-only: change a user's role ----------
@router.put(
    "/change-role/{id}",
    response_model=ApiResponse[User],
    status_code=200,
    dependencies=[Depends(roles_required("admin"))],  # Auth: admin role required
)
def change_user_role(id: int, role_update: RoleChange, db: Session = Depends(get_db)):
    """
    Change a user's role. Replaces **all** existing roles with the single
    role specified in the ``RoleChange`` body.

    **Auth:** admin only.
    Returns 404 if the user or the target role does not exist.
    """
    user_service = UserService(db)
    user = user_service.change_user_role(user_id=id, role_name=role_update.role)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User or role not found",
        )

    return ApiResponse(data=user, message="User role updated successfully", type="success")


# ---------- Admin-only: membership approval flow ----------

@router.get(
    "/pending",
    response_model=ApiResponse[list[User]],
    status_code=200,
    dependencies=[Depends(roles_required("admin"))],
)
def get_pending_users(db: Session = Depends(get_db)):
    """List all users awaiting membership approval in this Operation."""
    users = UserService(db).get_pending_users()
    return ApiResponse(data=users)


@router.post(
    "/{user_id}/approve",
    response_model=ApiResponse[User],
    status_code=200,
    dependencies=[Depends(roles_required("admin"))],
)
def approve_user(user_id: int, db: Session = Depends(get_db)):
    """Approve a PENDING user — grants them ACTIVE access."""
    result = UserService(db).approve_user(user_id)
    if result == "not_found":
        raise HTTPException(status_code=404, detail="User not found")
    if result == "not_pending":
        raise HTTPException(status_code=409, detail="User is not in PENDING state")
    return ApiResponse(data=result, message="User approved", type="success")


@router.post(
    "/{user_id}/reject",
    response_model=ApiResponse[User],
    status_code=200,
    dependencies=[Depends(roles_required("admin"))],
)
def reject_user(user_id: int, db: Session = Depends(get_db)):
    """Reject a PENDING user — permanently denies access."""
    result = UserService(db).reject_user(user_id)
    if result == "not_found":
        raise HTTPException(status_code=404, detail="User not found")
    if result == "not_pending":
        raise HTTPException(status_code=409, detail="User is not in PENDING state")
    return ApiResponse(data=result, message="User rejected", type="success")


@router.post(
    "/{user_id}/revoke",
    response_model=ApiResponse[User],
    status_code=200,
    dependencies=[Depends(roles_required("admin"))],
)
def revoke_user(user_id: int, db: Session = Depends(get_db)):
    """Revoke an ACTIVE user's access."""
    result = UserService(db).revoke_user(user_id)
    if result == "not_found":
        raise HTTPException(status_code=404, detail="User not found")
    if result == "not_active":
        raise HTTPException(status_code=409, detail="User is not currently ACTIVE")
    return ApiResponse(data=result, message="User access revoked", type="success")
