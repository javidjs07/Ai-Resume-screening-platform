import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.job_service import JobService
from app.services.feedback_service import AIFeedbackService
from app.models.resume import Resume, ResumeSkill, Experience, Education, ResumeStatus
from app.models.job import JobDescription, JobStatus
import uuid


pytestmark = pytest.mark.asyncio


@pytest.fixture
async def parsed_resume(db_session: AsyncSession, test_user):
    resume = Resume(
        user_id=test_user.id,
        file_name="test_resume.pdf",
        file_path="/tmp/test_resume.pdf",
        file_size=2048,
        file_type="pdf",
        status=ResumeStatus.PARSED,
        full_name="Jane Developer",
        email="jane@example.com",
        total_experience_years=6.0,
        raw_text="Senior Python developer with 6 years experience in FastAPI PostgreSQL Docker Kubernetes REST API microservices cloud AWS React JavaScript",
    )
    db_session.add(resume)
    await db_session.flush()

    skills = [
        ResumeSkill(resume_id=resume.id, name="Python", category="Programming Languages"),
        ResumeSkill(resume_id=resume.id, name="FastAPI", category="Web Frameworks"),
        ResumeSkill(resume_id=resume.id, name="PostgreSQL", category="Databases"),
        ResumeSkill(resume_id=resume.id, name="Docker", category="Cloud"),
        ResumeSkill(resume_id=resume.id, name="AWS", category="Cloud"),
        ResumeSkill(resume_id=resume.id, name="React", category="Web Frameworks"),
    ]
    for s in skills:
        db_session.add(s)

    exp = Experience(
        resume_id=resume.id,
        company="Tech Company",
        title="Senior Developer",
        duration_months=72,
        description="Developed microservices using Python FastAPI and PostgreSQL",
        is_current=True,
    )
    db_session.add(exp)

    edu = Education(
        resume_id=resume.id,
        institution="State University",
        degree="Bachelor of Science",
        field_of_study="Computer Science",
    )
    db_session.add(edu)

    await db_session.commit()
    await db_session.refresh(resume)
    return resume


async def test_score_candidate(db_session: AsyncSession, parsed_resume, test_job):
    service = JobService(db_session)
    score = await service.score_candidate(parsed_resume.id, test_job.id)

    assert score is not None
    assert 0 <= score.ats_score <= 100
    assert 0 <= score.skill_match_score <= 100
    assert 0 <= score.experience_match_score <= 100
    assert 0 <= score.education_match_score <= 100
    assert 0 <= score.keyword_match_score <= 100
    assert score.resume_id == parsed_resume.id
    assert score.job_id == test_job.id


async def test_score_strong_candidate_gets_high_score(db_session: AsyncSession, parsed_resume, test_job):
    service = JobService(db_session)
    score = await service.score_candidate(parsed_resume.id, test_job.id)
    assert score.ats_score >= 40


async def test_score_idempotent(db_session: AsyncSession, parsed_resume, test_job):
    service = JobService(db_session)
    score1 = await service.score_candidate(parsed_resume.id, test_job.id)
    score2 = await service.score_candidate(parsed_resume.id, test_job.id)
    assert score1.id == score2.id
    assert score1.ats_score == score2.ats_score


async def test_rank_candidates(db_session: AsyncSession, parsed_resume, test_user, test_job):
    from app.models.resume import Resume, ResumeSkill, ResumeStatus
    weak_resume = Resume(
        user_id=test_user.id,
        file_name="weak_resume.pdf",
        file_path="/tmp/weak.pdf",
        file_size=512,
        file_type="pdf",
        status=ResumeStatus.PARSED,
        full_name="Weak Candidate",
        total_experience_years=0.5,
        raw_text="Java developer entry level",
    )
    db_session.add(weak_resume)
    await db_session.flush()
    weak_skill = ResumeSkill(resume_id=weak_resume.id, name="Java", category="Programming Languages")
    db_session.add(weak_skill)
    await db_session.commit()

    service = JobService(db_session)
    await service.score_candidate(parsed_resume.id, test_job.id)
    await service.score_candidate(weak_resume.id, test_job.id)

    ranked = await service.rank_candidates_for_job(test_job.id)
    assert len(ranked) == 2
    assert ranked[0].rank == 1
    assert ranked[1].rank == 2
    assert ranked[0].ats_score >= ranked[1].ats_score


def test_feedback_generates_strengths():
    service = AIFeedbackService()
    score_data = {
        "ats_score": 82.0,
        "skill_match_score": 90.0,
        "experience_match_score": 85.0,
        "education_match_score": 100.0,
        "keyword_match_score": 75.0,
        "matched_skills": ["Python", "FastAPI", "PostgreSQL"],
        "missing_skills": [],
        "missing_keywords": [],
    }
    resume_data = {
        "full_name": "Jane Dev",
        "total_experience_years": 6.0,
        "skills": [{"name": "Python"}, {"name": "FastAPI"}],
        "experiences": [{"description": "Led team of 5 engineers, increased performance by 40%"}],
        "educations": [{"degree": "B.S. Computer Science", "institution": "State University"}],
        "certifications": [{"name": "AWS Certified"}],
        "linkedin_url": "https://linkedin.com/in/janedev",
        "github_url": "https://github.com/janedev",
        "summary": "Experienced Python developer",
    }
    job_data = {
        "title": "Senior Python Developer",
        "required_skills": ["Python", "FastAPI"],
        "required_experience_years": 5.0,
        "required_education_level": "Bachelor's Degree",
    }

    feedback = service.generate_applicant_feedback(score_data, resume_data, job_data)
    assert len(feedback["strengths"]) > 0
    assert len(feedback["recommendations"]) > 0
    assert feedback["overall_summary"] is not None
    assert "82" in feedback["overall_summary"]


def test_feedback_generates_weaknesses_for_low_score():
    service = AIFeedbackService()
    score_data = {
        "ats_score": 25.0,
        "skill_match_score": 15.0,
        "experience_match_score": 20.0,
        "education_match_score": 30.0,
        "keyword_match_score": 10.0,
        "matched_skills": ["Python"],
        "missing_skills": ["Kubernetes", "AWS", "Terraform", "Docker", "Go"],
        "missing_keywords": ["cloud", "microservices", "distributed"],
    }
    resume_data = {
        "full_name": "Junior Dev",
        "total_experience_years": 0.5,
        "skills": [{"name": "Python"}],
        "experiences": [{"description": "Intern work"}],
        "educations": [],
        "certifications": [],
        "linkedin_url": None,
        "github_url": None,
        "summary": None,
    }
    job_data = {
        "title": "Principal Cloud Engineer",
        "required_skills": ["Kubernetes", "AWS", "Terraform", "Docker", "Go", "Python"],
        "required_experience_years": 10.0,
        "required_education_level": "Master's Degree",
    }

    feedback = service.generate_applicant_feedback(score_data, resume_data, job_data)
    assert len(feedback["weaknesses"]) > 0
    assert len(feedback["recommendations"]) > 0
    assert "25" in feedback["overall_summary"]


def test_recruiter_insights_verdict():
    service = AIFeedbackService()
    score_data = {
        "ats_score": 88.0,
        "skill_match_score": 90.0,
        "experience_match_score": 85.0,
        "education_match_score": 100.0,
        "keyword_match_score": 80.0,
        "matched_skills": ["Python", "FastAPI", "PostgreSQL", "Docker"],
        "missing_skills": [],
        "missing_keywords": [],
    }
    resume_data = {
        "full_name": "Strong Candidate",
        "total_experience_years": 8.0,
        "skills": [{"name": "Python"}],
        "experiences": [],
        "educations": [{"degree": "M.S. Computer Science"}],
        "certifications": [{"name": "AWS Certified Solutions Architect"}],
    }
    job_data = {
        "title": "Senior Engineer",
        "required_skills": ["Python"],
        "required_experience_years": 5.0,
        "required_education_level": "Bachelor's Degree",
    }

    insights = service.generate_recruiter_insights(score_data, resume_data, job_data, "Strong Candidate")
    assert any("STRONG MATCH" in r or "interview" in r.lower() for r in insights["recommendations"])
    assert len(insights["strengths"]) > 0
