# بریف کامل پروژه — پلتفرم مدیریت پروژه (کلون Asana/Jira/Trello)

## ۱. معرفی کلی

یک نرم‌افزار وب مدیریت پروژه و کار تیمی است که چند سطح سلسله‌مراتبی دارد:

```
Organization (اختیاری - آینده)
  └── Workspace (فضای کاری)
        └── Project (پروژه)
              └── Board (کانبان) → Column (ستون وضعیت) → Task → Subtask
```

هدف: تیم‌ها بتوانند وایورک‌اسپیس بسازند، داخل آن پروژه تعریف کنند، هر پروژه یک برد کانبان اختصاصی دارد، تسک‌ها را مدیریت، زمان‌بندی، کامنت‌گذاری و پیگیری کنند و همه‌چیز به‌صورت real-time به‌روزرسانی و اطلاع‌رسانی شود.

### استک فنی نهایی
| لایه | تکنولوژی |
|---|---|
| بک‌اند | FastAPI (پایتون) — پیشنهاد نهایی به دلیل تناسب بهتر با WebSocket، Background Tasks و Async ORM |
| دیتابیس | PostgreSQL |
| ORM | SQLAlchemy 2.x (Async) + Alembic برای migration |
| Cache/Realtime broker | Redis (برای pub/sub نوتیفیکیشن‌ها و WebSocket scaling) |
| فرانت‌اند | Next.js (App Router) + TypeScript + Shadcn/UI + TailwindCSS |
| احراز هویت | JWT (Access + Refresh Token) |
| فایل استوریج | ذخیره لوکال در فاز اول (پوشه `/uploads`)، معماری آماده برای S3 در آینده |
| تست بک‌اند | Swagger UI (خودکار توسط FastAPI) + مجموعه Postman |
| Real-time | WebSocket native FastAPI + Redis Pub/Sub |

---

## ۲. نقش‌ها و سطوح دسترسی (RBAC)

سه نقش اصلی در سطح **Workspace** و به‌صورت جداگانه در سطح **Project**:

### نقش‌های Workspace
- **Admin (مدیر ورک‌اسپیس):** مالک ورک‌اسپیس. می‌تواند اعضا اضافه/حذف کند، پروژه بسازد/حذف کند، نقش‌ها را تغییر دهد، تنظیمات کلی را مدیریت کند.
- **Project Manager:** می‌تواند پروژه بسازد، اعضای پروژه را مدیریت کند، تسک تعریف/حذف کند، گزارش بگیرد. به تنظیمات کلی ورک‌اسپیس دسترسی ندارد.
- **Member:** فقط به پروژه‌هایی دسترسی دارد که در آن‌ها عضو است؛ می‌تواند تسک بسازد (در صورت مجوز)، کامنت بگذارد، تسک‌های اساین‌شده به خودش را آپدیت کند.

### ماتریس دسترسی (خلاصه)
| عملیات | Admin | Project Manager | Member |
|---|:---:|:---:|:---:|
| ساخت Workspace | ✅ | ❌ | ❌ |
| دعوت/حذف عضو Workspace | ✅ | ❌ | ❌ |
| ساخت Project | ✅ | ✅ | ❌ |
| حذف Project | ✅ | ✅ (فقط پروژه خودش) | ❌ |
| افزودن/حذف عضو Project | ✅ | ✅ | ❌ |
| ساخت/ویرایش/حذف Task | ✅ | ✅ | ✅ (فقط تسک خودش یا در صورت مجوز پروژه) |
| تغییر وضعیت Task | ✅ | ✅ | ✅ (تسک‌های اساین‌شده) |
| کامنت/آپلود فایل | ✅ | ✅ | ✅ |
| مشاهده داشبورد کلی | ✅ | ✅ (پروژه‌های خودش) | ✅ (تسک‌های خودش) |

> پیاده‌سازی این جدول باید از طریق یک لایه Permission مرکزی (Dependency در FastAPI) انجام شود، نه چک پراکنده در هر endpoint.

---

## ۳. فیچرهای کامل و طراحی هرکدام

### ۳.۱ احراز هویت (Authentication)
- ثبت‌نام با ایمیل/پسورد
- ورود با ایمیل/پسورد
- Access Token (کوتاه‌مدت، ۱۵ دقیقه) + Refresh Token (بلندمدت، ۷ روز) — ذخیره Refresh در `httpOnly cookie`
- فراموشی رمز عبور (ارسال لینک ریست — در فاز اول می‌تواند mock/console log باشد)
- صفحه‌ی Verify Email (اختیاری فاز دوم)
- Logout (باطل کردن Refresh Token در دیتابیس/Redis)

**طراحی UI:** صفحات Login و Register ساده، دو ستونه (فرم سمت چپ، illustration/برندینگ سمت راست)، فرم با Shadcn `Form` + `react-hook-form` + `zod` validation.

### ۳.۲ Workspace
- کاربر می‌تواند چند Workspace بسازد یا عضو چند Workspace باشد.
- هنگام ورود اولیه، Workspace Switcher در بالای Sidebar نمایش داده می‌شود.
- هر Workspace: نام، آیکون/لوگو، توضیحات، لیست اعضا.

**UI:** یک Dropdown/Switcher در بالای سایدبار برای تعویض ورک‌اسپیس + صفحه‌ی Settings برای مدیریت اعضا با جدول (نام، ایمیل، نقش، دکمه حذف).

### ۳.۳ Project
- هر Workspace شامل چند Project است.
- هر Project: نام، توضیحات، رنگ/آیکون، تاریخ شروع/پایان، وضعیت (Active, Archived).
- هر Project یک Board کانبان اختصاصی دارد.

**UI:** صفحه لیست پروژه‌ها به‌صورت Grid از Card ها (Shadcn `Card`) با نوار پیشرفت (progress bar درصد تسک‌های انجام‌شده).

### ۳.۴ برد کانبان (Board)
- ستون‌های پیش‌فرض: `To Do`, `In Progress`, `In Review`, `Done` — قابل تعریف/ویرایش/جابه‌جایی توسط کاربر.
- Drag & Drop تسک بین ستون‌ها (کتابخانه `@dnd-kit/core`).
- Drag & Drop برای تغییر ترتیب ستون‌ها.
- فیلتر بر اساس: Assignee، Label، Due Date، Priority.

**UI:** طراحی مشابه Trello — کارت‌های تسک با آواتار اساینی، لیبل‌های رنگی، آیکون کامنت/فایل، badge تاریخ سررسید (قرمز اگر عقب‌افتاده).

### ۳.۵ Task (تسک)
فیلدهای هر تسک:
- عنوان، توضیحات (Rich text — می‌توان از `Tiptap` استفاده کرد)
- وضعیت (ستون کانبان)
- اولویت (Low, Medium, High, Urgent)
- لیبل‌ها (چندتایی، رنگی)
- تاریخ شروع و Due Date
- Assignee (یک یا چند نفر)
- ساب‌تسک‌ها (چک‌لیست با درصد تکمیل)
- کامنت‌ها (با mention کاربران با `@`)
- فایل‌های پیوست (چند فایل)
- Time Tracking (شروع/توقف تایمر یا ثبت دستی ساعت)
- Activity Log مخصوص همان تسک (چه کسی چه تغییری داد)

**UI:** کلیک روی کارت تسک یک **Modal/Drawer بزرگ** (side panel از راست) باز می‌کند شامل تمام فیلدها؛ شبیه به Task Detail در Asana. تب‌بندی داخلی: `Details` | `Sub-tasks` | `Comments` | `Activity`.

### ۳.۶ ساب‌تسک (Subtask)
- چک‌لیست ساده با امکان تیک زدن، اساین جداگانه (اختیاری)، ترتیب قابل جابجایی.
- نوار پیشرفت خودکار روی کارت تسک اصلی (مثلاً ۳/۵ انجام‌شده).

### ۳.۷ نوتیفیکیشن Real-time
رویدادهایی که باید نوتیف تولید کنند:
- اساین شدن تسک به کاربر
- کامنت جدید روی تسک کاربر یا mention شدن
- تغییر وضعیت تسک
- نزدیک شدن Due Date (Cron/Background Job)
- افزوده شدن به پروژه/ورک‌اسپیس

**طراحی فنی:** اتصال WebSocket در لود اپ (`/ws/notifications`) با احراز هویت توکن؛ رویدادها از طریق Redis Pub/Sub broadcast می‌شوند تا در صورت چند instance بودن بک‌اند هم کار کند.

**UI:** آیکون زنگوله در Header با Badge شمارنده، Dropdown لیست نوتیف‌ها، Toast لحظه‌ای (Shadcn `Sonner`/`Toast`) هنگام دریافت رویداد جدید.

### ۳.۸ Activity Feed
- تاریخچه کامل رویدادهای هر پروژه (کی، چه‌کاری، چه‌زمانی) — مثل: «علی وضعیت تسک X را به Done تغییر داد».
- صفحه‌ی مجزا در سطح پروژه با Timeline عمودی (آیکون + متن + زمان نسبی).

### ۳.۹ Time Tracking
- روی هر تسک دکمه Start/Stop Timer.
- امکان ثبت دستی زمان (Manual Entry) با تاریخ و مدت.
- گزارش مجموع زمان صرف‌شده per کاربر / per پروژه در Dashboard.

### ۳.۱۰ Timeline (Gantt-like)
- نمای افقی زمانی از تسک‌ها بر اساس start/due date، شبیه Gantt ساده.
- کتابخانه پیشنهادی: `react-calendar-timeline` یا پیاده‌سازی سفارشی با CSS Grid.
- Filter بر اساس پروژه/اعضا.

### ۳.۱۱ Calendar
- نمای ماهانه/هفتگی که تسک‌ها بر اساس due date روی آن نمایش داده می‌شوند (کتابخانه `FullCalendar` یا `react-big-calendar`).
- کلیک روی روز → لیست تسک‌های آن روز؛ کلیک روی تسک → باز شدن Task Detail.

### ۳.۱۲ Dashboard
اجزای داشبورد شخصی (My Dashboard):
- ویجت «تسک‌های من» (گروه‌بندی بر اساس Overdue / Today / Upcoming)
- نمودار وضعیت پروژه‌ها (Pie/Bar chart با `recharts`)
- ویجت آخرین Activity ها
- ویجت زمان ثبت‌شده هفته جاری

### ۳.۱۳ پروفایل کاربری
- نام، ایمیل، آواتار، تغییر رمز عبور، تنظیمات نوتیفیکیشن (کدام رویدادها ایمیل/درون‌برنامه‌ای بفرستند).

### ۳.۱۴ اعضای پروژه
- تب Members در هر پروژه: لیست اعضا با نقش، دکمه Invite (با ایمیل یا انتخاب از اعضای Workspace)، دکمه Remove.

---

## ۴. مدل داده (خلاصه Entity ها)

```
User(id, name, email, password_hash, avatar_url, created_at)
Workspace(id, name, description, owner_id, created_at)
WorkspaceMember(id, workspace_id, user_id, role[admin|pm|member])
Project(id, workspace_id, name, description, color, start_date, end_date, status, created_by)
ProjectMember(id, project_id, user_id, role)
Board(id, project_id) -- one-to-one با Project
Column(id, board_id, name, order)
Task(id, project_id, column_id, title, description, priority, start_date, due_date, created_by, order)
TaskAssignee(id, task_id, user_id)
Label(id, project_id, name, color)
TaskLabel(id, task_id, label_id)
Subtask(id, task_id, title, is_done, order, assignee_id)
Comment(id, task_id, user_id, content, created_at)
Attachment(id, task_id, file_url, file_name, uploaded_by, created_at)
TimeEntry(id, task_id, user_id, started_at, ended_at, duration_seconds, note)
ActivityLog(id, project_id, task_id, user_id, action_type, description, created_at)
Notification(id, user_id, type, content, is_read, link, created_at)
```

---

## ۵. جریان‌های کاربری کلیدی (User Flows)

1. **Onboarding:** Register → Create/Join Workspace → Create First Project → Board با ستون پیش‌فرض ساخته می‌شود.
2. **ساخت تسک:** کلیک "+ Task" روی ستون → فرم سریع (عنوان) → باز شدن Detail Panel برای تکمیل بقیه فیلدها.
3. **تغییر وضعیت:** Drag & Drop روی برد یا تغییر دستی از Dropdown داخل Task Detail.
4. **کامنت با Mention:** تایپ `@` → لیست اعضای پروژه → انتخاب → ارسال کامنت → نوتیف برای فرد mention‌شده.
5. **Time Tracking:** کلیک Start در Task Detail → تایمر در Header اپ نمایش داده می‌شود (Persistent Timer Bar) → کلیک Stop → ثبت خودکار.

---

## ۶. طراحی بصری (Design System)

- تم روشن + تیره (Dark mode toggle)
- رنگ اصلی برند: یک رنگ بنفش/آبی مدرن (قابل تنظیم توسط ایجنت فرانت)
- فونت: Vazirmatn برای متن فارسی / Inter برای انگلیسی (اپ باید RTL/LTR سوییچ‌پذیر باشد چون بازار فارسی‌زبان است)
- کامپوننت‌ها: تماماً بر پایه Shadcn/UI (Button, Dialog, Sheet, Dropdown, Table, Tabs, Avatar, Badge, Toast/Sonner, Command—برای Quick Search)
- Layout اصلی: Sidebar ثابت سمت راست (RTL) شامل Workspace Switcher، لیست پروژه‌ها، لینک‌های Dashboard/Calendar/Timeline، و Header بالا شامل Search، Notification Bell، User Menu.

---

## ۷. الزامات غیرفنی (Non-Functional)

- Responsive کامل (موبایل حداقل قابل استفاده برای مشاهده و کامنت)
- تمام لیست‌ها Paginate یا Infinite Scroll شوند (نه Load کامل)
- تمام عملیات نوشتاری (Create/Update/Delete) باید Optimistic UI Update داشته باشند در فرانت
- لاگ خطا در بک‌اند (structured logging)
- تمام endpoint های حساس نیازمند احراز هویت + بررسی Permission

این فایل مرجع اصلی است؛ فایل‌های فرانت‌اند و بک‌اند بر پایه همین مشخصات نوشته شده‌اند.
