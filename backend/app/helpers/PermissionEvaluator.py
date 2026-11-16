import uuid

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.repositories.UserPermissionRepository import UserPermissionRepository


def _check_uris(
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    permission_uris: list[str],
    db: Session,
) -> bool:
    return bool(
        UserPermissionRepository(db).check_by_user_and_uris(
            tenant_id,
            user_id,
            permission_uris,
        )
    )


def _deny(detail: str) -> None:
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=detail,
    )


def has_tenant_admin_permission(
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    throw_error: bool = False,
    db: Session = Depends(get_db),
) -> bool:
    permission_uris = [f"/{tenant_id}/*/*/*"]
    is_permitted = _check_uris(tenant_id, user_id, permission_uris, db)
    if not is_permitted and throw_error:
        _deny("Permission denied to administer this tenant")
    return is_permitted


def has_permission_management_permission(
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    throw_error: bool = False,
    db: Session = Depends(get_db),
) -> bool:
    permission_uris = [
        f"/{tenant_id}/permissions/*/*",
        f"/{tenant_id}/*/*/*",
    ]
    is_permitted = _check_uris(tenant_id, user_id, permission_uris, db)
    if not is_permitted and throw_error:
        _deny("Permission denied to manage permissions")
    return is_permitted


def has_document_access(
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    document_id: uuid.UUID,
    throw_error: bool = False,
    db: Session = Depends(get_db),
) -> bool:
    permission_uris = [
        f"/{tenant_id}/documents/{document_id}/read",
        f"/{tenant_id}/documents/{document_id}/write",
        f"/{tenant_id}/documents/{document_id}/*",
        f"/{tenant_id}/documents/*/*",
        f"/{tenant_id}/*/*/*",
    ]
    is_permitted = _check_uris(tenant_id, user_id, permission_uris, db)
    if not is_permitted and throw_error:
        _deny("Permission denied to this document")
    return is_permitted


def has_document_write_access(
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    document_id: uuid.UUID | None = None,
    throw_error: bool = False,
    db: Session = Depends(get_db),
) -> bool:
    permission_uris = [
        f"/{tenant_id}/documents/*/*",
        f"/{tenant_id}/*/*/*",
    ]
    if document_id is not None:
        permission_uris = [
            f"/{tenant_id}/documents/{document_id}/write",
            f"/{tenant_id}/documents/{document_id}/*",
            *permission_uris,
        ]
    is_permitted = _check_uris(tenant_id, user_id, permission_uris, db)
    if not is_permitted and throw_error:
        _deny("Permission denied to write documents")
    return is_permitted


def has_user_creation_updation_permission(
    tenant_id: uuid.UUID,
    user_id: uuid.UUID,
    throw_error: bool = False,
    db: Session = Depends(get_db),
) -> bool:
    permission_uris = [
        f"/{tenant_id}/user/write",
        f"/{tenant_id}/user/*/*",
        f"/{tenant_id}/*/*/*",
    ]
    is_permitted = _check_uris(tenant_id, user_id, permission_uris, db)
    if not is_permitted and throw_error:
        _deny("Permission denied to create users")
    return is_permitted
