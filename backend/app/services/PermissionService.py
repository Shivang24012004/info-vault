import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.helpers.opensearch_acl import sync_allowed_user_ids_for_assignments
from app.models.Permission import Permission
from app.models.UserPermission import UserPermission
from app.types.Permission import PermissionAssignment
from app.repositories.PermissionRepository import PermissionRepository
from app.repositories.TenantRepository import TenantRepository
from app.repositories.UserPermissionRepository import UserPermissionRepository


class TenantNotFoundError(Exception):
    pass


class DuplicatePermissionError(Exception):
    pass


class PermissionService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = PermissionRepository(db)
        self.tenants = TenantRepository(db)
        self.user_permissions = UserPermissionRepository(db)

    def create_permission(
        self,
        tenant_id: uuid.UUID,
        resource_type: str,
        resource_id: str,
        allowed_actions: str,
    ) -> Permission:
        self._require_tenant(tenant_id)
        resource_type = resource_type.strip()
        resource_id = resource_id.strip()
        allowed_actions = allowed_actions.strip()
        permission_uri = self._build_permission_uri(
            tenant_id,
            resource_type,
            resource_id,
            allowed_actions,
        )
        self._require_unique(tenant_id, permission_uri)

        permission = Permission(
            tenant_id=tenant_id,
            resource_type=resource_type,
            resource_id=resource_id,
            allowed_actions=allowed_actions,
            permission_uri=permission_uri,
        )
        return self.repository.create(permission)

    def get_permission(
        self,
        tenant_id: uuid.UUID,
        permission_id: uuid.UUID,
    ) -> Permission | None:
        return self.repository.get_by_id(tenant_id, permission_id)

    def list_permissions(
        self,
        tenant_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Permission]:
        self._require_tenant(tenant_id)
        return self.repository.list(tenant_id, skip=skip, limit=limit)

    def update_permission(
        self,
        tenant_id: uuid.UUID,
        permission_id: uuid.UUID,
        resource_type: str | None = None,
        resource_id: str | None = None,
        allowed_actions: str | None = None,
    ) -> Permission | None:
        permission = self.repository.get_by_id(tenant_id, permission_id)
        if permission is None:
            return None

        next_resource_type = (
            resource_type.strip()
            if resource_type is not None
            else permission.resource_type
        )
        next_resource_id = (
            resource_id.strip()
            if resource_id is not None
            else permission.resource_id
        )
        next_allowed_actions = (
            allowed_actions.strip()
            if allowed_actions is not None
            else permission.allowed_actions
        )
        next_uri = self._build_permission_uri(
            tenant_id,
            next_resource_type,
            next_resource_id,
            next_allowed_actions,
        )

        if (
            next_uri != permission.permission_uri
            or next_resource_type != permission.resource_type
            or next_resource_id != permission.resource_id
            or next_allowed_actions != permission.allowed_actions
        ):
            if next_uri != permission.permission_uri:
                self._require_unique(
                    tenant_id,
                    next_uri,
                    exclude_id=permission.id,
                )
            permission.resource_type = next_resource_type
            permission.resource_id = next_resource_id
            permission.allowed_actions = next_allowed_actions
            permission.permission_uri = next_uri

        return self.repository.update(permission)
    
    def assign_permissions(
        self,
        tenant_id: uuid.UUID,
        assignment: PermissionAssignment
    ):
        rows: list[UserPermission] = []
        grant_pairs: list[tuple[uuid.UUID, str]] = []
        for user_id_str, permission_uris in assignment.assignment.items():
            user_id = uuid.UUID(user_id_str)
            for permission_uri in permission_uris:
                rows.append(
                    UserPermission(
                        user_id=user_id,
                        tenant_id=tenant_id,
                        permission_uri=permission_uri
                    )
                )
                grant_pairs.append((user_id, permission_uri))

        created = self.user_permissions.create_many(rows)
        sync_allowed_user_ids_for_assignments(self.db, tenant_id, grant_pairs)
        return created
        

    def delete_permission(
        self,
        tenant_id: uuid.UUID,
        permission_id: uuid.UUID,
    ) -> Permission | None:
        permission = self.repository.get_by_id(tenant_id, permission_id)
        if permission is None:
            return None

        permission.deleted_at = datetime.now(timezone.utc)
        return self.repository.update(permission)

    def check_permission_uris(
        self,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        permission_uris: list[str],
    ) -> list[str]:
        requested = [uri.strip() for uri in permission_uris if uri and uri.strip()]
        if not requested:
            return []

        held = set(
            self.user_permissions.list_matching_uris_for_user(
                tenant_id=tenant_id,
                user_id=user_id,
                permission_uris=requested,
            )
        )
        matched: list[str] = []
        seen: set[str] = set()
        for uri in requested:
            if uri in held and uri not in seen:
                matched.append(uri)
                seen.add(uri)
        return matched

    def _require_tenant(self, tenant_id: uuid.UUID) -> None:
        if self.tenants.get_by_id(tenant_id) is None:
            raise TenantNotFoundError

    def _require_unique(
        self,
        tenant_id: uuid.UUID,
        permission_uri: str,
        exclude_id: uuid.UUID | None = None,
    ) -> None:
        existing = self.repository.get_by_uri(tenant_id, permission_uri)
        if existing is not None and existing.id != exclude_id:
            raise DuplicatePermissionError

    @staticmethod
    def _build_permission_uri(
        tenant_id: uuid.UUID,
        resource_type: str,
        resource_id: str,
        allowed_actions: str,
    ) -> str:
        resource_type = resource_type.strip()
        resource_id = resource_id.strip()
        allowed_actions = allowed_actions.strip()
        if not resource_type or not resource_id or not allowed_actions:
            raise ValueError(
                "Resource type, resource id, and allowed actions must not be empty"
            )

        uri = f"/{tenant_id}/{resource_type}/{resource_id}/{allowed_actions}"
        if len(uri) > 255:
            raise ValueError("Permission URI must not exceed 255 characters")
        return uri
