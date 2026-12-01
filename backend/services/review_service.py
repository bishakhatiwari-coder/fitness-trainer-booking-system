"""Rating and review service with completion and uniqueness enforcement."""

from backend.db import DBConnection, get_db, now_str
from backend.services.auth_service import ServiceError
from backend.validators import validate_required_fields


def recalculate_trainer_rating(db: DBConnection, trainer_id: int) -> None:
    agg = db.fetchone(
        """SELECT COUNT(*) AS cnt, COALESCE(AVG(rating), 0) AS avg_rating
           FROM reviews
           WHERE trainer_id = ? AND status = 'Visible'""",
        (trainer_id,),
    )
    cnt = int(agg["cnt"]) if agg else 0
    avg_val = round(float(agg["avg_rating"]), 2) if cnt > 0 else 0.0
    db.execute(
        "UPDATE trainers SET rating_avg = ?, review_count = ?, updated_at = ? WHERE id = ?",
        (avg_val, cnt, now_str(), trainer_id),
    )


def submit_review(user_id: int, data: dict) -> dict:
    err = validate_required_fields(data, ["booking_id", "rating", "comment"])
    if err:
        raise ServiceError(err, 400)

    try:
        booking_id = int(data["booking_id"])
        rating = int(data["rating"])
    except (ValueError, TypeError):
        raise ServiceError("booking_id and rating must be integers.", 400)

    if rating < 1 or rating > 5:
        raise ServiceError("Rating must be between 1 and 5 stars.", 400)

    comment = data["comment"].strip()
    if len(comment) < 5:
        raise ServiceError("Please write a brief review (at least 5 characters).", 400)

    ts = now_str()
    with get_db(write=True) as db:
        booking = db.fetchone("SELECT * FROM bookings WHERE id = ?", (booking_id,))
        if not booking:
            raise ServiceError("Booking not found.", 404)
        if booking["user_id"] != user_id:
            raise ServiceError("Forbidden: you can only review your own bookings.", 403)
        if booking["status"] != "Completed":
            raise ServiceError("You can only submit a review after the session is marked Completed.", 400)

        existing = db.fetchone("SELECT id FROM reviews WHERE booking_id = ?", (booking_id,))
        if existing:
            raise ServiceError("A review has already been submitted for this booking.", 409)

        cur = db.execute(
            """INSERT INTO reviews (booking_id, user_id, trainer_id, rating, comment, status, created_at)
               VALUES (?, ?, ?, ?, ?, 'Visible', ?)""",
            (booking_id, user_id, booking["trainer_id"], rating, comment, ts),
        )
        recalculate_trainer_rating(db, booking["trainer_id"])
        return db.fetchone(
            """SELECT r.*, u.name AS user_name, tu.name AS trainer_name, b.booking_code
               FROM reviews r
               JOIN users u ON r.user_id = u.id
               JOIN trainers t ON r.trainer_id = t.id
               JOIN users tu ON t.user_id = tu.id
               JOIN bookings b ON r.booking_id = b.id
               WHERE r.id = ?""",
            (cur.lastrowid,),
        )


def list_user_reviews(user_id: int) -> dict:
    with get_db() as db:
        submitted = db.fetchall(
            """SELECT r.*, tu.name AS trainer_name, t.specialization, b.booking_code, b.booking_date
               FROM reviews r
               JOIN trainers t ON r.trainer_id = t.id
               JOIN users tu ON t.user_id = tu.id
               JOIN bookings b ON r.booking_id = b.id
               WHERE r.user_id = ?
               ORDER BY r.id DESC""",
            (user_id,),
        )
        eligible = db.fetchall(
            """SELECT b.id AS booking_id, b.booking_code, b.booking_date, b.start_time, b.end_time,
                      tu.name AS trainer_name, t.id AS trainer_id, t.specialization
               FROM bookings b
               JOIN trainers t ON b.trainer_id = t.id
               JOIN users tu ON t.user_id = tu.id
               LEFT JOIN reviews r ON r.booking_id = b.id
               WHERE b.user_id = ? AND b.status = 'Completed' AND r.id IS NULL
               ORDER BY b.booking_date DESC""",
            (user_id,),
        )
    return {"submitted": submitted, "eligible_bookings": eligible}


def list_public_reviews(limit: int = 12) -> list[dict]:
    with get_db() as db:
        return db.fetchall(
            """SELECT r.id, r.rating, r.comment, r.created_at,
                      u.name AS user_name, tu.name AS trainer_name, t.specialization
               FROM reviews r
               JOIN users u ON r.user_id = u.id
               JOIN trainers t ON r.trainer_id = t.id
               JOIN users tu ON t.user_id = tu.id
               WHERE r.status = 'Visible'
               ORDER BY r.id DESC
               LIMIT ?""",
            (limit,),
        )
