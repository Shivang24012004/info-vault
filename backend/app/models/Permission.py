from sqlalchemy.orm import Mapped
from sqlalchemy import String
from sqlalchemy.orm import mapped_column
from app.models.BaseModel import BaseModel
import uuid
from sqlalchemy.dialects.postgresql import UUID

class Permission(BaseModel):
    __tablename__ = "permissions"

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True
    )

    resource_type: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    # Concrete resource UUID, or "*" for tenant/resource wildcards.
    resource_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    allowed_actions: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    # /{tenant_id}/{resource_type}/{resource_id}/{allowed_actions}
    permission_uri: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
        index=True
    )
