import asyncio
from typing import AsyncGenerator, Generator
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.security import create_access_token, get_password_hash
from app.db.base import Base
from app.main import app
from app.core.dependencies import get_db
from app.models.user import User, UserRole
from app.models.job import JobDescription, JobStatus


TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestSessionLocal = async_sessionmaker(test_engine, expire_on_commit=False, class_=AsyncSession)


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with TestSessionLocal() as session:
        yield session
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession) -> User:
    user = User(
        email="testuser@example.com",
        hashed_password=get_password_hash("TestPass@123"),
        full_name="Test User",
        role=UserRole.APPLICANT,
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_recruiter(db_session: AsyncSession) -> User:
    user = User(
        email="recruiter@example.com",
        hashed_password=get_password_hash("TestPass@123"),
        full_name="Test Recruiter",
        role=UserRole.RECRUITER,
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_admin(db_session: AsyncSession) -> User:
    user = User(
        email="admin@example.com",
        hashed_password=get_password_hash("TestPass@123"),
        full_name="Test Admin",
        role=UserRole.ADMIN,
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest.fixture
def user_token(test_user: User) -> str:
    return create_access_token(str(test_user.id))


@pytest.fixture
def recruiter_token(test_recruiter: User) -> str:
    return create_access_token(str(test_recruiter.id))


@pytest.fixture
def admin_token(test_admin: User) -> str:
    return create_access_token(str(test_admin.id))


@pytest.fixture
def auth_headers(user_token: str) -> dict:
    return {"Authorization": f"Bearer {user_token}"}


@pytest.fixture
def recruiter_headers(recruiter_token: str) -> dict:
    return {"Authorization": f"Bearer {recruiter_token}"}


@pytest.fixture
def admin_headers(admin_token: str) -> dict:
    return {"Authorization": f"Bearer {admin_token}"}


@pytest_asyncio.fixture
async def test_job(db_session: AsyncSession, test_recruiter: User) -> JobDescription:
    job = JobDescription(
        created_by_id=test_recruiter.id,
        title="Senior Python Developer",
        company="Test Corp",
        description="We are looking for a senior Python developer with 5+ years of experience.",
        requirements="Python, FastAPI, PostgreSQL, Docker",
        status=JobStatus.ACTIVE,
        required_skills=["Python", "FastAPI", "PostgreSQL"],
        keywords=["python", "fastapi", "postgresql", "docker"],
        required_experience_years=5.0,
    )
    db_session.add(job)
    await db_session.commit()
    await db_session.refresh(job)
    return job
