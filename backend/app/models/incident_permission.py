from sqlalchemy import Boolean, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base


class IncidentPermission(Base):
    __tablename__ = "incident_permissions"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "incident_id",
            name="uq_user_incident_permission",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    incident_id: Mapped[int] = mapped_column(
        ForeignKey("incidents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    can_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    can_update: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    can_delete: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
