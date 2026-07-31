from app.routers.auth import router as auth_router
from app.routers.workspaces import router as workspaces_router
from app.routers.projects import router as projects_router
from app.routers.boards import router as boards_router
from app.routers.tasks import router as tasks_router
from app.routers.subtasks import router as subtasks_router
from app.routers.labels import router as labels_router
from app.routers.comments import router as comments_router
from app.routers.attachments import router as attachments_router
from app.routers.time_entries import router as time_entries_router
from app.routers.activity import router as activity_router
from app.routers.notifications import router as notifications_router
from app.routers.ws import router as ws_router

all_routers = [
    auth_router,
    workspaces_router,
    projects_router,
    boards_router,
    tasks_router,
    subtasks_router,
    labels_router,
    comments_router,
    attachments_router,
    time_entries_router,
    activity_router,
    notifications_router,
    ws_router,
]
