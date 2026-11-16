import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _normalize_email(value: str) -> str:
    email = value.strip().lower()
    local, separator, domain = email.partition("@")
    if separator != "@" or not local or not domain or "." not in domain:
        raise ValueError("Invalid email")
    return email


def _normalize_name(value: str) -> str:
    name = value.strip()
    if not name:
        raise ValueError("Must not be empty")
    return name


class UserCreate(BaseModel):
    email: str
    password: str | None = Field(default=None, min_length=1)
    first_name: str
    last_name: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("first_name", "last_name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return _normalize_name(value)


class AdminCreate(UserCreate):
    password: str = Field(min_length=1)


class UserUpdate(BaseModel):
    email: str | None = None
    password: str | None = Field(default=None, min_length=1)
    first_name: str | None = None
    last_name: str | None = None
    tenant_id: uuid.UUID | None = None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalize_email(value)

    @field_validator("first_name", "last_name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalize_name(value)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    first_name: str
    last_name: str
    tenant_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
