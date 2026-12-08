import logging

from fastapi import FastAPI

from app.routers.auth import router as auth_router


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

app = FastAPI(
    title="ML Monitor API",
    description="API for ML incidents monitoring and access management",
    version="0.1.0",
)

app.include_router(auth_router)


@app.get("/")
def root():
    return {
        "message": "ML Monitor API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
