# Task Management Backend Service

High-performance, async FastAPI backend implementation for the Task Management platform (Asana / Jira / Trello clone).

## Tech Stack

- **Framework:** FastAPI (Python 3.11+)
- **ORM & DB:** Async SQLAlchemy 2.x + Alembic (PostgreSQL native, SQLite + aiosqlite fallback)
- **Validation:** Pydantic v2
- **Auth:** JWT Access Token (15m) + Refresh Token (7d httpOnly cookie & DB table with revocation) + Passlib bcrypt
- **Real-time:** Native FastAPI WebSockets + Redis Pub/Sub broadcast (with in-memory pub/sub fallback)
- **Testing:** Pytest + httpx AsyncClient
- **Documentation & Collection:** OpenAPI Swagger (`/docs`) + Postman Collection

---

## Folder Structure

```
backend/
├── app/
│   ├── main.py                # App entry point, CORS, static files, routers
│   ├── config.py              # Pydantic environment configuration
│   ├── database.py            # Async engine, sessionmaker, get_db dependency
│   ├── models/                # SQLAlchemy ORM models
│   │   ├── base.py            # GUID type, Timestamps
│   │   ├── user.py            # User model
│   │   ├── refresh_token.py   # Refresh token model
│   │   ├── workspace.py       # Workspace & WorkspaceMember
│   │   ├── project.py         # Project & ProjectMember
│   │   ├── board.py           # Board & Column models
│   │   ├── task.py            # Task & TaskAssignee
│   │   ├── subtask.py         # Subtask model
│   │   ├── label.py           # Label & TaskLabel
│   │   ├── comment.py         # Comment model
│   │   ├── attachment.py      # Attachment model
│   │   ├── time_entry.py      # TimeEntry model
│   │   ├── activity.py        # ActivityLog model
│   │   └── notification.py    # Notification model
│   ├── schemas/               # Pydantic schemas (Request/Response DTOs)
│   ├── routers/               # API Endpoint routes
│   │   ├── auth.py
│   │   ├── workspaces.py
│   │   ├── projects.py
│   │   ├── boards.py
│   │   ├── tasks.py
│   │   ├── subtasks.py
│   │   ├── labels.py
│   │   ├── comments.py
│   │   ├── attachments.py
│   │   ├── time_entries.py
│   │   ├── activity.py
│   │   ├── notifications.py
│   │   └── ws.py              # WebSocket endpoint (/ws/notifications)
│   ├── services/              # Business logic (Activity log & Notification creators)
│   └── core/                  # Security, RBAC permissions & Redis client
├── alembic/                   # Database migration scripts
├── uploads/                   # Uploaded attachments storage
├── tests/                     # Automated Pytest suite
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_workspaces.py
│   ├── test_projects.py
│   ├── test_tasks.py
│   ├── test_permissions.py
│   └── test_ws.py
├── postman/                   # Postman collection & environment
│   ├── ProjectManagement.postman_collection.json
│   └── ProjectManagement.postman_environment.json
├── alembic.ini
├── requirements.txt
└── README.md
```

---

## Setup & Running

### 1. Setup Environment

Create virtual environment and install dependencies:

```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Environment Configuration (`.env`)

Create a `.env` file in the `backend/` directory:

```env
DATABASE_URL=sqlite+aiosqlite:///./task_mgmt.db
# Or PostgreSQL: postgresql+asyncpg://user:pass@localhost:5432/task_mgmt_db
REDIS_URL=redis://localhost:6379/0
JWT_SECRET_KEY=super-secret-key-change-in-production-1234567890
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
FRONTEND_URL=http://localhost:3000
UPLOAD_DIR=./uploads
```

### 3. Run Database Migrations

```bash
alembic upgrade head
```

### 4. Start Server

```bash
uvicorn app.main:app --reload --port 8000
```

- **Interactive API Docs (Swagger UI):** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc Documentation:** [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## Running Tests

Run the full async test suite using Pytest:

```bash
pytest -v
```

The test suite covers:
- Authentication & JWT handling (Register, Login, Me, Refresh, Logout)
- Workspace CRUD & Member Role Management
- Project CRUD, Boards & Column creation
- Task CRUD, Assignees, Subtasks, Comments, Drag&Drop reordering, Time tracking
- Permissions & RBAC Enforcement (403 checks)
- WebSocket Connection validation

---

## Postman Collection

Import `postman/ProjectManagement.postman_collection.json` and `postman/ProjectManagement.postman_environment.json` into Postman.
Log in via `/auth/login` to automatically set `accessToken` and `refreshToken` variables in your environment.

---

## Real-Time Notifications (WebSocket)

Clients connect to:
`ws://localhost:8000/ws/notifications?token=<ACCESS_TOKEN>`

Real-time events (task assignment, mentions, comments) are pushed instantly to connected clients.
