from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, NotFoundException
from app.core.security import (
    create_password_reset_token,
    get_password_hash,
    verify_password,
)
from app.models.user import User, UserRole
from app.schemas.user import UserAdminUpdate, UserCreate, UserUpdate


class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, user_id: UUID) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.email == email.lower()))
        return result.scalar_one_or_none()

    async def get_all(self, offset: int = 0, limit: int = 20, role: Optional[UserRole] = None) -> tuple[List[User], int]:
        query = select(User)
        count_query = select(func.count(User.id))
        if role:
            query = query.where(User.role == role)
            count_query = count_query.where(User.role == role)
        query = query.order_by(User.created_at.desc()).offset(offset).limit(limit)
        result = await self.db.execute(query)
        count_result = await self.db.execute(count_query)
        return result.scalars().all(), count_result.scalar()

    async def create(self, user_data: UserCreate) -> User:
        existing = await self.get_by_email(user_data.email)
        if existing:
            raise ConflictException(f"User with email '{user_data.email}' already exists")

        user = User(
            email=user_data.email.lower(),
            hashed_password=get_password_hash(user_data.password),
            full_name=user_data.full_name,
            role=user_data.role,
            phone=user_data.phone,
            bio=user_data.bio,
            is_active=True,
            is_verified=False,
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def create_superuser(self, email: str, password: str, full_name: str) -> User:
        existing = await self.get_by_email(email)
        if existing:
            return existing

        user = User(
            email=email.lower(),
            hashed_password=get_password_hash(password),
            full_name=full_name,
            role=UserRole.ADMIN,
            is_active=True,
            is_verified=True,
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def update(self, user_id: UUID, user_data: UserUpdate | UserAdminUpdate) -> User:
        user = await self.get_by_id(user_id)
        if not user:
            raise NotFoundException("User", str(user_id))

        update_data = user_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(user, field, value)

        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def authenticate(self, email: str, password: str) -> Optional[User]:
        user = await self.get_by_email(email)
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        user.last_login = datetime.now(timezone.utc)
        await self.db.commit()
        return user

    async def change_password(self, user_id: UUID, current_password: str, new_password: str) -> bool:
        user = await self.get_by_id(user_id)
        if not user:
            raise NotFoundException("User", str(user_id))
        if not verify_password(current_password, user.hashed_password):
            return False
        user.hashed_password = get_password_hash(new_password)
        await self.db.commit()
        return True

    async def request_password_reset(self, email: str) -> Optional[str]:
        user = await self.get_by_email(email)
        if not user:
            return None
        token = create_password_reset_token(email)
        from datetime import timedelta
        user.password_reset_token = token
        user.password_reset_expires = datetime.now(timezone.utc) + timedelta(hours=24)
        await self.db.commit()
        return token

    async def reset_password(self, token: str, new_password: str) -> bool:
        from app.core.security import verify_token
        email = verify_token(token, token_type="password_reset")
        if not email:
            return False
        user = await self.get_by_email(email)
        if not user:
            return False
        if user.password_reset_token != token:
            return False
        user.hashed_password = get_password_hash(new_password)
        user.password_reset_token = None
        user.password_reset_expires = None
        await self.db.commit()
        return True

    async def delete(self, user_id: UUID) -> bool:
        user = await self.get_by_id(user_id)
        if not user:
            raise NotFoundException("User", str(user_id))
        await self.db.delete(user)
        await self.db.commit()
        return True

    async def get_stats(self) -> dict:
        total = await self.db.execute(select(func.count(User.id)))
        recruiters = await self.db.execute(select(func.count(User.id)).where(User.role == UserRole.RECRUITER))
        applicants = await self.db.execute(select(func.count(User.id)).where(User.role == UserRole.APPLICANT))
        admins = await self.db.execute(select(func.count(User.id)).where(User.role == UserRole.ADMIN))
        active = await self.db.execute(select(func.count(User.id)).where(User.is_active.is_(True)))
        return {
            "total": total.scalar(),
            "recruiters": recruiters.scalar(),
            "applicants": applicants.scalar(),
            "admins": admins.scalar(),
            "active": active.scalar(),
        }
