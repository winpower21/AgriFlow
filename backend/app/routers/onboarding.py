from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..core.dependencies import get_current_user, roles_required
from ..core.operation_scope import unscoped
from ..database import get_db
from ..models.operation import Operation
from ..models.user import User
from ..schemas.response import ApiResponse

router = APIRouter(prefix="/onboarding", tags=["onboarding"])


class OnboardingStepUpdate(BaseModel):
    step: int


@router.get("", response_model=ApiResponse[dict])
def get_onboarding_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return the current Operation's onboarding progress."""
    with unscoped():
        op = db.query(Operation).filter(Operation.id == current_user.operation_id).first()
    if not op:
        raise HTTPException(status_code=404, detail="Operation not found")
    return ApiResponse(data={"onboarding_step": op.onboarding_step})


@router.put("", response_model=ApiResponse[dict])
def update_onboarding_step(
    body: OnboardingStepUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(roles_required("admin")),
):
    """Advance or reset the Operation's onboarding step (admin only).

    Frontend calls this as the user completes each wizard step.
    Set step=null (None) to mark onboarding complete.
    """
    with unscoped():
        op = db.query(Operation).filter(Operation.id == current_user.operation_id).first()
    if not op:
        raise HTTPException(status_code=404, detail="Operation not found")
    op.onboarding_step = body.step
    db.commit()
    return ApiResponse(data={"onboarding_step": op.onboarding_step}, message="Onboarding step updated", type="success")
