import logging

from fastapi import FastAPI

from app.routers.auth import router as auth_router
from app.routers.incidents import router as incidents_router
from app.routers.ml_models import router as ml_models_router
from app.routers.permissions import router as permissions_router
from app.routers.access_requests import router as access_requests_router
from app.routers.audit import router as audit_router


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

app = FastAPI(
    title="ML Monitor API",
    description="API for ML model catalog, incident monitoring, and access management",
    version="0.1.0",
)

app.include_router(auth_router)
app.include_router(incidents_router)
app.include_router(ml_models_router)
app.include_router(permissions_router)
app.include_router(access_requests_router)
app.include_router(audit_router)


@app.get("/")
def root():
    return {"message": "ML Monitor API is running"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}
