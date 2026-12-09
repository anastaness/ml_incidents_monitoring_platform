import logging
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.incident_permission import IncidentPermission
from app.models.user import User
from app.permissions.checks import get_incident_or_404
from app.schemas.access import PermissionUpdate, PermissionResponse
from app.services.audit import record_audit

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/incidents/{incident_id}/permissions", tags=["Incident permissions"])


def require_owner(incident, user):
    if incident.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Only the incident owner can manage permissions")


@router.get("", response_model=list[PermissionResponse])
def list_permissions(incident_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    incident = get_incident_or_404(db, incident_id)
    require_owner(incident, user)
    return list(db.scalars(select(IncidentPermission).where(
        IncidentPermission.incident_id == incident_id
    ).order_by(IncidentPermission.user_id)).all())


@router.put("/{target_user_id}", response_model=PermissionResponse)
def set_permissions(
    incident_id: int,
    target_user_id: int,
    data: PermissionUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    incident = get_incident_or_404(db, incident_id)
    require_owner(incident, user)
    target = db.get(User, target_user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Target user not found")
    if target.id == user.id:
        raise HTTPException(status_code=400, detail="Owner already has full access")
    permission = db.scalar(select(IncidentPermission).where(
        IncidentPermission.incident_id == incident_id,
        IncidentPermission.user_id == target_user_id,
    ))
    if permission is None:
        permission = IncidentPermission(incident_id=incident_id, user_id=target_user_id)
        db.add(permission)
    before = {
        "can_read": permission.can_read,
        "can_update": permission.can_update,
        "can_delete": permission.can_delete,
    } if permission.id is not None else None
    permission.can_read = data.can_read
    permission.can_update = data.can_update
    permission.can_delete = data.can_delete
    record_audit(db, actor_id=user.id, incident_id=incident_id,
                 action="permission.granted_or_updated",
                 details={"target_user_id": target_user_id, "before": before, "after": data.model_dump()})
    db.commit()
    db.refresh(permission)
    logger.info("Incident permissions updated: incident_id=%s actor_id=%s target_user_id=%s",
                incident_id, user.id, target_user_id)
    return permission


@router.delete("/{target_user_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_permissions(
    incident_id: int,
    target_user_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    incident = get_incident_or_404(db, incident_id)
    require_owner(incident, user)
    permission = db.scalar(select(IncidentPermission).where(
        IncidentPermission.incident_id == incident_id,
        IncidentPermission.user_id == target_user_id,
    ))
    if permission is None:
        raise HTTPException(status_code=404, detail="Permission record not found")
    db.delete(permission)
    record_audit(db, actor_id=user.id, incident_id=incident_id,
                 action="permission.revoked", details={"target_user_id": target_user_id})
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
