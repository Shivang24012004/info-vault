import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, require_current_tenant
from app.core.database import get_db
from app.helpers.PermissionEvaluator import has_tenant_admin_permission
from app.models.User import User
from app.repositories.TenantProvisioningRepository import (
    TenantProvisioningRepository,
)
from app.services.TenantService import TenantService
from app.tasks.TenantTasks import bootstrap_tenant
from app.types.Tenant import (
    TenantCreate,
    TenantProvisioningResponse,
    TenantProvisioningStatusResponse,
    TenantResponse,
    TenantUpdate,
)

router = APIRouter(
    prefix="/tenants",
    tags=["Tenants"],
)


@router.post(
    "",
    response_model=TenantProvisioningResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def create_tenant(
    tenant_data: TenantCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    tenant_id = uuid.uuid7()
    TenantProvisioningRepository(db).create(
        tenant_id=tenant_id,
        status="queued",
        message="Tenant provisioning has been queued",
    )
    background_tasks.add_task(
        bootstrap_tenant,
        tenant_id=tenant_id,
        tenant_data=tenant_data,
    )
    return TenantProvisioningResponse(
        id=tenant_id,
        status="queued",
        message="Tenant provisioning has been queued",
    )


@router.get(
    "/{tenant_id}/provisioning",
    response_model=TenantProvisioningStatusResponse,
)
def get_tenant_provisioning_status(
    tenant_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    record = TenantProvisioningRepository(db).get(tenant_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provisioning record not found",
        )
    return record


@router.get(
    "",
    response_model=list[TenantResponse],
)
def list_tenants(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = TenantService(db)
    tenant = service.get_tenant(current_user.tenant_id)
    if tenant is None:
        return []
    # Multi-tenant users only see their own tenant.
    tenants = [tenant]
    return tenants[skip : skip + limit]


@router.get(
    "/{tenant_id}",
    response_model=TenantResponse,
)
def get_tenant(
    tenant_id: uuid.UUID,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    service = TenantService(db)
    tenant = service.get_tenant(tenant_id)

    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )

    return tenant


@router.patch(
    "/{tenant_id}",
    response_model=TenantResponse,
)
def update_tenant(
    tenant_id: uuid.UUID,
    tenant_data: TenantUpdate,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    has_tenant_admin_permission(
        tenant_id=tenant_id,
        user_id=current_user.id,
        throw_error=True,
        db=db,
    )
    service = TenantService(db)

    tenant = service.update_tenant(
        tenant_id=tenant_id,
        name=tenant_data.name,
        label=tenant_data.label,
        preference=tenant_data.preference,
    )

    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )

    return tenant


@router.delete(
    "/{tenant_id}",
    response_model=TenantResponse,
)
def delete_tenant(
    tenant_id: uuid.UUID,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    has_tenant_admin_permission(
        tenant_id=tenant_id,
        user_id=current_user.id,
        throw_error=True,
        db=db,
    )
    service = TenantService(db)
    tenant = service.delete_tenant(tenant_id)

    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )

    return tenant
