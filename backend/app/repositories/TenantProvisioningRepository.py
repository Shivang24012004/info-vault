import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.TenantProvisioning import TenantProvisioning


class TenantProvisioningRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        tenant_id: uuid.UUID,
        status: str = "queued",
        message: str | None = None,
    ) -> TenantProvisioning:
        record = TenantProvisioning(
            tenant_id=tenant_id,
            status=status,
            message=message,
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def get(self, tenant_id: uuid.UUID) -> TenantProvisioning | None:
        statement = select(TenantProvisioning).where(
            TenantProvisioning.tenant_id == tenant_id
        )
        return self.db.scalar(statement)

    def update_status(
        self,
        tenant_id: uuid.UUID,
        status: str,
        message: str | None = None,
    ) -> TenantProvisioning | None:
        record = self.get(tenant_id)
        if record is None:
            return None
        record.status = status
        record.message = message
        record.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(record)
        return record
