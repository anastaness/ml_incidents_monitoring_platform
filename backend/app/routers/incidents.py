import logging

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.incident import Incident
from app.models.ml_model import MLModel
from app.models.incident_permission import IncidentPermission
from app.models.user import User
from app.permissions.checks import (
    check_incident_permission,
    get_incident_or_404,
)
from app.services.audit import record_audit
from app.schemas.incident import (
    IncidentCreate,
    IncidentResponse,
    IncidentUpdate,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/incidents",
    tags=["Incidents"],
)


@router.post(
    "",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_incident(
    incident_data: IncidentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if incident_data.ml_model_id is not None and db.get(MLModel, incident_data.ml_model_id) is None:
        raise HTTPException(status_code=404, detail="ML model not found")

    incident = Incident(
        title=incident_data.title,
        description=incident_data.description,
        incident_type=incident_data.incident_type,
        ml_model_id=incident_data.ml_model_id,
        status="open",
        owner_id=current_user.id,
    )

    db.add(incident)
    db.flush()
    record_audit(db, actor_id=current_user.id, incident_id=incident.id,
                 action="incident.created", details={"title": incident.title})
    db.commit()
    db.refresh(incident)

    logger.info(
        "Incident created: incident_id=%s owner_id=%s",
        incident.id,
        current_user.id,
    )

    return incident


@router.get("", response_model=list[IncidentResponse])
def list_incidents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    readable_incident_ids = select(
        IncidentPermission.incident_id
    ).where(
        IncidentPermission.user_id == current_user.id,
        IncidentPermission.can_read.is_(True),
    )

    query = (
        select(Incident)
        .where(
            (Incident.owner_id == current_user.id)
            | (Incident.id.in_(readable_incident_ids))
        )
        .order_by(Incident.created_at.desc())
    )

    return list(db.scalars(query).all())


@router.get("/{incident_id}", response_model=IncidentResponse)
def get_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    incident = get_incident_or_404(db, incident_id)
    check_incident_permission(db, incident, current_user, "read")
    return incident


@router.patch("/{incident_id}", response_model=IncidentResponse)
def update_incident(
    incident_id: int,
    incident_data: IncidentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    incident = get_incident_or_404(db, incident_id)
    check_incident_permission(db, incident, current_user, "update")

    update_data = incident_data.model_dump(exclude_unset=True)

    if update_data.get("ml_model_id") is not None and db.get(MLModel, update_data["ml_model_id"]) is None:
        raise HTTPException(status_code=404, detail="ML model not found")

    for field, value in update_data.items():
        setattr(incident, field, value)

    record_audit(db, actor_id=current_user.id, incident_id=incident.id,
                 action="incident.updated", details={"changed_fields": sorted(update_data.keys())})
    db.commit()
    db.refresh(incident)

    logger.info(
        "Incident updated: incident_id=%s user_id=%s",
        incident.id,
        current_user.id,
    )

    return incident


@router.delete("/{incident_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    incident = get_incident_or_404(db, incident_id)
    check_incident_permission(db, incident, current_user, "delete")

    record_audit(db, actor_id=current_user.id, incident_id=incident.id,
                 action="incident.deleted", details={"title": incident.title})
    db.delete(incident)
    db.commit()

    logger.info(
        "Incident deleted: incident_id=%s user_id=%s",
        incident_id,
        current_user.id,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
