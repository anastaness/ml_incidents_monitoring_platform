import logging
from sqlalchemy.orm import Session
from app.models.audit_log import AuditLog

logger = logging.getLogger(__name__)


def record_audit(
    db: Session,
    *,
    actor_id: int | None,
    action: str,
    incident_id: int | None = None,
    details: dict | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_id=actor_id,
        incident_id=incident_id,
        action=action,
        details=details or {},
    )
    db.add(entry)
    logger.info(
        "Audit event: action=%s actor_id=%s incident_id=%s",
        action, actor_id, incident_id,
    )
    return entry
