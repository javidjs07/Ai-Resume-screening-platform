from datetime import date, datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel

from app.models.resume import ResumeStatus


class SkillBase(BaseModel):
    name: str
    category: Optional[str] = None
    proficiency_level: Optional[str] = None
    years_of_experience: Optional[float] = None


class SkillResponse(SkillBase):
    id: UUID
    resume_id: UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class ExperienceBase(BaseModel):
    company: str
    title: str
    location: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_current: bool = False
    description: Optional[str] = None
    achievements: Optional[List[str]] = None
    duration_months: Optional[int] = None


class ExperienceResponse(ExperienceBase):
    id: UUID
    resume_id: UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class EducationBase(BaseModel):
    institution: str
    degree: Optional[str] = None
    field_of_study: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    gpa: Optional[float] = None
    description: Optional[str] = None


class EducationResponse(EducationBase):
    id: UUID
    resume_id: UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class CertificationBase(BaseModel):
    name: str
    issuing_organization: Optional[str] = None
    issue_date: Optional[date] = None
    expiry_date: Optional[date] = None
    credential_id: Optional[str] = None
    credential_url: Optional[str] = None


class CertificationResponse(CertificationBase):
    id: UUID
    resume_id: UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    technologies: Optional[List[str]] = None
    url: Optional[str] = None
    github_url: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class ProjectResponse(ProjectBase):
    id: UUID
    resume_id: UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class ResumeResponse(BaseModel):
    id: UUID
    user_id: UUID
    file_name: str
    file_size: int
    file_type: str
    status: ResumeStatus
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    website_url: Optional[str] = None
    summary: Optional[str] = None
    total_experience_years: Optional[float] = None
    is_primary: bool
    created_at: datetime
    updated_at: datetime
    skills: List[SkillResponse] = []
    experiences: List[ExperienceResponse] = []
    educations: List[EducationResponse] = []
    certifications: List[CertificationResponse] = []
    projects: List[ProjectResponse] = []

    model_config = {"from_attributes": True}


class ResumeListResponse(BaseModel):
    id: UUID
    user_id: UUID
    file_name: str
    file_size: int
    file_type: str
    status: ResumeStatus
    full_name: Optional[str] = None
    email: Optional[str] = None
    total_experience_years: Optional[float] = None
    is_primary: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ParsedResumeData(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    website_url: Optional[str] = None
    summary: Optional[str] = None
    skills: List[Dict[str, Any]] = []
    experiences: List[Dict[str, Any]] = []
    educations: List[Dict[str, Any]] = []
    certifications: List[Dict[str, Any]] = []
    projects: List[Dict[str, Any]] = []
    total_experience_years: Optional[float] = None
    raw_text: Optional[str] = None
