import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base, get_db
from app.models.ml_model import MLModel
from datetime import datetime, timezone
from app.main import app


@pytest.fixture
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    Base.metadata.create_all(bind=test_engine)

    # Alembic seed migrations are not executed against the isolated SQLite test DB.
    # Seed the same four informational catalog entries for API tests.
    with TestingSessionLocal() as seed_db:
        seed_db.add_all([
            MLModel(
                slug="transaction-fraud-detection",
                name="Transaction Fraud Detection Model",
                description="Identifies potentially fraudulent financial transactions.",
                purpose="Fraud transaction detection",
                status="healthy",
                demo_metrics={"history": [{"date": "2026-01-01", "value": 0.96}]},
                metrics_updated_at=datetime.now(timezone.utc),
            ),
            MLModel(
                slug="credit-offer-ranker",
                name="Credit Offer Ranker",
                description="Ranks available credit offers for customers.",
                purpose="Credit offer ranking",
                status="warning",
                demo_metrics={"history": [{"date": "2026-01-01", "value": 0.91}]},
                metrics_updated_at=datetime.now(timezone.utc),
            ),
            MLModel(
                slug="customer-churn-predictor",
                name="Customer Churn Predictor",
                description="Estimates the likelihood of customer churn next month.",
                purpose="Customer churn prediction",
                status="healthy",
                demo_metrics={"history": [{"date": "2026-01-01", "value": 0.88}]},
                metrics_updated_at=datetime.now(timezone.utc),
            ),
            MLModel(
                slug="behavioral-anomaly-detection",
                name="Behavioral Anomaly Detection Model",
                description="Detects unusual patterns in user behavior.",
                purpose="Behavioral anomaly detection",
                status="critical",
                demo_metrics={"history": [{"date": "2026-01-01", "value": 0.73}]},
                metrics_updated_at=datetime.now(timezone.utc),
            ),
        ])
        seed_db.commit()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()
