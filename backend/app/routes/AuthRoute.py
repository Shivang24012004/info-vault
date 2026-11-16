import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.auth import require_current_tenant
from app.core.database import get_db
from app.models.User import User
from app.services.AuthService import (
    AuthService,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
)
from app.types.Auth import (
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    TokenResponse,
    TokenUserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    tenant_id: uuid.UUID,
    login_data: LoginRequest,
    db: Session = Depends(get_db),
):
    try:
        access_token, refresh_token, expires_at = AuthService(db).login(
            tenant_id=tenant_id,
            email=login_data.email,
            password=login_data.password,
        )
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_at=expires_at,
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    tenant_id: uuid.UUID,
    refresh_data: RefreshRequest,
    db: Session = Depends(get_db),
):
    try:
        access_token, refresh_token, expires_at = AuthService(db).refresh(
            tenant_id,
            refresh_data.refresh_token
        )
    except InvalidRefreshTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_at=expires_at,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    tenant_id: uuid.UUID,
    logout_data: LogoutRequest,
    db: Session = Depends(get_db),
):
    try:
        AuthService(db).logout(tenant_id, logout_data.refresh_token)
    except InvalidRefreshTokenError:
        pass


@router.get("/me", response_model=TokenUserResponse)
def me(current_user: User = Depends(require_current_tenant)):
    return current_user
