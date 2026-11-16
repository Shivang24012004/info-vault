from sqlalchemy.orm import Mapped
from app.models.BaseModel import BaseModel
from sqlalchemy import String
from sqlalchemy.orm import mapped_column
import uuid
from sqlalchemy.dialects.postgresql import UUID

class UserPermission(BaseModel):
    __tablename__ = "user_permissions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True
    )

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True
    )

    # {tenant_id}/{resource_type}/{resource_id}/{action}
    permission_uri: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True
    )