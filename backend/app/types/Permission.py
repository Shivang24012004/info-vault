import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _normalize_resource_id(value: str) -> str:
    resource_id = value.strip()
    if not resource_id:
        raise ValueError("Must not be empty")
    if resource_id == "*":
        return resource_id
    try:
        return str(uuid.UUID(resource_id))
    except ValueError as exc:
        raise ValueError("Must be a UUID or '*'") from exc


class PermissionCreate(BaseModel):
    resource_type: str = Field(min_length=1, max_length=255)
    resource_id: str = Field(min_length=1, max_length=255)
    allowed_actions: str = Field(min_length=1, max_length=255)

    @field_validator("resource_type", "allowed_actions")
    @classmethod
    def normalize_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Must not be empty")
        return value

    @field_validator("resource_id")
    @classmethod
    def normalize_resource_id(cls, value: str) -> str:
        return _normalize_resource_id(value)


class PermissionUpdate(BaseModel):
    resource_type: str | None = Field(default=None, min_length=1, max_length=255)
    resource_id: str | None = Field(default=None, min_length=1, max_length=255)
    allowed_actions: str | None = Field(default=None, min_length=1, max_length=255)

    @field_validator("resource_type", "allowed_actions")
    @classmethod
    def normalize_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Must not be empty")
        return value

    @field_validator("resource_id")
    @classmethod
    def normalize_resource_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalize_resource_id(value)
    
class PermissionAssignment(BaseModel):
    assignment: dict[str, list[str]]

class PermissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    resource_type: str
    resource_id: str
    allowed_actions: str
    permission_uri: str
    created_at: datetime
    updated_at: datetime


class PermissionUrisCheckRequest(BaseModel):
    permission_uris: list[str] = Field(min_length=1)


class PermissionUrisCheckResponse(BaseModel):
    permission_uris: list[str]
    count: int