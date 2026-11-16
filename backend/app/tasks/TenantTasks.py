import logging
import uuid

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.Permission import Permission
from app.models.Tenant import Tenant
from app.models.User import User
from app.models.UserPermission import UserPermission
from app.repositories.TenantProvisioningRepository import (
    TenantProvisioningRepository,
)
from app.types.Tenant import TenantCreate

logger = logging.getLogger(__name__)


def bootstrap_tenant(tenant_id: uuid.UUID, tenant_data: TenantCreate) -> None:
    db = SessionLocal()
    provisioning = TenantProvisioningRepository(db)
    try:
        tenant = Tenant(
            id=tenant_id,
            name=tenant_data.name,
            label=tenant_data.label,
            preference=tenant_data.preference,
        )
        db.add(tenant)
        db.flush()

        admin = tenant_data.admin
        user = User(
            email=admin.email,
            hashed_password=hash_password(admin.password),
            first_name=admin.first_name,
            last_name=admin.last_name,
            tenant_id=tenant_id,
        )
        db.add(user)
        db.flush()

        # URI shape: /{tenant_id}/{resource_type}/{resource_id}/{allowed_actions}
        tenant_permission_uri = f"/{tenant_id}/*/*/*"
        user_permission_uri = f"/{tenant_id}/user/*/*"
        permissions = [
            Permission(
                tenant_id=tenant_id,
                resource_type="*",
                resource_id="*",
                allowed_actions="*",
                permission_uri=tenant_permission_uri,
            ),
            Permission(
                tenant_id=tenant_id,
                resource_type="user",
                resource_id="*",
                allowed_actions="*",
                permission_uri=user_permission_uri,
            ),
        ]
        db.add_all(permissions)

        db.add_all(
            [
                UserPermission(
                    user_id=user.id,
                    tenant_id=tenant_id,
                    permission_uri=tenant_permission_uri,
                ),
                UserPermission(
                    user_id=user.id,
                    tenant_id=tenant_id,
                    permission_uri=user_permission_uri,
                ),
            ]
        )
        db.commit()
        provisioning.update_status(
            tenant_id,
            status="ready",
            message="Tenant provisioning completed",
        )
    except Exception as exc:
        db.rollback()
        logger.exception("Tenant bootstrap failed for tenant %s", tenant_id)
        try:
            provisioning.update_status(
                tenant_id,
                status="failed",
                message=str(exc),
            )
        except Exception:
            logger.exception(
                "Could not persist failed provisioning status for tenant %s",
                tenant_id,
            )
    finally:
        db.close()
