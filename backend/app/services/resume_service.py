import os
import uuid
from pathlib import Path
from typing import List, Optional, Tuple
from uuid import UUID

import structlog
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.exceptions import (
    ConflictException,
    NotFoundException,
    StorageException,
    ValidationException,
)
from app.models.resume import (
    Certification,
    Education,
    Experience,
    Project,
    Resume,
    ResumeSkill,
    ResumeStatus,
)
from app.services.parser_service import resume_parser

logger = structlog.get_logger()


class ResumeService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, resume_id: UUID, load_relations: bool = True) -> Optional[Resume]:
        query = select(Resume).where(Resume.id == resume_id)
        if load_relations:
            query = query.options(
                selectinload(Resume.skills),
                selectinload(Resume.experiences),
                selectinload(Resume.educations),
                selectinload(Resume.certifications),
                selectinload(Resume.projects),
            )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_user_resumes(self, user_id: UUID, offset: int = 0, limit: int = 20) -> Tuple[List[Resume], int]:
        query = select(Resume).where(Resume.user_id == user_id).order_by(Resume.created_at.desc())
        count_query = select(func.count(Resume.id)).where(Resume.user_id == user_id)
        result = await self.db.execute(query.offset(offset).limit(limit))
        count = await self.db.execute(count_query)
        return result.scalars().all(), count.scalar()

    async def get_all_resumes(self, offset: int = 0, limit: int = 20, status: Optional[ResumeStatus] = None) -> Tuple[List[Resume], int]:
        query = select(Resume)
        count_query = select(func.count(Resume.id))
        if status:
            query = query.where(Resume.status == status)
            count_query = count_query.where(Resume.status == status)
        query = query.order_by(Resume.created_at.desc()).offset(offset).limit(limit)
        result = await self.db.execute(query)
        count = await self.db.execute(count_query)
        return result.scalars().all(), count.scalar()

    async def save_file(self, file_content: bytes, filename: str, file_type: str) -> str:
        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)

        unique_filename = f"{uuid.uuid4()}_{filename}"
        file_path = upload_dir / unique_filename

        try:
            with open(file_path, "wb") as f:
                f.write(file_content)
            return str(file_path)
        except Exception as e:
            logger.error("Failed to save file", error=str(e))
            raise StorageException(f"Failed to save file: {str(e)}")

    async def create_resume(
        self,
        user_id: UUID,
        file_content: bytes,
        filename: str,
        file_type: str,
        file_size: int,
    ) -> Resume:
        if file_size > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
            raise ValidationException(f"File size exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB}MB")

        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in settings.ALLOWED_EXTENSIONS:
            raise ValidationException(f"File type '{ext}' not allowed. Allowed: {', '.join(settings.ALLOWED_EXTENSIONS)}")

        file_hash = resume_parser.compute_file_hash(file_content)
        existing = await self.db.execute(
            select(Resume).where(and_(Resume.user_id == user_id, Resume.file_hash == file_hash))
        )
        if existing.scalar_one_or_none():
            raise ConflictException("This resume has already been uploaded")

        file_path = await self.save_file(file_content, filename, file_type)

        resume = Resume(
            user_id=user_id,
            file_name=filename,
            file_path=file_path,
            file_size=file_size,
            file_type=file_type,
            file_hash=file_hash,
            status=ResumeStatus.UPLOADED,
        )
        self.db.add(resume)
        await self.db.commit()
        await self.db.refresh(resume)
        return resume

    async def parse_resume(self, resume_id: UUID) -> Resume:
        resume = await self.get_by_id(resume_id, load_relations=False)
        if not resume:
            raise NotFoundException("Resume", str(resume_id))

        resume.status = ResumeStatus.PARSING
        await self.db.commit()

        try:
            with open(resume.file_path, "rb") as f:
                file_content = f.read()

            parsed_data = await resume_parser.parse_resume(file_content, resume.file_type)

            resume.full_name = parsed_data.get("full_name")
            resume.email = parsed_data.get("email")
            resume.phone = parsed_data.get("phone")
            resume.location = parsed_data.get("location")
            resume.linkedin_url = parsed_data.get("linkedin_url")
            resume.github_url = parsed_data.get("github_url")
            resume.website_url = parsed_data.get("website_url")
            resume.summary = parsed_data.get("summary")
            resume.raw_text = parsed_data.get("raw_text")
            resume.total_experience_years = parsed_data.get("total_experience_years")
            resume.parsed_data = parsed_data
            resume.status = ResumeStatus.PARSED

            await self._save_skills(resume_id, parsed_data.get("skills", []))
            await self._save_experiences(resume_id, parsed_data.get("experiences", []))
            await self._save_educations(resume_id, parsed_data.get("educations", []))
            await self._save_certifications(resume_id, parsed_data.get("certifications", []))
            await self._save_projects(resume_id, parsed_data.get("projects", []))

            await self.db.commit()
            await self.db.refresh(resume)
            logger.info("Resume parsed successfully", resume_id=str(resume_id))
            return resume

        except Exception as e:
            logger.error("Resume parsing failed", resume_id=str(resume_id), error=str(e))
            resume.status = ResumeStatus.FAILED
            await self.db.commit()
            raise

    async def _save_skills(self, resume_id: UUID, skills: list):
        from sqlalchemy import delete
        await self.db.execute(delete(ResumeSkill).where(ResumeSkill.resume_id == resume_id))

        for skill_data in skills:
            if isinstance(skill_data, dict):
                skill = ResumeSkill(
                    resume_id=resume_id,
                    name=skill_data.get("name", ""),
                    category=skill_data.get("category"),
                    proficiency_level=skill_data.get("proficiency_level"),
                    years_of_experience=skill_data.get("years_of_experience"),
                )
            else:
                skill = ResumeSkill(resume_id=resume_id, name=str(skill_data))
            self.db.add(skill)

    async def _save_experiences(self, resume_id: UUID, experiences: list):
        from sqlalchemy import delete
        await self.db.execute(delete(Experience).where(Experience.resume_id == resume_id))

        from datetime import date
        for exp_data in experiences:
            if not isinstance(exp_data, dict):
                continue

            def parse_date(date_str):
                if not date_str:
                    return None
                try:
                    if isinstance(date_str, date):
                        return date_str
                    parts = str(date_str).split("-")
                    return date(int(parts[0]), int(parts[1]) if len(parts) > 1 else 1, 1)
                except (ValueError, IndexError):
                    return None

            exp = Experience(
                resume_id=resume_id,
                company=exp_data.get("company", "Unknown Company"),
                title=exp_data.get("title", "Unknown Role"),
                location=exp_data.get("location"),
                start_date=parse_date(exp_data.get("start_date")),
                end_date=parse_date(exp_data.get("end_date")),
                is_current=exp_data.get("is_current", False),
                description=exp_data.get("description"),
                achievements=exp_data.get("achievements"),
                duration_months=exp_data.get("duration_months"),
            )
            self.db.add(exp)

    async def _save_educations(self, resume_id: UUID, educations: list):
        from sqlalchemy import delete
        await self.db.execute(delete(Education).where(Education.resume_id == resume_id))

        from datetime import date
        for edu_data in educations:
            if not isinstance(edu_data, dict):
                continue

            def parse_date(date_str):
                if not date_str:
                    return None
                try:
                    if isinstance(date_str, date):
                        return date_str
                    parts = str(date_str).split("-")
                    return date(int(parts[0]), int(parts[1]) if len(parts) > 1 else 1, 1)
                except (ValueError, IndexError):
                    return None

            edu = Education(
                resume_id=resume_id,
                institution=edu_data.get("institution", "Unknown Institution"),
                degree=edu_data.get("degree"),
                field_of_study=edu_data.get("field_of_study"),
                start_date=parse_date(edu_data.get("start_date")),
                end_date=parse_date(edu_data.get("end_date")),
                gpa=edu_data.get("gpa"),
                description=edu_data.get("description"),
            )
            self.db.add(edu)

    async def _save_certifications(self, resume_id: UUID, certifications: list):
        from sqlalchemy import delete
        await self.db.execute(delete(Certification).where(Certification.resume_id == resume_id))

        from datetime import date
        for cert_data in certifications:
            if not isinstance(cert_data, dict):
                continue

            def parse_date(date_str):
                if not date_str:
                    return None
                try:
                    if isinstance(date_str, date):
                        return date_str
                    parts = str(date_str).split("-")
                    return date(int(parts[0]), int(parts[1]) if len(parts) > 1 else 1, 1)
                except (ValueError, IndexError):
                    return None

            cert = Certification(
                resume_id=resume_id,
                name=cert_data.get("name", ""),
                issuing_organization=cert_data.get("issuing_organization"),
                issue_date=parse_date(cert_data.get("issue_date")),
                expiry_date=parse_date(cert_data.get("expiry_date")),
                credential_id=cert_data.get("credential_id"),
                credential_url=cert_data.get("credential_url"),
            )
            self.db.add(cert)

    async def _save_projects(self, resume_id: UUID, projects: list):
        from sqlalchemy import delete
        await self.db.execute(delete(Project).where(Project.resume_id == resume_id))

        for proj_data in projects:
            if not isinstance(proj_data, dict):
                continue
            project = Project(
                resume_id=resume_id,
                name=proj_data.get("name", ""),
                description=proj_data.get("description"),
                technologies=proj_data.get("technologies"),
                url=proj_data.get("url"),
                github_url=proj_data.get("github_url"),
            )
            self.db.add(project)

    async def delete_resume(self, resume_id: UUID, user_id: Optional[UUID] = None) -> bool:
        query = select(Resume).where(Resume.id == resume_id)
        if user_id:
            query = query.where(Resume.user_id == user_id)
        result = await self.db.execute(query)
        resume = result.scalar_one_or_none()

        if not resume:
            raise NotFoundException("Resume", str(resume_id))

        try:
            if os.path.exists(resume.file_path):
                os.remove(resume.file_path)
        except Exception as e:
            logger.warning("Failed to delete resume file", path=resume.file_path, error=str(e))

        await self.db.delete(resume)
        await self.db.commit()
        return True

    async def get_resume_stats(self) -> dict:
        total = await self.db.execute(select(func.count(Resume.id)))
        parsed = await self.db.execute(select(func.count(Resume.id)).where(Resume.status == ResumeStatus.PARSED))
        failed = await self.db.execute(select(func.count(Resume.id)).where(Resume.status == ResumeStatus.FAILED))
        return {
            "total": total.scalar(),
            "parsed": parsed.scalar(),
            "failed": failed.scalar(),
        }
