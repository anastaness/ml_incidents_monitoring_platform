import logging
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.access_request import AccessRequest
from app.models.incident_permission import IncidentPermission
from app.models.user import User
from app.permissions.checks import get_incident_or_404
from app.schemas.access import AccessRequestCreate, AccessRequestDecision, AccessRequestResponse
from app.services.audit import record_audit

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/incidents/{incident_id}/access-requests", tags=["Access requests"])


@router.post("", response_model=AccessRequestResponse, status_code=status.HTTP_201_CREATED)
def create_access_request(
    incident_id: int,
    data: AccessRequestCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    incident = get_incident_or_404(db, incident_id)
    if incident.owner_id == user.id:
        raise HTTPException(status_code=400, detail="Owner does not need to request access")
    requester_permission = db.scalar(select(IncidentPermission).where(
        IncidentPermission.incident_id == incident_id,
        IncidentPermission.user_id == user.id,
    ))
    if requester_permission is None or not any((
        requester_permission.can_read, requester_permission.can_update, requester_permission.can_delete
    )):
        raise HTTPException(status_code=403, detail="Only a user with existing access can request access for another user")
    target = db.scalar(select(User).where(User.login == data.target_login))
    if target is None:
        raise HTTPException(status_code=404, detail="Target user not found")
    if target.id in {user.id, incident.owner_id}:
        raise HTTPException(status_code=400, detail="Invalid target user")
    existing_permission = db.scalar(select(IncidentPermission).where(
        IncidentPermission.incident_id == incident_id,
        IncidentPermission.user_id == target.id,
    ))
    if existing_permission and (
        existing_permission.can_read or existing_permission.can_update or existing_permission.can_delete
    ):
        raise HTTPException(status_code=409, detail="Target user already has access")
    pending = db.scalar(select(AccessRequest).where(
        AccessRequest.incident_id == incident_id,
        AccessRequest.requester_id == user.id,
        AccessRequest.target_user_id == target.id,
        AccessRequest.status == "pending",
    ))
    if pending:
        raise HTTPException(status_code=409, detail="A pending request already exists")
    request = AccessRequest(
        incident_id=incident_id, requester_id=user.id, target_user_id=target.id,
        can_read=data.can_read, can_update=data.can_update, can_delete=data.can_delete,
        message=data.message, status="pending",
    )
    db.add(request)
    record_audit(db, actor_id=user.id, incident_id=incident_id,
                 action="access_request.created",
                 details={"target_user_id": target.id, "permissions": {
                     "can_read": data.can_read, "can_update": data.can_update, "can_delete": data.can_delete
                 }})
    db.commit()
    db.refresh(request)
    logger.info("Access request created: request_id=%s incident_id=%s requester_id=%s",
                request.id, incident_id, user.id)
    return request


@router.get("", response_model=list[AccessRequestResponse])
def list_access_requests(
    incident_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    incident = get_incident_or_404(db, incident_id)
    if incident.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Only the incident owner can view access requests")
    return list(db.scalars(select(AccessRequest).where(
        AccessRequest.incident_id == incident_id
    ).order_by(AccessRequest.created_at.desc())).all())


@router.post("/{request_id}/decision", response_model=AccessRequestResponse)
def decide_access_request(
    incident_id: int,
    request_id: int,
    data: AccessRequestDecision,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    incident = get_incident_or_404(db, incident_id)
    if incident.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Only the incident owner can resolve access requests")
    request = db.scalar(select(AccessRequest).where(
        AccessRequest.id == request_id,
        AccessRequest.incident_id == incident_id,
    ))
    if request is None:
        raise HTTPException(status_code=404, detail="Access request not found")
    if request.status != "pending":
        raise HTTPException(status_code=409, detail="Access request has already been resolved")

    request.status = data.decision
    request.resolved_at = datetime.now(timezone.utc)
    request.resolved_by = user.id
    if data.decision == "approved":
        permission = db.scalar(select(IncidentPermission).where(
            IncidentPermission.incident_id == incident_id,
            IncidentPermission.user_id == request.target_user_id,
        ))
        if permission is None:
            permission = IncidentPermission(
                incident_id=incident_id, user_id=request.target_user_id,
                can_read=request.can_read, can_update=request.can_update, can_delete=request.can_delete,
            )
            db.add(permission)
        else:
            permission.can_read = request.can_read
            permission.can_update = request.can_update
            permission.can_delete = request.can_delete
    record_audit(db, actor_id=user.id, incident_id=incident_id,
                 action=f"access_request.{data.decision}",
                 details={"request_id": request.id, "target_user_id": request.target_user_id})
    db.commit()
    db.refresh(request)
    logger.info("Access request resolved: request_id=%s decision=%s owner_id=%s",
                request.id, data.decision, user.id)
    return request
