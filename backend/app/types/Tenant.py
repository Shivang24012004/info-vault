import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.types.User import AdminCreate


class TenantCreate(BaseModel):
    name: str
    label: str
    preference: dict | None = None
    admin: AdminCreate


class TenantUpdate(BaseModel):
    name: str | None = None
    label: str | None = None
    preference: dict | None = None


class TenantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    label: str
    preference: dict | None
    created_at: datetime
    updated_at: datetime


class TenantProvisioningResponse(BaseModel):
    id: uuid.UUID
    status: str
    message: str


class TenantProvisioningStatusResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tenant_id: uuid.UUID
    status: str
    message: str | None
    created_at: datetime
    updated_at: datetime
