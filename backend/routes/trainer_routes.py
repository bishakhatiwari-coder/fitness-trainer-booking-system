"""Trainer discovery and trainer dashboard/availability routes."""

import uuid
from pathlib import Path

from flask import Blueprint, current_app, g, request
from werkzeug.utils import secure_filename

from backend.decorators import csrf_protect, error_response, role_required, success_response
from backend.services.auth_service import ServiceError
from backend.services.trainer_service import (
    add_availability_slot,
    delete_availability_slot,
    get_trainer_by_user_id,
    get_trainer_dashboard,
    get_trainer_detail,
    list_trainer_bookings,
    list_trainer_slots,
    mark_booking_completed,
    search_trainers,
    update_availability_slot,
    update_trainer_photo,
    update_trainer_profile,
)
from backend.validators import allowed_image_file

trainer_bp = Blueprint("trainers", __name__, url_prefix="/api/trainers")


@trainer_bp.get("")
def api_search_trainers():
    try:
        trainers = search_trainers(request.args)
        return success_response({"trainers": trainers, "count": len(trainers)})
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@trainer_bp.get("/<int:trainer_id>")
def api_trainer_detail(trainer_id: int):
    try:
        trainer = get_trainer_detail(trainer_id)
        return success_response({"trainer": trainer})
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@trainer_bp.get("/me/dashboard")
@role_required("trainer")
def api_trainer_dashboard():
    try:
        data = get_trainer_dashboard(g.current_user["id"])
        return success_response(data)
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@trainer_bp.get("/me/profile")
@role_required("trainer")
def api_get_my_trainer_profile():
    try:
        trainer = get_trainer_by_user_id(g.current_user["id"])
        return success_response({"trainer": trainer})
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@trainer_bp.put("/me/profile")
@role_required("trainer")
@csrf_protect
def api_update_my_trainer_profile():
    data = request.get_json(silent=True) or {}
    try:
        trainer = update_trainer_profile(g.current_user["id"], data)
        return success_response({"trainer": trainer}, message="Trainer profile updated successfully.")
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@trainer_bp.post("/me/photo")
@role_required("trainer")
@csrf_protect
def api_upload_trainer_photo():
    if "photo" not in request.files:
        return error_response("No photo file provided.", 400)
    file = request.files["photo"]
    if not file or not file.filename:
        return error_response("No selected file.", 400)

    allowed = current_app.config.get("ALLOWED_IMAGE_EXTENSIONS", {"png", "jpg", "jpeg", "webp", "gif"})
    if not allowed_image_file(file.filename, allowed):
        return error_response("Invalid file type. Allowed formats: png, jpg, jpeg, webp, gif.", 400)

    safe_name = secure_filename(file.filename)
    unique_name = f"trainer_{g.current_user['id']}_{uuid.uuid4().hex[:8]}_{safe_name}"
    upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
    upload_dir.mkdir(parents=True, exist_ok=True)
    file.save(str(upload_dir / unique_name))

    photo_url = f"/uploads/{unique_name}"
    try:
        trainer = update_trainer_photo(g.current_user["id"], photo_url)
        return success_response({"photo_url": photo_url, "trainer": trainer}, message="Profile photo uploaded.")
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@trainer_bp.get("/me/slots")
@role_required("trainer")
def api_list_my_slots():
    try:
        slots = list_trainer_slots(g.current_user["id"])
        return success_response({"slots": slots})
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@trainer_bp.post("/me/slots")
@role_required("trainer")
@csrf_protect
def api_add_slot():
    data = request.get_json(silent=True) or {}
    try:
        slot = add_availability_slot(g.current_user["id"], data)
        return success_response({"slot": slot}, message="Availability slot added.", status_code=201)
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@trainer_bp.put("/me/slots/<int:slot_id>")
@role_required("trainer")
@csrf_protect
def api_update_slot(slot_id: int):
    data = request.get_json(silent=True) or {}
    try:
        slot = update_availability_slot(g.current_user["id"], slot_id, data)
        return success_response({"slot": slot}, message="Availability slot updated.")
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@trainer_bp.delete("/me/slots/<int:slot_id>")
@role_required("trainer")
@csrf_protect
def api_delete_slot(slot_id: int):
    try:
        delete_availability_slot(g.current_user["id"], slot_id)
        return success_response(message="Availability slot deleted.")
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@trainer_bp.get("/me/bookings")
@role_required("trainer")
def api_trainer_bookings():
    try:
        bookings = list_trainer_bookings(g.current_user["id"])
        return success_response({"bookings": bookings})
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@trainer_bp.post("/me/bookings/<int:booking_id>/complete")
@role_required("trainer")
@csrf_protect
def api_complete_booking(booking_id: int):
    try:
        booking = mark_booking_completed(g.current_user["id"], booking_id)
        return success_response({"booking": booking}, message="Session marked as Completed.")
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)
