import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_task_full_workflow(client: AsyncClient):
    # Setup User, Workspace, Project, Board
    await client.post("/auth/register", json={
        "email": "dev@example.com",
        "password": "Password123!",
        "full_name": "Dev User"
    })
    login_res = await client.post("/auth/login", json={
        "email": "dev@example.com",
        "password": "Password123!"
    })
    token = login_res.json()["access_token"]
    user_id = login_res.json()["user"]["id"]
    headers = {"Authorization": f"Bearer {token}"}

    ws_res = await client.post("/workspaces", json={"name": "Dev Workspace"}, headers=headers)
    ws_id = ws_res.json()["id"]

    proj_res = await client.post(f"/workspaces/{ws_id}/projects", json={"name": "Sprint 1"}, headers=headers)
    proj_id = proj_res.json()["id"]

    board_res = await client.get(f"/projects/{proj_id}/board", headers=headers)
    columns = board_res.json()["columns"]
    todo_col_id = columns[0]["id"]
    done_col_id = columns[3]["id"]

    # 1. Create Task
    task_res = await client.post(f"/projects/{proj_id}/tasks", json={
        "column_id": todo_col_id,
        "title": "Implement JWT Auth",
        "description": "Add access and refresh tokens",
        "priority": "high",
        "assignee_ids": [user_id]
    }, headers=headers)
    assert task_res.status_code == 201
    task_data = task_res.json()
    task_id = task_data["id"]
    assert task_data["title"] == "Implement JWT Auth"
    assert len(task_data["assignees"]) == 1

    # 2. Get My Tasks
    my_tasks = await client.get("/tasks/me", headers=headers)
    assert my_tasks.status_code == 200
    assert any(t["id"] == task_id for t in my_tasks.json())

    # 3. Create Subtask
    sub_res = await client.post(f"/tasks/{task_id}/subtasks", json={
        "title": "Setup passlib bcrypt",
        "is_done": False
    }, headers=headers)
    assert sub_res.status_code == 201
    sub_id = sub_res.json()["id"]

    # Update Subtask (check it)
    sub_patch = await client.patch(f"/subtasks/{sub_id}", json={"is_done": True}, headers=headers)
    assert sub_patch.status_code == 200
    assert sub_patch.json()["is_done"] is True

    # 4. Add Comment
    comment_res = await client.post(f"/tasks/{task_id}/comments", json={
        "content": "Finished implementing auth module! @dev@example.com"
    }, headers=headers)
    assert comment_res.status_code == 201

    comments_list = await client.get(f"/tasks/{task_id}/comments", headers=headers)
    assert len(comments_list.json()) == 1

    # 5. Move Task to Done Column (Drag & Drop behavior test)
    move_res = await client.patch(f"/tasks/{task_id}", json={
        "column_id": done_col_id,
        "order": 1.5
    }, headers=headers)
    assert move_res.status_code == 200
    assert move_res.json()["column_id"] == done_col_id

    # 6. Time Tracking Test
    start_timer = await client.post(f"/tasks/{task_id}/time-entries/start", headers=headers)
    assert start_timer.status_code == 201

    stop_timer = await client.post(f"/tasks/{task_id}/time-entries/stop", headers=headers)
    assert stop_timer.status_code == 200

    report = await client.get(f"/projects/{proj_id}/time-report", headers=headers)
    assert report.status_code == 200

    # 7. Activity Feed Test
    activity_res = await client.get(f"/projects/{proj_id}/activity", headers=headers)
    assert activity_res.status_code == 200
    assert len(activity_res.json()) >= 2

    # 8. Notifications Test
    notif_res = await client.get("/notifications", headers=headers)
    assert notif_res.status_code == 200
