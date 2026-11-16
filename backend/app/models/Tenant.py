from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, JSON
from app.models.BaseModel import BaseModel

class Tenant(BaseModel):
    __tablename__ = "tenants"

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    label: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    preference: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )
