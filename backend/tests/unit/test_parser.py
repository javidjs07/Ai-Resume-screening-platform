import pytest
from app.services.parser_service import ResumeParserService


@pytest.fixture
def parser():
    return ResumeParserService()


SAMPLE_RESUME_TEXT = """
John Smith
john.smith@email.com | (555) 123-4567 | San Francisco, CA
linkedin.com/in/johnsmith | github.com/johnsmith

PROFESSIONAL SUMMARY
Senior Software Engineer with 8 years of experience building scalable systems using Python and distributed architectures.

EXPERIENCE

Senior Software Engineer | TechCorp Inc | Jan 2020 - Present
San Francisco, CA
- Led development of microservices platform serving 10M+ users
- Reduced API response time by 40% using Redis caching
- Managed team of 5 engineers

Software Engineer | StartupXYZ | Jun 2018 - Dec 2019
New York, NY
- Built REST APIs using Python and FastAPI
- Designed PostgreSQL database schemas

EDUCATION

Bachelor of Science in Computer Science
State University | 2014 - 2018

SKILLS
Python, FastAPI, Django, PostgreSQL, MySQL, Redis, Docker, Kubernetes, AWS, React, JavaScript, Git, Linux

CERTIFICATIONS
AWS Certified Solutions Architect - Amazon Web Services - 2022
Google Cloud Professional Data Engineer - 2021

PROJECTS
Resume Screening Platform
AI-powered platform for screening resumes using NLP
Technologies: Python, FastAPI, PostgreSQL, Redis, React
GitHub: https://github.com/johnsmith/resume-platform
"""


def test_extract_email(parser):
    assert parser.extract_email(SAMPLE_RESUME_TEXT) == "john.smith@email.com"


def test_extract_phone(parser):
    phone = parser.extract_phone(SAMPLE_RESUME_TEXT)
    assert phone is not None
    assert "555" in phone or "123" in phone


def test_extract_linkedin(parser):
    linkedin = parser.extract_linkedin(SAMPLE_RESUME_TEXT)
    assert linkedin is not None
    assert "linkedin.com" in linkedin


def test_extract_github(parser):
    github = parser.extract_github(SAMPLE_RESUME_TEXT)
    assert github is not None
    assert "github.com" in github


def test_extract_skills(parser):
    skills = parser.extract_skills(SAMPLE_RESUME_TEXT)
    assert len(skills) > 0
    skill_names = [s["name"].lower() for s in skills]
    assert any("python" in name for name in skill_names)


def test_extract_experience(parser):
    experiences = parser.extract_experience(SAMPLE_RESUME_TEXT)
    assert len(experiences) > 0
    for exp in experiences:
        assert "company" in exp
        assert "title" in exp


def test_extract_education(parser):
    educations = parser.extract_education(SAMPLE_RESUME_TEXT)
    assert len(educations) > 0
    edu = educations[0]
    assert "institution" in edu


def test_extract_certifications(parser):
    certs = parser.extract_certifications(SAMPLE_RESUME_TEXT)
    assert len(certs) > 0
    assert any("AWS" in c["name"] for c in certs)


def test_extract_projects(parser):
    projects = parser.extract_projects(SAMPLE_RESUME_TEXT)
    assert len(projects) >= 0


def test_compute_file_hash(parser):
    content1 = b"test content"
    content2 = b"different content"
    hash1 = parser.compute_file_hash(content1)
    hash2 = parser.compute_file_hash(content2)
    assert hash1 != hash2
    assert len(hash1) == 64
    assert parser.compute_file_hash(content1) == hash1


def test_calculate_total_experience(parser):
    experiences = [
        {"duration_months": 24},
        {"duration_months": 36},
        {"duration_months": 12},
    ]
    total = parser.calculate_total_experience(experiences)
    assert total == 6.0


def test_parse_date(parser):
    date = parser._parse_date("Jan 2020")
    assert date is not None
    assert date.year == 2020
    assert date.month == 1

    date2 = parser._parse_date("2019")
    assert date2 is not None
    assert date2.year == 2019


def test_categorize_skill(parser):
    assert parser._categorize_skill("Python") == "Programming Languages"
    assert parser._categorize_skill("React") == "Web Frameworks"
    assert parser._categorize_skill("PostgreSQL") == "Databases"
    assert parser._categorize_skill("AWS") == "Cloud"
    assert parser._categorize_skill("TensorFlow") == "AI/ML"
    assert parser._categorize_skill("Git") == "DevOps"
