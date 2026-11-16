import uuid
from datetime import datetime, timezone

from sqlalchemy import String, and_, cast, func, or_, select, exists
from sqlalchemy.orm import Session

from app.models.Document import Document
from app.models.UserPermission import UserPermission


class DocumentRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, document: Document) -> Document:
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    def get_by_id(
        self,
        tenant_id: uuid.UUID,
        document_id: uuid.UUID,
    ) -> Document | None:
        statement = select(Document).where(
            Document.id == document_id,
            Document.tenant_id == tenant_id,
            Document.deleted_at.is_(None),
        )
        return self.db.scalar(statement)
    
    def checksum_exist(
        self,
        tenant_id: uuid.UUID,
        checksum: str
    ) -> bool | None:
        
        statement = select(
            exists().where(
                Document.checksum == checksum,
                Document.tenant_id == tenant_id,
                Document.deleted_at.is_(None)
            )
        )
        
        return self.db.scalar(statement)

    def list(
        self,
        tenant_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
        document_ids: list[uuid.UUID] | None = None,
    ) -> list[Document]:
        statement = select(Document).where(
            Document.tenant_id == tenant_id,
            Document.deleted_at.is_(None),
        )
        if document_ids is not None:
            if not document_ids:
                return []
            statement = statement.where(Document.id.in_(document_ids))
        statement = (
            statement.order_by(Document.created_at.desc(), Document.id)
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(statement).all())

    def list_accessible_for_user(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Document]:
        """List documents the user can access via permission_uri grants.

        Matches the same URI shapes used by PermissionEvaluator:
        - /{tenant}/documents/{id}/read|write|*
        - /{tenant}/documents/*/*
        - /{tenant}/*/*/*
        """
        tenant_str = str(tenant_id)
        permission_uri = UserPermission.permission_uri
        wildcard_uris = (
            f"/{tenant_id}/documents/*/*",
            f"/{tenant_id}/*/*/*",
        )

        statement = (
            select(Document)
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
                            == cast(Document.id, String),
                            func.split_part(permission_uri, "/", 5).in_(
                                ("read", "write", "*")
                            ),
                        ),
                    ),
                ),
            )
            .where(
                Document.tenant_id == tenant_id,
                Document.deleted_at.is_(None),
            )
            .distinct()
            .order_by(Document.created_at.desc(), Document.id)
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(statement).all())

    def update(self, document: Document) -> Document:
        self.db.commit()
        self.db.refresh(document)
        return document

    def soft_delete(self, document: Document) -> Document:
        document.deleted_at = datetime.now(timezone.utc)
        return self.update(document)
