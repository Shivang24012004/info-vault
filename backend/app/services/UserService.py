import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.User import User
from app.repositories.TenantRepository import TenantRepository
from app.repositories.UserRepository import UserRepository


class TenantNotFoundError(Exception):
    pass


class DuplicateEmailError(Exception):
    pass


class UserService:
    def __init__(self, db: Session):
        self.repository = UserRepository(db)
        self.tenants = TenantRepository(db)

    def create_user(
        self,
        email: str,
        first_name: str,
        last_name: str,
        tenant_id: uuid.UUID,
        password: str | None = None,
    ) -> User:
        self._require_tenant(tenant_id)
        self._require_unique_email(tenant_id, email)

        user = User(
            email=email,
            hashed_password=hash_password(password) if password else None,
            first_name=first_name,
            last_name=last_name,
            tenant_id=tenant_id,
        )
        return self.repository.create(user)

    def get_user(self, user_id: uuid.UUID, tenant_id: uuid.UUID) -> User | None:
        user = self.repository.get_by_id(user_id)

        if user is None or user.tenant_id != tenant_id:
            return None

        return user

    def list_users(
        self,
        tenant_id: uuid.UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> list[User]:
        self._require_tenant(tenant_id)
        return self.repository.list(skip=skip, limit=limit, tenant_id=tenant_id)

    def update_user(
        self,
        user_id: uuid.UUID,
        tenant_id: uuid.UUID,
        email: str | None = None,
        password: str | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
        next_tenant_id: uuid.UUID | None = None,
    ) -> User | None:
        user = self.get_user(user_id, tenant_id)

        if user is None:
            return None

        destination_tenant_id = next_tenant_id if next_tenant_id is not None else user.tenant_id
        next_email = email if email is not None else user.email

        if next_tenant_id is not None:
            self._require_tenant(next_tenant_id)

        if next_email != user.email or destination_tenant_id != user.tenant_id:
            self._require_unique_email(
                destination_tenant_id,
                next_email,
                exclude_user_id=user.id,
            )

        if email is not None:
            user.email = email

        if password is not None:
            user.hashed_password = hash_password(password)

        if first_name is not None:
            user.first_name = first_name

        if last_name is not None:
            user.last_name = last_name

        if next_tenant_id is not None:
            user.tenant_id = next_tenant_id

        return self.repository.update(user)

    def delete_user(self, user_id: uuid.UUID, tenant_id: uuid.UUID) -> User | None:
        user = self.get_user(user_id, tenant_id)

        if user is None:
            return None

        user.deleted_at = datetime.now(timezone.utc)
        return self.repository.update(user)

    def _require_tenant(self, tenant_id: uuid.UUID) -> None:
        if self.tenants.get_by_id(tenant_id) is None:
            raise TenantNotFoundError

    def _require_unique_email(
        self,
        tenant_id: uuid.UUID,
        email: str,
        exclude_user_id: uuid.UUID | None = None,
    ) -> None:
        existing = self.repository.get_by_email(tenant_id, email)

        if existing is None:
            return

        if exclude_user_id is not None and existing.id == exclude_user_id:
            return

        raise DuplicateEmailError
