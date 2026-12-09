from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class MLModelResponse(BaseModel):
    id: int
    slug: str
    name: str
    description: str
    purpose: str
    status: str
    demo_metrics: dict[str, Any]
    metrics_updated_at: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
