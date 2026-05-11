from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy.orm import Session

from ..core.operation_scope import require_operation_id
from ..models.invite import OperationInvite, _default_expires_at


class InviteService:
    def __init__(self, db: Session):
        self.db = db

    def generate(self, created_by_id: int) -> OperationInvite:
        invite = OperationInvite(
            code=OperationInvite.generate_code(),
            created_by_id=created_by_id,
            expires_at=_default_expires_at(),  # 7-day TTL
            operation_id=require_operation_id(),
        )
        self.db.add(invite)
        self.db.commit()
        self.db.refresh(invite)
        return invite

    def get_all(self) -> List[OperationInvite]:
        return (
            self.db.query(OperationInvite)
            .order_by(OperationInvite.created_at.desc())
            .all()
        )

    def get_by_id(self, invite_id: int) -> Optional[OperationInvite]:
        return self.db.query(OperationInvite).filter(OperationInvite.id == invite_id).first()

    def revoke(self, invite_id: int) -> Optional[str]:
        """Soft-delete an invite. Returns None on success or an error string."""
        invite = self.get_by_id(invite_id)
        if not invite:
            return "not_found"
        if invite.used_at is not None:
            return "already_used"
        if not invite.is_active:
            return "already_revoked"
        invite.is_active = False
        self.db.commit()
        return None

    def redeem(self, code: str) -> OperationInvite | str:
        """Validate an invite code without consuming it yet.

        Returns the OperationInvite on success, or an error string:
          - "not_found"   — code does not exist
          - "already_used"  — code was already redeemed
          - "revoked"     — admin revoked it
          - "expired"     — past the 7-day TTL
        """
        invite = self.db.query(OperationInvite).filter(
            OperationInvite.code == code
        ).first()
        if not invite:
            return "not_found"
        if invite.used_at is not None:
            return "already_used"
        if not invite.is_active:
            return "revoked"
        if datetime.now(timezone.utc) > invite.expires_at:
            return "expired"
        return invite

    def mark_used(self, invite: OperationInvite, user_id: int) -> None:
        """Stamp the invite as consumed after the joining user is created."""
        invite.used_at = datetime.now(timezone.utc)
        invite.used_by_id = user_id
        self.db.commit()
