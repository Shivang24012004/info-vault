import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.UserPermission import UserPermission
from app.models.Permission import Permission


class PermissionRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, permission: Permission) -> Permission:
        self.db.add(permission)
        self.db.commit()
        self.db.refresh(permission)
        return permission

    def get_by_id(
        self,
        tenant_id: uuid.UUID,
        permission_id: uuid.UUID,
    ) -> Permission | None:
        statement = select(Permission).where(
            Permission.id == permission_id,
            Permission.tenant_id == tenant_id,
            Permission.deleted_at.is_(None),
        )
        return self.db.scalar(statement)

    def get_by_uri(
        self,
        tenant_id: uuid.UUID,
        permission_uri: str,
    ) -> Permission | None:
        statement = select(Permission).where(
            Permission.tenant_id == tenant_id,
            Permission.permission_uri == permission_uri,
            Permission.deleted_at.is_(None),
        )
        return self.db.scalar(statement)

    def list(
        self,
        tenant_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Permission]:
        statement = (
            select(Permission)
            .where(
                Permission.tenant_id == tenant_id,
                Permission.deleted_at.is_(None),
            )
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(statement).all())

    def update(self, permission: Permission) -> Permission:
        self.db.commit()
        self.db.refresh(permission)
        return permission