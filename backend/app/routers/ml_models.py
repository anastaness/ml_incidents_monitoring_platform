from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.ml_model import MLModel
from app.models.user import User
from app.schemas.ml_model import MLModelResponse

router = APIRouter(prefix="/api/models", tags=["ML Models"])


@router.get("", response_model=list[MLModelResponse])
def list_models(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    """Return the informational model catalog. Metrics are demo data."""
    return list(db.scalars(select(MLModel).order_by(MLModel.id)).all())


@router.get("/{model_id}", response_model=MLModelResponse)
def get_model(
    model_id: int,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    model = db.get(MLModel, model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="ML model not found")
    return model
