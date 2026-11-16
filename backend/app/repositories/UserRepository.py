import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.User import User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        return user

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        statement = select(User).where(
            User.id == user_id,
            User.deleted_at.is_(None),
        )
        return self.db.scalar(statement)

    def get_by_email(self, tenant_id: uuid.UUID, email: str) -> User | None:
        statement = select(User).where(
            User.tenant_id == tenant_id,
            User.email == email,
            User.deleted_at.is_(None),
        )
        return self.db.scalar(statement)

    def list(
        self,
        skip: int = 0,
        limit: int = 100,
        tenant_id: uuid.UUID | None = None,
    ) -> list[User]:
        statement = select(User).where(User.deleted_at.is_(None))

        if tenant_id is not None:
            statement = statement.where(User.tenant_id == tenant_id)

        statement = statement.offset(skip).limit(limit)
        return list(self.db.scalars(statement).all())

    def update(self, user: User) -> User:
        self.db.commit()
        return user
