import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_create_job_as_recruiter(client: AsyncClient, recruiter_headers):
    response = await client.post("/api/v1/jobs/", headers=recruiter_headers, json={
        "title": "Backend Engineer",
        "company": "Test Corp",
        "description": "We need a skilled backend engineer with Python and FastAPI experience to build scalable microservices.",
        "requirements": "5+ years Python, FastAPI, PostgreSQL, Docker experience required",
        "location": "Remote",
        "job_type": "Full-time",
        "experience_level": "senior",
        "is_remote": True,
    })
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Backend Engineer"
    assert data["is_remote"] is True
    assert data["status"] == "active"
    assert "id" in data


async def test_create_job_as_applicant_forbidden(client: AsyncClient, auth_headers):
    response = await client.post("/api/v1/jobs/", headers=auth_headers, json={
        "title": "Test Job",
        "description": "This should fail because applicants cannot post jobs",
    })
    assert response.status_code == 403


async def test_create_job_unauthenticated(client: AsyncClient):
    response = await client.post("/api/v1/jobs/", json={
        "title": "Test Job",
        "description": "No auth provided",
    })
    assert response.status_code == 401


async def test_list_jobs(client: AsyncClient, auth_headers, test_job):
    response = await client.get("/api/v1/jobs/", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 1


async def test_list_jobs_with_status_filter(client: AsyncClient, auth_headers, test_job):
    response = await client.get("/api/v1/jobs/?status=active", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert all(item["status"] == "active" for item in data["items"])


async def test_get_job(client: AsyncClient, auth_headers, test_job):
    response = await client.get(f"/api/v1/jobs/{test_job.id}", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(test_job.id)
    assert data["title"] == test_job.title


async def test_get_job_not_found(client: AsyncClient, auth_headers):
    response = await client.get(
        "/api/v1/jobs/00000000-0000-0000-0000-000000000000",
        headers=auth_headers,
    )
    assert response.status_code == 404


async def test_update_job(client: AsyncClient, recruiter_headers, test_job):
    response = await client.put(
        f"/api/v1/jobs/{test_job.id}",
        headers=recruiter_headers,
        json={"title": "Updated Senior Python Developer", "status": "closed"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Senior Python Developer"
    assert data["status"] == "closed"


async def test_delete_job(client: AsyncClient, recruiter_headers, test_job):
    response = await client.delete(f"/api/v1/jobs/{test_job.id}", headers=recruiter_headers)
    assert response.status_code == 200

    get_response = await client.get(f"/api/v1/jobs/{test_job.id}", headers=recruiter_headers)
    assert get_response.status_code == 404


async def test_apply_to_job(client: AsyncClient, auth_headers, test_user, test_job, db_session):
    from app.models.resume import Resume, ResumeStatus
    import uuid
    resume = Resume(
        user_id=test_user.id,
        file_name="test_resume.pdf",
        file_path="/tmp/test_resume.pdf",
        file_size=1024,
        file_type="pdf",
        status=ResumeStatus.PARSED,
        full_name="Test User",
        total_experience_years=5.0,
        raw_text="Python developer with 5 years experience",
    )
    db_session.add(resume)
    await db_session.commit()
    await db_session.refresh(resume)

    response = await client.post(
        "/api/v1/jobs/applications",
        headers=auth_headers,
        json={
            "job_id": str(test_job.id),
            "resume_id": str(resume.id),
            "cover_letter": "I am very interested in this position.",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["job_id"] == str(test_job.id)
    assert data["status"] == "applied"


async def test_get_job_rankings(client: AsyncClient, recruiter_headers, test_job):
    response = await client.get(
        f"/api/v1/jobs/{test_job.id}/rankings",
        headers=recruiter_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


async def test_pagination(client: AsyncClient, auth_headers, test_job):
    response = await client.get("/api/v1/jobs/?page=1&page_size=5", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 5
    assert len(data["items"]) <= 5
