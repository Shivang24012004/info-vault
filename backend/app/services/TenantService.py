import uuid
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models.Tenant import Tenant
from app.repositories.TenantRepository import TenantRepository


class TenantService:
    def __init__(self, db: Session):
        self.repository = TenantRepository(db)

    def create_tenant(
        self,
        name: str,
        label: str,
        preference: dict | None = None,
    ) -> Tenant:
        tenant = Tenant(
            name=name,
            label=label,
            preference=preference,
        )

        return self.repository.create(tenant)

    def get_tenant(self, tenant_id: uuid.UUID) -> Tenant | None:
        return self.repository.get_by_id(tenant_id)

    def list_tenants(
        self,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Tenant]:
        return self.repository.list(skip=skip, limit=limit)

    def update_tenant(
        self,
        tenant_id: uuid.UUID,
        name: str | None = None,
        label: str | None = None,
        preference: dict | None = None,
    ) -> Tenant | None:
        tenant = self.repository.get_by_id(tenant_id)

        if tenant is None:
            return None

        if name is not None:
            tenant.name = name

        if label is not None:
            tenant.label = label

        if preference is not None:
            tenant.preference = preference

        return self.repository.update(tenant)

    def delete_tenant(self, tenant_id: uuid.UUID) -> Tenant | None:
        tenant = self.repository.get_by_id(tenant_id)

        if tenant is None:
            return None

        tenant.deleted_at = datetime.now(timezone.utc)

        return self.repository.update(tenant)
