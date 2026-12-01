"""Booking creation, viewing, cancellation, and rescheduling API routes."""

from flask import Blueprint, g, request

from backend.decorators import csrf_protect, error_response, login_required, role_required, success_response
from backend.services.auth_service import ServiceError
from backend.services.booking_service import (
    cancel_booking,
    create_booking,
    get_booking_detail,
    list_user_bookings,
    reschedule_booking,
)

booking_bp = Blueprint("bookings", __name__, url_prefix="/api/bookings")


@booking_bp.post("")
@role_required("user")
@csrf_protect
def api_create_booking():
    data = request.get_json(silent=True) or {}
    try:
        booking = create_booking(g.current_user["id"], data)
        return success_response(
            {"booking": booking},
            message=f"Booking confirmed with ID {booking['booking_code']}.",
            status_code=201,
        )
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@booking_bp.get("/my")
@role_required("user")
def api_my_bookings():
    bookings = list_user_bookings(g.current_user["id"])
    return success_response({"bookings": bookings})


@booking_bp.get("/<int:booking_id>")
@login_required
def api_get_booking(booking_id: int):
    try:
        booking = get_booking_detail(booking_id, g.current_user)
        return success_response({"booking": booking})
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@booking_bp.post("/<int:booking_id>/cancel")
@role_required("user")
@csrf_protect
def api_cancel_booking(booking_id: int):
    data = request.get_json(silent=True) or {}
    try:
        booking = cancel_booking(g.current_user["id"], booking_id, reason=data.get("reason"))
        return success_response({"booking": booking}, message="Booking cancelled successfully.")
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@booking_bp.post("/<int:booking_id>/reschedule")
@role_required("user")
@csrf_protect
def api_reschedule_booking(booking_id: int):
    data = request.get_json(silent=True) or {}
    try:
        booking = reschedule_booking(g.current_user["id"], booking_id, data.get("new_slot_id"))
        return success_response({"booking": booking}, message="Booking rescheduled successfully.")
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)
