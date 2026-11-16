import uuid

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.repositories.TenantRepository import TenantRepository


def require_tenant(
    tenant_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> None:
    if TenantRepository(db).get_by_id(tenant_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )
