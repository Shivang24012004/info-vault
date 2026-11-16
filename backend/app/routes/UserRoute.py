import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.auth import require_current_tenant
from app.models.User import User
from app.services.UserService import (
    DuplicateEmailError,
    TenantNotFoundError,
    UserService,
)
from app.types.User import UserCreate, UserResponse, UserUpdate
from app.helpers.PermissionEvaluator import has_user_creation_updation_permission

router = APIRouter(
    prefix="/users",
    tags=["Users"],
)


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    tenant_id: uuid.UUID,
    user_data: UserCreate,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    has_user_creation_updation_permission(
        tenant_id=tenant_id,
        user_id=current_user.id,
        throw_error=True,
        db=db,
    )
    service = UserService(db)

    try:
        return service.create_user(
            email=user_data.email,
            password=user_data.password,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            tenant_id=tenant_id,
        )
    except TenantNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )
    except DuplicateEmailError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists",
        )


@router.get(
    "",
    response_model=list[UserResponse],
    dependencies=[Depends(require_current_tenant)],
)
def list_users(
    tenant_id: uuid.UUID,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    service = UserService(db)

    try:
        return service.list_users(tenant_id=tenant_id, skip=skip, limit=limit)
    except TenantNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    dependencies=[Depends(require_current_tenant)],
)
def get_user(
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    service = UserService(db)
    user = service.get_user(user_id, tenant_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return user


@router.patch(
    "/{user_id}",
    response_model=UserResponse
)
def update_user(
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    user_data: UserUpdate,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    has_user_creation_updation_permission(
        tenant_id=tenant_id,
        user_id=current_user.id,
        throw_error=True,
        db=db,
    )
    service = UserService(db)

    try:
        user = service.update_user(
            user_id=user_id,
            tenant_id=tenant_id,
            email=user_data.email,
            password=user_data.password,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
            next_tenant_id=user_data.tenant_id,
        )
    except TenantNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )
    except DuplicateEmailError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists",
        )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return user


@router.delete(
    "/{user_id}",
    response_model=UserResponse,
)
def delete_user(
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    current_user: User = Depends(require_current_tenant),
    db: Session = Depends(get_db),
):
    has_user_creation_updation_permission(
        tenant_id=tenant_id,
        user_id=current_user.id,
        throw_error=True,
        db=db,
    )
    service = UserService(db)
    user = service.delete_user(user_id, tenant_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return user
