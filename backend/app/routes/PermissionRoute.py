import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import require_current_tenant
from app.core.database import get_db
from app.helpers.PermissionEvaluator import has_permission_management_permission
from app.models.User import User
from app.services.PermissionService import (
    DuplicatePermissionError,
    PermissionService,
    TenantNotFoundError,
)
from app.types.Permission import (
    PermissionCreate,
    PermissionResponse,
    PermissionUpdate,
    PermissionUrisCheckRequest,
    PermissionUrisCheckResponse,
    PermissionAssignment
)
from app.types.UserPermission import UserPermissionResponse

router = APIRouter(
    prefix="/permissions",
    tags=["Permissions"],
    dependencies=[Depends(require_current_tenant)],
)


@router.post(
    "/check",
    response_model=PermissionUrisCheckResponse,
)
def check_permission_uris(
    tenant_id: uuid.UUID,
    payload: PermissionUrisCheckRequest,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    matched = PermissionService(db).check_permission_uris(
        tenant_id=tenant_id,
        user_id=current_user.id,
        permission_uris=payload.permission_uris,
    )
    return PermissionUrisCheckResponse(
        permission_uris=matched,
        count=len(matched),
    )

@router.post(
    "/check/{user_id}",
    response_model=PermissionUrisCheckResponse,
)
def check_permission_uris_for_user(
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    payload: PermissionUrisCheckRequest,
    db: Session = Depends(get_db),
):
    matched = PermissionService(db).check_permission_uris(
        tenant_id=tenant_id,
        user_id=user_id,
        permission_uris=payload.permission_uris,
    )
    return PermissionUrisCheckResponse(
        permission_uris=matched,
        count=len(matched),
    )

@router.post(
    "",
    response_model=PermissionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_permission(
    tenant_id: uuid.UUID,
    permission_data: PermissionCreate,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    has_permission_management_permission(
        tenant_id=tenant_id,
        user_id=current_user.id,
        throw_error=True,
        db=db,
    )
    service = PermissionService(db)
    try:
        return service.create_permission(
            tenant_id=tenant_id,
            resource_type=permission_data.resource_type,
            resource_id=permission_data.resource_id,
            allowed_actions=permission_data.allowed_actions,
        )
    except TenantNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )
    except DuplicatePermissionError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Permission already exists",
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )


@router.get("", response_model=list[PermissionResponse])
def list_permissions(
    tenant_id: uuid.UUID,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    try:
        return PermissionService(db).list_permissions(
            tenant_id=tenant_id,
            skip=skip,
            limit=limit,
        )
    except TenantNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )


@router.patch("/assignment", response_model=list[UserPermissionResponse])
def assign_permissions(
    tenant_id: uuid.UUID,
    assignment: PermissionAssignment,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    has_permission_management_permission(
        tenant_id=tenant_id,
        user_id=current_user.id,
        throw_error=True,
        db=db,
    )
    created = PermissionService(db).assign_permissions(tenant_id, assignment)
    if created is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid assignment found",
        )

    return created


@router.get("/{permission_id}", response_model=PermissionResponse)
def get_permission(
    tenant_id: uuid.UUID,
    permission_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    permission = PermissionService(db).get_permission(tenant_id, permission_id)
    if permission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Permission not found",
        )
    return permission


@router.patch("/{permission_id}", response_model=PermissionResponse)
def update_permission(
    tenant_id: uuid.UUID,
    permission_id: uuid.UUID,
    permission_data: PermissionUpdate,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    has_permission_management_permission(
        tenant_id=tenant_id,
        user_id=current_user.id,
        throw_error=True,
        db=db,
    )
    service = PermissionService(db)
    try:
        permission = service.update_permission(
            tenant_id=tenant_id,
            permission_id=permission_id,
            resource_type=permission_data.resource_type,
            resource_id=permission_data.resource_id,
            allowed_actions=permission_data.allowed_actions,
        )
    except DuplicatePermissionError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Permission already exists",
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )

    if permission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Permission not found",
        )
    return permission


@router.delete("/{permission_id}", response_model=PermissionResponse)
def delete_permission(
    tenant_id: uuid.UUID,
    permission_id: uuid.UUID,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    has_permission_management_permission(
        tenant_id=tenant_id,
        user_id=current_user.id,
        throw_error=True,
        db=db,
    )
    permission = PermissionService(db).delete_permission(
        tenant_id,
        permission_id,
    )
    if permission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Permission not found",
        )
    return permission
