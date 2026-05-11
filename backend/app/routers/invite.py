from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..core.dependencies import get_current_user, roles_required
from ..crud.invite import InviteService
from ..database import get_db
from ..models.user import User
from ..schemas.invite import InviteResponse
from ..schemas.response import ApiResponse

router = APIRouter(prefix="/invites", tags=["invites"])


@router.post("", response_model=ApiResponse[InviteResponse], status_code=201)
def create_invite(
    db: Session = Depends(get_db),
    current_user: User = Depends(roles_required("admin")),
):
    """Generate a single-use invite code for this Operation (admin only)."""
    invite = InviteService(db).generate(created_by_id=current_user.id)
    return ApiResponse(data=invite, message="Invite code generated", type="success")


@router.get("", response_model=ApiResponse[list[InviteResponse]])
def list_invites(
    db: Session = Depends(get_db),
    current_user: User = Depends(roles_required("admin")),
):
    """List all invite codes for this Operation (admin only)."""
    invites = InviteService(db).get_all()
    return ApiResponse(data=invites)


@router.delete("/{invite_id}", response_model=ApiResponse[None])
def revoke_invite(
    invite_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(roles_required("admin")),
):
    """Revoke an unused invite code (admin only)."""
    error = InviteService(db).revoke(invite_id)
    if error == "not_found":
        raise HTTPException(status_code=404, detail="Invite not found")
    if error == "already_used":
        raise HTTPException(status_code=409, detail="Invite has already been used and cannot be revoked")
    if error == "already_revoked":
        raise HTTPException(status_code=409, detail="Invite is already revoked")
    return ApiResponse(data=None, message="Invite revoked", type="success")
