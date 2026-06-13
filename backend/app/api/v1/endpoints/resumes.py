from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import Pagination, get_current_recruiter_or_admin, get_current_user, get_db
from app.core.exceptions import ForbiddenException, ValidationException
from app.models.resume import ResumeStatus
from app.models.user import User, UserRole
from app.schemas.resume import ResumeListResponse, ResumeResponse
from app.schemas.user import PaginatedResponse
from app.services.resume_service import ResumeService

router = APIRouter()


async def parse_resume_background(resume_id: UUID, db_session):
    from app.db.session import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        service = ResumeService(db)
        try:
            await service.parse_resume(resume_id)
        except Exception as e:
            import structlog
            logger = structlog.get_logger()
            logger.error("Background resume parsing failed", resume_id=str(resume_id), error=str(e))


@router.post("/upload", response_model=ResumeResponse, status_code=201)
async def upload_resume(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    allowed_types = {"application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "application/msword"}
    allowed_extensions = {"pdf", "docx", "doc"}

    filename = file.filename or "resume"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext not in allowed_extensions:
        raise ValidationException(f"File type '{ext}' not supported. Upload PDF or DOCX files.")

    file_content = await file.read()
    file_size = len(file_content)

    service = ResumeService(db)
    resume = await service.create_resume(
        user_id=current_user.id,
        file_content=file_content,
        filename=filename,
        file_type=ext,
        file_size=file_size,
    )

    background_tasks.add_task(parse_resume_background, resume.id, None)

    resume = await service.get_by_id(resume.id)
    return resume


@router.post("/upload/batch", response_model=List[ResumeResponse], status_code=201)
async def upload_batch_resumes(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_recruiter_or_admin),
    db: AsyncSession = Depends(get_db),
):
    if len(files) > 20:
        raise ValidationException("Maximum 20 files per batch upload")

    service = ResumeService(db)
    results = []

    for file in files:
        try:
            filename = file.filename or "resume"
            ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
            if ext not in {"pdf", "docx", "doc"}:
                continue

            file_content = await file.read()
            resume = await service.create_resume(
                user_id=current_user.id,
                file_content=file_content,
                filename=filename,
                file_type=ext,
                file_size=len(file_content),
            )
            background_tasks.add_task(parse_resume_background, resume.id, None)
            resume = await service.get_by_id(resume.id)
            results.append(resume)
        except Exception:
            continue

    return results


@router.get("/", response_model=PaginatedResponse)
async def list_resumes(
    pagination: Pagination = Depends(),
    status: Optional[ResumeStatus] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = ResumeService(db)

    if current_user.role in [UserRole.ADMIN, UserRole.RECRUITER]:
        resumes, total = await service.get_all_resumes(
            offset=pagination.offset, limit=pagination.page_size, status=status
        )
    else:
        resumes, total = await service.get_user_resumes(
            user_id=current_user.id, offset=pagination.offset, limit=pagination.page_size
        )

    return PaginatedResponse(
        items=[ResumeListResponse.model_validate(r) for r in resumes],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size,
    )


@router.get("/my", response_model=PaginatedResponse)
async def list_my_resumes(
    pagination: Pagination = Depends(),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = ResumeService(db)
    resumes, total = await service.get_user_resumes(
        user_id=current_user.id, offset=pagination.offset, limit=pagination.page_size
    )
    return PaginatedResponse(
        items=[ResumeListResponse.model_validate(r) for r in resumes],
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
        total_pages=(total + pagination.page_size - 1) // pagination.page_size,
    )


@router.get("/{resume_id}", response_model=ResumeResponse)
async def get_resume(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = ResumeService(db)
    resume = await service.get_by_id(resume_id)
    if not resume:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Resume", str(resume_id))

    if current_user.role == UserRole.APPLICANT and resume.user_id != current_user.id:
        raise ForbiddenException("You do not have access to this resume")

    return resume


@router.post("/{resume_id}/parse", response_model=ResumeResponse)
async def trigger_parse_resume(
    resume_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = ResumeService(db)
    resume = await service.get_by_id(resume_id, load_relations=False)
    if not resume:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Resume", str(resume_id))

    if current_user.role == UserRole.APPLICANT and resume.user_id != current_user.id:
        raise ForbiddenException("Access denied")

    background_tasks.add_task(parse_resume_background, resume_id, None)
    return await service.get_by_id(resume_id)


@router.delete("/{resume_id}")
async def delete_resume(
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = ResumeService(db)
    resume = await service.get_by_id(resume_id, load_relations=False)
    if not resume:
        from app.core.exceptions import NotFoundException
        raise NotFoundException("Resume", str(resume_id))

    if current_user.role == UserRole.APPLICANT and resume.user_id != current_user.id:
        raise ForbiddenException("You can only delete your own resumes")

    user_id = current_user.id if current_user.role == UserRole.APPLICANT else None
    await service.delete_resume(resume_id, user_id=user_id)
    return {"message": "Resume deleted successfully"}


@router.get("/stats/overview")
async def resume_stats(
    current_user: User = Depends(get_current_recruiter_or_admin),
    db: AsyncSession = Depends(get_db),
):
    service = ResumeService(db)
    return await service.get_resume_stats()
