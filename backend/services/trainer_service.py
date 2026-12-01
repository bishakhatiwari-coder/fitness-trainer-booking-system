"""Trainer discovery, profile management, availability CRUD, and session completion service."""

from datetime import datetime, timedelta
from typing import Optional

from backend.db import get_db, now_str
from backend.services.auth_service import ServiceError
from backend.validators import (
    SPECIALIZATIONS,
    TRAINING_MODES,
    validate_date_str,
    validate_required_fields,
    validate_time_range,
    validate_url_or_empty,
)


def _attach_upcoming_slot_count(db, trainers: list[dict]) -> list[dict]:
    today = datetime.now().date().strftime("%Y-%m-%d")
    week_end = (datetime.now().date() + timedelta(days=7)).strftime("%Y-%m-%d")
    now_time = datetime.now().strftime("%H:%M")

    for t in trainers:
        row = db.fetchone(
            """SELECT COUNT(*) AS cnt
               FROM availability_slots
               WHERE trainer_id = ?
                 AND status = 'Available'
                 AND slot_date >= ? AND slot_date <= ?
                 AND (slot_date > ? OR start_time > ?)""",
            (t["id"], today, week_end, today, now_time),
        )
        t["slots_this_week"] = int(row["cnt"]) if row else 0
    return trainers


def search_trainers(filters: dict) -> list[dict]:
    query = (filters.get("q") or "").strip().lower()
    specialization = (filters.get("specialization") or "").strip()
    training_mode = (filters.get("training_mode") or "").strip()
    min_fee = filters.get("min_fee")
    max_fee = filters.get("max_fee")
    min_exp = filters.get("min_experience")
    avail_date = (filters.get("availability_date") or "").strip()
    sort_by = (filters.get("sort") or "rating_desc").strip()

    sql = """
        SELECT t.*, u.name, u.email, u.phone
        FROM trainers t
        JOIN users u ON t.user_id = u.id
        WHERE t.verification_status = 'Verified' AND u.is_active = 1
    """
    params = []

    if query:
        like_q = f"%{query}%"
        sql += " AND (LOWER(u.name) LIKE ? OR LOWER(t.specialization) LIKE ? OR LOWER(t.qualifications) LIKE ? OR LOWER(COALESCE(t.location,'')) LIKE ?)"
        params.extend([like_q, like_q, like_q, like_q])

    if specialization:
        sql += " AND t.specialization = ?"
        params.append(specialization)

    if training_mode:
        if training_mode in ("Online", "In-person"):
            sql += " AND (t.training_mode = ? OR t.training_mode = 'Both')"
            params.append(training_mode)
        else:
            sql += " AND t.training_mode = ?"
            params.append(training_mode)

    if min_fee not in (None, ""):
        sql += " AND t.session_fee >= ?"
        params.append(float(min_fee))

    if max_fee not in (None, ""):
        sql += " AND t.session_fee <= ?"
        params.append(float(max_fee))

    if min_exp not in (None, ""):
        sql += " AND t.experience_years >= ?"
        params.append(int(min_exp))

    if avail_date:
        date_err = validate_date_str(avail_date, "availability date")
        if date_err:
            raise ServiceError(date_err, 400)
        now_date = datetime.now().strftime("%Y-%m-%d")
        now_time = datetime.now().strftime("%H:%M")
        sql += """ AND EXISTS (
            SELECT 1 FROM availability_slots s
            WHERE s.trainer_id = t.id
              AND s.slot_date = ?
              AND s.status = 'Available'
              AND (s.slot_date > ? OR s.start_time > ?)
        )"""
        params.extend([avail_date, now_date, now_time])

    order_map = {
        "rating_desc": "t.rating_avg DESC, t.review_count DESC, t.experience_years DESC",
        "fee_asc": "t.session_fee ASC, t.rating_avg DESC",
        "fee_desc": "t.session_fee DESC, t.rating_avg DESC",
        "experience_desc": "t.experience_years DESC, t.rating_avg DESC",
    }
    sql += " ORDER BY " + order_map.get(sort_by, order_map["rating_desc"])

    with get_db() as db:
        rows = db.fetchall(sql, params)
        return _attach_upcoming_slot_count(db, rows)


def get_trainer_detail(trainer_id: int) -> dict:
    with get_db() as db:
        trainer = db.fetchone(
            """SELECT t.*, u.name, u.email, u.phone, u.is_active
               FROM trainers t
               JOIN users u ON t.user_id = u.id
               WHERE t.id = ?""",
            (trainer_id,),
        )
        if not trainer or not trainer["is_active"]:
            raise ServiceError("Trainer not found.", 404)

        today = datetime.now().strftime("%Y-%m-%d")
        now_time = datetime.now().strftime("%H:%M")
        slots = db.fetchall(
            """SELECT id, trainer_id, slot_date, start_time, end_time, status
               FROM availability_slots
               WHERE trainer_id = ?
                 AND (slot_date > ? OR (slot_date = ? AND start_time > ?))
               ORDER BY slot_date ASC, start_time ASC""",
            (trainer_id, today, today, now_time),
        )
        reviews = db.fetchall(
            """SELECT r.id, r.rating, r.comment, r.created_at, u.name AS user_name
               FROM reviews r
               JOIN users u ON r.user_id = u.id
               WHERE r.trainer_id = ? AND r.status = 'Visible'
               ORDER BY r.id DESC""",
            (trainer_id,),
        )
        trainer["slots"] = slots
        trainer["reviews"] = reviews
        trainer["slots_this_week"] = sum(
            1
            for s in slots
            if s["status"] == "Available"
            and s["slot_date"] <= (datetime.now().date() + timedelta(days=7)).strftime("%Y-%m-%d")
        )
    return trainer


def get_trainer_by_user_id(user_id: int) -> dict:
    with get_db() as db:
        trainer = db.fetchone(
            """SELECT t.*, u.name, u.email, u.phone
               FROM trainers t
               JOIN users u ON t.user_id = u.id
               WHERE t.user_id = ?""",
            (user_id,),
        )
    if not trainer:
        raise ServiceError("Trainer profile not found.", 404)
    return trainer


def update_trainer_profile(user_id: int, data: dict) -> dict:
    err = validate_required_fields(
        data, ["name", "specialization", "qualifications", "experience_years", "session_fee", "training_mode"]
    )
    if err:
        raise ServiceError(err, 400)

    specialization = data["specialization"].strip()
    training_mode = data["training_mode"].strip()
    photo_url = (data.get("photo_url") or "").strip() or None

    if specialization not in SPECIALIZATIONS:
        raise ServiceError("Invalid specialization.", 400)
    if training_mode not in TRAINING_MODES:
        raise ServiceError("Invalid training mode.", 400)
    url_err = validate_url_or_empty(photo_url)
    if url_err:
        raise ServiceError(url_err, 400)

    try:
        exp = int(data["experience_years"])
        fee = float(data["session_fee"])
    except (ValueError, TypeError):
        raise ServiceError("Experience and session fee must be numeric.", 400)

    if exp < 0 or fee < 100:
        raise ServiceError("Experience must be >= 0 and fee must be at least Rs. 100.", 400)

    ts = now_str()
    with get_db(write=True) as db:
        trainer = db.fetchone("SELECT id FROM trainers WHERE user_id = ?", (user_id,))
        if not trainer:
            raise ServiceError("Trainer profile not found.", 404)

        db.execute(
            "UPDATE users SET name = ?, phone = COALESCE(?, phone), updated_at = ? WHERE id = ?",
            (data["name"].strip(), (data.get("phone") or "").strip() or None, ts, user_id),
        )
        db.execute(
            """UPDATE trainers
               SET specialization = ?, qualifications = ?, certifications = ?,
                   experience_years = ?, session_fee = ?, training_mode = ?,
                   bio = ?, photo_url = COALESCE(?, photo_url), location = ?, updated_at = ?
               WHERE id = ?""",
            (
                specialization,
                data["qualifications"].strip(),
                (data.get("certifications") or "").strip() or None,
                exp,
                fee,
                training_mode,
                (data.get("bio") or "").strip() or None,
                photo_url,
                (data.get("location") or "").strip() or None,
                ts,
                trainer["id"],
            ),
        )
    return get_trainer_by_user_id(user_id)


def update_trainer_photo(user_id: int, photo_url: str) -> dict:
    ts = now_str()
    with get_db(write=True) as db:
        trainer = db.fetchone("SELECT id FROM trainers WHERE user_id = ?", (user_id,))
        if not trainer:
            raise ServiceError("Trainer profile not found.", 404)
        db.execute("UPDATE trainers SET photo_url = ?, updated_at = ? WHERE id = ?", (photo_url, ts, trainer["id"]))
    return get_trainer_by_user_id(user_id)


def list_trainer_slots(user_id: int) -> list[dict]:
    trainer = get_trainer_by_user_id(user_id)
    with get_db() as db:
        return db.fetchall(
            """SELECT s.*, b.booking_code, b.status AS booking_status
               FROM availability_slots s
               LEFT JOIN bookings b ON b.slot_id = s.id AND b.status IN ('Confirmed', 'Rescheduled')
               WHERE s.trainer_id = ?
               ORDER BY s.slot_date ASC, s.start_time ASC""",
            (trainer["id"],),
        )


def add_availability_slot(user_id: int, data: dict) -> dict:
    err = validate_required_fields(data, ["slot_date", "start_time", "end_time"])
    if err:
        raise ServiceError(err, 400)

    slot_date = data["slot_date"].strip()
    start_time = data["start_time"].strip()
    end_time = data["end_time"].strip()

    time_err = validate_time_range(slot_date, start_time, end_time, allow_past=False)
    if time_err:
        raise ServiceError(time_err, 400)

    with get_db(write=True) as db:
        trainer = db.fetchone("SELECT id, verification_status FROM trainers WHERE user_id = ?", (user_id,))
        if not trainer:
            raise ServiceError("Trainer profile not found.", 404)

        overlap = db.fetchone(
            """SELECT id, start_time, end_time FROM availability_slots
               WHERE trainer_id = ? AND slot_date = ?
                 AND start_time < ? AND end_time > ?""",
            (trainer["id"], slot_date, end_time, start_time),
        )
        if overlap:
            raise ServiceError(
                f"Slot overlaps with existing slot ({overlap['start_time']} - {overlap['end_time']}).",
                409,
            )

        conflict_booking = db.fetchone(
            """SELECT id, booking_code FROM bookings
               WHERE trainer_id = ? AND booking_date = ?
                 AND status IN ('Confirmed', 'Rescheduled')
                 AND start_time < ? AND end_time > ?""",
            (trainer["id"], slot_date, end_time, start_time),
        )
        if conflict_booking:
            raise ServiceError(
                f"Slot conflicts with existing booking {conflict_booking['booking_code']}.",
                409,
            )

        cur = db.execute(
            """INSERT INTO availability_slots (trainer_id, slot_date, start_time, end_time, status, created_at)
               VALUES (?, ?, ?, ?, 'Available', ?)""",
            (trainer["id"], slot_date, start_time, end_time, now_str()),
        )
        return db.fetchone("SELECT * FROM availability_slots WHERE id = ?", (cur.lastrowid,))


def update_availability_slot(user_id: int, slot_id: int, data: dict) -> dict:
    err = validate_required_fields(data, ["slot_date", "start_time", "end_time"])
    if err:
        raise ServiceError(err, 400)

    slot_date = data["slot_date"].strip()
    start_time = data["start_time"].strip()
    end_time = data["end_time"].strip()
    new_status = (data.get("status") or "Available").strip()
    if new_status not in ("Available", "Blocked"):
        raise ServiceError("Slot status can only be set to Available or Blocked.", 400)

    time_err = validate_time_range(slot_date, start_time, end_time, allow_past=False)
    if time_err:
        raise ServiceError(time_err, 400)

    with get_db(write=True) as db:
        trainer = db.fetchone("SELECT id FROM trainers WHERE user_id = ?", (user_id,))
        if not trainer:
            raise ServiceError("Trainer profile not found.", 404)

        slot = db.fetchone("SELECT * FROM availability_slots WHERE id = ? AND trainer_id = ?", (slot_id, trainer["id"]))
        if not slot:
            raise ServiceError("Availability slot not found.", 404)
        if slot["status"] == "Booked":
            raise ServiceError("Cannot edit a slot that is currently booked.", 409)

        active_booking = db.fetchone(
            """SELECT id FROM bookings
               WHERE slot_id = ? AND status IN ('Confirmed', 'Rescheduled')""",
            (slot_id,),
        )
        if active_booking:
            raise ServiceError("Cannot edit a slot linked to an active booking.", 409)

        overlap = db.fetchone(
            """SELECT id, start_time, end_time FROM availability_slots
               WHERE trainer_id = ? AND slot_date = ? AND id != ?
                 AND start_time < ? AND end_time > ?""",
            (trainer["id"], slot_date, slot_id, end_time, start_time),
        )
        if overlap:
            raise ServiceError(
                f"Updated slot overlaps with existing slot ({overlap['start_time']} - {overlap['end_time']}).",
                409,
            )

        conflict_booking = db.fetchone(
            """SELECT id, booking_code FROM bookings
               WHERE trainer_id = ? AND booking_date = ?
                 AND status IN ('Confirmed', 'Rescheduled')
                 AND start_time < ? AND end_time > ?""",
            (trainer["id"], slot_date, end_time, start_time),
        )
        if conflict_booking:
            raise ServiceError(
                f"Updated slot conflicts with booking {conflict_booking['booking_code']}.",
                409,
            )

        db.execute(
            """UPDATE availability_slots
               SET slot_date = ?, start_time = ?, end_time = ?, status = ?
               WHERE id = ?""",
            (slot_date, start_time, end_time, new_status, slot_id),
        )
        return db.fetchone("SELECT * FROM availability_slots WHERE id = ?", (slot_id,))


def delete_availability_slot(user_id: int, slot_id: int) -> None:
    with get_db(write=True) as db:
        trainer = db.fetchone("SELECT id FROM trainers WHERE user_id = ?", (user_id,))
        if not trainer:
            raise ServiceError("Trainer profile not found.", 404)

        slot = db.fetchone("SELECT * FROM availability_slots WHERE id = ? AND trainer_id = ?", (slot_id, trainer["id"]))
        if not slot:
            raise ServiceError("Availability slot not found.", 404)
        if slot["status"] == "Booked":
            raise ServiceError("Cannot delete a booked availability slot.", 409)

        active_booking = db.fetchone(
            "SELECT id FROM bookings WHERE slot_id = ? AND status IN ('Confirmed', 'Rescheduled')",
            (slot_id,),
        )
        if active_booking:
            raise ServiceError("Cannot delete a slot with an active booking.", 409)

        db.execute("DELETE FROM availability_slots WHERE id = ?", (slot_id,))


def list_trainer_bookings(user_id: int) -> list[dict]:
    trainer = get_trainer_by_user_id(user_id)
    with get_db() as db:
        return db.fetchall(
            """SELECT b.*, u.name AS client_name, u.email AS client_email, u.phone AS client_phone,
                      p.payment_status, p.payment_method
               FROM bookings b
               JOIN users u ON b.user_id = u.id
               LEFT JOIN payments p ON p.booking_id = b.id
               WHERE b.trainer_id = ?
               ORDER BY b.booking_date DESC, b.start_time DESC""",
            (trainer["id"],),
        )


def mark_booking_completed(user_id: int, booking_id: int) -> dict:
    with get_db(write=True) as db:
        trainer = db.fetchone("SELECT id FROM trainers WHERE user_id = ?", (user_id,))
        if not trainer:
            raise ServiceError("Trainer profile not found.", 404)

        booking = db.fetchone(
            "SELECT * FROM bookings WHERE id = ? AND trainer_id = ?",
            (booking_id, trainer["id"]),
        )
        if not booking:
            raise ServiceError("Booking not found for this trainer.", 404)
        if booking["status"] not in ("Confirmed", "Rescheduled"):
            raise ServiceError(f"Booking with status '{booking['status']}' cannot be marked Completed.", 400)

        db.execute(
            "UPDATE bookings SET status = 'Completed', updated_at = ? WHERE id = ?",
            (now_str(), booking_id),
        )
        from backend.services.notification_service import create_notification

        create_notification(
            db,
            user_id=booking["user_id"],
            booking_id=booking_id,
            notif_type="booking_completed",
            title=f"Session Completed ({booking['booking_code']})",
            message="Your trainer marked this session as Completed. You can now submit a rating and review.",
        )
        return db.fetchone("SELECT * FROM bookings WHERE id = ?", (booking_id,))


def get_trainer_dashboard(user_id: int) -> dict:
    trainer = get_trainer_by_user_id(user_id)
    bookings = list_trainer_bookings(user_id)
    with get_db() as db:
        reviews = db.fetchall(
            """SELECT r.*, u.name AS user_name, b.booking_code
               FROM reviews r
               JOIN users u ON r.user_id = u.id
               JOIN bookings b ON r.booking_id = b.id
               WHERE r.trainer_id = ? AND r.status = 'Visible'
               ORDER BY r.id DESC""",
            (trainer["id"],),
        )
        slot_counts = db.fetchone(
            """SELECT
                 SUM(CASE WHEN status = 'Available' THEN 1 ELSE 0 END) AS available_slots,
                 SUM(CASE WHEN status = 'Booked' THEN 1 ELSE 0 END) AS booked_slots
               FROM availability_slots
               WHERE trainer_id = ?""",
            (trainer["id"],),
        )
    upcoming = [b for b in bookings if b["status"] in ("Confirmed", "Rescheduled")]
    completed = [b for b in bookings if b["status"] == "Completed"]
    return {
        "trainer": trainer,
        "stats": {
            "total_bookings": len(bookings),
            "upcoming_count": len(upcoming),
            "completed_count": len(completed),
            "available_slots": int(slot_counts["available_slots"] or 0) if slot_counts else 0,
            "rating_avg": float(trainer["rating_avg"]),
            "review_count": int(trainer["review_count"]),
        },
        "upcoming_bookings": upcoming[:10],
        "reviews": reviews,
    }
