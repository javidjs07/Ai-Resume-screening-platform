import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


pytestmark = pytest.mark.asyncio


async def test_register_success(client: AsyncClient):
    response = await client.post("/api/v1/auth/register", json={
        "email": "newuser@test.com",
        "password": "NewPass@123",
        "full_name": "New User",
        "role": "applicant",
    })
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newuser@test.com"
    assert data["full_name"] == "New User"
    assert data["role"] == "applicant"
    assert "hashed_password" not in data
    assert "id" in data


async def test_register_duplicate_email(client: AsyncClient, test_user):
    response = await client.post("/api/v1/auth/register", json={
        "email": test_user.email,
        "password": "AnotherPass@123",
        "full_name": "Duplicate User",
    })
    assert response.status_code == 409


async def test_register_weak_password(client: AsyncClient):
    response = await client.post("/api/v1/auth/register", json={
        "email": "weakpass@test.com",
        "password": "weak",
        "full_name": "Weak Pass User",
    })
    assert response.status_code == 422


async def test_login_success(client: AsyncClient, test_user):
    response = await client.post("/api/v1/auth/login", json={
        "email": test_user.email,
        "password": "TestPass@123",
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"
    assert data["expires_in"] > 0


async def test_login_wrong_password(client: AsyncClient, test_user):
    response = await client.post("/api/v1/auth/login", json={
        "email": test_user.email,
        "password": "WrongPass@123",
    })
    assert response.status_code == 401


async def test_login_wrong_email(client: AsyncClient):
    response = await client.post("/api/v1/auth/login", json={
        "email": "nonexistent@test.com",
        "password": "SomePass@123",
    })
    assert response.status_code == 401


async def test_get_me(client: AsyncClient, auth_headers, test_user):
    response = await client.get("/api/v1/auth/me", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == test_user.email
    assert data["id"] == str(test_user.id)


async def test_get_me_no_token(client: AsyncClient):
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 401


async def test_refresh_token(client: AsyncClient, test_user):
    login_response = await client.post("/api/v1/auth/login", json={
        "email": test_user.email,
        "password": "TestPass@123",
    })
    refresh_token = login_response.json()["refresh_token"]

    response = await client.post("/api/v1/auth/refresh", json={
        "refresh_token": refresh_token,
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


async def test_refresh_invalid_token(client: AsyncClient):
    response = await client.post("/api/v1/auth/refresh", json={
        "refresh_token": "invalid.token.here",
    })
    assert response.status_code == 401


async def test_change_password(client: AsyncClient, auth_headers, test_user):
    response = await client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers,
        json={"current_password": "TestPass@123", "new_password": "NewPass@456"},
    )
    assert response.status_code == 200

    login_response = await client.post("/api/v1/auth/login", json={
        "email": test_user.email,
        "password": "NewPass@456",
    })
    assert login_response.status_code == 200


async def test_change_password_wrong_current(client: AsyncClient, auth_headers):
    response = await client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers,
        json={"current_password": "WrongPass@123", "new_password": "NewPass@456"},
    )
    assert response.status_code == 401


async def test_forgot_password(client: AsyncClient, test_user):
    response = await client.post("/api/v1/auth/forgot-password", json={
        "email": test_user.email,
    })
    assert response.status_code == 200
    data = response.json()
    assert "message" in data


async def test_forgot_password_nonexistent_email(client: AsyncClient):
    response = await client.post("/api/v1/auth/forgot-password", json={
        "email": "noone@nowhere.com",
    })
    assert response.status_code == 200


async def test_logout(client: AsyncClient, auth_headers):
    response = await client.post("/api/v1/auth/logout", headers=auth_headers)
    assert response.status_code == 200
