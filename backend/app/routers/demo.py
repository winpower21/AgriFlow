"""
Demo mode registration endpoint.

Only active when DEPLOYMENT_MODE=demo. Creates a TTL-limited Operation
(is_demo=True, expires_at=now+DEMO_TTL_MINUTES) and captures lead info.
"""

from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import settings
from ..core.operation_scope import unscoped
from ..crud import UserService
from ..database import get_db
from ..models.expense import ExpenseCategory
from ..models.lead import Lead
from ..models.operation import Operation
from ..models.personnel import WageType
from ..schemas import DemoRegister, User
from ..schemas.response import ApiResponse

router = APIRouter(prefix="/demo", tags=["demo"])


def _seed_operation_defaults(db: Session, operation_id: int) -> None:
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


@router.post("/register", response_model=User, status_code=201)
def demo_register(payload: DemoRegister, db: Session = Depends(get_db)):
    """Create a demo Operation with a TTL and capture lead info.

    Returns 503 when DEPLOYMENT_MODE != demo.
    Returns 400 if email is already registered.
    Returns 409 if operation slug is already taken.
    """
    if settings.DEPLOYMENT_MODE != "demo":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Demo registration is not available on this deployment",
        )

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

    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.DEMO_TTL_MINUTES)

    try:
        new_op = Operation(
            name=payload.operation_name,
            slug=payload.operation_slug,
            is_demo=True,
            expires_at=expires_at,
        )
        db.add(new_op)
        db.flush()

        user = user_service.create_admin_user(user=payload, operation_id=new_op.id)
        _seed_operation_defaults(db, new_op.id)

        # Capture lead info — stored unscoped (no operation_id FK on Lead)
        lead = Lead(
            email=payload.email,
            full_name=payload.full_name,
            phone=payload.phone,
            operation_slug=payload.operation_slug,
            source=payload.source,
            utm_source=payload.utm_source,
            utm_medium=payload.utm_medium,
            utm_campaign=payload.utm_campaign,
        )
        db.add(lead)
        db.commit()

        return user
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Operation slug is already taken",
        )


@router.get("/config", response_model=ApiResponse[dict])
def demo_config():
    """Return demo-mode configuration for the frontend.

    Frontend uses this to decide whether to show the countdown banner.
    Always accessible (no auth required).
    """
    return ApiResponse(data={
        "is_demo_deployment": settings.DEPLOYMENT_MODE == "demo",
        "demo_ttl_minutes": settings.DEMO_TTL_MINUTES,
    })
