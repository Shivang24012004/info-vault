import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.models.Tenant import Tenant


class TenantRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, tenant: Tenant) -> Tenant:
        self.db.add(tenant)
        self.db.commit()
        self.db.refresh(tenant)
        return tenant

    def get_by_id(self, tenant_id: uuid.UUID) -> Tenant | None:
        statement = select(Tenant).where(
            Tenant.id == tenant_id,
            Tenant.deleted_at.is_(None),
        )

        return self.db.scalar(statement)

    def list(self, skip: int = 0, limit: int = 100) -> list[Tenant]:
        statement = (
            select(Tenant)
            .where(Tenant.deleted_at.is_(None))
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(statement).all())

    def update(self, tenant: Tenant) -> Tenant:
        self.db.commit()
        self.db.refresh(tenant)
        return tenant

    def delete(self, tenant: Tenant) -> Tenant:
        tenant.deleted_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(tenant)
        return tenant
