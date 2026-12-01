"""Simulated payment processing and receipt service (no real gateway)."""

import uuid
from datetime import datetime

from backend.db import get_db, now_str
from backend.services.auth_service import ServiceError
from backend.services.notification_service import create_notification
from backend.validators import PAYMENT_METHODS, SIMULATED_OUTCOMES


def process_simulated_payment(user_id: int, data: dict) -> dict:
    booking_id = data.get("booking_id")
    payment_method = (data.get("payment_method") or "").strip()
    demo_outcome = (data.get("demo_outcome") or "Success").strip()

    if not booking_id:
        raise ServiceError("booking_id is required.", 400)
    try:
        booking_id = int(booking_id)
    except (ValueError, TypeError):
        raise ServiceError("Invalid booking_id.", 400)

    if payment_method not in PAYMENT_METHODS:
        raise ServiceError("Invalid payment method selected.", 400)
    if demo_outcome not in SIMULATED_OUTCOMES:
        raise ServiceError("Demo outcome must be Success, Pending, or Failed.", 400)

    # Cash & Pay After Session default to Pending unless explicitly tested, and Failed never becomes Paid
    outcome_status_map = {
        "Success": "Paid",
        "Pending": "Pending",
        "Failed": "Failed",
    }
    payment_status = outcome_status_map[demo_outcome]
    if payment_method in ("Cash", "Pay After Session") and demo_outcome == "Success":
        # Allow Pay After Session / Cash to record Pending if user chooses Pending, or Paid if settled in demo
        payment_status = "Paid"
    if demo_outcome == "Failed":
        payment_status = "Failed"

    ts = now_str()
    year = datetime.now().year
    paid_at = ts if payment_status == "Paid" else None
    tx_ref = f"SIM-{uuid.uuid4().hex[:10].upper()}"

    with get_db(write=True) as db:
        booking = db.fetchone(
            """SELECT b.*, tu.name AS trainer_name
               FROM bookings b
               JOIN trainers t ON b.trainer_id = t.id
               JOIN users tu ON t.user_id = tu.id
               WHERE b.id = ?""",
            (booking_id,),
        )
        if not booking:
            raise ServiceError("Booking not found.", 404)
        if booking["user_id"] != user_id:
            raise ServiceError("Forbidden: you can only pay for your own bookings.", 403)
        if booking["status"] == "Cancelled":
            raise ServiceError("Cannot pay for a cancelled booking.", 400)

        existing = db.fetchone("SELECT * FROM payments WHERE booking_id = ?", (booking_id,))
        if existing and existing["payment_status"] == "Paid":
            raise ServiceError("This booking has already been paid.", 409)

        amount = float(booking["session_fee"])
        if existing:
            db.execute(
                """UPDATE payments
                   SET payment_method = ?, payment_status = ?, transaction_ref = ?, paid_at = ?, amount = ?
                   WHERE id = ?""",
                (payment_method, payment_status, tx_ref, paid_at, amount, existing["id"]),
            )
            payment_id = existing["id"]
        else:
            temp_code = f"TMP-PAY-{uuid.uuid4().hex[:12]}"
            cur = db.execute(
                """INSERT INTO payments
                   (payment_code, booking_id, user_id, amount, payment_method, payment_status, is_simulated, transaction_ref, paid_at, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?)""",
                (temp_code, booking_id, user_id, amount, payment_method, payment_status, tx_ref, paid_at, ts),
            )
            payment_id = cur.lastrowid
            payment_code = f"PAY-{year}-{payment_id:05d}"
            db.execute("UPDATE payments SET payment_code = ? WHERE id = ?", (payment_code, payment_id))

        create_notification(
            db,
            user_id=user_id,
            booking_id=booking_id,
            notif_type="payment_update",
            title=f"Simulated Payment {payment_status} ({booking['booking_code']})",
            message=f"[Demo Simulation] {payment_method} payment of Rs. {amount:.2f} is marked {payment_status}.",
            is_simulated=True,
        )

        payment = db.fetchone("SELECT * FROM payments WHERE id = ?", (payment_id,))
    return payment


def get_receipt(booking_id: int, actor: dict) -> dict:
    with get_db() as db:
        row = db.fetchone(
            """SELECT p.*, b.booking_code, b.booking_date, b.start_time, b.end_time, b.training_mode,
                      b.status AS booking_status, b.session_fee,
                      u.name AS user_name, u.email AS user_email, u.phone AS user_phone,
                      tu.name AS trainer_name, t.specialization
               FROM payments p
               JOIN bookings b ON p.booking_id = b.id
               JOIN users u ON b.user_id = u.id
               JOIN trainers t ON b.trainer_id = t.id
               JOIN users tu ON t.user_id = tu.id
               WHERE b.id = ?""",
            (booking_id,),
        )
        if not row:
            raise ServiceError("No payment receipt found for this booking.", 404)
        if actor["role"] != "admin" and row["user_id"] != actor["id"]:
            raise ServiceError("Forbidden: you cannot access another user's receipt.", 403)
    return row
