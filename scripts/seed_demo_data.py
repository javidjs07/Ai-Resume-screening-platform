#!/usr/bin/env python3
"""
Seed script to populate the database with demo data.
Run: python scripts/seed_demo_data.py
"""
import asyncio
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.session import AsyncSessionLocal
from app.services.user_service import UserService
from app.services.job_service import JobService
from app.schemas.user import UserCreate
from app.schemas.job import JobDescriptionCreate
from app.models.user import UserRole
import structlog

logger = structlog.get_logger()


async def seed():
    async with AsyncSessionLocal() as db:
        user_service = UserService(db)
        job_service = JobService(db)

        # Create admin
        admin = await user_service.create_superuser(
            email="admin@resumeplatform.com",
            password="Admin@123456",
            full_name="Platform Admin",
        )
        logger.info("Admin user ready", email=admin.email)

        # Create recruiter
        try:
            recruiter = await user_service.create(UserCreate(
                email="recruiter@acmecorp.com",
                password="Recruiter@123",
                full_name="Sarah Johnson",
                role=UserRole.RECRUITER,
            ))
            logger.info("Recruiter created", email=recruiter.email)
        except Exception:
            recruiter = await user_service.get_by_email("recruiter@acmecorp.com")
            logger.info("Recruiter already exists", email=recruiter.email)

        # Create applicant
        try:
            applicant = await user_service.create(UserCreate(
                email="applicant@email.com",
                password="Applicant@123",
                full_name="John Developer",
                role=UserRole.APPLICANT,
            ))
            logger.info("Applicant created", email=applicant.email)
        except Exception:
            logger.info("Applicant already exists")

        # Load and create sample jobs
        sample_jobs_path = os.path.join(os.path.dirname(__file__), '..', 'sample_data', 'sample_jobs.json')
        if os.path.exists(sample_jobs_path):
            with open(sample_jobs_path) as f:
                jobs_data = json.load(f)

            for job_data in jobs_data:
                try:
                    job = await job_service.create(
                        JobDescriptionCreate(**job_data),
                        created_by_id=recruiter.id,
                    )
                    logger.info("Job created", title=job.title)
                except Exception as e:
                    logger.warning("Job creation skipped", error=str(e))

        logger.info("Seed completed successfully")
        logger.info("Login credentials:")
        logger.info("  Admin:     admin@resumeplatform.com / Admin@123456")
        logger.info("  Recruiter: recruiter@acmecorp.com / Recruiter@123")
        logger.info("  Applicant: applicant@email.com / Applicant@123")


if __name__ == "__main__":
    asyncio.run(seed())
