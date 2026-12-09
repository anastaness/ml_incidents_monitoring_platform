from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class IncidentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    description: str | None = None
    incident_type: str = Field(min_length=1, max_length=50)
    ml_model_id: int | None = None


class IncidentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    incident_type: str | None = Field(default=None, min_length=1, max_length=50)
    status: str | None = Field(default=None, min_length=1, max_length=30)
    ml_model_id: int | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")

        for field in ("title", "incident_type", "status"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")

        return self


class IncidentResponse(BaseModel):
    id: int
    title: str
    description: str | None
    incident_type: str
    status: str
    owner_id: int
    ml_model_id: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
