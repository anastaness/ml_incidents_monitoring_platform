from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import settings
from app.database.session import Base
from app.models.user import User
from app.models.incident import Incident
from app.models.incident_permission import IncidentPermission
from app.models.access_request import AccessRequest
from app.models.audit_log import AuditLog
from app.models.ml_model import MLModel
config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Получаем URL базы данных из настроек приложения.
# Замена % на %% нужна для корректной обработки URL в конфигурации Alembic.
config.set_main_option(
    "sqlalchemy.url",
    settings.database_url.replace("%", "%%"),
)

# Метаданные моделей SQLAlchemy.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Запуск миграций без непосредственного подключения к БД."""
    url = config.get_main_option("sqlalchemy.url")

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Запуск миграций с подключением к БД."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
