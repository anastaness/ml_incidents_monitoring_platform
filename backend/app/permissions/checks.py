from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.incident import Incident
from app.models.incident_permission import IncidentPermission
from app.models.user import User


def get_incident_or_404(db: Session, incident_id: int) -> Incident:
    incident = db.get(Incident, incident_id)

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )

    return incident


def check_incident_permission(
    db: Session,
    incident: Incident,
    user: User,
    action: str,
) -> None:
    # Владелец всегда имеет полный доступ.
    if incident.owner_id == user.id:
        return

    permission_field = {
        "read": IncidentPermission.can_read,
        "update": IncidentPermission.can_update,
        "delete": IncidentPermission.can_delete,
    }.get(action)

    if permission_field is None:
        raise ValueError(f"Unknown permission action: {action}")

    permission = db.scalar(
        select(IncidentPermission).where(
            IncidentPermission.incident_id == incident.id,
            IncidentPermission.user_id == user.id,
        )
    )

    if permission is None or not getattr(permission, f"can_{action}"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"You do not have permission to {action} this incident",
        )
