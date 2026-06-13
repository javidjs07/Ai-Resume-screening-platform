from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import Pagination, get_current_recruiter_or_admin, get_current_user, get_db
from app.core.exceptions import ForbiddenException
from app.models.job import ApplicationStatus, JobStatus
from app.models.user import User, UserRole
from app.schemas.job import (
    ApplicationCreate, ApplicationResponse, ApplicationUpdate,
    JobDescriptionCreate, JobDescriptionResponse, JobListResponse, JobDescriptionUpdate,
)
from app.schemas.user import PaginatedResponse
from app.services.job_service import JobService

router = APIRouter()


@router.post("/", response_model=JobDescriptionResponse, status_code=201)
async def create_job(
    job_data: JobDescriptionCreate,
    current_user: User = Depends(get_current_recruiter_or_admin),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    return await service.create(job_data, current_user.id)


@router.get("/", response_model=PaginatedResponse)
async def list_jobs(
    pagination: Pagination = Depends(),
    status: Optional[JobStatus] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    created_by = None
    if current_user.role == UserRole.RECRUITER:
        created_by = current_user.id
    jobs, total = await service.get_all(
        offset=pagination.offset, limit=pagination.page_size, status=status, created_by_id=created_by
    )
    return PaginatedResponse(
        items=[JobListResponse.model_validate(j) for j in jobs],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size,
    )


@router.get("/{job_id}", response_model=JobDescriptionResponse)
async def get_job(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    job = await service.get_by_id(job_id)
    if not job:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Job", str(job_id))
    return job


@router.put("/{job_id}", response_model=JobDescriptionResponse)
async def update_job(
    job_id: UUID,
    job_data: JobDescriptionUpdate,
    current_user: User = Depends(get_current_recruiter_or_admin),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    return await service.update(job_id, job_data, current_user.id)


@router.delete("/{job_id}")
async def delete_job(
    job_id: UUID,
    current_user: User = Depends(get_current_recruiter_or_admin),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    await service.delete(job_id)
    return {"message": "Job deleted successfully"}


@router.get("/{job_id}/applications", response_model=PaginatedResponse)
async def list_job_applications(
    job_id: UUID,
    pagination: Pagination = Depends(),
    status: Optional[ApplicationStatus] = Query(default=None),
    current_user: User = Depends(get_current_recruiter_or_admin),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    apps, total = await service.get_applications_for_job(
        job_id=job_id, offset=pagination.offset, limit=pagination.page_size, status=status
    )
    return PaginatedResponse(
        items=[ApplicationResponse.model_validate(a) for a in apps],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size,
    )


@router.get("/{job_id}/rankings")
async def get_job_rankings(
    job_id: UUID,
    current_user: User = Depends(get_current_recruiter_or_admin),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    return await service.rank_candidates_for_job(job_id)


@router.post("/applications", response_model=ApplicationResponse, status_code=201)
async def apply_to_job(
    app_data: ApplicationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    return await service.create_application(current_user.id, app_data)


@router.get("/applications/my", response_model=PaginatedResponse)
async def list_my_applications(
    pagination: Pagination = Depends(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    apps, total = await service.get_user_applications(
        user_id=current_user.id, offset=pagination.offset, limit=pagination.page_size
    )
    return PaginatedResponse(
        items=[ApplicationResponse.model_validate(a) for a in apps],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size,
    )


@router.put("/applications/{application_id}", response_model=ApplicationResponse)
async def update_application(
    application_id: UUID,
    update_data: ApplicationUpdate,
    current_user: User = Depends(get_current_recruiter_or_admin),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    return await service.update_application(application_id, update_data, current_user.id)
