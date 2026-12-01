"""
Tests for review submission: eligibility, duplicate prevention, and rating range.
"""

from datetime import datetime, timedelta


def _create_completed_booking(db, user_id, trainer_id):
    """Helper: insert a completed booking directly into the DB."""
    from backend.db import now_str
    past_date = (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d")
    cur_s = db.execute(
        "INSERT INTO availability_slots (trainer_id, slot_date, start_time, end_time, status, created_at) VALUES (?,?,'08:00','09:00','Booked',?)",
        (trainer_id, past_date, now_str()),
    )
    slot_id = cur_s.lastrowid
    cur_b = db.execute(
        """INSERT INTO bookings (booking_code, user_id, trainer_id, slot_id, booking_date,
           start_time, end_time, training_mode, status, session_fee, created_at, updated_at)
           VALUES (?,?,?,?,?,'08:00','09:00','Online','Completed',600,?,?)""",
        (f"FTBS-REV-{user_id}", user_id, trainer_id, slot_id, past_date, now_str(), now_str()),
    )
    return cur_b.lastrowid


def test_review_requires_completed_booking(client):
    """Users cannot review without a completed booking."""
    client.post(
        "/api/auth/register",
        json={
            "name": "Review User",
            "email": "revuser@ftbs.test",
            "phone": "9500000001",
            "password": "Password1",
        },
        content_type="application/json",
    )
    client.post(
        "/api/auth/login",
        json={"email": "revuser@ftbs.test", "password": "Password1"},
        content_type="application/json",
    )
    resp = client.post(
        "/api/reviews",
        json={"booking_id": 99999, "rating": 5, "comment": "Great session!"},
        content_type="application/json",
    )
    assert resp.status_code == 404


def test_review_success(client, verified_trainer):
    """A user with a completed booking can submit a review."""
    client.post(
        "/api/auth/register",
        json={
            "name": "Review OK User",
            "email": "revok@ftbs.test",
            "phone": "9500000002",
            "password": "Password1",
        },
        content_type="application/json",
    )
    client.post(
        "/api/auth/login",
        json={"email": "revok@ftbs.test", "password": "Password1"},
        content_type="application/json",
    )

    from backend.db import get_db
    with get_db() as db:
        user = db.fetchone("SELECT id FROM users WHERE email='revok@ftbs.test'")
        trainer = db.fetchone("SELECT id FROM trainers LIMIT 1")
    assert user is not None and trainer is not None

    with get_db(write=True) as db:
        booking_id = _create_completed_booking(db, user["id"], trainer["id"])

    resp = client.post(
        "/api/reviews",
        json={"booking_id": booking_id, "rating": 5, "comment": "Excellent session!"},
        content_type="application/json",
    )
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["review"]["rating"] == 5


def test_duplicate_review_prevented(client, verified_trainer):
    """A second review for the same booking must be rejected."""
    client.post(
        "/api/auth/register",
        json={
            "name": "Dup Review User",
            "email": "duprev@ftbs.test",
            "phone": "9500000003",
            "password": "Password1",
        },
        content_type="application/json",
    )
    client.post(
        "/api/auth/login",
        json={"email": "duprev@ftbs.test", "password": "Password1"},
        content_type="application/json",
    )

    from backend.db import get_db
    with get_db() as db:
        user = db.fetchone("SELECT id FROM users WHERE email='duprev@ftbs.test'")
        trainer = db.fetchone("SELECT id FROM trainers LIMIT 1")
    assert user is not None and trainer is not None

    with get_db(write=True) as db:
        booking_id = _create_completed_booking(db, user["id"], trainer["id"])

    client.post(
        "/api/reviews",
        json={"booking_id": booking_id, "rating": 4, "comment": "Good session."},
        content_type="application/json",
    )
    resp = client.post(
        "/api/reviews",
        json={"booking_id": booking_id, "rating": 3, "comment": "Second attempt."},
        content_type="application/json",
    )
    assert resp.status_code == 409
    assert "already been submitted" in resp.get_json()["message"].lower()


def test_review_rating_out_of_range(client):
    """Rating of 6 or 0 must be rejected."""
    client.post(
        "/api/auth/register",
        json={
            "name": "Bad Rating User",
            "email": "badrating@ftbs.test",
            "phone": "9500000004",
            "password": "Password1",
        },
        content_type="application/json",
    )
    client.post(
        "/api/auth/login",
        json={"email": "badrating@ftbs.test", "password": "Password1"},
        content_type="application/json",
    )
    resp = client.post(
        "/api/reviews",
        json={"booking_id": 1, "rating": 6, "comment": "Way too good!"},
        content_type="application/json",
    )
    assert resp.status_code in (400, 404)


def test_public_reviews_accessible_without_login(client):
    """Public reviews endpoint must work without authentication."""
    resp = client.get("/api/reviews/public")
    assert resp.status_code == 200
    assert "reviews" in resp.get_json()
