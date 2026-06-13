import pytest
from app.services.ats_scoring_service import ATSScoringEngine


@pytest.fixture
def engine():
    return ATSScoringEngine()


def test_skill_match_perfect(engine):
    resume_skills = ["Python", "FastAPI", "PostgreSQL", "Docker"]
    required_skills = ["Python", "FastAPI", "PostgreSQL"]
    score, matched, missing = engine._calculate_skill_match(resume_skills, required_skills)
    assert score == 1.0
    assert len(matched) == 3
    assert len(missing) == 0


def test_skill_match_partial(engine):
    resume_skills = ["Python", "FastAPI"]
    required_skills = ["Python", "FastAPI", "PostgreSQL", "Kubernetes"]
    score, matched, missing = engine._calculate_skill_match(resume_skills, required_skills)
    assert score == 0.5
    assert len(matched) == 2
    assert len(missing) == 2


def test_skill_match_no_skills(engine):
    score, matched, missing = engine._calculate_skill_match([], ["Python", "Django"])
    assert score == 0.0
    assert len(missing) == 2


def test_skill_match_no_requirements(engine):
    score, matched, missing = engine._calculate_skill_match(["Python"], [])
    assert score == 0.8


def test_experience_match_exact(engine):
    score = engine._calculate_experience_match(5.0, 5.0, None)
    assert score == 1.0


def test_experience_match_overqualified(engine):
    score = engine._calculate_experience_match(10.0, 3.0, None)
    assert score <= 1.0
    assert score >= 0.8


def test_experience_match_underqualified(engine):
    score = engine._calculate_experience_match(2.0, 5.0, None)
    assert score == 0.4


def test_experience_match_no_requirement(engine):
    score = engine._calculate_experience_match(5.0, None, None)
    assert score == 0.7


def test_education_match_phd_for_bachelors(engine):
    educations = [{"degree": "Ph.D Computer Science", "institution": "MIT"}]
    score = engine._calculate_education_match(educations, "Bachelor's Degree")
    assert score == 1.0


def test_education_match_no_degree(engine):
    educations = []
    score = engine._calculate_education_match(educations, "Bachelor's Degree")
    assert score == 0.3


def test_education_match_no_requirement(engine):
    educations = []
    score = engine._calculate_education_match(educations, None)
    assert score == 0.8


def test_keyword_match_partial(engine):
    resume_text = "experienced python developer with django fastapi rest api postgresql"
    keywords = ["python", "django", "kubernetes", "docker"]
    score, matched, missing = engine._calculate_keyword_match(resume_text, keywords, "")
    assert score == 0.5
    assert "python" in matched
    assert "django" in matched
    assert "kubernetes" in missing


def test_ats_score_full(engine):
    resume_data = {
        "skills": [{"name": "Python"}, {"name": "FastAPI"}, {"name": "PostgreSQL"}, {"name": "Docker"}],
        "experiences": [{"duration_months": 72}],
        "educations": [{"degree": "Bachelor of Science", "institution": "State University"}],
        "total_experience_years": 6.0,
        "raw_text": "Experienced Python developer with FastAPI PostgreSQL Docker Kubernetes REST API microservices",
    }
    job_data = {
        "required_skills": ["Python", "FastAPI", "PostgreSQL"],
        "preferred_skills": ["Docker"],
        "required_experience_years": 5.0,
        "required_education_level": "Bachelor's Degree",
        "experience_level": "senior",
        "keywords": ["python", "fastapi", "postgresql", "rest", "api"],
        "description": "Senior Python developer needed",
        "requirements": "5+ years Python FastAPI PostgreSQL experience required",
    }
    result = engine.calculate_ats_score(resume_data, job_data)
    assert result["ats_score"] > 50
    assert "skill_match_score" in result
    assert "experience_match_score" in result
    assert "education_match_score" in result
    assert "keyword_match_score" in result
    assert "improvement_suggestions" in result
    assert isinstance(result["improvement_suggestions"], list)


def test_ats_score_low_match(engine):
    resume_data = {
        "skills": [{"name": "Java"}],
        "experiences": [],
        "educations": [],
        "total_experience_years": 0.5,
        "raw_text": "Java developer with basic skills",
    }
    job_data = {
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "Kubernetes", "AWS"],
        "required_experience_years": 8.0,
        "required_education_level": "Master's Degree",
        "keywords": ["python", "fastapi", "cloud", "microservices"],
        "description": "Principal engineer needed",
        "requirements": "",
    }
    result = engine.calculate_ats_score(resume_data, job_data)
    assert result["ats_score"] < 50
    assert len(result["missing_skills"]) > 0
    assert len(result["improvement_suggestions"]) > 0


def test_rank_candidates(engine):
    candidates = [
        {"ats_score": 45, "skill_match_score": 40, "experience_match_score": 50, "resume_id": "1"},
        {"ats_score": 90, "skill_match_score": 95, "experience_match_score": 85, "resume_id": "2"},
        {"ats_score": 70, "skill_match_score": 75, "experience_match_score": 65, "resume_id": "3"},
    ]
    ranked = engine.rank_candidates(candidates)
    assert ranked[0]["ats_score"] == 90
    assert ranked[1]["ats_score"] == 70
    assert ranked[2]["ats_score"] == 45
    assert ranked[0]["rank"] == 1
    assert ranked[1]["rank"] == 2
    assert ranked[2]["rank"] == 3


def test_improvement_suggestions_missing_skills(engine):
    suggestions = engine.generate_improvement_suggestions(
        missing_skills=["Kubernetes", "AWS", "Docker"],
        missing_keywords=["cloud", "microservices"],
        experience_score=0.8,
        education_score=0.9,
        ats_score=55,
    )
    assert len(suggestions) > 0
    assert any("Kubernetes" in s or "AWS" in s for s in suggestions)


def test_skills_similar(engine):
    assert engine._skills_similar("js", "javascript") is True
    assert engine._skills_similar("ts", "typescript") is True
    assert engine._skills_similar("ml", "machine learning") is True
    assert engine._skills_similar("python", "java") is False
