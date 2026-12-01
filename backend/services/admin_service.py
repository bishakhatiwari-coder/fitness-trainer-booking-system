"""Administrator management, analytics charts, moderation, and CSV report service."""

import csv
import io
from datetime import datetime

from backend.db import get_db, now_str
from backend.services.auth_service import ServiceError
from backend.services.notification_service import create_notification
from backend.services.review_service import recalculate_trainer_rating
from backend.validators import COMPLAINT_STATUSES, validate_date_str


def get_dashboard_overview() -> dict:
    with get_db() as db:
        users_cnt = db.fetchone("SELECT COUNT(*) AS cnt FROM users WHERE role = 'user'")["cnt"]
        trainers_cnt = db.fetchone("SELECT COUNT(*) AS cnt FROM trainers")["cnt"]
        pending_trainers = db.fetchone(
            "SELECT COUNT(*) AS cnt FROM trainers WHERE verification_status = 'Pending'"
        )["cnt"]
        bookings_cnt = db.fetchone("SELECT COUNT(*) AS cnt FROM bookings")["cnt"]
        revenue_row = db.fetchone(
            "SELECT COALESCE(SUM(amount), 0) AS total FROM payments WHERE payment_status = 'Paid'"
        )
        open_complaints = db.fetchone(
            "SELECT COUNT(*) AS cnt FROM complaints WHERE status IN ('Open', 'In Progress')"
        )["cnt"]

        bookings_by_status = db.fetchall(
            "SELECT status, COUNT(*) AS count FROM bookings GROUP BY status"
        )
        bookings_by_spec = db.fetchall(
            """SELECT t.specialization, COUNT(b.id) AS count
               FROM trainers t
               LEFT JOIN bookings b ON b.trainer_id = t.id
               GROUP BY t.specialization"""
        )
        revenue_by_method = db.fetchall(
            """SELECT payment_method, COALESCE(SUM(amount), 0) AS total, COUNT(*) AS count
               FROM payments
               WHERE payment_status = 'Paid'
               GROUP BY payment_method"""
        )
        bookings_trend = db.fetchall(
            """SELECT booking_date, COUNT(*) AS count
               FROM bookings
               GROUP BY booking_date
               ORDER BY booking_date ASC
               LIMIT 14"""
        )

    return {
        "metrics": {
            "total_users": int(users_cnt),
            "total_trainers": int(trainers_cnt),
            "pending_verifications": int(pending_trainers),
            "total_bookings": int(bookings_cnt),
            "total_revenue": float(revenue_row["total"] or 0),
            "open_complaints": int(open_complaints),
        },
        "charts": {
            "bookings_by_status": bookings_by_status,
            "bookings_by_specialization": bookings_by_spec,
            "revenue_by_method": revenue_by_method,
            "bookings_trend": bookings_trend,
        },
    }


def list_all_users() -> list[dict]:
    with get_db() as db:
        return db.fetchall(
            """SELECT id, name, email, phone, role, is_active, fitness_goal, created_at
               FROM users
               WHERE role = 'user'
               ORDER BY id DESC"""
        )


def toggle_user_active(user_id: int, is_active: bool) -> dict:
    with get_db(write=True) as db:
        user = db.fetchone("SELECT id, role FROM users WHERE id = ?", (user_id,))
        if not user:
            raise ServiceError("User not found.", 404)
        if user["role"] == "admin":
            raise ServiceError("Cannot deactivate an administrator account.", 400)
        db.execute(
            "UPDATE users SET is_active = ?, updated_at = ? WHERE id = ?",
            (1 if is_active else 0, now_str(), user_id),
        )
        return db.fetchone(
            "SELECT id, name, email, phone, role, is_active, created_at FROM users WHERE id = ?",
            (user_id,),
        )


def list_all_trainers() -> list[dict]:
    with get_db() as db:
        return db.fetchall(
            """SELECT t.*, u.name, u.email, u.phone, u.is_active
               FROM trainers t
               JOIN users u ON t.user_id = u.id
               ORDER BY CASE t.verification_status WHEN 'Pending' THEN 0 WHEN 'Verified' THEN 1 ELSE 2 END, t.id DESC"""
        )


def verify_trainer(trainer_id: int, status: str) -> dict:
    if status not in ("Verified", "Rejected", "Pending"):
        raise ServiceError("Verification status must be Verified, Rejected, or Pending.", 400)
    with get_db(write=True) as db:
        trainer = db.fetchone("SELECT * FROM trainers WHERE id = ?", (trainer_id,))
        if not trainer:
            raise ServiceError("Trainer not found.", 404)
        db.execute(
            "UPDATE trainers SET verification_status = ?, updated_at = ? WHERE id = ?",
            (status, now_str(), trainer_id),
        )
        create_notification(
            db,
            user_id=trainer["user_id"],
            notif_type="trainer_verification",
            title=f"Trainer Verification Status: {status}",
            message=f"An administrator updated your trainer profile verification status to {status}.",
        )
        return db.fetchone(
            """SELECT t.*, u.name, u.email, u.phone, u.is_active
               FROM trainers t JOIN users u ON t.user_id = u.id WHERE t.id = ?""",
            (trainer_id,),
        )


def list_all_bookings() -> list[dict]:
    with get_db() as db:
        return db.fetchall(
            """SELECT b.*, u.name AS user_name, u.email AS user_email,
                      tu.name AS trainer_name, t.specialization,
                      p.payment_status, p.payment_method
               FROM bookings b
               JOIN users u ON b.user_id = u.id
               JOIN trainers t ON b.trainer_id = t.id
               JOIN users tu ON t.user_id = tu.id
               LEFT JOIN payments p ON p.booking_id = b.id
               ORDER BY b.id DESC"""
        )


def update_booking_status_admin(booking_id: int, status: str) -> dict:
    if status not in ("Confirmed", "Cancelled", "Rescheduled", "Completed"):
        raise ServiceError("Invalid booking status.", 400)
    with get_db(write=True) as db:
        booking = db.fetchone("SELECT * FROM bookings WHERE id = ?", (booking_id,))
        if not booking:
            raise ServiceError("Booking not found.", 404)
        db.execute(
            "UPDATE bookings SET status = ?, updated_at = ? WHERE id = ?",
            (status, now_str(), booking_id),
        )
        if status == "Cancelled" and booking["slot_id"]:
            db.execute("UPDATE availability_slots SET status = 'Available' WHERE id = ?", (booking["slot_id"],))
        return db.fetchone("SELECT * FROM bookings WHERE id = ?", (booking_id,))


def list_all_payments() -> list[dict]:
    with get_db() as db:
        return db.fetchall(
            """SELECT p.*, b.booking_code, b.booking_date, u.name AS user_name, u.email AS user_email
               FROM payments p
               JOIN bookings b ON p.booking_id = b.id
               JOIN users u ON p.user_id = u.id
               ORDER BY p.id DESC"""
        )


def update_payment_status_admin(payment_id: int, status: str) -> dict:
    if status not in ("Paid", "Pending", "Failed"):
        raise ServiceError("Payment status must be Paid, Pending, or Failed.", 400)
    ts = now_str()
    with get_db(write=True) as db:
        payment = db.fetchone("SELECT * FROM payments WHERE id = ?", (payment_id,))
        if not payment:
            raise ServiceError("Payment record not found.", 404)
        paid_at = ts if status == "Paid" else None
        db.execute(
            "UPDATE payments SET payment_status = ?, paid_at = ? WHERE id = ?",
            (status, paid_at, payment_id),
        )
        return db.fetchone("SELECT * FROM payments WHERE id = ?", (payment_id,))


def list_all_reviews_admin() -> list[dict]:
    with get_db() as db:
        return db.fetchall(
            """SELECT r.*, u.name AS user_name, tu.name AS trainer_name, b.booking_code
               FROM reviews r
               JOIN users u ON r.user_id = u.id
               JOIN trainers t ON r.trainer_id = t.id
               JOIN users tu ON t.user_id = tu.id
               JOIN bookings b ON r.booking_id = b.id
               ORDER BY r.id DESC"""
        )


def moderate_review(review_id: int, status: str, note: str = "") -> dict:
    if status not in ("Visible", "Hidden"):
        raise ServiceError("Review status must be Visible or Hidden.", 400)
    with get_db(write=True) as db:
        review = db.fetchone("SELECT * FROM reviews WHERE id = ?", (review_id,))
        if not review:
            raise ServiceError("Review not found.", 404)
        db.execute(
            "UPDATE reviews SET status = ?, moderation_note = ? WHERE id = ?",
            (status, note.strip() or None, review_id),
        )
        recalculate_trainer_rating(db, review["trainer_id"])
        return db.fetchone("SELECT * FROM reviews WHERE id = ?", (review_id,))


def delete_review_admin(review_id: int) -> None:
    with get_db(write=True) as db:
        review = db.fetchone("SELECT * FROM reviews WHERE id = ?", (review_id,))
        if not review:
            raise ServiceError("Review not found.", 404)
        db.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
        recalculate_trainer_rating(db, review["trainer_id"])


def list_all_complaints() -> list[dict]:
    with get_db() as db:
        return db.fetchall(
            """SELECT c.*, u.name AS user_name, u.email AS user_email, b.booking_code
               FROM complaints c
               JOIN users u ON c.user_id = u.id
               LEFT JOIN bookings b ON c.booking_id = b.id
               ORDER BY c.id DESC"""
        )


def update_complaint_admin(complaint_id: int, status: str, admin_response: str = "") -> dict:
    if status not in COMPLAINT_STATUSES:
        raise ServiceError("Invalid complaint status.", 400)
    with get_db(write=True) as db:
        complaint = db.fetchone("SELECT * FROM complaints WHERE id = ?", (complaint_id,))
        if not complaint:
            raise ServiceError("Complaint not found.", 404)
        db.execute(
            "UPDATE complaints SET status = ?, admin_response = ?, updated_at = ? WHERE id = ?",
            (status, admin_response.strip() or None, now_str(), complaint_id),
        )
        create_notification(
            db,
            user_id=complaint["user_id"],
            booking_id=complaint["booking_id"],
            notif_type="complaint_update",
            title=f"Complaint Update: {complaint['subject']}",
            message=f"Status updated to {status}." + (f" Response: {admin_response.strip()}" if admin_response.strip() else ""),
        )
        return db.fetchone("SELECT * FROM complaints WHERE id = ?", (complaint_id,))


def generate_report(report_type: str, start_date: str = "", end_date: str = "") -> dict:
    valid_types = {"bookings", "payments", "users", "trainers"}
    if report_type not in valid_types:
        raise ServiceError("Invalid report type. Choose bookings, payments, users, or trainers.", 400)

    if start_date:
        err = validate_date_str(start_date, "start_date")
        if err:
            raise ServiceError(err, 400)
    if end_date:
        err = validate_date_str(end_date, "end_date")
        if err:
            raise ServiceError(err, 400)
    if start_date and end_date:
        d1 = datetime.strptime(start_date, "%Y-%m-%d")
        d2 = datetime.strptime(end_date, "%Y-%m-%d")
        if d1 > d2:
            raise ServiceError("Invalid date range: start date cannot be after end date.", 400)

    with get_db() as db:
        if report_type == "bookings":
            sql = """
                SELECT b.booking_code, b.booking_date, b.start_time, b.end_time, b.training_mode,
                       b.status, b.session_fee, u.name AS client_name, tu.name AS trainer_name,
                       t.specialization, b.created_at
                FROM bookings b
                JOIN users u ON b.user_id = u.id
                JOIN trainers t ON b.trainer_id = t.id
                JOIN users tu ON t.user_id = tu.id
                WHERE 1=1
            """
            params = []
            if start_date:
                sql += " AND b.booking_date >= ?"
                params.append(start_date)
            if end_date:
                sql += " AND b.booking_date <= ?"
                params.append(end_date)
            sql += " ORDER BY b.booking_date DESC, b.id DESC"
            rows = db.fetchall(sql, params)
            columns = ["booking_code", "booking_date", "start_time", "end_time", "training_mode", "status", "session_fee", "client_name", "trainer_name", "specialization", "created_at"]

        elif report_type == "payments":
            sql = """
                SELECT p.payment_code, b.booking_code, u.name AS client_name, p.amount,
                       p.payment_method, p.payment_status, p.transaction_ref, p.paid_at, p.created_at
                FROM payments p
                JOIN bookings b ON p.booking_id = b.id
                JOIN users u ON p.user_id = u.id
                WHERE 1=1
            """
            params = []
            if start_date:
                sql += " AND SUBSTR(p.created_at, 1, 10) >= ?"
                params.append(start_date)
            if end_date:
                sql += " AND SUBSTR(p.created_at, 1, 10) <= ?"
                params.append(end_date)
            sql += " ORDER BY p.id DESC"
            rows = db.fetchall(sql, params)
            columns = ["payment_code", "booking_code", "client_name", "amount", "payment_method", "payment_status", "transaction_ref", "paid_at", "created_at"]

        elif report_type == "users":
            sql = """
                SELECT u.id, u.name, u.email, u.phone, u.is_active, u.fitness_goal,
                       COUNT(b.id) AS total_bookings, u.created_at
                FROM users u
                LEFT JOIN bookings b ON b.user_id = u.id
                WHERE u.role = 'user'
            """
            params = []
            if start_date:
                sql += " AND SUBSTR(u.created_at, 1, 10) >= ?"
                params.append(start_date)
            if end_date:
                sql += " AND SUBSTR(u.created_at, 1, 10) <= ?"
                params.append(end_date)
            sql += " GROUP BY u.id, u.name, u.email, u.phone, u.is_active, u.fitness_goal, u.created_at ORDER BY u.id DESC"
            rows = db.fetchall(sql, params)
            columns = ["id", "name", "email", "phone", "is_active", "fitness_goal", "total_bookings", "created_at"]

        else:  # trainers
            sql = """
                SELECT t.id, u.name, u.email, t.specialization, t.experience_years, t.session_fee,
                       t.training_mode, t.verification_status, t.rating_avg, t.review_count,
                       COUNT(b.id) AS total_bookings, t.created_at
                FROM trainers t
                JOIN users u ON t.user_id = u.id
                LEFT JOIN bookings b ON b.trainer_id = t.id
                WHERE 1=1
            """
            params = []
            if start_date:
                sql += " AND SUBSTR(t.created_at, 1, 10) >= ?"
                params.append(start_date)
            if end_date:
                sql += " AND SUBSTR(t.created_at, 1, 10) <= ?"
                params.append(end_date)
            sql += " GROUP BY t.id, u.name, u.email, t.specialization, t.experience_years, t.session_fee, t.training_mode, t.verification_status, t.rating_avg, t.review_count, t.created_at ORDER BY t.id DESC"
            rows = db.fetchall(sql, params)
            columns = ["id", "name", "email", "specialization", "experience_years", "session_fee", "training_mode", "verification_status", "rating_avg", "review_count", "total_bookings", "created_at"]

    return {"report_type": report_type, "columns": columns, "rows": rows}


def report_to_csv(report: dict) -> str:
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=report["columns"], extrasaction="ignore")
    writer.writeheader()
    for row in report["rows"]:
        writer.writerow(row)
    return output.getvalue()
