import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_permission_enforcement(client: AsyncClient):
    # Register Admin user
    await client.post("/auth/register", json={
        "email": "admin_user@example.com",
        "password": "Password123!",
        "full_name": "Admin User"
    })
    admin_login = await client.post("/auth/login", json={"email": "admin_user@example.com", "password": "Password123!"})
    admin_token = admin_login.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Admin creates workspace
    ws_res = await client.post("/workspaces", json={"name": "Restricted Workspace"}, headers=admin_headers)
    ws_id = ws_res.json()["id"]

    # Register Outsider user
    await client.post("/auth/register", json={
        "email": "outsider@example.com",
        "password": "Password123!",
        "full_name": "Outsider User"
    })
    outsider_login = await client.post("/auth/login", json={"email": "outsider@example.com", "password": "Password123!"})
    outsider_token = outsider_login.json()["access_token"]
    outsider_headers = {"Authorization": f"Bearer {outsider_token}"}

    # Outsider tries to access restricted workspace details -> 403 Forbidden
    get_res = await client.get(f"/workspaces/{ws_id}", headers=outsider_headers)
    assert get_res.status_code == 403

    # Outsider tries to update workspace -> 403 Forbidden
    patch_res = await client.patch(f"/workspaces/{ws_id}", json={"name": "Hacked Workspace"}, headers=outsider_headers)
    assert patch_res.status_code == 403

    # Outsider tries to create project in restricted workspace -> 403 Forbidden
    proj_res = await client.post(f"/workspaces/{ws_id}/projects", json={"name": "Hacked Project"}, headers=outsider_headers)
    assert proj_res.status_code == 403
