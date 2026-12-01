"""Atomic booking creation, listing, cancellation, and rescheduling service."""

import uuid
from datetime import datetime, timedelta
from typing import Optional

from backend.db import get_db, now_str
from backend.services.auth_service import ServiceError
from backend.services.notification_service import create_notification
from backend.validators import BOOKING_MODES


def _enrich_booking_query() -> str:
    return """
        SELECT b.*,
               u.name AS user_name, u.email AS user_email, u.phone AS user_phone,
               t.specialization, t.photo_url AS trainer_photo, t.location AS trainer_location,
               t.training_mode AS trainer_supported_mode,
               tu.name AS trainer_name, tu.email AS trainer_email,
               p.id AS payment_id, p.payment_code, p.payment_method, p.payment_status,
               p.amount AS paid_amount, p.transaction_ref, p.paid_at,
               r.id AS review_id, r.rating AS review_rating
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        JOIN trainers t ON b.trainer_id = t.id
        JOIN users tu ON t.user_id = tu.id
        LEFT JOIN payments p ON p.booking_id = b.id
        LEFT JOIN reviews r ON r.booking_id = b.id
    """


def create_booking(user_id: int, data: dict) -> dict:
    trainer_id = data.get("trainer_id")
    slot_id = data.get("slot_id")
    if not trainer_id or not slot_id:
        raise ServiceError("Both trainer_id and slot_id are required.", 400)

    try:
        trainer_id = int(trainer_id)
        slot_id = int(slot_id)
    except (ValueError, TypeError):
        raise ServiceError("Invalid trainer_id or slot_id.", 400)

    requested_mode = (data.get("training_mode") or "").strip()
    notes = (data.get("notes") or "").strip() or None
    ts = now_str()
    year = datetime.now().year

    with get_db(write=True) as db:
        trainer = db.fetchone(
            """SELECT t.*, u.name AS trainer_name, u.is_active, u.id AS trainer_user_id
               FROM trainers t
               JOIN users u ON t.user_id = u.id
               WHERE t.id = ?""",
            (trainer_id,),
        )
        if not trainer or not trainer["is_active"]:
            raise ServiceError("Trainer not found.", 404)
        if trainer["verification_status"] != "Verified":
            raise ServiceError("Only verified trainers can accept bookings.", 400)

        if trainer["training_mode"] == "Both":
            mode = requested_mode if requested_mode in BOOKING_MODES else "Online"
        else:
            if requested_mode and requested_mode != trainer["training_mode"]:
                raise ServiceError(
                    f"This trainer only offers {trainer['training_mode']} sessions.",
                    400,
                )
            mode = trainer["training_mode"]

        if db.engine == "mysql":
            slot = db.fetchone(
                "SELECT * FROM availability_slots WHERE id = ? AND trainer_id = ? FOR UPDATE",
                (slot_id, trainer_id),
            )
        else:
            slot = db.fetchone(
                "SELECT * FROM availability_slots WHERE id = ? AND trainer_id = ?",
                (slot_id, trainer_id),
            )

        if not slot:
            raise ServiceError("Selected availability slot does not exist for this trainer.", 404)
        if slot["status"] != "Available":
            raise ServiceError("This time slot has already been booked or is unavailable.", 409)

        slot_dt = datetime.strptime(f"{slot['slot_date']} {slot['start_time']}", "%Y-%m-%d %H:%M")
        if slot_dt <= datetime.now():
            raise ServiceError("Cannot book a time slot in the past.", 400)

        # Interval-overlap check across active bookings for this trainer
        overlap = db.fetchone(
            """SELECT id, booking_code, start_time, end_time
               FROM bookings
               WHERE trainer_id = ?
                 AND booking_date = ?
                 AND status IN ('Confirmed', 'Rescheduled')
                 AND start_time < ?
                 AND end_time > ?""",
            (trainer_id, slot["slot_date"], slot["end_time"], slot["start_time"]),
        )
        if overlap:
            raise ServiceError(
                f"Time slot overlaps with existing booking ({overlap['start_time']} - {overlap['end_time']}).",
                409,
            )

        cur_slot = db.execute(
            "UPDATE availability_slots SET status = 'Booked' WHERE id = ? AND status = 'Available'",
            (slot_id,),
        )
        if cur_slot.rowcount != 1:
            raise ServiceError("This time slot was just booked by another user.", 409)

        temp_code = f"TMP-{uuid.uuid4().hex[:16]}"
        cur_b = db.execute(
            """INSERT INTO bookings
               (booking_code, user_id, trainer_id, slot_id, booking_date, start_time, end_time,
                training_mode, status, session_fee, notes, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Confirmed', ?, ?, ?, ?)""",
            (
                temp_code,
                user_id,
                trainer_id,
                slot_id,
                slot["slot_date"],
                slot["start_time"],
                slot["end_time"],
                mode,
                float(trainer["session_fee"]),
                notes,
                ts,
                ts,
            ),
        )
        booking_id = cur_b.lastrowid
        booking_code = f"FTBS-{year}-{booking_id:05d}"
        db.execute("UPDATE bookings SET booking_code = ? WHERE id = ?", (booking_code, booking_id))

        create_notification(
            db,
            user_id=user_id,
            booking_id=booking_id,
            notif_type="booking_confirmed",
            title=f"Booking Confirmed ({booking_code})",
            message=f"Session with {trainer['trainer_name']} confirmed for {slot['slot_date']} ({slot['start_time']} - {slot['end_time']}).",
        )
        create_notification(
            db,
            user_id=trainer["trainer_user_id"],
            booking_id=booking_id,
            notif_type="booking_confirmed",
            title=f"New Session Booked ({booking_code})",
            message=f"A client booked your {slot['slot_date']} ({slot['start_time']} - {slot['end_time']}) {mode} slot.",
        )

        booking = db.fetchone(_enrich_booking_query() + " WHERE b.id = ?", (booking_id,))
    return booking


def list_user_bookings(user_id: int) -> list[dict]:
    with get_db() as db:
        return db.fetchall(
            _enrich_booking_query() + " WHERE b.user_id = ? ORDER BY b.booking_date DESC, b.start_time DESC",
            (user_id,),
        )


def get_booking_detail(booking_id: int, actor: dict) -> dict:
    with get_db() as db:
        booking = db.fetchone(_enrich_booking_query() + " WHERE b.id = ?", (booking_id,))
        if not booking:
            raise ServiceError("Booking not found.", 404)

        if actor["role"] == "admin":
            return booking
        if actor["role"] == "user" and booking["user_id"] == actor["id"]:
            return booking
        if actor["role"] == "trainer":
            trainer = db.fetchone("SELECT id FROM trainers WHERE user_id = ?", (actor["id"],))
            if trainer and booking["trainer_id"] == trainer["id"]:
                return booking
        raise ServiceError("Forbidden: you cannot view another user's booking.", 403)


def cancel_booking(user_id: int, booking_id: int, reason: Optional[str] = None, is_admin: bool = False) -> dict:
    ts = now_str()
    with get_db(write=True) as db:
        booking = db.fetchone(
            """SELECT b.*, t.user_id AS trainer_user_id, tu.name AS trainer_name
               FROM bookings b
               JOIN trainers t ON b.trainer_id = t.id
               JOIN users tu ON t.user_id = tu.id
               WHERE b.id = ?""",
            (booking_id,),
        )
        if not booking:
            raise ServiceError("Booking not found.", 404)
        if not is_admin and booking["user_id"] != user_id:
            raise ServiceError("Forbidden: you can only cancel your own bookings.", 403)
        if booking["status"] not in ("Confirmed", "Rescheduled"):
            raise ServiceError(f"Booking with status '{booking['status']}' cannot be cancelled.", 400)

        if not is_admin:
            session_dt = datetime.strptime(f"{booking['booking_date']} {booking['start_time']}", "%Y-%m-%d %H:%M")
            if (session_dt - datetime.now()) < timedelta(hours=2):
                raise ServiceError("Bookings cannot be cancelled within 2 hours of the scheduled session.", 400)

        db.execute(
            "UPDATE bookings SET status = 'Cancelled', cancellation_reason = ?, updated_at = ? WHERE id = ?",
            ((reason or "").strip() or None, ts, booking_id),
        )
        if booking["slot_id"]:
            db.execute(
                "UPDATE availability_slots SET status = 'Available' WHERE id = ? AND status = 'Booked'",
                (booking["slot_id"],),
            )

        create_notification(
            db,
            user_id=booking["user_id"],
            booking_id=booking_id,
            notif_type="booking_cancelled",
            title=f"Booking Cancelled ({booking['booking_code']})",
            message=f"Your session with {booking['trainer_name']} on {booking['booking_date']} at {booking['start_time']} has been cancelled.",
        )
        create_notification(
            db,
            user_id=booking["trainer_user_id"],
            booking_id=booking_id,
            notif_type="booking_cancelled",
            title=f"Session Cancelled ({booking['booking_code']})",
            message=f"The {booking['booking_date']} ({booking['start_time']}) booking was cancelled and the slot is available again.",
        )

        return db.fetchone(_enrich_booking_query() + " WHERE b.id = ?", (booking_id,))


def reschedule_booking(user_id: int, booking_id: int, new_slot_id: int) -> dict:
    if not new_slot_id:
        raise ServiceError("new_slot_id is required.", 400)
    try:
        new_slot_id = int(new_slot_id)
    except (ValueError, TypeError):
        raise ServiceError("Invalid new_slot_id.", 400)

    ts = now_str()
    with get_db(write=True) as db:
        booking = db.fetchone(
            """SELECT b.*, t.user_id AS trainer_user_id, tu.name AS trainer_name
               FROM bookings b
               JOIN trainers t ON b.trainer_id = t.id
               JOIN users tu ON t.user_id = tu.id
               WHERE b.id = ?""",
            (booking_id,),
        )
        if not booking:
            raise ServiceError("Booking not found.", 404)
        if booking["user_id"] != user_id:
            raise ServiceError("Forbidden: you can only reschedule your own bookings.", 403)
        if booking["status"] not in ("Confirmed", "Rescheduled"):
            raise ServiceError(f"Booking with status '{booking['status']}' cannot be rescheduled.", 400)

        orig_dt = datetime.strptime(f"{booking['booking_date']} {booking['start_time']}", "%Y-%m-%d %H:%M")
        if (orig_dt - datetime.now()) < timedelta(hours=2):
            raise ServiceError("Bookings cannot be rescheduled within 2 hours of the scheduled session.", 400)

        if booking["slot_id"] == new_slot_id:
            raise ServiceError("Please choose a different time slot to reschedule.", 400)

        if db.engine == "mysql":
            new_slot = db.fetchone(
                "SELECT * FROM availability_slots WHERE id = ? AND trainer_id = ? FOR UPDATE",
                (new_slot_id, booking["trainer_id"]),
            )
        else:
            new_slot = db.fetchone(
                "SELECT * FROM availability_slots WHERE id = ? AND trainer_id = ?",
                (new_slot_id, booking["trainer_id"]),
            )

        if not new_slot:
            raise ServiceError("Selected replacement slot does not belong to this trainer.", 404)
        if new_slot["status"] != "Available":
            raise ServiceError("Selected replacement slot is no longer available.", 409)

        new_dt = datetime.strptime(f"{new_slot['slot_date']} {new_slot['start_time']}", "%Y-%m-%d %H:%M")
        if new_dt <= datetime.now():
            raise ServiceError("Cannot reschedule to a slot in the past.", 400)

        overlap = db.fetchone(
            """SELECT id FROM bookings
               WHERE trainer_id = ?
                 AND booking_date = ?
                 AND id != ?
                 AND status IN ('Confirmed', 'Rescheduled')
                 AND start_time < ?
                 AND end_time > ?""",
            (booking["trainer_id"], new_slot["slot_date"], booking_id, new_slot["end_time"], new_slot["start_time"]),
        )
        if overlap:
            raise ServiceError("Selected replacement slot overlaps with another active booking.", 409)

        if booking["slot_id"]:
            db.execute(
                "UPDATE availability_slots SET status = 'Available' WHERE id = ? AND status = 'Booked'",
                (booking["slot_id"],),
            )

        cur_new = db.execute(
            "UPDATE availability_slots SET status = 'Booked' WHERE id = ? AND status = 'Available'",
            (new_slot_id,),
        )
        if cur_new.rowcount != 1:
            raise ServiceError("Selected replacement slot was just claimed.", 409)

        db.execute(
            """UPDATE bookings
               SET slot_id = ?, booking_date = ?, start_time = ?, end_time = ?,
                   status = 'Rescheduled', updated_at = ?
               WHERE id = ?""",
            (new_slot_id, new_slot["slot_date"], new_slot["start_time"], new_slot["end_time"], ts, booking_id),
        )

        create_notification(
            db,
            user_id=user_id,
            booking_id=booking_id,
            notif_type="booking_rescheduled",
            title=f"Booking Rescheduled ({booking['booking_code']})",
            message=f"Rescheduled to {new_slot['slot_date']} ({new_slot['start_time']} - {new_slot['end_time']}) with {booking['trainer_name']}.",
        )
        create_notification(
            db,
            user_id=booking["trainer_user_id"],
            booking_id=booking_id,
            notif_type="booking_rescheduled",
            title=f"Session Rescheduled ({booking['booking_code']})",
            message=f"Client moved session to {new_slot['slot_date']} ({new_slot['start_time']} - {new_slot['end_time']}).",
        )

        return db.fetchone(_enrich_booking_query() + " WHERE b.id = ?", (booking_id,))
