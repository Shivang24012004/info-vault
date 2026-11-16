import hashlib
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy.orm import Session

from app.core.security import (
    create_token,
    decode_token,
    verify_password,
)
from app.models.RefreshToken import RefreshToken
from app.models.User import User
from app.repositories.RefreshTokenRepository import RefreshTokenRepository
from app.repositories.UserRepository import UserRepository


class InvalidCredentialsError(Exception):
    pass


class InvalidRefreshTokenError(Exception):
    pass


class AuthService:
    def __init__(self, db: Session):
        self.users = UserRepository(db)
        self.refresh_tokens = RefreshTokenRepository(db)

    def login(
        self,
        tenant_id: uuid.UUID,
        email: str,
        password: str,
    ) -> tuple[str, str, datetime]:
        user = self.users.get_by_email(tenant_id, email.strip().lower())
        if (
            user is None
            or user.hashed_password is None
            or not verify_password(password, user.hashed_password)
        ):
            raise InvalidCredentialsError

        return self._issue_tokens(user)

    def refresh(
        self,
        tenant_id: uuid.UUID,
        refresh_token: str,
    ) -> tuple[str, str, datetime]:
        payload = self._decode_refresh_token(refresh_token)
        user_id = self._uuid_claim(payload, "sub")
        token_tenant_id = self._uuid_claim(payload, "tenant_id")
        if token_tenant_id != tenant_id:
            raise InvalidRefreshTokenError
        token_hash = self._hash_token(refresh_token)
        stored_token = self.refresh_tokens.get_active(
            token_hash,
            user_id,
            tenant_id,
        )
        user = self.users.get_by_id(user_id)
        if stored_token is None or user is None or user.tenant_id != tenant_id:
            raise InvalidRefreshTokenError

        self.refresh_tokens.delete(stored_token)
        return self._issue_tokens(user)

    def logout(self, tenant_id: uuid.UUID, refresh_token: str) -> None:
        payload = self._decode_refresh_token(refresh_token)
        user_id = self._uuid_claim(payload, "sub")
        token_tenant_id = self._uuid_claim(payload, "tenant_id")
        if token_tenant_id != tenant_id:
            raise InvalidRefreshTokenError
        stored_token = self.refresh_tokens.get_active(
            self._hash_token(refresh_token),
            user_id,
            tenant_id,
        )
        if stored_token is not None:
            self.refresh_tokens.delete(stored_token)

    def _issue_tokens(self, user: User) -> tuple[str, str, datetime]:
        access_token, access_expires_at = create_token(
            user.id,
            user.tenant_id,
            "access",
            timedelta(
                minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
            ),
        )
        refresh_token, _ = create_token(
            user.id,
            user.tenant_id,
            "refresh",
            timedelta(days=int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))),
        )
        self.refresh_tokens.create(
            RefreshToken(
                user_id=user.id,
                tenant_id=user.tenant_id,
                token_hash=self._hash_token(refresh_token),
                expires_at=datetime.fromtimestamp(
                    decode_token(refresh_token)["exp"],
                    tz=timezone.utc,
                ),
            )
        )
        return access_token, refresh_token, access_expires_at

    @staticmethod
    def _hash_token(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    @staticmethod
    def _uuid_claim(payload: dict, claim: str) -> uuid.UUID:
        try:
            return uuid.UUID(str(payload[claim]))
        except (KeyError, ValueError, TypeError):
            raise InvalidRefreshTokenError

    @staticmethod
    def _decode_refresh_token(token: str) -> dict:
        try:
            payload = decode_token(token)
        except (jwt.PyJWTError, RuntimeError):
            raise InvalidRefreshTokenError
        if payload.get("token_type") != "refresh":
            raise InvalidRefreshTokenError
        return payload
