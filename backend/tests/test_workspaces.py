import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_workspace_crud_and_members(client: AsyncClient):
    # Register Owner
    reg_owner = await client.post("/auth/register", json={
        "email": "owner@example.com",
        "password": "Password123!",
        "full_name": "Workspace Owner"
    })
    assert reg_owner.status_code == 201

    login_owner = await client.post("/auth/login", json={
        "email": "owner@example.com",
        "password": "Password123!"
    })
    owner_token = login_owner.json()["access_token"]
    headers = {"Authorization": f"Bearer {owner_token}"}

    # Register Member
    await client.post("/auth/register", json={
        "email": "member@example.com",
        "password": "Password123!",
        "full_name": "Workspace Member"
    })

    # Create Workspace
    ws_res = await client.post("/workspaces", json={
        "name": "Engineering Team",
        "description": "Dev Workspace"
    }, headers=headers)
    assert ws_res.status_code == 201
    ws_data = ws_res.json()
    ws_id = ws_data["id"]
    assert ws_data["name"] == "Engineering Team"

    # List Workspaces
    list_res = await client.get("/workspaces", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1

    # Get Workspace Detail
    get_res = await client.get(f"/workspaces/{ws_id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["id"] == ws_id

    # Update Workspace
    patch_res = await client.patch(f"/workspaces/{ws_id}", json={
        "name": "Engineering & Product"
    }, headers=headers)
    assert patch_res.status_code == 200
    assert patch_res.json()["name"] == "Engineering & Product"

    # Add Member
    add_mem_res = await client.post(f"/workspaces/{ws_id}/members", json={
        "email": "member@example.com",
        "role": "member"
    }, headers=headers)
    assert add_mem_res.status_code == 201
    mem_user_id = add_mem_res.json()["user_id"]

    # Update Member Role
    role_res = await client.patch(f"/workspaces/{ws_id}/members/{mem_user_id}", json={
        "role": "project_manager"
    }, headers=headers)
    assert role_res.status_code == 200
    assert role_res.json()["role"] == "project_manager"

    # Remove Member
    del_mem_res = await client.delete(f"/workspaces/{ws_id}/members/{mem_user_id}", headers=headers)
    assert del_mem_res.status_code == 204
