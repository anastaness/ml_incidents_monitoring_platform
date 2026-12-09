from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, model_validator


class PermissionUpdate(BaseModel):
    can_read: bool = False
    can_update: bool = False
    can_delete: bool = False


class PermissionResponse(PermissionUpdate):
    id: int
    user_id: int
    incident_id: int
    model_config = ConfigDict(from_attributes=True)


class AccessRequestCreate(PermissionUpdate):
    target_login: str = Field(min_length=3, max_length=32)
    message: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def require_permission(self):
        if not (self.can_read or self.can_update or self.can_delete):
            raise ValueError("At least one permission must be requested")
        return self


class AccessRequestDecision(BaseModel):
    decision: str

    @model_validator(mode="after")
    def validate_decision(self):
        if self.decision not in {"approved", "rejected"}:
            raise ValueError("Decision must be 'approved' or 'rejected'")
        return self


class AccessRequestResponse(PermissionUpdate):
    id: int
    incident_id: int
    requester_id: int
    target_user_id: int
    message: str | None
    status: str
    created_at: datetime
    resolved_at: datetime | None
    resolved_by: int | None
    model_config = ConfigDict(from_attributes=True)


class AuditLogResponse(BaseModel):
    id: int
    incident_id: int | None
    actor_id: int | None
    action: str
    details: dict
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
