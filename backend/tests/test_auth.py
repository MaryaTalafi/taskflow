import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_register_user(client: AsyncClient):
    payload = {
        "email": "user1@example.com",
        "password": "Password123!",
        "full_name": "Test User One"
    }
    response = await client.post("/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "user1@example.com"
    assert data["full_name"] == "Test User One"
    assert "id" in data

@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    payload = {
        "email": "user1@example.com",
        "password": "Password123!",
        "full_name": "Test User Duplicate"
    }
    response = await client.post("/auth/register", json=payload)
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]

@pytest.mark.asyncio
async def test_login_success(client: AsyncClient):
    payload = {
        "email": "user1@example.com",
        "password": "Password123!"
    }
    response = await client.post("/auth/login", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["user"]["email"] == "user1@example.com"

@pytest.mark.asyncio
async def test_login_invalid_password(client: AsyncClient):
    payload = {
        "email": "user1@example.com",
        "password": "WrongPassword!"
    }
    response = await client.post("/auth/login", json=payload)
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_get_me(client: AsyncClient):
    # Login first
    login_res = await client.post("/auth/login", json={"email": "user1@example.com", "password": "Password123!"})
    token = login_res.json()["access_token"]

    response = await client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "user1@example.com"

@pytest.mark.asyncio
async def test_refresh_token(client: AsyncClient):
    login_res = await client.post("/auth/login", json={"email": "user1@example.com", "password": "Password123!"})
    refresh_token = login_res.json()["refresh_token"]

    response = await client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert response.status_code == 200
    assert "access_token" in response.json()

@pytest.mark.asyncio
async def test_logout(client: AsyncClient):
    login_res = await client.post("/auth/login", json={"email": "user1@example.com", "password": "Password123!"})
    refresh_token = login_res.json()["refresh_token"]

    response = await client.post("/auth/logout", json={"refresh_token": refresh_token})
    assert response.status_code == 200

    # Try refreshing after logout
    ref_res = await client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert ref_res.status_code == 401
