import uuid

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column
from app.models.BaseModel import BaseModel
from sqlalchemy.dialects.postgresql import JSON, UUID

class Jobs(BaseModel):
    __tablename__ = "jobs"
    
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True
    )
    
    job_type: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    
    resource_type: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )
    
    resource_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True
    )
    
    status: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True
    )
    
    additional_data: Mapped[dict] = mapped_column(
        JSON,
        nullable=True,
    )