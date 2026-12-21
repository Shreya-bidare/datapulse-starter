from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AuditLog
from ..dependencies import require_role

router = APIRouter(
    prefix="/api/audit-logs",
    tags=["Audit Logs"]
)


@router.get("/")
def get_audit_logs(
    db: Session = Depends(get_db),
    current_user=Depends(require_role(["admin"]))
):
    logs = db.query(AuditLog).order_by(
        AuditLog.created_at.desc()
    ).all()

    return [
        {
            "id": log.id,
            "user": log.user,
            "action": log.action,
            "details": log.details,
            "created_at": log.created_at
        }
        for log in logs
    ]