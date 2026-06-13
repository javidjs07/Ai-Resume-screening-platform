from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, field_validator

from app.models.job import ApplicationStatus, JobStatus


class JobDescriptionCreate(BaseModel):
    title: str
    company: Optional[str] = None
    department: Optional[str] = None
    location: Optional[str] = None
    job_type: Optional[str] = None
    experience_level: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_currency: str = "USD"
    description: str
    requirements: Optional[str] = None
    benefits: Optional[str] = None
    deadline: Optional[datetime] = None
    is_remote: bool = False


class JobDescriptionUpdate(BaseModel):
    title: Optional[str] = None
    company: Optional[str] = None
    department: Optional[str] = None
    location: Optional[str] = None
    job_type: Optional[str] = None
    experience_level: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_currency: Optional[str] = None
    description: Optional[str] = None
    requirements: Optional[str] = None
    benefits: Optional[str] = None
    status: Optional[JobStatus] = None
    deadline: Optional[datetime] = None
    is_remote: Optional[bool] = None
    is_published: Optional[bool] = None


class JobDescriptionResponse(BaseModel):
    id: UUID
    created_by_id: Optional[UUID] = None
    title: str
    company: Optional[str] = None
    department: Optional[str] = None
    location: Optional[str] = None
    job_type: Optional[str] = None
    experience_level: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_currency: str
    description: str
    requirements: Optional[str] = None
    benefits: Optional[str] = None
    status: JobStatus
    required_skills: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None
    required_experience_years: Optional[float] = None
    required_education_level: Optional[str] = None
    keywords: Optional[List[str]] = None
    deadline: Optional[datetime] = None
    is_remote: bool
    is_published: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class JobListResponse(BaseModel):
    id: UUID
    title: str
    company: Optional[str] = None
    location: Optional[str] = None
    job_type: Optional[str] = None
    experience_level: Optional[str] = None
    status: JobStatus
    is_remote: bool
    created_at: datetime
    application_count: Optional[int] = 0

    model_config = {"from_attributes": True}


class CandidateScoreResponse(BaseModel):
    id: UUID
    resume_id: UUID
    job_id: UUID
    ats_score: float
    skill_match_score: float
    experience_match_score: float
    education_match_score: float
    keyword_match_score: float
    semantic_similarity_score: float
    matched_skills: Optional[List[str]] = None
    missing_skills: Optional[List[str]] = None
    matched_keywords: Optional[List[str]] = None
    missing_keywords: Optional[List[str]] = None
    improvement_suggestions: Optional[List[str]] = None
    rank: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ApplicationCreate(BaseModel):
    job_id: UUID
    resume_id: UUID
    cover_letter: Optional[str] = None


class ApplicationUpdate(BaseModel):
    status: Optional[ApplicationStatus] = None
    recruiter_notes: Optional[str] = None
    rejection_reason: Optional[str] = None


class ApplicationResponse(BaseModel):
    id: UUID
    applicant_id: UUID
    job_id: UUID
    resume_id: Optional[UUID] = None
    score_id: Optional[UUID] = None
    status: ApplicationStatus
    cover_letter: Optional[str] = None
    recruiter_notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    applied_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class FeedbackReportResponse(BaseModel):
    id: UUID
    application_id: UUID
    resume_id: UUID
    job_id: UUID
    strengths: Optional[List[str]] = None
    weaknesses: Optional[List[str]] = None
    recommendations: Optional[List[str]] = None
    overall_summary: Optional[str] = None
    is_recruiter_report: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ScoreRequest(BaseModel):
    resume_id: UUID
    job_id: UUID


class BulkScoreRequest(BaseModel):
    job_id: UUID
    resume_ids: List[UUID]


class RankedCandidate(BaseModel):
    rank: int
    resume_id: UUID
    candidate_name: Optional[str] = None
    candidate_email: Optional[str] = None
    ats_score: float
    skill_match_score: float
    experience_match_score: float
    education_match_score: float
    keyword_match_score: float
    matched_skills: Optional[List[str]] = None
    missing_skills: Optional[List[str]] = None
    application_status: Optional[ApplicationStatus] = None


class DashboardMetrics(BaseModel):
    total_applicants: int
    total_jobs: int
    total_resumes: int
    shortlisted: int
    rejected: int
    hired: int
    average_ats_score: float
    top_skills: List[Dict[str, Any]]
    hiring_funnel: Dict[str, int]
    ats_score_distribution: Dict[str, int]
    recent_applications: List[Dict[str, Any]]


class ApplicantDashboard(BaseModel):
    resume_count: int
    application_count: int
    latest_ats_score: Optional[float] = None
    average_ats_score: Optional[float] = None
    applications_by_status: Dict[str, int]
    recent_scores: List[Dict[str, Any]]
    improvement_suggestions: List[str]
    skill_gap_analysis: List[Dict[str, Any]]
