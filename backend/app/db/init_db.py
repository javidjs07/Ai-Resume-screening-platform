import asyncio

import structlog

from app.core.config import settings
from app.db.base import Base
from app.db.session import engine

logger = structlog.get_logger()


async def init_db():
    logger.info("Creating database tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created")

    from app.db.session import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        from app.services.user_service import UserService
        user_service = UserService(db)
        try:
            admin = await user_service.create_superuser(
                email=settings.FIRST_SUPERUSER_EMAIL,
                password=settings.FIRST_SUPERUSER_PASSWORD,
                full_name=settings.FIRST_SUPERUSER_NAME,
            )
            logger.info("Superuser ready", email=admin.email)
        except Exception as e:
            logger.warning("Superuser creation skipped (may already exist)", error=str(e))


if __name__ == "__main__":
    import app.models  # noqa - ensure all models are imported
    asyncio.run(init_db())
