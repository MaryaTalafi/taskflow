# مشخصات پیاده‌سازی فرانت‌اند

> این فایل مکمل `01-project-brief.md` است. قبل از شروع پیاده‌سازی حتماً آن فایل خوانده شود.

## ۱. استک و کتابخانه‌ها

- **Framework:** Next.js 14+ (App Router, TypeScript)
- **UI Kit:** Shadcn/UI + TailwindCSS
- **Form:** react-hook-form + zod
- **Data Fetching / Cache:** TanStack Query (React Query) — تمام تماس‌های API از این طریق
- **State مدیریت سبک global (auth, current workspace):** Zustand
- **Drag & Drop:** @dnd-kit/core + @dnd-kit/sortable
- **Rich Text Editor:** Tiptap (برای توضیحات تسک و کامنت)
- **Calendar:** react-big-calendar یا FullCalendar (react wrapper)
- **Timeline/Gantt:** react-calendar-timeline (یا کامپوننت سفارشی در صورت ناسازگاری با Next.js SSR)
- **Charts:** recharts
- **Icons:** lucide-react
- **WebSocket client:** native `WebSocket` API در یک Hook سفارشی (`useSocket`)
- **Date utils:** date-fns (با locale فارسی/jalali در صورت نیاز فاز بعد)
- **Toast:** Shadcn Sonner

## ۲. ساختار پوشه‌بندی پیشنهادی

```
/app
  /(auth)
    /login/page.tsx
    /register/page.tsx
    /forgot-password/page.tsx
  /(app)                          # layout با Sidebar+Header محافظت‌شده با auth
    /layout.tsx
    /dashboard/page.tsx
    /calendar/page.tsx
    /timeline/page.tsx
    /workspace/[workspaceId]
      /settings/page.tsx
      /members/page.tsx
    /project/[projectId]
      /page.tsx                  # Board کانبان
      /activity/page.tsx
      /members/page.tsx
      /settings/page.tsx
    /profile/page.tsx
  /api  (فقط اگر نیاز به BFF/proxy باشد؛ در غیر اینصورت مستقیم به بک‌اند FastAPI فراخوانی می‌شود)
/components
  /ui             # کامپوننت‌های shadcn (auto-generated)
  /board          # KanbanBoard, Column, TaskCard
  /task           # TaskDetailSheet, SubtaskList, CommentList, AttachmentList, TimeTrackerWidget
  /workspace      # WorkspaceSwitcher, MemberTable, InviteDialog
  /notifications  # NotificationBell, NotificationList
  /dashboard      # MyTasksWidget, ProjectStatsChart, ActivityWidget
  /calendar       # CalendarView
  /timeline       # TimelineView
  /layout         # Sidebar, Header, AppShell
/hooks
  useAuth.ts
  useSocket.ts
  useWorkspace.ts
  useTasks.ts  ...  (هر Entity یک هوک با React Query: useQuery/useMutation)
/lib
  api-client.ts      # axios/fetch instance با interceptor برای Authorization header + رفرش توکن
  socket.ts
  permissions.ts     # هلپرهای چک نقش در UI (نمایش/عدم نمایش دکمه‌ها)
/store
  auth-store.ts      # zustand: user, accessToken
  ui-store.ts        # zustand: sidebar open/close, active workspace id
/types
  index.ts           # تایپ‌های اشتراکی منطبق با اسکیمای بک‌اند (اتوماتیک از OpenAPI یا دستی)
```

## ۳. مدیریت احراز هویت در فرانت

- بعد از لاگین موفق: `access_token` در حافظه (Zustand store، نه localStorage) نگه داشته می‌شود؛ `refresh_token` به‌صورت httpOnly cookie توسط بک‌اند ست می‌شود.
- یک Axios Interceptor: اگر پاسخ ۴۰۱ برگشت، یک بار به `/auth/refresh` درخواست بزند و توکن جدید بگیرد، سپس درخواست اصلی را تکرار کند.
- Middleware سطح Next.js (`middleware.ts`) برای ریدایرکت کاربر غیرلاگین از مسیرهای `(app)` به `/login`.

## ۴. جزئیات پیاده‌سازی هر بخش UI

### ۴.۱ Sidebar / AppShell
- بالای سایدبار: `WorkspaceSwitcher` (Shadcn `DropdownMenu`) با لیست ورک‌اسپیس‌های کاربر + دکمه "+ New Workspace".
- زیر آن: لیست پروژه‌های ورک‌اسپیس جاری (fetch شده با React Query، cache شده با کلید `['projects', workspaceId]`).
- لینک‌های ثابت: Dashboard, Calendar, Timeline.
- پایین سایدبار: منوی کاربر (آواتار، نام، Logout).

### ۴.۲ Kanban Board (`/project/[projectId]`)
- فچ ستون‌ها + تسک‌ها با یک درخواست ترکیبی (`GET /projects/{id}/board`) تا از N+1 request جلوگیری شود.
- `DndContext` از dnd-kit دور کل برد؛ هر ستون `SortableContext`.
- `onDragEnd`: به‌صورت Optimistic، تسک را در state لوکال React Query جابجا کن، سپس `PATCH /tasks/{id}` با `column_id` و `order` جدید بفرست؛ در صورت خطا rollback کن.
- بالای برد: نوار فیلتر (Assignee avatar group قابل کلیک، Label multi-select، Priority select).
- هر `TaskCard`: عنوان (کوتاه‌شده)، آواتارهای اساین، لیبل‌های رنگی به‌صورت badge کوچک، آیکون تعداد کامنت، آیکون تعداد فایل پیوست، تاریخ سررسید با رنگ قرمز اگر گذشته باشد.

### ۴.۳ Task Detail (Sheet از راست — Shadcn `Sheet`)
- باز شدن با کلیک روی کارت؛ URL هم به‌صورت query param (`?task=<id>`) آپدیت شود تا لینک قابل اشتراک‌گذاری باشد.
- تب‌ها (Shadcn `Tabs`): `Details`, `Sub-tasks`, `Comments`, `Activity`.
- **Details:** فرم عنوان (inline editable)، Tiptap برای توضیحات با auto-save (debounce ۸۰۰ms)، Selectها برای Status/Priority، DatePicker برای start/due، MultiSelect برای Assignee و Label، `TimeTrackerWidget` (دکمه Start/Stop + لیست ورودی‌های زمان دستی).
- **Sub-tasks:** چک‌لیست ساده با drag-reorder، افزودن آیتم با Enter.
- **Comments:** لیست کامنت‌ها (infinite scroll به سمت بالا)، ادیتور پایین با پشتیبانی `@mention` (کوئری اعضای پروژه هنگام تایپ `@`).
- **Activity:** Timeline رویدادهای این تسک به‌خصوص.

### ۴.۴ Notifications
- `useSocket` هوک که در لود اپ اتصال WebSocket به `wss://.../ws/notifications?token=...` برقرار می‌کند.
- پیام دریافتی → هم به React Query cache نوتیفیکیشن‌ها اضافه شود (بدون رفرش صفحه) هم Toast نمایش داده شود.
- `NotificationBell` در Header با Badge شمارنده unread و Dropdown لیست (Shadcn `Popover` یا `DropdownMenu`).

### ۴.۵ Dashboard
- گرید ویجت‌ها با Tailwind grid.
- `MyTasksWidget`: سه ستون Overdue/Today/Upcoming (کوئری بک‌اند با فیلتر assignee=me).
- `ProjectStatsChart`: Pie chart با recharts نشان‌دهنده تعداد تسک در هر وضعیت.
- `ActivityWidget`: آخرین ۱۰ رویداد از پروژه‌های کاربر.

### ۴.۶ Calendar
- نمایش تسک‌ها روی روزهای مربوط به due_date؛ کلیک روز خالی → دیالوگ ساخت تسک سریع با آن تاریخ به‌عنوان due_date.

### ۴.۷ Timeline
- محور افقی زمان، هر ردیف یک تسک (یا گروه‌بندی بر اساس پروژه)، Bar از start_date تا due_date.
- درگ کردن لبه‌ی Bar برای تغییر تاریخ (اختیاری، فاز دوم؛ در فاز اول فقط نمایشی).

### ۴.۸ Members / Invite
- `MemberTable` (Shadcn `Table`) با ستون نام/ایمیل/نقش/عملیات.
- `InviteDialog`: input ایمیل + Select نقش → `POST /workspaces/{id}/members` یا `/projects/{id}/members`.

### ۴.۹ Profile
- فرم ساده ویرایش نام/آواتار (آپلود فایل) + فرم تغییر پسورد + Switch های تنظیمات نوتیفیکیشن.

## ۵. اتصال به بک‌اند

- Base URL از طریق `.env`: `NEXT_PUBLIC_API_URL`
- تمام endpoint ها دقیقاً باید مطابق مستندات Swagger بک‌اند (فایل `03-backend-implementation.md`) صدا زده شوند؛ در صورت تغییر schema بک‌اند، تایپ‌های `types/index.ts` باید sync شوند (پیشنهاد: تولید خودکار تایپ از OpenAPI با `openapi-typescript`).
- خطاهای API به‌صورت یکنواخت parse و به کاربر با Toast نمایش داده شوند (فرمت خطای مورد انتظار در بک‌اند: `{ detail: string }`).

## ۶. تست فرانت‌اند (حداقلی)

- تست اتصال موفق به هر endpoint اصلی با یک صفحه Debug ساده در فاز توسعه (اختیاری، حذف قبل از تحویل).
- تست دستی End-to-End: ثبت‌نام → ساخت Workspace → ساخت Project → ساخت Task → Drag روی برد → کامنت → نوتیف دریافت شود → Time Tracking کار کند.
