"""User profile and complaint management service."""

from backend.db import get_db, now_str
from backend.services.auth_service import ServiceError
from backend.validators import validate_phone, validate_required_fields


def get_user_profile(user_id: int) -> dict:
    with get_db() as db:
        user = db.fetchone(
            "SELECT id, name, email, phone, role, is_active, profile_bio, fitness_goal, created_at, updated_at FROM users WHERE id = ?",
            (user_id,),
        )
    if not user:
        raise ServiceError("User not found.", 404)
    return user


def update_user_profile(user_id: int, data: dict) -> dict:
    err = validate_required_fields(data, ["name", "phone"])
    if err:
        raise ServiceError(err, 400)

    name = data["name"].strip()
    phone = data["phone"].strip()
    phone_err = validate_phone(phone)
    if phone_err:
        raise ServiceError(phone_err, 400)

    profile_bio = (data.get("profile_bio") or "").strip() or None
    fitness_goal = (data.get("fitness_goal") or "").strip() or None

    with get_db(write=True) as db:
        db.execute(
            """UPDATE users SET name = ?, phone = ?, profile_bio = ?, fitness_goal = ?, updated_at = ?
               WHERE id = ?""",
            (name, phone, profile_bio, fitness_goal, now_str(), user_id),
        )
        user = db.fetchone(
            "SELECT id, name, email, phone, role, is_active, profile_bio, fitness_goal, created_at, updated_at FROM users WHERE id = ?",
            (user_id,),
        )
    return user


def create_complaint(user_id: int, data: dict) -> dict:
    err = validate_required_fields(data, ["subject", "description"])
    if err:
        raise ServiceError(err, 400)

    subject = data["subject"].strip()
    description = data["description"].strip()
    booking_id = data.get("booking_id")

    ts = now_str()
    with get_db(write=True) as db:
        if booking_id:
            booking = db.fetchone("SELECT id, user_id FROM bookings WHERE id = ?", (booking_id,))
            if not booking or booking["user_id"] != user_id:
                raise ServiceError("Selected booking was not found for your account.", 404)

        cur = db.execute(
            """INSERT INTO complaints (user_id, booking_id, subject, description, status, created_at, updated_at)
               VALUES (?, ?, ?, ?, 'Open', ?, ?)""",
            (user_id, booking_id or None, subject, description, ts, ts),
        )
        complaint = db.fetchone("SELECT * FROM complaints WHERE id = ?", (cur.lastrowid,))
    return complaint


def list_user_complaints(user_id: int) -> list[dict]:
    with get_db() as db:
        return db.fetchall(
            """SELECT c.*, b.booking_code
               FROM complaints c
               LEFT JOIN bookings b ON c.booking_id = b.id
               WHERE c.user_id = ?
               ORDER BY c.id DESC""",
            (user_id,),
        )
