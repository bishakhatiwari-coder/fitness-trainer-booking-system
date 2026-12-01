"""
Tests for booking cancellation rules and rescheduling validation.
"""

from datetime import datetime, timedelta


def test_cancellation_valid_booking_not_found(client):
    """Attempting to cancel a non-existent booking returns 404."""
    client.post(
        "/api/auth/register",
        json={
            "name": "Cancel Test",
            "email": "ctest@ftbs.test",
            "phone": "9400000001",
            "password": "Password1",
        },
        content_type="application/json",
    )
    client.post(
        "/api/auth/login",
        json={"email": "ctest@ftbs.test", "password": "Password1"},
        content_type="application/json",
    )
    resp = client.post(
        "/api/bookings/99999/cancel",
        json={"reason": "No reason"},
        content_type="application/json",
    )
    assert resp.status_code == 404


def test_reschedule_requires_different_slot(client, verified_trainer):
    """Rescheduling to the same slot ID must fail."""
    client.post(
        "/api/auth/register",
        json={
            "name": "Resched User",
            "email": "resched@ftbs.test",
            "phone": "9400000002",
            "password": "Password1",
        },
        content_type="application/json",
    )
    client.post(
        "/api/auth/login",
        json={"email": "resched@ftbs.test", "password": "Password1"},
        content_type="application/json",
    )

    from backend.db import get_db, now_str
    with get_db(write=True) as db:
        user = db.fetchone("SELECT id FROM users WHERE email='resched@ftbs.test'")
        trainer = db.fetchone("SELECT id FROM trainers LIMIT 1")
        assert user is not None and trainer is not None

        future_date = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d")
        cur_s = db.execute(
            "INSERT INTO availability_slots (trainer_id, slot_date, start_time, end_time, status, created_at) VALUES (?,?,'09:00','10:00','Booked',?)",
            (trainer["id"], future_date, now_str()),
        )
        slot_id = cur_s.lastrowid
        cur_b = db.execute(
            """INSERT INTO bookings (booking_code, user_id, trainer_id, slot_id, booking_date,
               start_time, end_time, training_mode, status, session_fee, created_at, updated_at)
               VALUES ('FTBS-RESCHED-001',?,?,?,?,'09:00','10:00','Online','Confirmed',500,?,?)""",
            (user["id"], trainer["id"], slot_id, future_date, now_str(), now_str()),
        )
        booking_id = cur_b.lastrowid

    resp = client.post(
        f"/api/bookings/{booking_id}/reschedule",
        json={"new_slot_id": slot_id},
        content_type="application/json",
    )
    assert resp.status_code == 400
    assert "different" in resp.get_json()["message"].lower() or "same" in resp.get_json()["message"].lower()


def test_other_user_cannot_cancel_booking(client, verified_trainer):
    """User B must not cancel User A's booking."""
    for suffix, phone in [("ca", "9400000003"), ("cb", "9400000004")]:
        client.post(
            "/api/auth/register",
            json={
                "name": f"User {suffix}",
                "email": f"user{suffix}@ftbs.test",
                "phone": phone,
                "password": "Password1",
            },
            content_type="application/json",
        )

    from backend.db import get_db, now_str
    with get_db(write=True) as db:
        user_a = db.fetchone("SELECT id FROM users WHERE email='userca@ftbs.test'")
        trainer = db.fetchone("SELECT id FROM trainers LIMIT 1")
        assert user_a is not None and trainer is not None

        future_date = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
        cur_s = db.execute(
            "INSERT INTO availability_slots (trainer_id, slot_date, start_time, end_time, status, created_at) VALUES (?,?,'11:00','12:00','Booked',?)",
            (trainer["id"], future_date, now_str()),
        )
        slot_id = cur_s.lastrowid
        cur_b = db.execute(
            """INSERT INTO bookings (booking_code, user_id, trainer_id, slot_id, booking_date,
               start_time, end_time, training_mode, status, session_fee, created_at, updated_at)
               VALUES ('FTBS-OWNER-001',?,?,?,?,'11:00','12:00','Online','Confirmed',500,?,?)""",
            (user_a["id"], trainer["id"], slot_id, future_date, now_str(), now_str()),
        )
        booking_id = cur_b.lastrowid

    # Log in as User B
    client.post(
        "/api/auth/login",
        json={"email": "usercb@ftbs.test", "password": "Password1"},
        content_type="application/json",
    )
    resp = client.post(
        f"/api/bookings/{booking_id}/cancel",
        json={"reason": "Stealing"},
        content_type="application/json",
    )
    assert resp.status_code == 403
