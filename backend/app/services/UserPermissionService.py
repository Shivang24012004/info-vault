import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.helpers.opensearch_acl import (
    grant_user_on_permission_uri,
    sync_allowed_user_ids_for_permission_uri,
)
from app.models.UserPermission import UserPermission
from app.repositories.TenantRepository import TenantRepository
from app.repositories.UserPermissionRepository import UserPermissionRepository
from app.repositories.UserRepository import UserRepository

logger = logging.getLogger(__name__)


class TenantNotFoundError(Exception):
    pass


class UserNotFoundError(Exception):
    pass


class DuplicateUserPermissionError(Exception):
    pass


class InvalidPermissionUriError(Exception):
    pass


class UserPermissionService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = UserPermissionRepository(db)
        self.tenants = TenantRepository(db)
        self.users = UserRepository(db)

    def create_user_permission(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        permission_uri: str,
    ) -> UserPermission:
        self._require_tenant(tenant_id)
        self._require_user(tenant_id, user_id)
        permission_uri = self._require_permission_uri(tenant_id, permission_uri)
        self._require_unique(tenant_id, user_id, permission_uri)

        user_permission = UserPermission(
            user_id=user_id,
            tenant_id=tenant_id,
            permission_uri=permission_uri,
        )
        created = self.repository.create(user_permission)
        try:
            grant_user_on_permission_uri(tenant_id, user_id, permission_uri)
        except Exception:
            logger.exception(
                "OpenSearch ACL grant failed after creating user permission %s",
                created.id,
            )
        return created

    def get_user_permission(
        self,
        tenant_id: uuid.UUID,
        assignment_id: uuid.UUID,
    ) -> UserPermission | None:
        return self.repository.get_by_id(tenant_id, assignment_id)

    def list_user_permissions(
        self,
        tenant_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
        user_id: uuid.UUID | None = None,
    ) -> list[UserPermission]:
        self._require_tenant(tenant_id)

        if user_id is not None:
            self._require_user(tenant_id, user_id)

        return self.repository.list(
            tenant_id=tenant_id,
            skip=skip,
            limit=limit,
            user_id=user_id,
        )

    def update_user_permission(
        self,
        tenant_id: uuid.UUID,
        assignment_id: uuid.UUID,
        new_permission_uri: str | None = None,
    ) -> UserPermission | None:
        user_permission = self.repository.get_by_id(tenant_id, assignment_id)
        if user_permission is None:
            return None

        if new_permission_uri is None:
            return user_permission

        new_permission_uri = self._require_permission_uri(
            tenant_id,
            new_permission_uri,
        )

        previous_uri = user_permission.permission_uri
        if new_permission_uri != previous_uri:
            self._require_unique(
                tenant_id,
                user_permission.user_id,
                new_permission_uri,
                exclude_id=user_permission.id,
            )
            user_permission.permission_uri = new_permission_uri

        updated = self.repository.update(user_permission)
        if new_permission_uri != previous_uri:
            try:
                # Recompute both old and new scopes so revoke/grant stay correct.
                sync_allowed_user_ids_for_permission_uri(
                    self.db,
                    tenant_id,
                    previous_uri,
                )
                sync_allowed_user_ids_for_permission_uri(
                    self.db,
                    tenant_id,
                    new_permission_uri,
                )
            except Exception:
                logger.exception(
                    "OpenSearch ACL sync failed after updating user permission %s",
                    assignment_id,
                )
        return updated

    def delete_user_permission(
        self,
        tenant_id: uuid.UUID,
        assignment_id: uuid.UUID,
    ) -> UserPermission | None:
        user_permission = self.repository.get_by_id(tenant_id, assignment_id)
        if user_permission is None:
            return None

        permission_uri = user_permission.permission_uri
        user_permission.deleted_at = datetime.now(timezone.utc)
        deleted = self.repository.update(user_permission)
        try:
            sync_allowed_user_ids_for_permission_uri(
                self.db,
                tenant_id,
                permission_uri,
            )
        except Exception:
            logger.exception(
                "OpenSearch ACL sync failed after deleting user permission %s",
                assignment_id,
            )
        return deleted

    def _require_tenant(self, tenant_id: uuid.UUID) -> None:
        if self.tenants.get_by_id(tenant_id) is None:
            raise TenantNotFoundError

    def _require_user(self, tenant_id: uuid.UUID, user_id: uuid.UUID) -> None:
        user = self.users.get_by_id(user_id)

        if user is None or user.tenant_id != tenant_id:
            raise UserNotFoundError

    def _require_unique(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        permission_uri: str,
        exclude_id: uuid.UUID | None = None,
    ) -> None:
        existing = self.repository.get_by_user_and_uri(
            tenant_id,
            user_id,
            permission_uri,
        )

        if existing is None:
            return

        if exclude_id is not None and existing.id == exclude_id:
            return

        raise DuplicateUserPermissionError

    def _require_permission_uri(self, tenant_id: uuid.UUID, permission_uri: str) -> str:
        uri = permission_uri.strip()
        parts = uri.split("/")
        if len(parts) != 5 or parts[0] != "":
            raise InvalidPermissionUriError

        try:
            uri_tenant_id = uuid.UUID(parts[1])
        except ValueError:
            raise InvalidPermissionUriError

        if uri_tenant_id != tenant_id:
            raise InvalidPermissionUriError

        resource_type, resource_id, allowed_actions = parts[2:]
        if not resource_type or not resource_id or not allowed_actions:
            raise InvalidPermissionUriError

        if resource_id != "*":
            try:
                uuid.UUID(resource_id)
            except ValueError:
                raise InvalidPermissionUriError

        if len(uri) > 255:
            raise InvalidPermissionUriError

        return uri
