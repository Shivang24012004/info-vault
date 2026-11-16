import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ChatSource = Literal["user", "system"]


class ChatCreate(BaseModel):
    message: str = Field(min_length=1)
    source: ChatSource = "user"


class ChatResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    conversation_id: uuid.UUID
    sequence_number: int
    source: ChatSource
    message: str
    created_at: datetime
    updated_at: datetime
