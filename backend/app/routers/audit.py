from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.audit_log import AuditLog
from app.models.incident import Incident
from app.models.incident_permission import IncidentPermission
from app.models.user import User
from app.schemas.access import AuditLogResponse

router = APIRouter(prefix="/api/audit", tags=["Audit log"])


@router.get("", response_model=list[AuditLogResponse])
def list_audit_logs(
    incident_id: int | None = Query(default=None, gt=0),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = select(AuditLog)
    if incident_id is not None:
        incident = db.get(Incident, incident_id)
        if incident is None:
            # Keep deleted-resource audit events available only to their actor.
            query = query.where(AuditLog.incident_id == incident_id, AuditLog.actor_id == user.id)
        else:
            if incident.owner_id != user.id:
                permission = db.scalar(select(IncidentPermission).where(
                    IncidentPermission.incident_id == incident_id,
                    IncidentPermission.user_id == user.id,
                    IncidentPermission.can_read.is_(True),
                ))
                if permission is None:
                    raise HTTPException(status_code=403, detail="You cannot view this incident audit log")
            query = query.where(AuditLog.incident_id == incident_id)
    else:
        # Global audit view is limited to events performed by this user.
        query = query.where(AuditLog.actor_id == user.id)
    return list(db.scalars(query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
                            .offset(offset).limit(limit)).all())
