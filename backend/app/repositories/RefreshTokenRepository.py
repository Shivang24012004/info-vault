import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.RefreshToken import RefreshToken


class RefreshTokenRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, refresh_token: RefreshToken) -> RefreshToken:
        self.db.add(refresh_token)
        self.db.commit()
        self.db.refresh(refresh_token)
        return refresh_token

    def get_active(
        self,
        token_hash: str,
        user_id: uuid.UUID,
        tenant_id: uuid.UUID,
    ) -> RefreshToken | None:
        statement = select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.user_id == user_id,
            RefreshToken.tenant_id == tenant_id,
            RefreshToken.expires_at > datetime.now(timezone.utc),
            RefreshToken.deleted_at.is_(None),
        )
        return self.db.scalar(statement)

    def delete(self, refresh_token: RefreshToken) -> None:
        self.db.delete(refresh_token)
        self.db.commit()
