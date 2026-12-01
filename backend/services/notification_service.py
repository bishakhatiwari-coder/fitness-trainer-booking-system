"""In-app notification and simulated reminder service."""

from datetime import datetime, timedelta
from typing import Optional

from backend.db import DBConnection, get_db, now_str


def create_notification(
    db: DBConnection,
    user_id: int,
    notif_type: str,
    title: str,
    message: str,
    booking_id: Optional[int] = None,
    is_simulated: bool = False,
) -> int:
    cur = db.execute(
        """INSERT INTO notifications (user_id, booking_id, notif_type, title, message, is_read, is_simulated, created_at)
           VALUES (?, ?, ?, ?, ?, 0, ?, ?)""",
        (user_id, booking_id, notif_type, title, message, 1 if is_simulated else 0, now_str()),
    )
    return cur.lastrowid


def generate_due_reminders_for_user(user_id: int) -> int:
    """Simulated reminder check: create reminders for bookings starting within 24 hours."""
    now = datetime.now()
    cutoff = now + timedelta(hours=24)
    created = 0

    with get_db(write=True) as db:
        rows = db.fetchall(
            """SELECT b.id, b.booking_code, b.booking_date, b.start_time, u.name AS trainer_name
               FROM bookings b
               JOIN trainers t ON b.trainer_id = t.id
               JOIN users u ON t.user_id = u.id
               WHERE b.user_id = ? AND b.status IN ('Confirmed', 'Rescheduled')""",
            (user_id,),
        )
        for row in rows:
            session_dt = datetime.strptime(f"{row['booking_date']} {row['start_time']}", "%Y-%m-%d %H:%M")
            if now <= session_dt <= cutoff:
                exists = db.fetchone(
                    "SELECT id FROM notifications WHERE user_id = ? AND booking_id = ? AND notif_type = 'session_reminder'",
                    (user_id, row["id"]),
                )
                if not exists:
                    create_notification(
                        db,
                        user_id=user_id,
                        booking_id=row["id"],
                        notif_type="session_reminder",
                        title=f"Upcoming Session Reminder ({row['booking_code']})",
                        message=f"[Simulated Reminder] Your session with {row['trainer_name']} starts on {row['booking_date']} at {row['start_time']}.",
                        is_simulated=True,
                    )
                    created += 1
    return created


def generate_all_due_reminders() -> int:
    """Admin/demo trigger: generate simulated 24-hour reminders across all users."""
    now = datetime.now()
    cutoff = now + timedelta(hours=24)
    created = 0

    with get_db(write=True) as db:
        rows = db.fetchall(
            """SELECT b.id, b.user_id, b.booking_code, b.booking_date, b.start_time, tu.name AS trainer_name
               FROM bookings b
               JOIN trainers t ON b.trainer_id = t.id
               JOIN users tu ON t.user_id = tu.id
               WHERE b.status IN ('Confirmed', 'Rescheduled')"""
        )
        for row in rows:
            session_dt = datetime.strptime(f"{row['booking_date']} {row['start_time']}", "%Y-%m-%d %H:%M")
            if now <= session_dt <= cutoff:
                exists = db.fetchone(
                    "SELECT id FROM notifications WHERE user_id = ? AND booking_id = ? AND notif_type = 'session_reminder'",
                    (row["user_id"], row["id"]),
                )
                if not exists:
                    create_notification(
                        db,
                        user_id=row["user_id"],
                        booking_id=row["id"],
                        notif_type="session_reminder",
                        title=f"Upcoming Session Reminder ({row['booking_code']})",
                        message=f"[Simulated Reminder] Your session with {row['trainer_name']} starts on {row['booking_date']} at {row['start_time']}.",
                        is_simulated=True,
                    )
                    created += 1
    return created


def list_notifications(user_id: int) -> dict:
    generate_due_reminders_for_user(user_id)
    with get_db() as db:
        items = db.fetchall(
            """SELECT id, user_id, booking_id, notif_type, title, message, is_read, is_simulated, created_at
               FROM notifications
               WHERE user_id = ?
               ORDER BY id DESC""",
            (user_id,),
        )
        unread = sum(1 for item in items if not item["is_read"])
    return {"notifications": items, "unread_count": unread}


def get_unread_count(user_id: int) -> int:
    with get_db() as db:
        row = db.fetchone("SELECT COUNT(*) AS cnt FROM notifications WHERE user_id = ? AND is_read = 0", (user_id,))
    return int(row["cnt"]) if row else 0


def mark_notification_read(user_id: int, notif_id: int) -> bool:
    with get_db(write=True) as db:
        cur = db.execute(
            "UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?",
            (notif_id, user_id),
        )
        return cur.rowcount > 0


def mark_all_read(user_id: int) -> int:
    with get_db(write=True) as db:
        cur = db.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ? AND is_read = 0", (user_id,))
        return cur.rowcount
