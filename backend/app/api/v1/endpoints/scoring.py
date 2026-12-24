from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import (
    get_current_recruiter_or_admin,
    get_current_user,
    get_db,
)
from app.core.exceptions import ForbiddenException
from app.models.user import User, UserRole
from app.schemas.job import BulkScoreRequest, CandidateScoreResponse, ScoreRequest
from app.services.job_service import JobService

router = APIRouter()


@router.post("/score", response_model=CandidateScoreResponse)
async def score_resume(
    request: ScoreRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    if current_user.role == UserRole.APPLICANT:
        from app.services.resume_service import ResumeService
        resume_service = ResumeService(db)
        resume = await resume_service.get_by_id(request.resume_id, load_relations=False)
        if not resume or resume.user_id != current_user.id:
            raise ForbiddenException("You can only score your own resumes")

    score = await service.score_candidate(request.resume_id, request.job_id)
    return score


@router.post("/score/bulk")
async def score_bulk_resumes(
    request: BulkScoreRequest,
    current_user: User = Depends(get_current_recruiter_or_admin),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    results = []
    errors = []

    for resume_id in request.resume_ids:
        try:
            score = await service.score_candidate(resume_id, request.job_id)
            results.append(CandidateScoreResponse.model_validate(score))
        except Exception as e:
            errors.append({"resume_id": str(resume_id), "error": str(e)})

    return {
        "success_count": len(results),
        "error_count": len(errors),
        "scores": results,
        "errors": errors,
    }


@router.get("/score/{resume_id}/{job_id}", response_model=CandidateScoreResponse)
async def get_score(
    resume_id: UUID,
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import and_, select

    from app.models.job import CandidateScore

    result = await db.execute(
        select(CandidateScore).where(
            and_(CandidateScore.resume_id == resume_id, CandidateScore.job_id == job_id)
        )
    )
    score = result.scalar_one_or_none()

    if not score:
        service = JobService(db)
        score = await service.score_candidate(resume_id, job_id)

    return score


@router.get("/rank/{job_id}")
async def rank_candidates(
    job_id: UUID,
    current_user: User = Depends(get_current_recruiter_or_admin),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    return await service.rank_candidates_for_job(job_id)


@router.post("/feedback/{resume_id}/{job_id}")
async def generate_feedback(
    resume_id: UUID,
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = JobService(db)
    is_recruiter = current_user.role in [UserRole.ADMIN, UserRole.RECRUITER]

    if current_user.role == UserRole.APPLICANT:
        from app.services.resume_service import ResumeService
        resume_service = ResumeService(db)
        resume = await resume_service.get_by_id(resume_id, load_relations=False)
        if not resume or resume.user_id != current_user.id:
            raise ForbiddenException("Access denied")

    report = await service.generate_feedback(
        resume_id=resume_id,
        job_id=job_id,
        is_recruiter=is_recruiter,
    )
    return report
