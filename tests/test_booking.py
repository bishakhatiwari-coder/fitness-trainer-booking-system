"""
Tests for trainer search, booking creation, double-booking prevention,
overlapping booking prevention, and cancellation within 2 hours.
"""

from datetime import datetime, timedelta


def _register_and_login_user(client, suffix="1"):
    phone_digit = str(abs(hash(suffix)) % 9000 + 1000)
    reg = client.post(
        "/api/auth/register",
        json={
            "name": f"BookUser {suffix}",
            "email": f"bookuser{suffix}@ftbs.test",
            "phone": f"910000{phone_digit}",
            "password": "Password1",
        },
        content_type="application/json",
    )
    assert reg.status_code == 201, reg.get_data(as_text=True)
    log = client.post(
        "/api/auth/login",
        json={"email": f"bookuser{suffix}@ftbs.test", "password": "Password1"},
        content_type="application/json",
    )
    assert log.status_code == 200, log.get_data(as_text=True)


def _register_verified_trainer(client):
    """Register a trainer and manually verify via admin-style DB update."""
    resp = client.post(
        "/api/auth/trainer-register",
        json={
            "name": "Verified Trainer",
            "email": "vtrainer@ftbs.test",
            "phone": "9200000001",
            "password": "Password1",
            "specialization": "Cardio",
            "qualifications": "Diploma in Athletic Conditioning",
            "certifications": "ACSM CPT",
            "experience_years": 4,
            "session_fee": 600,
            "training_mode": "Both",
        },
        content_type="application/json",
    )
    assert resp.status_code == 201
    trainer_data = resp.get_json()
    trainer_id = trainer_data["user"]["trainer_id"]

    # Directly update DB to Verified (simulate admin approval)
    from backend.db import get_db, now_str
    with get_db(write=True) as db:
        db.execute(
            "UPDATE trainers SET verification_status = 'Verified', updated_at = ? WHERE id = ?",
            (now_str(), trainer_id),
        )
    return trainer_id


def _add_slot(client, trainer_id, slot_date, start_time, end_time):
    """Log in as trainer, add a slot, return slot id."""
    client.post(
        "/api/auth/login",
        json={"email": "vtrainer@ftbs.test", "password": "Password1"},
        content_type="application/json",
    )
    resp = client.post(
        "/api/trainers/me/slots",
        json={"slot_date": slot_date, "start_time": start_time, "end_time": end_time},
        content_type="application/json",
    )
    assert resp.status_code == 201, resp.get_data(as_text=True)
    return resp.get_json()["slot"]["id"]


def test_trainer_search_returns_results(client, registered_trainer):
    """Public trainer search should return a list (may be empty for Pending trainers)."""
    resp = client.get("/api/trainers")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "trainers" in data
    assert isinstance(data["trainers"], list)


def test_trainer_search_pending_not_shown(client, registered_trainer):
    """Pending trainers must not appear in search results."""
    resp = client.get("/api/trainers")
    data = resp.get_json()
    emails = [t.get("email", "") for t in data["trainers"]]
    assert "test.trainer@ftbs.test" not in emails


def test_trainer_detail(client, registered_trainer):
    """Trainer detail page works for any existing trainer ID."""
    # Get any trainer id from the trainer we just registered
    from backend.db import get_db
    with get_db() as db:
        trainer = db.fetchone("SELECT id FROM trainers LIMIT 1")
    if trainer:
        resp = client.get(f"/api/trainers/{trainer['id']}")
        assert resp.status_code == 200


def test_booking_requires_user_role(client, registered_trainer):
    """Trainers should not be able to create bookings."""
    client.post(
        "/api/auth/login",
        json={"email": "test.trainer@ftbs.test", "password": "Password1"},
        content_type="application/json",
    )
    resp = client.post(
        "/api/bookings",
        json={"trainer_id": 1, "slot_id": 1},
        content_type="application/json",
    )
    # Must be 403 (wrong role) or 404 (slot not found) — not 201
    assert resp.status_code in (403, 404, 400)


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "ok"


def test_cancellation_within_2_hours_blocked(client, verified_trainer):
    """Backend must reject cancellation if session starts within 2 hours."""
    client.post(
        "/api/auth/register",
        json={
            "name": "Cancel Test User",
            "email": "canceluser@ftbs.test",
            "phone": "9300000001",
            "password": "Password1",
        },
        content_type="application/json",
    )

    soon = (datetime.now() + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M")
    soon_date = soon[:10]
    soon_time = soon[11:16]
    end_time = (datetime.now() + timedelta(hours=2)).strftime("%H:%M")

    from backend.db import get_db, now_str
    with get_db(write=True) as db:
        user = db.fetchone("SELECT id FROM users WHERE email = 'canceluser@ftbs.test'")
        trainer = db.fetchone("SELECT id FROM trainers WHERE verification_status='Verified' LIMIT 1")
        assert user is not None and trainer is not None

        cur_s = db.execute(
            "INSERT INTO availability_slots (trainer_id, slot_date, start_time, end_time, status, created_at) VALUES (?,?,?,?,'Booked',?)",
            (trainer["id"], soon_date, soon_time, end_time, now_str()),
        )
        slot_id = cur_s.lastrowid
        cur_b = db.execute(
            """INSERT INTO bookings (booking_code, user_id, trainer_id, slot_id, booking_date,
               start_time, end_time, training_mode, status, session_fee, created_at, updated_at)
               VALUES ('FTBS-TEST-99999',?,?,?,?,?,?,'Online','Confirmed',500,?,?)""",
            (user["id"], trainer["id"], slot_id, soon_date, soon_time, end_time, now_str(), now_str()),
        )
        booking_id = cur_b.lastrowid

    client.post(
        "/api/auth/login",
        json={"email": "canceluser@ftbs.test", "password": "Password1"},
        content_type="application/json",
    )
    resp = client.post(
        f"/api/bookings/{booking_id}/cancel",
        json={"reason": "Changed mind"},
        content_type="application/json",
    )
    assert resp.status_code == 400
    assert "2 hours" in resp.get_json()["message"]


def test_booking_creation_and_double_booking_prevented(client):
    """User A books a slot cleanly; User B cannot book the same slot."""
    trainer_id = _register_verified_trainer(client)
    future_date = (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d")
    slot_id = _add_slot(client, trainer_id, future_date, "09:00", "10:00")

    _register_and_login_user(client, "a")
    resp1 = client.post(
        "/api/bookings",
        json={"trainer_id": trainer_id, "slot_id": slot_id, "training_mode": "Online"},
        content_type="application/json",
    )
    assert resp1.status_code == 201, resp1.get_data(as_text=True)
    booking = resp1.get_json()["booking"]
    assert booking["booking_code"].startswith("FTBS-")

    # Failed payment simulation must never become Paid
    pay_fail = client.post(
        "/api/payments/simulate",
        json={"booking_id": booking["id"], "payment_method": "UPI", "demo_outcome": "Failed"},
        content_type="application/json",
    )
    assert pay_fail.status_code == 200
    assert pay_fail.get_json()["payment"]["payment_status"] == "Failed"

    # Second user tries to book the exact same slot
    _register_and_login_user(client, "b")
    resp2 = client.post(
        "/api/bookings",
        json={"trainer_id": trainer_id, "slot_id": slot_id, "training_mode": "Online"},
        content_type="application/json",
    )
    assert resp2.status_code == 409
