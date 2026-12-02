"""Unified database layer supporting SQLite (default) and MySQL seamlessly."""

import logging
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterable, Optional

from flask import current_app
from werkzeug.security import generate_password_hash

from backend.config import Config

logger = logging.getLogger(__name__)

SQLITE_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    phone TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'trainer', 'admin')),
    is_active INTEGER NOT NULL DEFAULT 1,
    profile_bio TEXT,
    fitness_goal TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_users_role ON users (role);
CREATE INDEX IF NOT EXISTS idx_users_active ON users (is_active);

CREATE TABLE IF NOT EXISTS trainers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    specialization TEXT NOT NULL CHECK (specialization IN ('Yoga', 'Weight Loss', 'Cardio', 'Muscle Building', 'Other')),
    qualifications TEXT NOT NULL,
    certifications TEXT,
    experience_years INTEGER NOT NULL DEFAULT 0 CHECK (experience_years >= 0),
    session_fee REAL NOT NULL CHECK (session_fee >= 0),
    training_mode TEXT NOT NULL DEFAULT 'Both' CHECK (training_mode IN ('Online', 'In-person', 'Both')),
    bio TEXT,
    photo_url TEXT,
    location TEXT,
    verification_status TEXT NOT NULL DEFAULT 'Pending' CHECK (verification_status IN ('Pending', 'Verified', 'Rejected')),
    rating_avg REAL NOT NULL DEFAULT 0.00,
    review_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_trainers_spec ON trainers (specialization);
CREATE INDEX IF NOT EXISTS idx_trainers_mode ON trainers (training_mode);
CREATE INDEX IF NOT EXISTS idx_trainers_fee ON trainers (session_fee);
CREATE INDEX IF NOT EXISTS idx_trainers_verification ON trainers (verification_status);
CREATE INDEX IF NOT EXISTS idx_trainers_rating ON trainers (rating_avg);

CREATE TABLE IF NOT EXISTS availability_slots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trainer_id INTEGER NOT NULL,
    slot_date TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Available' CHECK (status IN ('Available', 'Booked', 'Blocked')),
    created_at TEXT NOT NULL,
    FOREIGN KEY (trainer_id) REFERENCES trainers (id) ON DELETE CASCADE,
    UNIQUE (trainer_id, slot_date, start_time, end_time)
);
CREATE INDEX IF NOT EXISTS idx_slots_trainer_date ON availability_slots (trainer_id, slot_date, status);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_code TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL,
    trainer_id INTEGER NOT NULL,
    slot_id INTEGER,
    booking_date TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    training_mode TEXT NOT NULL DEFAULT 'Online' CHECK (training_mode IN ('Online', 'In-person')),
    status TEXT NOT NULL DEFAULT 'Confirmed' CHECK (status IN ('Confirmed', 'Cancelled', 'Rescheduled', 'Completed')),
    session_fee REAL NOT NULL,
    notes TEXT,
    cancellation_reason TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (trainer_id) REFERENCES trainers (id) ON DELETE CASCADE,
    FOREIGN KEY (slot_id) REFERENCES availability_slots (id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_bookings_user ON bookings (user_id, status);
CREATE INDEX IF NOT EXISTS idx_bookings_trainer_dt ON bookings (trainer_id, booking_date, status);
CREATE INDEX IF NOT EXISTS idx_bookings_date ON bookings (booking_date);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    payment_code TEXT NOT NULL UNIQUE,
    booking_id INTEGER NOT NULL UNIQUE,
    user_id INTEGER NOT NULL,
    amount REAL NOT NULL,
    payment_method TEXT NOT NULL CHECK (payment_method IN ('UPI', 'Credit/Debit Card', 'Net Banking', 'Cash', 'Pay After Session')),
    payment_status TEXT NOT NULL DEFAULT 'Pending' CHECK (payment_status IN ('Paid', 'Pending', 'Failed')),
    is_simulated INTEGER NOT NULL DEFAULT 1,
    transaction_ref TEXT,
    paid_at TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_payments_user ON payments (user_id);
CREATE INDEX IF NOT EXISTS idx_payments_status ON payments (payment_status);

CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL UNIQUE,
    user_id INTEGER NOT NULL,
    trainer_id INTEGER NOT NULL,
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Visible' CHECK (status IN ('Visible', 'Hidden')),
    moderation_note TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (trainer_id) REFERENCES trainers (id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_reviews_trainer ON reviews (trainer_id, status);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    booking_id INTEGER,
    notif_type TEXT NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    is_read INTEGER NOT NULL DEFAULT 0,
    is_simulated INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_notifications_user_read ON notifications (user_id, is_read);

CREATE TABLE IF NOT EXISTS complaints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    booking_id INTEGER,
    subject TEXT NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open', 'In Progress', 'Resolved', 'Dismissed')),
    admin_response TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_complaints_status ON complaints (status);
"""


def _get_cfg(key: str, default: Any = None) -> Any:
    try:
        if current_app:
            return current_app.config.get(key, getattr(Config, key, default))
    except RuntimeError:
        pass
    return getattr(Config, key, default)


def _adapt_sql_for_mysql(sql: str) -> str:
    """Convert '?' placeholders outside single quotes to '%s' for PyMySQL."""
    out = []
    in_quote = False
    i = 0
    while i < len(sql):
        ch = sql[i]
        if ch == "'" and (i == 0 or sql[i - 1] != "\\"):
            in_quote = not in_quote
            out.append(ch)
        elif ch == "?" and not in_quote:
            out.append("%s")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


class DBConnection:
    """Thin adapter normalizing SQLite and PyMySQL cursor/row behavior."""

    def __init__(self, raw_conn: Any, engine: str):
        self.raw = raw_conn
        self.engine = engine

    def execute(self, sql: str, params: Optional[Iterable[Any]] = None):
        params_tuple = tuple(params) if params is not None else ()
        if self.engine == "mysql":
            cur = self.raw.cursor()
            cur.execute(_adapt_sql_for_mysql(sql), params_tuple)
            return cur
        cur = self.raw.cursor()
        cur.execute(sql, params_tuple)
        return cur

    def fetchone(self, sql: str, params: Optional[Iterable[Any]] = None) -> Optional[dict]:
        cur = self.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            return None
        return dict(row)

    def fetchall(self, sql: str, params: Optional[Iterable[Any]] = None) -> list[dict]:
        cur = self.execute(sql, params)
        rows = cur.fetchall()
        return [dict(r) for r in rows]

    def commit(self) -> None:
        self.raw.commit()

    def rollback(self) -> None:
        self.raw.rollback()

    def close(self) -> None:
        self.raw.close()


def _open_raw_connection() -> tuple[Any, str]:
    engine = str(_get_cfg("DB_ENGINE", "sqlite")).lower()
    if engine == "mysql":
        import pymysql
        import pymysql.cursors

        conn = pymysql.connect(
            host=_get_cfg("MYSQL_HOST", "localhost"),
            port=int(_get_cfg("MYSQL_PORT", 3306)),
            user=_get_cfg("MYSQL_USER", "root"),
            password=_get_cfg("MYSQL_PASSWORD", ""),
            database=_get_cfg("MYSQL_DATABASE", "ftbs_db"),
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False,
            ssl={"fake_flag_to_enable_tls":True},
        )
        return conn, "mysql"

    sqlite_path = _get_cfg("SQLITE_PATH", Config.SQLITE_PATH)
    Path(sqlite_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(sqlite_path, timeout=15.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn, "sqlite"


@contextmanager
def get_db(write: bool = False):
    """Context manager yielding DBConnection; uses atomic transactions on writes."""
    raw_conn, engine = _open_raw_connection()
    db = DBConnection(raw_conn, engine)
    try:
        if write:
            if engine == "sqlite":
                raw_conn.execute("BEGIN IMMEDIATE;")
            else:
                raw_conn.begin()
        yield db
        if write:
            db.commit()
    except Exception:
        if write:
            try:
                db.rollback()
            except Exception:
                pass
        raise
    finally:
        db.close()


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def seed_demo_data(db: DBConnection) -> None:
    """Populate realistic demo records when the users table is empty."""
    existing = db.fetchone("SELECT COUNT(*) AS cnt FROM users")
    if existing and int(existing["cnt"]) > 0:
        return

    ts = now_str()
    admin_hash = generate_password_hash("Admin@123", method="pbkdf2:sha256")
    trainer_hash = generate_password_hash("Trainer@123", method="pbkdf2:sha256")
    user_hash = generate_password_hash("User@123", method="pbkdf2:sha256")

    users_seed = [
        ("System Admin", "admin@ftbs.local", "9000000001", admin_hash, "admin", "FTBS Platform Administrator", "Platform Operations"),
        ("Aarav Sharma", "aarav.sharma@ftbs.local", "9811000002", trainer_hash, "trainer", "Ashtanga & Hatha Yoga specialist.", "Flexibility & Mindfulness"),
        ("Meera Nair", "meera.nair@ftbs.local", "9811000003", trainer_hash, "trainer", "Sustainable fat-loss and metabolic conditioning coach.", "Fat Loss"),
        ("Rohan Kapoor", "rohan.kapoor@ftbs.local", "9811000004", trainer_hash, "trainer", "Hypertrophy & strength progression coach.", "Muscle Gain"),
        ("Priya Menon", "priya.menon@ftbs.local", "9811000005", trainer_hash, "trainer", "HIIT, endurance & marathon conditioning coach.", "Cardio Endurance"),
        ("Vikram Joshi", "vikram.joshi@ftbs.local", "9811000006", trainer_hash, "trainer", "Pilates, functional mobility & posture correction.", "Mobility & Rehab"),
        ("Ananya Iyer", "ananya.iyer@ftbs.local", "9811000007", trainer_hash, "trainer", "Vinyasa flow & prenatal yoga instructor.", "Core & Balance"),
        ("Kabir Verma", "kabir.verma@ftbs.local", "9811000008", trainer_hash, "trainer", "Evidence-based body recomposition trainer.", "Body Recomposition"),
        ("Sneha Patel", "sneha.patel@ftbs.local", "9811000009", trainer_hash, "trainer", "Zumba, athletic agility & cardio conditioning.", "Stamina Boost"),
        ("Dev Malhotra", "dev.malhotra@ftbs.local", "9811000010", trainer_hash, "trainer", "Powerlifting & barbell strength coach.", "Strength"),
        ("Rahul Das", "rahul.das@ftbs.local", "9822000011", user_hash, "user", "Software engineering student building consistency.", "Lean Muscle & Core"),
        ("Neha Gupta", "neha.gupta@ftbs.local", "9822000012", user_hash, "user", "Morning runner aiming for 10K readiness.", "Endurance & Weight Loss"),
        ("Arjun Reddy", "arjun.reddy@ftbs.local", "9822000013", user_hash, "user", "Desk worker fixing posture and flexibility.", "Flexibility & Mobility"),
        ("Pooja Singh", "pooja.singh@ftbs.local", "9822000014", user_hash, "user", "Beginner exploring guided yoga & cardio.", "General Fitness"),
        ("Siddharth Rao", "siddharth.rao@ftbs.local", "9822000015", user_hash, "user", "Strength enthusiast tracking weekly workouts.", "Muscle Building"),
    ]

    user_ids = {}
    for name, email, phone, pwd_hash, role, bio, goal in users_seed:
        cur = db.execute(
            """INSERT INTO users (name, email, phone, password_hash, role, is_active, profile_bio, fitness_goal, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?, ?)""",
            (name, email, phone, pwd_hash, role, bio, goal, ts, ts),
        )
        user_ids[email] = cur.lastrowid

    trainers_seed = [
        ("aarav.sharma@ftbs.local", "Yoga", "B.Sc. Yogic Science, 500-Hr RYT", "Yoga Alliance RYT-500, Pranayama Mastery", 7, 600.0, "Both",
         "Blends traditional Ashtanga alignment with breathwork for stress relief and joint longevity.",
         "https://images.unsplash.com/photo-1544367567-0f2fcb009e0b?auto=format&fit=crop&w=600&q=80", "Bengaluru", "Verified", 5.0, 2),
        ("meera.nair@ftbs.local", "Weight Loss", "B.P.Ed., Certified Nutrition Specialist", "ACE CPT, Precision Nutrition Level 1", 6, 850.0, "Online",
         "Designs sustainable calorie-smart workouts and progressive HIIT circuits for lasting fat loss.",
         "https://images.unsplash.com/photo-1518611012118-696072aa579a?auto=format&fit=crop&w=600&q=80", "Mumbai", "Verified", 5.0, 1),
        ("rohan.kapoor@ftbs.local", "Muscle Building", "M.Sc. Sports Biomechanics", "NSCA-CSCS, K11 Certified Personal Trainer", 9, 1400.0, "In-person",
         "Structured hypertrophy programming with biomechanics-backed form coaching and progressive overload.",
         "https://images.unsplash.com/photo-1583454110551-21f2fa2afe61?auto=format&fit=crop&w=600&q=80", "Delhi NCR", "Verified", 5.0, 1),
        ("priya.menon@ftbs.local", "Cardio", "Diploma in Athletic Conditioning", "ACSM CPT, Marathon Endurance Specialist", 5, 500.0, "Both",
         "Heart-rate zone training, sprint intervals, and stamina programs tailored to every fitness level.",
         "https://images.unsplash.com/photo-1571019614242-c5c5dee9f50b?auto=format&fit=crop&w=600&q=80", "Hyderabad", "Verified", 0.0, 0),
        ("vikram.joshi@ftbs.local", "Other", "BPT (Bachelor of Physiotherapy)", "STOTT Pilates Certified, FRC Mobility", 8, 1200.0, "Both",
         "Focuses on Pilates core stability, spinal health, and athletic mobility for pain-free movement.",
         "https://images.unsplash.com/photo-1534438327276-14e5300c3a48?auto=format&fit=crop&w=600&q=80", "Pune", "Verified", 0.0, 0),
        ("ananya.iyer@ftbs.local", "Yoga", "M.A. Yoga & Wellness", "RYT-200, Prenatal & Restorative Yoga", 4, 400.0, "Online",
         "Mindful Vinyasa flows designed for beginners, busy professionals, and evening wind-down routines.",
         "https://images.unsplash.com/photo-1599901860904-17e6ed7083a0?auto=format&fit=crop&w=600&q=80", "Chennai", "Verified", 0.0, 0),
        ("kabir.verma@ftbs.local", "Weight Loss", "Certified Strength & Conditioning Coach", "ISSA CPT, Kettlebell Level 2", 3, 350.0, "In-person",
         "Budget-friendly metabolic conditioning and kettlebell circuits for college students and beginners.",
         "https://images.unsplash.com/photo-1567013127542-490d757e51fc?auto=format&fit=crop&w=600&q=80", "Kolkata", "Verified", 0.0, 0),
        ("sneha.patel@ftbs.local", "Cardio", "B.Sc. Exercise Science", "NASM CPT, Licensed Zumba & Dance Fitness", 6, 750.0, "Both",
         "High-energy cardio, functional plyometrics, and rhythm-based conditioning that keeps workouts fun.",
         "https://images.unsplash.com/photo-1594381898411-846e7d193883?auto=format&fit=crop&w=600&q=80", "Ahmedabad", "Verified", 0.0, 0),
        ("dev.malhotra@ftbs.local", "Muscle Building", "Certified Barbell & Powerlifting Coach", "IPF Level 1 Coach, First Aid & CPR", 4, 1500.0, "In-person",
         "Competitive squat, bench, and deadlift technique coaching with periodized strength blocks.",
         "https://images.unsplash.com/photo-1526506118085-60ce8714f8c5?auto=format&fit=crop&w=600&q=80", "Bengaluru", "Pending", 0.0, 0),
    ]

    trainer_ids = {}
    for email, spec, qual, certs, exp, fee, mode, bio, photo, loc, v_stat, r_avg, r_cnt in trainers_seed:
        cur = db.execute(
            """INSERT INTO trainers
               (user_id, specialization, qualifications, certifications, experience_years, session_fee,
                training_mode, bio, photo_url, location, verification_status, rating_avg, review_count, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_ids[email], spec, qual, certs, exp, fee, mode, bio, photo, loc, v_stat, r_avg, r_cnt, ts, ts),
        )
        trainer_ids[email] = cur.lastrowid

    today = datetime.now().date()
    daily_times = [("07:00", "08:00"), ("10:00", "11:00"), ("18:00", "19:00")]
    slot_lookup = {}
    for email, t_id in trainer_ids.items():
        if email == "dev.malhotra@ftbs.local":
            continue
        for day_offset in range(1, 15):
            s_date = (today + timedelta(days=day_offset)).strftime("%Y-%m-%d")
            for st, et in daily_times:
                cur = db.execute(
                    """INSERT INTO availability_slots (trainer_id, slot_date, start_time, end_time, status, created_at)
                       VALUES (?, ?, ?, ?, 'Available', ?)""",
                    (t_id, s_date, st, et, ts),
                )
                slot_lookup[(t_id, s_date, st)] = cur.lastrowid

    # Past slots + completed bookings
    past_specs = [
        ("rahul.das@ftbs.local", "aarav.sharma@ftbs.local", -5, "07:00", "08:00", "Online", "Completed", 600.0, "Morning flexibility session"),
        ("arjun.reddy@ftbs.local", "aarav.sharma@ftbs.local", -3, "18:00", "19:00", "In-person", "Completed", 600.0, "Back mobility & posture"),
        ("neha.gupta@ftbs.local", "meera.nair@ftbs.local", -4, "10:00", "11:00", "Online", "Completed", 850.0, "Fat loss starter plan"),
        ("siddharth.rao@ftbs.local", "rohan.kapoor@ftbs.local", -2, "07:00", "08:00", "In-person", "Completed", 1400.0, "Compound lift form check"),
        ("pooja.singh@ftbs.local", "priya.menon@ftbs.local", -1, "18:00", "19:00", "Online", "Completed", 500.0, "Beginner HIIT endurance"),
    ]
    booking_ids = []
    for idx, (u_email, t_email, d_off, st, et, mode, b_stat, fee, notes) in enumerate(past_specs, start=1):
        s_date = (today + timedelta(days=d_off)).strftime("%Y-%m-%d")
        t_id = trainer_ids[t_email]
        cur_s = db.execute(
            """INSERT INTO availability_slots (trainer_id, slot_date, start_time, end_time, status, created_at)
               VALUES (?, ?, ?, ?, 'Booked', ?)""",
            (t_id, s_date, st, et, ts),
        )
        s_id = cur_s.lastrowid
        b_code = f"FTBS-{today.year}-{idx:05d}"
        cur_b = db.execute(
            """INSERT INTO bookings
               (booking_code, user_id, trainer_id, slot_id, booking_date, start_time, end_time,
                training_mode, status, session_fee, notes, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (b_code, user_ids[u_email], t_id, s_id, s_date, st, et, mode, b_stat, fee, notes, ts, ts),
        )
        booking_ids.append(cur_b.lastrowid)

    # Two upcoming confirmed bookings
    d1 = (today + timedelta(days=1)).strftime("%Y-%m-%d")
    d2 = (today + timedelta(days=2)).strftime("%Y-%m-%d")
    s6 = slot_lookup[(trainer_ids["aarav.sharma@ftbs.local"], d1, "07:00")]
    s7 = slot_lookup[(trainer_ids["rohan.kapoor@ftbs.local"], d2, "18:00")]
    db.execute("UPDATE availability_slots SET status = 'Booked' WHERE id IN (?, ?)", (s6, s7))

    cur_b6 = db.execute(
        """INSERT INTO bookings
           (booking_code, user_id, trainer_id, slot_id, booking_date, start_time, end_time,
            training_mode, status, session_fee, notes, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, '07:00', '08:00', 'Online', 'Confirmed', 600.0, 'Follow-up Ashtanga flow', ?, ?)""",
        (f"FTBS-{today.year}-00006", user_ids["rahul.das@ftbs.local"], trainer_ids["aarav.sharma@ftbs.local"], s6, d1, ts, ts),
    )
    b6_id = cur_b6.lastrowid
    cur_b7 = db.execute(
        """INSERT INTO bookings
           (booking_code, user_id, trainer_id, slot_id, booking_date, start_time, end_time,
            training_mode, status, session_fee, notes, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, '18:00', '19:00', 'In-person', 'Confirmed', 1400.0, 'Upper body strength', ?, ?)""",
        (f"FTBS-{today.year}-00007", user_ids["neha.gupta@ftbs.local"], trainer_ids["rohan.kapoor@ftbs.local"], s7, d2, ts, ts),
    )
    b7_id = cur_b7.lastrowid

    payments_seed = [
        (f"PAY-{today.year}-00001", booking_ids[0], user_ids["rahul.das@ftbs.local"], 600.0, "UPI", "Paid", "SIM-UPI-10001", ts),
        (f"PAY-{today.year}-00002", booking_ids[1], user_ids["arjun.reddy@ftbs.local"], 600.0, "Credit/Debit Card", "Paid", "SIM-CRD-10002", ts),
        (f"PAY-{today.year}-00003", booking_ids[2], user_ids["neha.gupta@ftbs.local"], 850.0, "Net Banking", "Paid", "SIM-NBK-10003", ts),
        (f"PAY-{today.year}-00004", booking_ids[3], user_ids["siddharth.rao@ftbs.local"], 1400.0, "UPI", "Paid", "SIM-UPI-10004", ts),
        (f"PAY-{today.year}-00005", booking_ids[4], user_ids["pooja.singh@ftbs.local"], 500.0, "Pay After Session", "Pending", "SIM-PAS-10005", None),
        (f"PAY-{today.year}-00006", b6_id, user_ids["rahul.das@ftbs.local"], 600.0, "UPI", "Paid", "SIM-UPI-10006", ts),
    ]
    for p_code, b_id, u_id, amt, method, p_stat, ref, p_at in payments_seed:
        db.execute(
            """INSERT INTO payments
               (payment_code, booking_id, user_id, amount, payment_method, payment_status, is_simulated, transaction_ref, paid_at, created_at)
               VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?)""",
            (p_code, b_id, u_id, amt, method, p_stat, ref, p_at, ts),
        )

    reviews_seed = [
        (booking_ids[0], user_ids["rahul.das@ftbs.local"], trainer_ids["aarav.sharma@ftbs.local"], 5,
         "Aarav explained every posture clearly and tailored breathing cues for beginners."),
        (booking_ids[1], user_ids["arjun.reddy@ftbs.local"], trainer_ids["aarav.sharma@ftbs.local"], 5,
         "My lower back stiffness dropped dramatically after just one guided mobility flow."),
        (booking_ids[2], user_ids["neha.gupta@ftbs.local"], trainer_ids["meera.nair@ftbs.local"], 5,
         "Meera gave a realistic workout cadence plus actionable habit targets. Highly recommend!"),
        (booking_ids[3], user_ids["siddharth.rao@ftbs.local"], trainer_ids["rohan.kapoor@ftbs.local"], 5,
         "Rohan corrected my deadlift bracing immediately. Worth every rupee."),
    ]
    for b_id, u_id, t_id, rating, comment in reviews_seed:
        db.execute(
            """INSERT INTO reviews (booking_id, user_id, trainer_id, rating, comment, status, created_at)
               VALUES (?, ?, ?, ?, ?, 'Visible', ?)""",
            (b_id, u_id, t_id, rating, comment, ts),
        )

    notifications_seed = [
        (user_ids["rahul.das@ftbs.local"], b6_id, "booking_confirmed", f"Booking Confirmed (FTBS-{today.year}-00006)",
         f"Your Yoga session with Aarav Sharma is confirmed for {d1} at 07:00.", 0, 0),
        (user_ids["rahul.das@ftbs.local"], booking_ids[0], "payment_update", "Simulated Payment Paid",
         f"Simulated UPI payment of Rs. 600.00 for FTBS-{today.year}-00001 succeeded.", 1, 1),
        (user_ids["neha.gupta@ftbs.local"], b7_id, "booking_confirmed", f"Booking Confirmed (FTBS-{today.year}-00007)",
         f"Your Muscle Building session with Rohan Kapoor is confirmed for {d2} at 18:00.", 0, 0),
        (user_ids["pooja.singh@ftbs.local"], booking_ids[4], "payment_update", "Pay After Session Pending",
         f"Your booking FTBS-{today.year}-00005 is marked Completed. Please settle Rs. 500.00.", 0, 1),
    ]
    for u_id, b_id, n_type, title, msg, is_read, is_sim in notifications_seed:
        db.execute(
            """INSERT INTO notifications (user_id, booking_id, notif_type, title, message, is_read, is_simulated, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (u_id, b_id, n_type, title, msg, is_read, is_sim, ts),
        )

    db.execute(
        """INSERT INTO complaints (user_id, booking_id, subject, description, status, admin_response, created_at, updated_at)
           VALUES (?, ?, 'Audio echo during online cardio session',
                   'Experienced brief audio echo in the first 5 minutes of the online video call.',
                   'Open', NULL, ?, ?)""",
        (user_ids["pooja.singh@ftbs.local"], booking_ids[4], ts, ts),
    )


def init_db(auto_seed: Optional[bool] = None) -> None:
    """Initialize SQLite schema (or verify MySQL connection) and optionally seed demo data."""
    engine = str(_get_cfg("DB_ENGINE", "sqlite")).lower()
    should_seed = _get_cfg("AUTO_SEED", True) if auto_seed is None else auto_seed

    if engine == "sqlite":
        raw_conn, _ = _open_raw_connection()
        try:
            raw_conn.executescript(SQLITE_SCHEMA_SQL)
            raw_conn.commit()
        finally:
            raw_conn.close()

    if should_seed:
        with get_db(write=True) as db:
            seed_demo_data(db)
