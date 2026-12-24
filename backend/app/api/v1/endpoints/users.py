from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import (
    Pagination,
    get_current_admin,
    get_current_user,
    get_db,
)
from app.models.user import User, UserRole
from app.schemas.user import (
    PaginatedResponse,
    UserAdminUpdate,
    UserResponse,
    UserUpdate,
)
from app.services.user_service import UserService

router = APIRouter()


@router.get("/", response_model=PaginatedResponse)
async def list_users(
    pagination: Pagination = Depends(),
    role: Optional[UserRole] = Query(default=None),
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    user_service = UserService(db)
    users, total = await user_service.get_all(
        offset=pagination.offset, limit=pagination.page_size, role=role
    )
    return PaginatedResponse(
        items=[UserResponse.model_validate(u) for u in users],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size,
    )


@router.get("/stats")
async def user_stats(current_user: User = Depends(get_current_admin), db: AsyncSession = Depends(get_db)):
    user_service = UserService(db)
    return await user_service.get_stats()


@router.get("/me", response_model=UserResponse)
async def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/me", response_model=UserResponse)
async def update_my_profile(
    update_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_service = UserService(db)
    return await user_service.update(current_user.id, update_data)


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    user_service = UserService(db)
    user = await user_service.get_by_id(user_id)
    if not user:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("User", str(user_id))
    return user


@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    update_data: UserAdminUpdate,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    user_service = UserService(db)
    return await user_service.update(user_id, update_data)


@router.delete("/{user_id}")
async def delete_user(
    user_id: UUID,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    user_service = UserService(db)
    await user_service.delete(user_id)
    return {"message": "User deleted successfully"}
