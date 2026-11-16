import uuid
from datetime import datetime, timezone

from sqlalchemy import String, and_, cast, func, or_, select, update
from sqlalchemy.orm import Session

from app.models.DocumentChunk import DocumentChunk
from app.models.UserPermission import UserPermission


class DocumentChunkRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_many(self, chunks: list[DocumentChunk]) -> list[DocumentChunk]:
        self.db.add_all(chunks)
        self.db.commit()
        for chunk in chunks:
            self.db.refresh(chunk)
        return chunks

    def list_by_document(
        self,
        tenant_id: uuid.UUID,
        document_id: uuid.UUID,
    ) -> list[DocumentChunk]:
        statement = (
            select(DocumentChunk)
            .where(
                DocumentChunk.tenant_id == tenant_id,
                DocumentChunk.document_id == document_id,
                DocumentChunk.deleted_at.is_(None),
            )
            .order_by(DocumentChunk.page_number.asc(), DocumentChunk.created_at.asc())
        )
        return list(self.db.scalars(statement).all())

    def search_similar_for_user(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        query_vector: list[float],
        limit: int = 8,
    ) -> list[tuple[DocumentChunk, float]]:
        """Nearest chunks the user can access, via UserPermission join."""
        distance = DocumentChunk.embedding.cosine_distance(query_vector)
        tenant_str = str(tenant_id)
        permission_uri = UserPermission.permission_uri
        wildcard_uris = (
            f"/{tenant_id}/documents/*/*",
            f"/{tenant_id}/*/*/*",
        )

        # Over-fetch so permission-join duplicates can be collapsed safely.
        fetch_limit = max(limit * 4, limit)
        statement = (
            select(DocumentChunk, distance.label("distance"))
            .join(
                UserPermission,
                and_(
                    UserPermission.tenant_id == tenant_id,
                    UserPermission.user_id == user_id,
                    UserPermission.deleted_at.is_(None),
                    or_(
                        UserPermission.permission_uri.in_(wildcard_uris),
                        and_(
                            func.split_part(permission_uri, "/", 2) == tenant_str,
                            func.split_part(permission_uri, "/", 3) == "documents",
                            func.split_part(permission_uri, "/", 4)
                            == cast(DocumentChunk.document_id, String),
                            func.split_part(permission_uri, "/", 5).in_(
                                ("read", "write", "*")
                            ),
                        ),
                    ),
                ),
            )
            .where(
                DocumentChunk.tenant_id == tenant_id,
                DocumentChunk.deleted_at.is_(None),
                DocumentChunk.embedding.is_not(None),
            )
            .order_by(distance)
            .limit(fetch_limit)
        )

        best_by_id: dict[uuid.UUID, tuple[DocumentChunk, float]] = {}
        for chunk, dist in self.db.execute(statement).all():
            score = float(dist)
            existing = best_by_id.get(chunk.id)
            if existing is None or score < existing[1]:
                best_by_id[chunk.id] = (chunk, score)

        ranked = sorted(best_by_id.values(), key=lambda item: item[1])
        return ranked[:limit]

    def soft_delete_by_document(
        self,
        tenant_id: uuid.UUID,
        document_id: uuid.UUID,
    ) -> int:
        statement = (
            update(DocumentChunk)
            .where(
                DocumentChunk.tenant_id == tenant_id,
                DocumentChunk.document_id == document_id,
                DocumentChunk.deleted_at.is_(None),
            )
            .values(deleted_at=datetime.now(timezone.utc))
        )
        result = self.db.execute(statement)
        self.db.commit()
        return result.rowcount or 0

    def update(self, chunk: DocumentChunk) -> DocumentChunk:
        self.db.commit()
        self.db.refresh(chunk)
        return chunk
