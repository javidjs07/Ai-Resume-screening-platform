from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

import structlog
from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ConflictException, NotFoundException
from app.models.job import (
    Application,
    ApplicationStatus,
    CandidateScore,
    FeedbackReport,
    JobDescription,
    JobStatus,
)
from app.models.resume import Resume, ResumeSkill
from app.models.user import User
from app.schemas.job import (
    ApplicationCreate,
    ApplicationUpdate,
    JobDescriptionCreate,
    JobDescriptionUpdate,
    RankedCandidate,
)
from app.services.ats_scoring_service import ats_engine
from app.services.feedback_service import ai_feedback_service
from app.services.job_analyzer_service import job_analyzer

logger = structlog.get_logger()


class JobService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, job_id: UUID) -> Optional[JobDescription]:
        result = await self.db.execute(select(JobDescription).where(JobDescription.id == job_id))
        return result.scalar_one_or_none()

    async def get_all(self, offset: int = 0, limit: int = 20, status: Optional[JobStatus] = None, created_by_id: Optional[UUID] = None) -> Tuple[List[JobDescription], int]:
        query = select(JobDescription)
        count_query = select(func.count(JobDescription.id))
        if status:
            query = query.where(JobDescription.status == status)
            count_query = count_query.where(JobDescription.status == status)
        if created_by_id:
            query = query.where(JobDescription.created_by_id == created_by_id)
            count_query = count_query.where(JobDescription.created_by_id == created_by_id)
        query = query.order_by(JobDescription.created_at.desc()).offset(offset).limit(limit)
        result = await self.db.execute(query)
        count = await self.db.execute(count_query)
        return result.scalars().all(), count.scalar()

    async def create(self, job_data: JobDescriptionCreate, created_by_id: UUID) -> JobDescription:
        analyzed = job_analyzer.analyze_job_description(
            job_data.title,
            job_data.description,
            job_data.requirements,
        )

        job = JobDescription(
            created_by_id=created_by_id,
            title=job_data.title,
            company=job_data.company,
            department=job_data.department,
            location=job_data.location,
            job_type=job_data.job_type,
            experience_level=job_data.experience_level or analyzed.get("experience_level_suggested"),
            salary_min=job_data.salary_min,
            salary_max=job_data.salary_max,
            salary_currency=job_data.salary_currency,
            description=job_data.description,
            requirements=job_data.requirements,
            benefits=job_data.benefits,
            deadline=job_data.deadline,
            is_remote=job_data.is_remote,
            required_skills=analyzed.get("required_skills", []),
            preferred_skills=analyzed.get("preferred_skills", []),
            required_experience_years=analyzed.get("required_experience_years"),
            required_education_level=analyzed.get("required_education_level"),
            keywords=analyzed.get("keywords", []),
            parsed_data=analyzed,
        )
        self.db.add(job)
        await self.db.commit()
        await self.db.refresh(job)
        return job

    async def update(self, job_id: UUID, job_data: JobDescriptionUpdate, user_id: Optional[UUID] = None) -> JobDescription:
        job = await self.get_by_id(job_id)
        if not job:
            raise NotFoundException("Job", str(job_id))

        update_data = job_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(job, field, value)

        if "description" in update_data or "requirements" in update_data:
            analyzed = job_analyzer.analyze_job_description(
                job.title, job.description, job.requirements
            )
            job.required_skills = analyzed.get("required_skills", [])
            job.preferred_skills = analyzed.get("preferred_skills", [])
            job.required_experience_years = analyzed.get("required_experience_years") or job.required_experience_years
            job.required_education_level = analyzed.get("required_education_level") or job.required_education_level
            job.keywords = analyzed.get("keywords", [])
            job.parsed_data = analyzed

        await self.db.commit()
        await self.db.refresh(job)
        return job

    async def delete(self, job_id: UUID) -> bool:
        job = await self.get_by_id(job_id)
        if not job:
            raise NotFoundException("Job", str(job_id))
        await self.db.delete(job)
        await self.db.commit()
        return True

    async def score_candidate(self, resume_id: UUID, job_id: UUID) -> CandidateScore:
        resume_result = await self.db.execute(
            select(Resume).options(
                selectinload(Resume.skills),
                selectinload(Resume.experiences),
                selectinload(Resume.educations),
                selectinload(Resume.certifications),
                selectinload(Resume.projects),
            ).where(Resume.id == resume_id)
        )
        resume = resume_result.scalar_one_or_none()
        if not resume:
            raise NotFoundException("Resume", str(resume_id))

        job = await self.get_by_id(job_id)
        if not job:
            raise NotFoundException("Job", str(job_id))

        resume_data = {
            "skills": [{"name": s.name, "category": s.category} for s in resume.skills],
            "experiences": [{"duration_months": e.duration_months, "description": e.description} for e in resume.experiences],
            "educations": [{"degree": e.degree, "institution": e.institution} for e in resume.educations],
            "certifications": [{"name": c.name} for c in resume.certifications],
            "total_experience_years": resume.total_experience_years,
            "raw_text": resume.raw_text or "",
        }

        job_data = {
            "required_skills": job.required_skills or [],
            "preferred_skills": job.preferred_skills or [],
            "required_experience_years": job.required_experience_years,
            "required_education_level": job.required_education_level,
            "experience_level": job.experience_level,
            "keywords": job.keywords or [],
            "description": job.description,
            "requirements": job.requirements or "",
        }

        score_result = ats_engine.calculate_ats_score(resume_data, job_data)

        existing = await self.db.execute(
            select(CandidateScore).where(
                and_(CandidateScore.resume_id == resume_id, CandidateScore.job_id == job_id)
            )
        )
        score = existing.scalar_one_or_none()

        if score:
            score.ats_score = score_result["ats_score"]
            score.skill_match_score = score_result["skill_match_score"]
            score.experience_match_score = score_result["experience_match_score"]
            score.education_match_score = score_result["education_match_score"]
            score.keyword_match_score = score_result["keyword_match_score"]
            score.semantic_similarity_score = score_result["semantic_similarity_score"]
            score.matched_skills = score_result["matched_skills"]
            score.missing_skills = score_result["missing_skills"]
            score.matched_keywords = score_result["matched_keywords"]
            score.missing_keywords = score_result["missing_keywords"]
            score.improvement_suggestions = score_result["improvement_suggestions"]
        else:
            score = CandidateScore(
                resume_id=resume_id,
                job_id=job_id,
                ats_score=score_result["ats_score"],
                skill_match_score=score_result["skill_match_score"],
                experience_match_score=score_result["experience_match_score"],
                education_match_score=score_result["education_match_score"],
                keyword_match_score=score_result["keyword_match_score"],
                semantic_similarity_score=score_result["semantic_similarity_score"],
                matched_skills=score_result["matched_skills"],
                missing_skills=score_result["missing_skills"],
                matched_keywords=score_result["matched_keywords"],
                missing_keywords=score_result["missing_keywords"],
                improvement_suggestions=score_result["improvement_suggestions"],
            )
            self.db.add(score)

        await self.db.commit()
        await self.db.refresh(score)
        return score

    async def rank_candidates_for_job(self, job_id: UUID) -> List[RankedCandidate]:
        job = await self.get_by_id(job_id)
        if not job:
            raise NotFoundException("Job", str(job_id))

        scores_result = await self.db.execute(
            select(CandidateScore, Resume, User).join(
                Resume, CandidateScore.resume_id == Resume.id
            ).join(
                User, Resume.user_id == User.id
            ).where(CandidateScore.job_id == job_id)
            .order_by(desc(CandidateScore.ats_score))
        )
        rows = scores_result.all()

        apps_result = await self.db.execute(
            select(Application).where(Application.job_id == job_id)
        )
        apps = {str(a.resume_id): a for a in apps_result.scalars().all()}

        candidates = []
        for rank, (score, resume, user) in enumerate(rows, start=1):
            score.rank = rank
            app = apps.get(str(resume.id))
            candidates.append(RankedCandidate(
                rank=rank,
                resume_id=resume.id,
                candidate_name=resume.full_name or user.full_name,
                candidate_email=resume.email or user.email,
                ats_score=score.ats_score,
                skill_match_score=score.skill_match_score,
                experience_match_score=score.experience_match_score,
                education_match_score=score.education_match_score,
                keyword_match_score=score.keyword_match_score,
                matched_skills=score.matched_skills,
                missing_skills=score.missing_skills,
                application_status=app.status if app else None,
            ))

        await self.db.commit()
        return candidates

    async def generate_feedback(self, resume_id: UUID, job_id: UUID, application_id: Optional[UUID] = None, is_recruiter: bool = False) -> FeedbackReport:
        score_result = await self.db.execute(
            select(CandidateScore).where(
                and_(CandidateScore.resume_id == resume_id, CandidateScore.job_id == job_id)
            )
        )
        score = score_result.scalar_one_or_none()
        if not score:
            score = await self.score_candidate(resume_id, job_id)

        resume_result = await self.db.execute(
            select(Resume).options(
                selectinload(Resume.skills),
                selectinload(Resume.experiences),
                selectinload(Resume.educations),
                selectinload(Resume.certifications),
            ).where(Resume.id == resume_id)
        )
        resume = resume_result.scalar_one_or_none()
        job = await self.get_by_id(job_id)

        score_data = {
            "ats_score": score.ats_score,
            "skill_match_score": score.skill_match_score,
            "experience_match_score": score.experience_match_score,
            "education_match_score": score.education_match_score,
            "keyword_match_score": score.keyword_match_score,
            "matched_skills": score.matched_skills or [],
            "missing_skills": score.missing_skills or [],
            "missing_keywords": score.missing_keywords or [],
        }

        resume_data = {
            "full_name": resume.full_name,
            "total_experience_years": resume.total_experience_years,
            "skills": [{"name": s.name} for s in resume.skills],
            "experiences": [{"description": e.description} for e in resume.experiences],
            "educations": [{"degree": e.degree, "institution": e.institution} for e in resume.educations],
            "certifications": [{"name": c.name} for c in resume.certifications],
            "linkedin_url": resume.linkedin_url,
            "github_url": resume.github_url,
            "summary": resume.summary,
        }

        job_data = {
            "title": job.title,
            "required_skills": job.required_skills or [],
            "required_experience_years": job.required_experience_years,
            "required_education_level": job.required_education_level,
        }

        if is_recruiter:
            feedback_data = ai_feedback_service.generate_recruiter_insights(score_data, resume_data, job_data)
        else:
            feedback_data = ai_feedback_service.generate_applicant_feedback(score_data, resume_data, job_data)

        if not application_id:
            app_result = await self.db.execute(
                select(Application).where(
                    and_(Application.resume_id == resume_id, Application.job_id == job_id)
                )
            )
            app = app_result.scalar_one_or_none()
            if app:
                application_id = app.id

        if not application_id:
            # Create a temporary application record for feedback generation
            temp_app = Application(
                applicant_id=(await self.db.execute(
                    select(Resume.user_id).where(Resume.id == resume_id)
                )).scalar(),
                job_id=job_id,
                resume_id=resume_id,
                status=ApplicationStatus.SCREENING,
            )
            self.db.add(temp_app)
            await self.db.flush()
            application_id = temp_app.id

        report = FeedbackReport(
            application_id=application_id,
            resume_id=resume_id,
            job_id=job_id,
            strengths=feedback_data.get("strengths", []),
            weaknesses=feedback_data.get("weaknesses", []),
            recommendations=feedback_data.get("recommendations", []),
            overall_summary=feedback_data.get("overall_summary"),
            is_recruiter_report=is_recruiter,
        )
        self.db.add(report)
        await self.db.commit()
        await self.db.refresh(report)
        return report

    async def create_application(self, applicant_id: UUID, app_data: ApplicationCreate) -> Application:
        existing = await self.db.execute(
            select(Application).where(
                and_(
                    Application.applicant_id == applicant_id,
                    Application.job_id == app_data.job_id,
                )
            )
        )
        if existing.scalar_one_or_none():
            raise ConflictException("You have already applied to this job")

        job = await self.get_by_id(app_data.job_id)
        if not job or job.status != JobStatus.ACTIVE:
            raise NotFoundException("Active job", str(app_data.job_id))

        application = Application(
            applicant_id=applicant_id,
            job_id=app_data.job_id,
            resume_id=app_data.resume_id,
            cover_letter=app_data.cover_letter,
            status=ApplicationStatus.APPLIED,
        )
        self.db.add(application)
        await self.db.commit()
        await self.db.refresh(application)

        try:
            score = await self.score_candidate(app_data.resume_id, app_data.job_id)
            application.score_id = score.id
            await self.db.commit()
        except Exception as e:
            logger.warning("Auto-scoring failed on application", error=str(e))
            await self.db.rollback()

        # reload server-set fields (updated_at) before the response is built
        await self.db.refresh(application)
        return application

    async def update_application(self, application_id: UUID, update_data: ApplicationUpdate, updated_by_id: UUID) -> Application:
        result = await self.db.execute(select(Application).where(Application.id == application_id))
        app = result.scalar_one_or_none()
        if not app:
            raise NotFoundException("Application", str(application_id))

        for field, value in update_data.model_dump(exclude_unset=True).items():
            setattr(app, field, value)

        await self.db.commit()
        await self.db.refresh(app)
        return app

    async def get_applications_for_job(self, job_id: UUID, offset: int = 0, limit: int = 20, status: Optional[ApplicationStatus] = None) -> Tuple[List[Application], int]:
        query = select(Application).where(Application.job_id == job_id)
        count_query = select(func.count(Application.id)).where(Application.job_id == job_id)
        if status:
            query = query.where(Application.status == status)
            count_query = count_query.where(Application.status == status)
        query = query.order_by(Application.applied_at.desc()).offset(offset).limit(limit)
        result = await self.db.execute(query)
        count = await self.db.execute(count_query)
        return result.scalars().all(), count.scalar()

    async def get_user_applications(self, user_id: UUID, offset: int = 0, limit: int = 20) -> Tuple[List[Application], int]:
        query = select(Application).where(Application.applicant_id == user_id).order_by(Application.applied_at.desc())
        count_query = select(func.count(Application.id)).where(Application.applicant_id == user_id)
        result = await self.db.execute(query.offset(offset).limit(limit))
        count = await self.db.execute(count_query)
        return result.scalars().all(), count.scalar()

    async def get_recruiter_dashboard(self) -> Dict[str, Any]:
        total_applicants = (await self.db.execute(select(func.count(Application.id)))).scalar()
        total_jobs = (await self.db.execute(select(func.count(JobDescription.id)).where(JobDescription.status == JobStatus.ACTIVE))).scalar()
        total_resumes = (await self.db.execute(select(func.count(Resume.id)))).scalar()

        status_counts = {}
        for status in ApplicationStatus:
            count = (await self.db.execute(
                select(func.count(Application.id)).where(Application.status == status)
            )).scalar()
            status_counts[status.value] = count

        avg_score = (await self.db.execute(
            select(func.avg(CandidateScore.ats_score))
        )).scalar() or 0.0

        skills_result = await self.db.execute(
            select(ResumeSkill.name, func.count(ResumeSkill.name).label("count"))
            .group_by(ResumeSkill.name)
            .order_by(desc("count"))
            .limit(10)
        )
        top_skills = [{"skill": row[0], "count": row[1]} for row in skills_result.all()]

        recent_apps_result = await self.db.execute(
            select(Application, User, JobDescription)
            .join(User, Application.applicant_id == User.id)
            .join(JobDescription, Application.job_id == JobDescription.id)
            .order_by(desc(Application.applied_at))
            .limit(10)
        )
        recent_apps = []
        for app, user, job in recent_apps_result.all():
            recent_apps.append({
                "id": str(app.id),
                "candidate": user.full_name,
                "job": job.title,
                "status": app.status.value,
                "applied_at": app.applied_at.isoformat(),
            })

        score_ranges = {"0-25": 0, "26-50": 0, "51-75": 0, "76-100": 0}
        scores_result = await self.db.execute(select(CandidateScore.ats_score))
        for (score,) in scores_result.all():
            if score <= 25:
                score_ranges["0-25"] += 1
            elif score <= 50:
                score_ranges["26-50"] += 1
            elif score <= 75:
                score_ranges["51-75"] += 1
            else:
                score_ranges["76-100"] += 1

        return {
            "total_applicants": total_applicants,
            "total_jobs": total_jobs,
            "total_resumes": total_resumes,
            "shortlisted": status_counts.get(ApplicationStatus.SHORTLISTED.value, 0),
            "rejected": status_counts.get(ApplicationStatus.REJECTED.value, 0),
            "hired": status_counts.get(ApplicationStatus.HIRED.value, 0),
            "average_ats_score": round(avg_score, 1),
            "top_skills": top_skills,
            "hiring_funnel": status_counts,
            "ats_score_distribution": score_ranges,
            "recent_applications": recent_apps,
        }

    async def get_applicant_dashboard(self, user_id: UUID) -> Dict[str, Any]:
        resume_count = (await self.db.execute(
            select(func.count(Resume.id)).where(Resume.user_id == user_id)
        )).scalar()

        app_count = (await self.db.execute(
            select(func.count(Application.id)).where(Application.applicant_id == user_id)
        )).scalar()

        status_counts = {}
        apps_result = await self.db.execute(
            select(Application).where(Application.applicant_id == user_id)
        )
        for app in apps_result.scalars().all():
            status_counts[app.status.value] = status_counts.get(app.status.value, 0) + 1

        user_resumes = await self.db.execute(
            select(Resume.id).where(Resume.user_id == user_id)
        )
        resume_ids = [row[0] for row in user_resumes.all()]

        avg_score = 0.0
        latest_score = None
        recent_scores = []
        if resume_ids:
            scores_result = await self.db.execute(
                select(CandidateScore, JobDescription)
                .join(JobDescription, CandidateScore.job_id == JobDescription.id)
                .where(CandidateScore.resume_id.in_(resume_ids))
                .order_by(desc(CandidateScore.created_at))
                .limit(5)
            )
            scores = scores_result.all()
            if scores:
                avg_score = sum(s.ats_score for s, _ in scores) / len(scores)
                latest_score = scores[0][0].ats_score
                recent_scores = [{
                    "job_title": j.title,
                    "ats_score": s.ats_score,
                    "skill_match": s.skill_match_score,
                    "created_at": s.created_at.isoformat(),
                } for s, j in scores]

        suggestions = []
        if resume_ids:
            improvement_result = await self.db.execute(
                select(CandidateScore.improvement_suggestions)
                .where(CandidateScore.resume_id.in_(resume_ids))
                .order_by(desc(CandidateScore.created_at))
                .limit(3)
            )
            for (imp_list,) in improvement_result.all():
                if imp_list:
                    suggestions.extend(imp_list)
        suggestions = list(set(suggestions))[:5]

        return {
            "resume_count": resume_count,
            "application_count": app_count,
            "latest_ats_score": latest_score,
            "average_ats_score": round(avg_score, 1),
            "applications_by_status": status_counts,
            "recent_scores": recent_scores,
            "improvement_suggestions": suggestions,
            "skill_gap_analysis": [],
        }
