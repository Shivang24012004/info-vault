import hashlib
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt

_DEFAULT_PASSWORD_HASH_ALGORITHM = "pbkdf2_sha256"
_DEFAULT_PASSWORD_HASH_ITERATIONS = 600_000


def _password_hash_algorithm() -> str:
    return os.getenv(
        "PASSWORD_HASH_ALGORITHM",
        _DEFAULT_PASSWORD_HASH_ALGORITHM,
    )


def _password_hash_iterations() -> int:
    return int(
        os.getenv(
            "PASSWORD_HASH_ITERATIONS",
            str(_DEFAULT_PASSWORD_HASH_ITERATIONS),
        )
    )


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    algorithm = _password_hash_algorithm()
    iterations = _password_hash_iterations()
    if algorithm != _DEFAULT_PASSWORD_HASH_ALGORITHM:
        raise ValueError("Unsupported password hash algorithm")
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    )
    return f"{algorithm}${iterations}${salt}${digest.hex()}"


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        algorithm, iterations, salt, expected = hashed_password.split("$", 3)
    except ValueError:
        return False

    if algorithm != _password_hash_algorithm():
        return False

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        int(iterations),
    )
    return secrets.compare_digest(digest.hex(), expected)


def _jwt_secret_key() -> str:
    secret_key = os.getenv("JWT_SECRET_KEY")
    if not secret_key:
        raise RuntimeError("JWT_SECRET_KEY is not configured")
    return secret_key


def create_token(
    user_id: uuid.UUID,
    tenant_id: uuid.UUID,
    token_type: str,
    expires_delta: timedelta,
) -> tuple[str, datetime]:
    now = datetime.now(timezone.utc)
    expires_at = now + expires_delta
    payload = {
        "sub": str(user_id),
        "tenant_id": str(tenant_id),
        "token_type": token_type,
        "iat": now,
        "exp": expires_at,
        "jti": str(uuid.uuid4()),
    }
    return (
        jwt.encode(
            payload,
            _jwt_secret_key(),
            algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
        ),
        expires_at,
    )


def decode_token(token: str) -> dict:
    return jwt.decode(
        token,
        _jwt_secret_key(),
        algorithms=[os.getenv("JWT_ALGORITHM", "HS256")],
    )
