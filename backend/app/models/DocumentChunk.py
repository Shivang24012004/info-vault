from sqlalchemy import ARRAY, Text
from sqlalchemy.orm import Mapped
from app.models.BaseModel import BaseModel
import uuid
from sqlalchemy.orm import mapped_column
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import Integer
from pgvector.sqlalchemy import Vector

class DocumentChunk(BaseModel):
    __tablename__ = "document_chunks"

    parent_chunk_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
        index=True
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True
    )

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        index=True
    )

    page_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    text: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )
    
    bounding_box: Mapped[list[Integer] | None] = mapped_column(
        ARRAY(Integer),
        nullable=True
    )

    # Do not use SQLAlchemy index=True here: btree cannot index VECTOR(768).
    # Create an HNSW/IVFFlat index via SQL when similarity search is needed.
    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(768),
        nullable=True,
    )