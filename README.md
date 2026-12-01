# FTBS — Fitness Trainer Booking System

A complete, student-friendly full-stack college mini-project built with **Python (Flask)**, **SQLite / MySQL**, and **HTML5 / CSS3 / Vanilla JavaScript**.

FTBS connects fitness seekers with admin-verified trainers across Yoga, Weight Loss, Cardio, Muscle Building, and Mobility/Other specializations—featuring real-time atomic slot locking, simulated payments with printable receipts, session rescheduling, 2-hour cancellation enforcement, verified client reviews, and an administrator analytics dashboard.

---

## 1. Key Features

### User Module
- Account registration, session login/logout, and **simulated password reset** (verifies matching email + phone number—no real SMS/email sent).
- Profile & fitness goal management plus support complaint submission.
- Trainer search & multi-filter directory (keyword, specialization, training mode `Online`/`In-person`/`Both`, fee range, minimum experience, availability date, and sorting by rating/fee/experience).
- Detailed trainer profiles showing qualifications, certifications, bio, open upcoming slots, and client reviews.
- Atomic slot-locked session booking generating unique IDs (e.g., `FTBS-2026-00001`).
- **Simulated payment interface** (`UPI`, `Credit/Debit Card`, `Net Banking`, `Cash`, `Pay After Session`) with selectable demo outcomes (`Success`, `Pending`, `Failed`) and printable receipts.
- Upcoming & previous booking history, rescheduling to open slots, and cancellations (blocked within 2 hours of session start).
- 1–5 star ratings and written reviews (restricted to `Completed` sessions, one review per booking).
- In-app notifications with unread badge count and simulated 24-hour upcoming session reminders.

### Trainer Module
- Trainer registration (initial verification status starts as `Pending`).
- Profile & credential editor with local photo upload or image URL support.
- Availability slot manager (add, edit, delete slots with rejection of past dates, invalid time ranges, overlapping slots, and booked slots).
- Upcoming & previous sessions list with ability to mark sessions `Completed`.
- Trainer dashboard KPIs and client reviews view.

### Administrator Module
- KPI dashboard & **Chart.js** charts (Bookings by Status, Bookings by Specialization, Booking Activity Trend).
- Verify or reject pending trainer profiles.
- Activate or deactivate user and trainer accounts.
- View/manage all bookings, monitor payment statuses, moderate inappropriate reviews (`Visible`/`Hidden`), and respond to/resolve complaints.
- Date-range validated reports (`bookings`, `payments`, `users`, `trainers`) with empty-state messages and **CSV export**.

---

## 2. Technology Stack

| Layer | Technology |
|---|---|
| **Frontend** | HTML5, CSS3 (Dark Charcoal & Electric Lime theme + Light/Dark toggle), Vanilla JavaScript, Fetch API, Chart.js |
| **Backend** | Python 3, Flask, Flask Blueprints, Werkzeug Password Hashing, Session + CSRF Protection |
| **Database** | SQLite (default for zero-config local dev) & MySQL (`PyMySQL`, configured purely via `.env`) |
| **Testing & Deploy** | Pytest, Gunicorn (`Procfile`) |

---

## 3. Project Structure

```text
ftbs/
├── app.py                     # Root-level launcher & gunicorn entry point
├── Procfile                   # web: gunicorn app:app
├── pytest.ini                 # Pytest configuration
├── .env                       # Active local environment config
├── backend/
│   ├── app.py                 # Flask app factory & static frontend serving
│   ├── config.py              # Environment config loader (SQLite/MySQL paths)
│   ├── db.py                  # Dual-engine SQLite/MySQL adapter + auto-seed
│   ├── decorators.py          # login_required, role_required, csrf_protect
│   ├── validators.py          # Input, date, time, phone, password validation
│   ├── requirements.txt       # Python dependencies
│   ├── .env.example           # Environment variable template
│   ├── routes/                # Flask Blueprints (auth, user, trainer, booking, payment, review, admin)
│   └── services/              # Business logic & database transaction layers
├── database/
│   ├── schema.sql             # MySQL schema (8 tables, PK/FK/indexes/checks)
│   └── seed.sql               # MySQL sample seed data
├── frontend/
│   ├── index.html             # Landing page
│   ├── css/styles.css         # Shared responsive stylesheet + print styles
│   ├── assets/                # Default SVG avatar
│   ├── js/                    # api.js, ui.js, auth.js, and page controllers
│   └── pages/                 # All 26 role & feature HTML pages
├── tests/
│   ├── conftest.py            # Isolated temporary SQLite test fixtures
│   ├── test_auth.py
│   ├── test_booking.py
│   ├── test_cancellation.py
│   └── test_reviews.py
└── README.md
```

---

## 4. Database Design Overview

The relational schema (`database/schema.sql`) uses 8 normalized tables with foreign keys, unique constraints, check constraints, and indexes:

1. `users` — Accounts across `user`, `trainer`, and `admin` roles.
2. `trainers` — Extended coach profile, fees, mode, bio, `verification_status`, cached rating metrics (`1:1` with `users`).
3. `availability_slots` — Trainer date/time windows (`Available`, `Booked`, `Blocked`).
4. `bookings` — Unique `booking_code`, user/trainer/slot links, mode, status (`Confirmed`, `Rescheduled`, `Completed`, `Cancelled`).
5. `payments` — Simulated payment records (`Paid`, `Pending`, `Failed`) linked `1:1` to `bookings`.
6. `reviews` — Verified 1–5 star ratings and comments (`1:1` per completed `booking_id`).
7. `notifications` — In-app alerts and simulated reminder logs.
8. `complaints` — User support tickets optionally linked to a booking.

---

## 5. Installation & Running Locally

### Prerequisites
- Python 3.10+ (tested on Python 3.14)
- Optional: MySQL 8.x (only needed if switching `DB_ENGINE=mysql`)

### Setup Steps
1. Open a terminal inside the `ftbs/` folder:
   ```bash
   cd ftbs
   ```
2. Install Python dependencies:
   ```bash
   pip install -r backend/requirements.txt
   ```
3. Configure environment variables (already preconfigured in `.env` for SQLite):
   - Copy `backend/.env.example` to `.env` if needed.
   - Default values use `DB_ENGINE=sqlite`, `SQLITE_PATH=database/ftbs.db`, and `AUTO_SEED=true`.

### Start the Application
You can launch the app from **either** location:

**Option A — From the project root (`ftbs/`):**
```bash
python app.py
```

**Option B — From the `backend/` directory:**
```bash
cd backend && python app.py
```

Open your browser at: **http://localhost:5000**

On first startup in SQLite mode, `database/ftbs.db` is created and populated automatically with realistic demonstration accounts, trainers, slots, bookings, payments, and reviews.

---

## 6. Switching to MySQL (Optional)

No application code changes are required to run on MySQL:

1. Create and seed the MySQL database:
   ```bash
   mysql -u root -p < database/schema.sql
   mysql -u root -p < database/seed.sql
   ```
2. Update `.env`:
   ```ini
   DB_ENGINE=mysql
   MYSQL_HOST=localhost
   MYSQL_PORT=3306
   MYSQL_USER=root
   MYSQL_PASSWORD=your_mysql_password
   MYSQL_DATABASE=ftbs_db
   ```
3. Restart `python app.py`.

---

## 7. Demo Credentials

Use the quick-fill buttons on `/pages/login.html` or enter these credentials directly:

| Role | Email | Password | Notes |
|---|---|---|---|
| **Admin** | `admin@ftbs.local` | `Admin@123` | Full dashboard, reports & trainer approvals |
| **Trainer (Verified)** | `aarav.sharma@ftbs.local` | `Trainer@123` | Yoga trainer (Bengaluru, ₹600) |
| **Trainer (Verified)** | `meera.nair@ftbs.local` | `Trainer@123` | Weight Loss trainer (Mumbai, ₹850) |
| **Trainer (Verified)** | `rohan.kapoor@ftbs.local` | `Trainer@123` | Muscle Building trainer (Delhi NCR, ₹1400) |
| **Trainer (Pending)** | `dev.malhotra@ftbs.local` | `Trainer@123` | Pending admin verification |
| **User** | `rahul.das@ftbs.local` | `User@123` | Has sample completed & upcoming bookings |
| **User** | `neha.gupta@ftbs.local` | `User@123` | Has sample bookings & review |

*(All 9 demo trainers share `Trainer@123`; all 5 demo users share `User@123`.)*

---

## 8. REST API Endpoints Overview

| Group | Endpoints | Access |
|---|---|---|
| **Auth** | `GET /api/auth/csrf`, `GET /api/auth/me`, `POST /api/auth/register`, `POST /api/auth/trainer-register`, `POST /api/auth/login`, `POST /api/auth/logout`, `POST /api/auth/reset-password` | Public / Session |
| **Users** | `GET/PUT /api/users/profile`, `GET /api/users/notifications`, `PATCH /api/users/notifications/:id/read`, `POST /api/users/notifications/read-all`, `GET/POST /api/users/complaints` | Authenticated (`user` / all for notifications) |
| **Trainers (Public)** | `GET /api/trainers`, `GET /api/trainers/:id` | Public |
| **Trainer Portal** | `GET /api/trainers/me/dashboard`, `GET/PUT /api/trainers/me/profile`, `POST /api/trainers/me/photo`, `GET/POST /api/trainers/me/slots`, `PUT/DELETE /api/trainers/me/slots/:id`, `GET /api/trainers/me/bookings`, `POST /api/trainers/me/bookings/:id/complete` | `trainer` |
| **Bookings** | `POST /api/bookings`, `GET /api/bookings/my`, `GET /api/bookings/:id`, `POST /api/bookings/:id/cancel`, `POST /api/bookings/:id/reschedule` | `user` (ownership verified) |
| **Payments** | `POST /api/payments/simulate`, `GET /api/payments/receipt/:booking_id` | `user` / `admin` |
| **Reviews** | `GET /api/reviews/public`, `GET /api/reviews/my`, `POST /api/reviews` | Public / `user` |
| **Admin** | `GET /api/admin/dashboard`, `GET /api/admin/users`, `PATCH /api/admin/users/:id/status`, `GET /api/admin/trainers`, `PATCH /api/admin/trainers/:id/verify`, `GET /api/admin/bookings`, `PATCH /api/admin/bookings/:id/status`, `GET /api/admin/payments`, `GET /api/admin/reviews`, `PATCH /api/admin/reviews/:id/status`, `GET /api/admin/complaints`, `PATCH /api/admin/complaints/:id`, `GET /api/admin/reports`, `GET /api/admin/reports/export`, `POST /api/admin/reminders/send` | `admin` |

---

## 9. Running Tests

Run the automated Pytest suite from the `ftbs/` root directory:

```bash
python -m pytest tests/ -v
```

Tests run against an isolated temporary SQLite database and cover:
- User registration, duplicate email rejection, login/logout, role protection, and simulated password reset (`tests/test_auth.py`).
- Trainer search, pending trainer hiding, trainer detail, atomic booking creation, double-booking prevention, simulated payment failure handling, and 2-hour cancellation blocking (`tests/test_booking.py`).
- Missing booking cancellation, same-slot reschedule rejection, and cross-user cancellation blocking (`tests/test_cancellation.py`).
- Review eligibility for completed sessions only, duplicate review rejection, rating bounds, and public review access (`tests/test_reviews.py`).

---

## 10. College-Demo Simulations & Known Limitations

- **Simulated Payments:** No real payment gateway or banking API is connected; card numbers, CVVs, and UPI PINs are never collected or stored. Users choose a payment method and demo outcome (`Success`, `Pending`, or `Failed`).
- **Simulated Password Reset:** Identity verification matches email + phone number directly in the database without sending real OTPs or emails.
- **Simulated Reminders:** 24-hour session reminders are generated on login/notification fetch and via the Admin dashboard trigger rather than a background cron worker.
- **Chart.js CDN:** Admin dashboard charts load Chart.js via jsDelivr CDN and require internet access in the browser to render charts.

---

## 11. Deployment Notes

1. Set a strong `SECRET_KEY` and `DEBUG=false` in environment variables.
2. Configure a managed MySQL instance (`DB_ENGINE=mysql`, `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`) and run `database/schema.sql`.
3. Deploy using the included `Procfile`:
   ```text
   web: gunicorn app:app
   ```
