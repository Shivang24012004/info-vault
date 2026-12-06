import uuid

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.models.UserPermission import UserPermission


class UserPermissionRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, user_permission: UserPermission) -> UserPermission:
        self.db.add(user_permission)
        self.db.commit()
        self.db.refresh(user_permission)
        return user_permission

    def check_by_user_and_uris(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        permission_uris: list[str],
    ) -> bool | None:
        statement = select(
            exists(
                select(1).where(
                    UserPermission.tenant_id == tenant_id,
                    UserPermission.user_id == user_id,
                    UserPermission.deleted_at.is_(None),
                    UserPermission.permission_uri.in_(permission_uris)
                )
            )
        )
        return self.db.scalar(statement)

    def list_matching_uris_for_user(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        permission_uris: list[str],
    ) -> list[str]:
        if not permission_uris:
            return []

        statement = select(UserPermission.permission_uri).where(
            UserPermission.tenant_id == tenant_id,
            UserPermission.user_id == user_id,
            UserPermission.deleted_at.is_(None),
            UserPermission.permission_uri.in_(permission_uris),
        )
        return list(self.db.scalars(statement).all())
    
    def list_users_with_permission_uris(
        self,
        tenant_id: uuid.UUID,
        permission_uris: list[str],
    ) -> list[str]:
        if not permission_uris:
            return []
        
        statement = select(UserPermission.user_id).distinct().where(
            UserPermission.tenant_id == tenant_id,
            UserPermission.deleted_at.is_(None),
            UserPermission.permission_uri.in_(permission_uris),
        )
        return [str(user_id) for user_id in self.db.scalars(statement).all()]

    def get_by_id(
        self,
        tenant_id: uuid.UUID,
        assignment_id: uuid.UUID,
    ) -> UserPermission | None:
        statement = select(UserPermission).where(
            UserPermission.id == assignment_id,
            UserPermission.tenant_id == tenant_id,
            UserPermission.deleted_at.is_(None),
        )
        return self.db.scalar(statement)

    def get_by_user_and_uri(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        permission_uri: str,
    ) -> UserPermission | None:
        statement = select(UserPermission).where(
            UserPermission.tenant_id == tenant_id,
            UserPermission.user_id == user_id,
            UserPermission.permission_uri == permission_uri,
            UserPermission.deleted_at.is_(None),
        )
        return self.db.scalar(statement)

    def check_by_uri(
        self,
        tenant_id: uuid.UUID,
        permission_uri: str,
    ) -> bool | None:
        statement = select(
            exists(
                select(1).where(
                    UserPermission.tenant_id == tenant_id,
                    UserPermission.permission_uri == permission_uri,
                    UserPermission.deleted_at.is_(None),
                )
            )
        )
        return self.db.scalar(statement)

    def get_by_uri(
        self,
        tenant_id: uuid.UUID,
        permission_uri: str,
    ) -> UserPermission | None:
        statement = select(UserPermission).where(
            UserPermission.tenant_id == tenant_id,
            UserPermission.permission_uri == permission_uri,
            UserPermission.deleted_at.is_(None),
        )
        return self.db.scalar(statement)

    def list_by_user(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> list[UserPermission]:
        statement = (
            select(UserPermission)
            .where(
                UserPermission.tenant_id == tenant_id,
                UserPermission.user_id == user_id,
                UserPermission.deleted_at.is_(None),
            )
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(statement).all())

    def has_document_access_permission(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        document_id: uuid.UUID,
    ) -> bool:
        permission_uris = [
            f"/{tenant_id}/documents/{document_id}/read",
            f"/{tenant_id}/documents/{document_id}/write",
            f"/{tenant_id}/documents/{document_id}/*",
            f"/{tenant_id}/documents/*/*",
        ]
        statement = select(UserPermission).where(
            UserPermission.tenant_id == tenant_id,
            UserPermission.user_id == user_id,
            UserPermission.permission_uri.in_(permission_uris),
            UserPermission.deleted_at.is_(None),
        )
        return self.db.scalar(statement) is not None

    def list(
        self,
        tenant_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
        user_id: uuid.UUID | None = None,
    ) -> list[UserPermission]:
        statement = select(UserPermission).where(
            UserPermission.tenant_id == tenant_id,
            UserPermission.deleted_at.is_(None),
        )

        if user_id is not None:
            statement = statement.where(UserPermission.user_id == user_id)

        statement = statement.offset(skip).limit(limit)
        return list(self.db.scalars(statement).all())

    def update(self, user_permission: UserPermission) -> UserPermission:
        self.db.commit()
        self.db.refresh(user_permission)
        return user_permission
    
    def create_many(self, user_permissions: list[UserPermission]) -> list[UserPermission]:
        self.db.add_all(user_permissions)
        self.db.commit()
        for row in user_permissions:
            self.db.refresh(row)
            
        return user_permissions
