# مشخصات پیاده‌سازی بک‌اند

> این فایل مکمل `01-project-brief.md` است. قبل از شروع پیاده‌سازی حتماً آن فایل خوانده شود.

## ۱. استک فنی

- **Framework:** FastAPI (Python 3.11+)
- **ORM:** SQLAlchemy 2.x (Async) + Alembic برای migrations
- **دیتابیس:** PostgreSQL
- **Validation:** Pydantic v2 (schemas جدا از مدل‌های ORM)
- **Auth:** JWT (python-jose یا pyjwt) — Access Token (۱۵ دقیقه) + Refresh Token (۷ روز، httpOnly cookie)
- **Password Hashing:** passlib[bcrypt]
- **Real-time:** FastAPI native WebSocket + Redis Pub/Sub برای broadcast بین چند instance
- **Background Jobs:** FastAPI `BackgroundTasks` برای موارد ساده (ارسال نوتیف)، در فاز بعد Celery/APScheduler برای job های زمان‌بندی‌شده (چک Due Date نزدیک)
- **File Upload:** ذخیره لوکال در `/uploads` (فاز اول)، سرو با `StaticFiles`
- **مستندسازی API:** Swagger (خودکار در `/docs`) + ReDoc (`/redoc`)
- **تست:** pytest + httpx.AsyncClient برای تست‌های خودکار + مجموعه Postman برای تست دستی/اسکرین‌شات

## ۲. ساختار پروژه پیشنهادی

```
/app
  main.py                     # ساخت FastAPI app، include روترها، CORS، Middleware
  config.py                   # تنظیمات (env vars) با pydantic-settings
  database.py                 # async engine, session maker, get_db dependency
  /models                     # SQLAlchemy ORM models
    user.py, workspace.py, project.py, task.py, comment.py, ...
  /schemas                    # Pydantic schemas (Request/Response DTO)
    user.py, workspace.py, project.py, task.py, ...
  /routers
    auth.py
    workspaces.py
    projects.py
    boards.py
    tasks.py
    subtasks.py
    comments.py
    attachments.py
    labels.py
    time_entries.py
    notifications.py
    activity.py
    ws.py                     # روت WebSocket
  /services                   # منطق تجاری جدا از روتر (testability بالاتر)
    auth_service.py, task_service.py, notification_service.py, ...
  /core
    security.py                # هش پسورد، ساخت/دیکد JWT
    permissions.py              # Dependency های بررسی نقش (require_admin, require_project_member, ...)
    redis_client.py
  /alembic                     # migrations
tests/
  test_auth.py, test_tasks.py, ...
postman/
  ProjectManagement.postman_collection.json
  ProjectManagement.postman_environment.json
```

## ۳. مدل‌های دیتابیس (جزئیات فیلدها)

مطابق بخش ۴ فایل `01-project-brief.md`، با این نکات اضافه:

- همه جداول: `id: UUID (primary key)`, `created_at`, `updated_at`
- `User`: `email (unique)`, `hashed_password`, `full_name`, `avatar_url (nullable)`
- `WorkspaceMember.role`: Enum(`admin`, `project_manager`, `member`)
- `Task.priority`: Enum(`low`, `medium`, `high`, `urgent`)
- `Task.order`: float یا int برای ترتیب در ستون (پیشنهاد: float برای درگ راحت‌تر بین دو آیتم)
- `ActivityLog.action_type`: Enum ثابت (`task_created`, `task_status_changed`, `comment_added`, `member_added`, ...)
- `Notification.type`: باید با `action_type` هماهنگ باشد تا رندر یکنواخت در فرانت ممکن شود.

## ۴. احراز هویت و امنیت

### Endpointها
```
POST   /auth/register          {email, password, full_name} -> User
POST   /auth/login              {email, password} -> {access_token, user}  (+ set refresh cookie)
POST   /auth/refresh            (از کوکی refresh می‌خواند) -> {access_token}
POST   /auth/logout             باطل کردن refresh token
GET    /auth/me                 -> User (نیازمند Bearer token)
```

### قوانین امنیتی
- پسورد هرگز plaintext ذخیره نشود؛ bcrypt با cost factor مناسب.
- Refresh Token در جدول جداگانه (`refresh_tokens`) با امکان revoke ذخیره شود (نه فقط stateless).
- تمام روت‌های غیر از `/auth/*` و `/docs` باید از `Depends(get_current_user)` استفاده کنند.
- Rate limiting ساده روی `/auth/login` (اختیاری فاز دوم، با slowapi).

### لایه Permission
یک Dependency عمومی مثل:
```python
def require_role(min_role: RoleEnum):
    async def checker(workspace_id: UUID, user=Depends(get_current_user), db=Depends(get_db)):
        member = await get_workspace_member(db, workspace_id, user.id)
        if not member or not role_at_least(member.role, min_role):
            raise HTTPException(403, "Insufficient permissions")
        return member
    return checker
```
این الگو باید هم برای Workspace و هم برای Project پیاده‌سازی شود (نگاه کنید به ماتریس دسترسی فایل بریف).

## ۵. Endpoint های اصلی (نقشه کامل)

```
# Workspace
POST   /workspaces
GET    /workspaces               (لیست ورک‌اسپیس‌های کاربر)
GET    /workspaces/{id}
PATCH  /workspaces/{id}
DELETE /workspaces/{id}
POST   /workspaces/{id}/members
DELETE /workspaces/{id}/members/{user_id}
PATCH  /workspaces/{id}/members/{user_id}   # تغییر نقش

# Project
POST   /workspaces/{ws_id}/projects
GET    /workspaces/{ws_id}/projects
GET    /projects/{id}
PATCH  /projects/{id}
DELETE /projects/{id}
POST   /projects/{id}/members
DELETE /projects/{id}/members/{user_id}

# Board / Kanban
GET    /projects/{id}/board       # ترکیب Columns + Tasks در یک پاسخ
POST   /projects/{id}/columns
PATCH  /columns/{id}              # rename / reorder
DELETE /columns/{id}

# Task
POST   /projects/{id}/tasks
GET    /projects/{id}/tasks       (با query params فیلتر: assignee, label, priority, status)
GET    /tasks/{id}
PATCH  /tasks/{id}                (شامل تغییر column_id/order برای drag&drop)
DELETE /tasks/{id}
GET    /tasks/me                  (تسک‌های اساین‌شده به کاربر جاری، برای Dashboard)

# Subtask
POST   /tasks/{id}/subtasks
PATCH  /subtasks/{id}
DELETE /subtasks/{id}

# Label
POST   /projects/{id}/labels
GET    /projects/{id}/labels
DELETE /labels/{id}
POST   /tasks/{id}/labels/{label_id}
DELETE /tasks/{id}/labels/{label_id}

# Comment
POST   /tasks/{id}/comments
GET    /tasks/{id}/comments
DELETE /comments/{id}

# Attachment
POST   /tasks/{id}/attachments    (multipart/form-data)
GET    /tasks/{id}/attachments
DELETE /attachments/{id}

# Time Tracking
POST   /tasks/{id}/time-entries/start
POST   /tasks/{id}/time-entries/stop
POST   /tasks/{id}/time-entries            (ثبت دستی)
GET    /tasks/{id}/time-entries
GET    /projects/{id}/time-report          (جمع زمان بر اساس کاربر)

# Activity
GET    /projects/{id}/activity
GET    /tasks/{id}/activity

# Notification
GET    /notifications
PATCH  /notifications/{id}/read
PATCH  /notifications/read-all

# Calendar / Timeline (اختیاری - می‌تواند از همان GET /projects/{id}/tasks با فیلتر تاریخ استفاده کند)
GET    /projects/{id}/tasks?due_after=...&due_before=...

# WebSocket
WS     /ws/notifications?token=<access_token>
```

## ۶. جزئیات WebSocket و نوتیفیکیشن

1. کاربر با `access_token` به `/ws/notifications` وصل می‌شود؛ سرور توکن را دیکد و `user_id` را استخراج می‌کند.
2. یک `ConnectionManager` در حافظه، اتصالات فعال هر `user_id` را نگه می‌دارد.
3. وقتی رویدادی رخ می‌دهد (مثلاً اساین شدن تسک)، `notification_service`:
   - رکورد `Notification` در دیتابیس می‌سازد.
   - پیام را در Redis channel مربوط به `user_id` پابلیش می‌کند.
4. یک Subscriber (در همان پروسه یا worker جدا) پیام Redis را می‌خواند و از طریق `ConnectionManager` به سوکت مربوطه push می‌کند.
5. اگر کاربر آنلاین نبود، پیام فقط در دیتابیس می‌ماند و در لاگین بعدی از طریق `GET /notifications` خوانده می‌شود.

> استفاده از Redis Pub/Sub حتی در فاز اول (تک‌instance) توصیه می‌شود تا مقیاس‌پذیری آینده تضمین شود.

## ۷. Activity Logging

هر عملیات مهم (create/update/delete روی Task, Comment, Project Member و ...) باید در یک نقطه مرکزی (مثلاً decorator یا service helper `log_activity(...)`) ثبت شود تا در `ActivityLog` ذخیره و هم‌زمان به‌عنوان Notification (در صورت نیاز) استفاده شود.

## ۸. تست بک‌اند (الزام تحویل)

### تست خودکار
- برای هر روتر حداقل یک فایل تست pytest با پوشش مسیرهای: موفق، خطای Validation، خطای Permission (۴۰۳)، خطای Not Found (۴۰۴).
- استفاده از دیتابیس تست جدا (SQLite in-memory async یا PostgreSQL تست‌کانتینر).

### تست دستی و مستندسازی (الزام صریح کارفرما)
1. Swagger UI (`/docs`) باید کامل و بدون خطا لود شود؛ همه Endpoint ها Tag‌بندی‌شده (`Auth`, `Workspace`, `Project`, `Task`, ...).
2. یک Postman Collection کامل (`postman/ProjectManagement.postman_collection.json`) شامل تمام Endpoint ها با نمونه Body و تست‌های `pm.test(...)` ساده (بررسی status code).
3. **اسکرین‌شات از اجرای موفق تست‌ها در Swagger یا Postman باید تهیه و ضمیمه تحویل نهایی شود** — این یک الزام قطعی کارفرماست و نباید نادیده گرفته شود.

## ۹. CORS و تنظیمات اتصال به فرانت

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,   # برای httpOnly refresh cookie
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## ۱۰. متغیرهای محیطی مورد نیاز (`.env`)

```
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/pmapp
REDIS_URL=redis://localhost:6379/0
JWT_SECRET_KEY=...
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
FRONTEND_URL=http://localhost:3000
UPLOAD_DIR=./uploads
```
