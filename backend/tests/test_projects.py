import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_project_crud(client: AsyncClient):
    # Setup User & Workspace
    await client.post("/auth/register", json={
        "email": "pm@example.com",
        "password": "Password123!",
        "full_name": "Project Manager"
    })
    login_res = await client.post("/auth/login", json={
        "email": "pm@example.com",
        "password": "Password123!"
    })
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    ws_res = await client.post("/workspaces", json={
        "name": "PM Workspace"
    }, headers=headers)
    ws_id = ws_res.json()["id"]

    # Create Project
    proj_res = await client.post(f"/workspaces/{ws_id}/projects", json={
        "name": "Backend v1",
        "description": "API Development",
        "color": "#10B981"
    }, headers=headers)
    assert proj_res.status_code == 201
    proj_data = proj_res.json()
    proj_id = proj_data["id"]
    assert proj_data["name"] == "Backend v1"
    assert proj_data["color"] == "#10B981"

    # List Projects in Workspace
    list_res = await client.get(f"/workspaces/{ws_id}/projects", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1

    # Get Project Detail
    get_res = await client.get(f"/projects/{proj_id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["id"] == proj_id

    # Update Project
    patch_res = await client.patch(f"/projects/{proj_id}", json={
        "name": "Backend v2 (Refactored)"
    }, headers=headers)
    assert patch_res.status_code == 200
    assert patch_res.json()["name"] == "Backend v2 (Refactored)"

    # Get Board for Project
    board_res = await client.get(f"/projects/{proj_id}/board", headers=headers)
    assert board_res.status_code == 200
    board_data = board_res.json()
    assert len(board_data["columns"]) == 4  # Default To Do, In Progress, In Review, Done
