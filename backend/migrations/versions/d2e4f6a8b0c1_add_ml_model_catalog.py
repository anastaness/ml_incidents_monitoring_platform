"""add informational ML model catalog

Revision ID: d2e4f6a8b0c1
Revises: c71a8b92d4e1
Create Date: 2026-12-09
"""
from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "d2e4f6a8b0c1"
down_revision: Union[str, None] = "c71a8b92d4e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

MODELS = [
    {
        "slug": "transaction-fraud-detection",
        "name": "Transaction Fraud Detection Model",
        "description": "Информационная модель для выявления потенциально мошеннических транзакций.",
        "purpose": "Обнаружение мошенничества",
        "status": "healthy",
        "demo_metrics": {"precision": 0.96, "recall": 0.91, "f1_score": 0.93, "roc_auc": 0.98,
                         "history": [{"period": "2026-12-01", "value": 0.94}, {"period": "2026-12-03", "value": 0.95}, {"period": "2026-12-05", "value": 0.96}, {"period": "2026-12-07", "value": 0.96}]},
    },
    {
        "slug": "credit-offer-ranker",
        "name": "Credit Offer Ranker",
        "description": "Информационная модель ранжирования кредитных предложений по релевантности для клиента.",
        "purpose": "Ранжирование кредитных предложений",
        "status": "warning",
        "demo_metrics": {"ndcg_at_5": 0.87, "map_at_5": 0.82, "precision_at_5": 0.89,
                         "history": [{"period": "2026-12-01", "value": 0.91}, {"period": "2026-12-03", "value": 0.90}, {"period": "2026-12-05", "value": 0.88}, {"period": "2026-12-07", "value": 0.87}]},
    },
    {
        "slug": "customer-churn-predictor",
        "name": "Customer Churn Predictor",
        "description": "Информационная модель оценки риска ухода клиента в следующем месяце.",
        "purpose": "Прогноз оттока клиентов",
        "status": "healthy",
        "demo_metrics": {"roc_auc": 0.89, "f1_score": 0.84, "recall": 0.86, "accuracy": 0.88,
                         "history": [{"period": "2026-12-01", "value": 0.86}, {"period": "2026-12-03", "value": 0.87}, {"period": "2026-12-05", "value": 0.88}, {"period": "2026-12-07", "value": 0.89}]},
    },
    {
        "slug": "behavioral-anomaly-detection",
        "name": "Behavioral Anomaly Detection Model",
        "description": "Информационная модель обнаружения нетипичных паттернов поведения пользователей.",
        "purpose": "Обнаружение поведенческих аномалий",
        "status": "critical",
        "demo_metrics": {"precision": 0.79, "recall": 0.72, "f1_score": 0.75, "false_positive_rate": 0.08,
                         "history": [{"period": "2026-12-01", "value": 0.86}, {"period": "2026-12-03", "value": 0.83}, {"period": "2026-12-05", "value": 0.80}, {"period": "2026-12-07", "value": 0.75}]},
    },
]


def upgrade() -> None:
    op.create_table(
        "ml_models",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(length=80), nullable=False, unique=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("purpose", sa.String(length=160), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("demo_metrics", sa.JSON(), nullable=False),
        sa.Column("metrics_updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('healthy', 'warning', 'critical')", name="ck_ml_models_status"),
    )
    op.create_index("ix_ml_models_id", "ml_models", ["id"])
    op.add_column("incidents", sa.Column("ml_model_id", sa.Integer(), nullable=True))
    op.create_index("ix_incidents_ml_model_id", "incidents", ["ml_model_id"])
    op.create_foreign_key("fk_incidents_ml_model_id_ml_models", "incidents", "ml_models", ["ml_model_id"], ["id"], ondelete="SET NULL")

    table = sa.table(
        "ml_models",
        sa.column("slug", sa.String), sa.column("name", sa.String),
        sa.column("description", sa.Text), sa.column("purpose", sa.String),
        sa.column("status", sa.String), sa.column("demo_metrics", sa.JSON),
        sa.column("metrics_updated_at", sa.DateTime(timezone=True)),
    )
    now = datetime.now(timezone.utc)
    op.bulk_insert(table, [{**model, "metrics_updated_at": now} for model in MODELS])


def downgrade() -> None:
    op.drop_constraint("fk_incidents_ml_model_id_ml_models", "incidents", type_="foreignkey")
    op.drop_index("ix_incidents_ml_model_id", table_name="incidents")
    op.drop_column("incidents", "ml_model_id")
    op.drop_index("ix_ml_models_id", table_name="ml_models")
    op.drop_table("ml_models")
