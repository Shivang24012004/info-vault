import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UserPermissionCreate(BaseModel):
    user_id: uuid.UUID
    permission_uri: str = Field(min_length=1, max_length=255)


class UserPermissionUpdate(BaseModel):
    permission_uri: str | None = Field(default=None, min_length=1, max_length=255)


class UserPermissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    tenant_id: uuid.UUID
    permission_uri: str
    created_at: datetime
    updated_at: datetime
