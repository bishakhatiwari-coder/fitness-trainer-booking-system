"""Authentication, registration, and simulated password-reset service."""

import hashlib
from typing import Optional

from werkzeug.security import check_password_hash, generate_password_hash

from backend.db import get_db, now_str
from backend.services.notification_service import create_notification
from backend.validators import (
    SPECIALIZATIONS,
    TRAINING_MODES,
    validate_email,
    validate_password,
    validate_phone,
    validate_required_fields,
    validate_url_or_empty,
)


class ServiceError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def hash_password(password: str) -> str:
    return generate_password_hash(password, method="pbkdf2:sha256")


def verify_password(stored_hash: str, password: str) -> tuple[bool, bool]:
    """Return (is_valid, needs_upgrade_to_werkzeug)."""
    if stored_hash.startswith("mysql_sha256$"):
        parts = stored_hash.split("$", 2)
        if len(parts) == 3:
            salt, expected_hex = parts[1], parts[2]
            digest = hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()
            return (digest == expected_hex, True)
        return (False, False)
    return (check_password_hash(stored_hash, password), False)


def register_user(data: dict) -> dict:
    err = validate_required_fields(data, ["name", "email", "phone", "password"])
    if err:
        raise ServiceError(err, 400)

    name = data["name"].strip()
    email = data["email"].strip().lower()
    phone = data["phone"].strip()
    password = data["password"]
    fitness_goal = (data.get("fitness_goal") or "").strip() or None
    profile_bio = (data.get("profile_bio") or "").strip() or None

    for check_err in (validate_email(email), validate_phone(phone), validate_password(password)):
        if check_err:
            raise ServiceError(check_err, 400)

    ts = now_str()
    pwd_hash = hash_password(password)

    with get_db(write=True) as db:
        existing = db.fetchone("SELECT id FROM users WHERE email = ?", (email,))
        if existing:
            raise ServiceError("An account with this email already exists.", 409)

        cur = db.execute(
            """INSERT INTO users (name, email, phone, password_hash, role, is_active, profile_bio, fitness_goal, created_at, updated_at)
               VALUES (?, ?, ?, ?, 'user', 1, ?, ?, ?, ?)""",
            (name, email, phone, pwd_hash, profile_bio, fitness_goal, ts, ts),
        )
        user_id = cur.lastrowid
        create_notification(
            db,
            user_id=user_id,
            notif_type="welcome",
            title="Welcome to FTBS",
            message="Your account is active. Search verified trainers and book your first session.",
        )
        user = db.fetchone(
            "SELECT id, name, email, phone, role, is_active, profile_bio, fitness_goal, created_at FROM users WHERE id = ?",
            (user_id,),
        )
    return user


def register_trainer(data: dict) -> dict:
    err = validate_required_fields(
        data,
        ["name", "email", "phone", "password", "specialization", "qualifications", "experience_years", "session_fee", "training_mode"],
    )
    if err:
        raise ServiceError(err, 400)

    name = data["name"].strip()
    email = data["email"].strip().lower()
    phone = data["phone"].strip()
    password = data["password"]
    specialization = data["specialization"].strip()
    qualifications = data["qualifications"].strip()
    certifications = (data.get("certifications") or "").strip() or None
    training_mode = data["training_mode"].strip()
    bio = (data.get("bio") or "").strip() or None
    photo_url = (data.get("photo_url") or "").strip() or None
    location = (data.get("location") or "").strip() or None

    for check_err in (
        validate_email(email),
        validate_phone(phone),
        validate_password(password),
        validate_url_or_empty(photo_url),
    ):
        if check_err:
            raise ServiceError(check_err, 400)

    if specialization not in SPECIALIZATIONS:
        raise ServiceError("Invalid specialization selected.", 400)
    if training_mode not in TRAINING_MODES:
        raise ServiceError("Invalid training mode selected.", 400)

    try:
        experience_years = int(data["experience_years"])
        session_fee = float(data["session_fee"])
    except (ValueError, TypeError):
        raise ServiceError("Experience years and session fee must be valid numbers.", 400)

    if experience_years < 0 or experience_years > 60:
        raise ServiceError("Experience years must be between 0 and 60.", 400)
    if session_fee < 100 or session_fee > 50000:
        raise ServiceError("Session fee must be between Rs. 100 and Rs. 50,000.", 400)

    ts = now_str()
    pwd_hash = hash_password(password)

    with get_db(write=True) as db:
        existing = db.fetchone("SELECT id FROM users WHERE email = ?", (email,))
        if existing:
            raise ServiceError("An account with this email already exists.", 409)

        cur_u = db.execute(
            """INSERT INTO users (name, email, phone, password_hash, role, is_active, profile_bio, created_at, updated_at)
               VALUES (?, ?, ?, ?, 'trainer', 1, ?, ?, ?)""",
            (name, email, phone, pwd_hash, bio, ts, ts),
        )
        user_id = cur_u.lastrowid

        cur_t = db.execute(
            """INSERT INTO trainers
               (user_id, specialization, qualifications, certifications, experience_years, session_fee,
                training_mode, bio, photo_url, location, verification_status, rating_avg, review_count, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', 0.0, 0, ?, ?)""",
            (user_id, specialization, qualifications, certifications, experience_years, session_fee, training_mode, bio, photo_url, location, ts, ts),
        )
        trainer_id = cur_t.lastrowid

        create_notification(
            db,
            user_id=user_id,
            notif_type="trainer_verification",
            title="Trainer Registration Received",
            message="Your trainer profile is currently Pending admin verification. You can set up availability slots once verified.",
        )
        user = db.fetchone(
            "SELECT id, name, email, phone, role, is_active, created_at FROM users WHERE id = ?",
            (user_id,),
        )
        user["trainer_id"] = trainer_id
        user["verification_status"] = "Pending"
    return user


def authenticate_user(email: str, password: str) -> dict:
    if not email or not password:
        raise ServiceError("Email and password are required.", 400)
    clean_email = email.strip().lower()
    with get_db(write=True) as db:
        user = db.fetchone(
            "SELECT id, name, email, phone, password_hash, role, is_active, profile_bio, fitness_goal, created_at FROM users WHERE email = ?",
            (clean_email,),
        )
        if not user:
            raise ServiceError("Invalid email or password.", 401)
        if not user["is_active"]:
            raise ServiceError("Your account has been deactivated. Please contact the administrator.", 403)

        valid, needs_upgrade = verify_password(user["password_hash"], password)
        if not valid:
            raise ServiceError("Invalid email or password.", 401)

        if needs_upgrade:
            db.execute(
                "UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
                (hash_password(password), now_str(), user["id"]),
            )

        trainer_info: Optional[dict] = None
        if user["role"] == "trainer":
            trainer_info = db.fetchone(
                "SELECT id AS trainer_id, verification_status, specialization FROM trainers WHERE user_id = ?",
                (user["id"],),
            )

    user.pop("password_hash", None)
    if trainer_info:
        user.update(trainer_info)
    return user


def reset_password_simulated(email: str, phone: str, new_password: str) -> None:
    """College-demo simulation: verify matching email + phone and update hashed password."""
    err = validate_required_fields({"email": email, "phone": phone, "new_password": new_password}, ["email", "phone", "new_password"])
    if err:
        raise ServiceError(err, 400)

    for check_err in (validate_email(email), validate_phone(phone), validate_password(new_password)):
        if check_err:
            raise ServiceError(check_err, 400)

    clean_email = email.strip().lower()
    clean_phone = "".join(ch for ch in phone if ch.isdigit())

    with get_db(write=True) as db:
        user = db.fetchone("SELECT id, phone, is_active FROM users WHERE email = ?", (clean_email,))
        if not user:
            raise ServiceError("No account matches the provided email and phone number.", 404)
        stored_digits = "".join(ch for ch in user["phone"] if ch.isdigit())
        if stored_digits != clean_phone:
            raise ServiceError("Email and phone number do not match our records.", 400)
        if not user["is_active"]:
            raise ServiceError("This account is deactivated. Contact administrator.", 403)

        db.execute(
            "UPDATE users SET password_hash = ?, updated_at = ? WHERE id = ?",
            (hash_password(new_password), now_str(), user["id"]),
        )
        create_notification(
            db,
            user_id=user["id"],
            notif_type="security",
            title="Password Reset Successful (Simulated)",
            message="Your password was updated via simulated email & phone verification.",
            is_simulated=True,
        )
