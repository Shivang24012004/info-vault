import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field


class DocumentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    source_type: str = Field(min_length=1, max_length=255)
    source_uri: str = Field(min_length=1, max_length=255)
    size: int = Field(ge=0)
    checksum: str = Field(min_length=1, max_length=64)

class OpenSearchDocumentChunk(BaseModel):
    chunk_id: str | None
    document_id: str | None
    tenant_id: str | None
    page_number: int | None
    text: str | None
    embedding: list[float] | None
    allowed_user_ids: list[str] | None
    created_at: datetime | None = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime | None = Field(default_factory=lambda: datetime.now(timezone.utc))

class DocumentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    source_type: str | None = Field(default=None, min_length=1, max_length=255)
    source_uri: str | None = Field(default=None, min_length=1, max_length=255)
    size: int | None = Field(default=None, ge=0)
    checksum: str | None = Field(default=None, min_length=1, max_length=64)

class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    name: str
    source_type: str
    source_uri: str
    size: int
    checksum: str
    created_at: datetime
    updated_at: datetime
    
class ChatQuery(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    conversation_id: uuid.UUID
    query: str