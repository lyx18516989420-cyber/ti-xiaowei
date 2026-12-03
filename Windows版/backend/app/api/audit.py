from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.api.auth import get_current_active_user, require_roles
from app.core.database import get_db
from app.models.user import User
from app.services.audit_service import AuditService

router = APIRouter(prefix="/api/audit-logs", tags=["audit"])


@router.get("")
def list_audit_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    module: Optional[str] = None,
    action: Optional[str] = None,
    operator_id: Optional[int] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin"])),
):
    try:
        total, items = AuditService.list_logs(
            db, page=page, page_size=page_size,
            module=module, action=action, operator_id=operator_id,
            date_from=date_from, date_to=date_to,
        )
        return {
            "code": 200, "message": "success",
            "data": {
                "total": total,
                "page": page,
                "page_size": page_size,
                "items": [AuditService.to_dict(item) for item in items],
            },
        }
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
