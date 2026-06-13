from datetime import timedelta

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.dependencies import get_current_user, get_db
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.security import create_access_token, create_refresh_token, verify_token
from app.models.user import User
from app.schemas.user import (
    LoginRequest, PasswordChangeRequest, PasswordResetConfirm,
    PasswordResetRequest, Token, TokenRefresh, UserCreate, UserResponse,
)
from app.services.user_service import UserService

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    user_service = UserService(db)
    user = await user_service.create(user_data)
    return user


@router.post("/login", response_model=Token)
async def login(login_data: LoginRequest, db: AsyncSession = Depends(get_db)):
    user_service = UserService(db)
    user = await user_service.authenticate(login_data.email, login_data.password)
    if not user:
        raise UnauthorizedException("Invalid email or password")
    if not user.is_active:
        raise ForbiddenException("Account is deactivated. Please contact support.")

    access_token = create_access_token(str(user.id))
    refresh_token = create_refresh_token(str(user.id))

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/refresh", response_model=Token)
async def refresh_token(token_data: TokenRefresh, db: AsyncSession = Depends(get_db)):
    user_id = verify_token(token_data.refresh_token, token_type="refresh")
    if not user_id:
        raise UnauthorizedException("Invalid or expired refresh token")

    user_service = UserService(db)
    from uuid import UUID
    user = await user_service.get_by_id(UUID(user_id))
    if not user or not user.is_active:
        raise UnauthorizedException("User not found or inactive")

    access_token = create_access_token(str(user.id))
    new_refresh_token = create_refresh_token(str(user.id))

    return Token(
        access_token=access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/change-password")
async def change_password(
    password_data: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_service = UserService(db)
    success = await user_service.change_password(
        current_user.id, password_data.current_password, password_data.new_password
    )
    if not success:
        raise UnauthorizedException("Current password is incorrect")
    return {"message": "Password changed successfully"}


@router.post("/forgot-password")
async def forgot_password(request_data: PasswordResetRequest, db: AsyncSession = Depends(get_db)):
    user_service = UserService(db)
    await user_service.request_password_reset(request_data.email)
    return {"message": "If this email exists, a password reset link has been sent"}


@router.post("/reset-password")
async def reset_password(reset_data: PasswordResetConfirm, db: AsyncSession = Depends(get_db)):
    user_service = UserService(db)
    success = await user_service.reset_password(reset_data.token, reset_data.new_password)
    if not success:
        raise UnauthorizedException("Invalid or expired reset token")
    return {"message": "Password reset successfully"}


@router.post("/logout")
async def logout(current_user: User = Depends(get_current_user)):
    return {"message": "Logged out successfully"}
