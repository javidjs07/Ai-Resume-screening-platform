from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import (
    get_current_recruiter_or_admin,
    get_current_user,
    get_db,
)
from app.models.user import User
from app.services.job_service import JobService

router = APIRouter()


@router.get("/recruiter")
async def recruiter_dashboard(
    current_user: User = Depends(get_current_recruiter_or_admin),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    return await service.get_recruiter_dashboard()


@router.get("/applicant")
async def applicant_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    return await service.get_applicant_dashboard(current_user.id)


@router.get("/admin/overview")
async def admin_overview(
    current_user: User = Depends(get_current_recruiter_or_admin),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    recruiter_data = await service.get_recruiter_dashboard()

    from app.services.resume_service import ResumeService
    from app.services.user_service import UserService
    resume_service = ResumeService(db)
    user_service = UserService(db)

    resume_stats = await resume_service.get_resume_stats()
    user_stats = await user_service.get_stats()

    return {
        **recruiter_data,
        "resume_stats": resume_stats,
        "user_stats": user_stats,
    }
