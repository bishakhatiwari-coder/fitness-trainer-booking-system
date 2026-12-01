"""User profile, notifications, and complaints API routes."""

from flask import Blueprint, g, request

from backend.decorators import csrf_protect, error_response, login_required, success_response
from backend.services.auth_service import ServiceError
from backend.services.notification_service import (
    generate_due_reminders_for_user,
    get_unread_count,
    list_notifications,
    mark_all_read,
    mark_notification_read,
)
from backend.services.user_service import (
    create_complaint,
    get_user_profile,
    list_user_complaints,
    update_user_profile,
)

user_bp = Blueprint("users", __name__, url_prefix="/api/users")


@user_bp.get("/profile")
@login_required
def api_get_profile():
    try:
        profile = get_user_profile(g.current_user["id"])
        return success_response({"profile": profile})
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@user_bp.put("/profile")
@login_required
@csrf_protect
def api_update_profile():
    data = request.get_json(silent=True) or {}
    try:
        profile = update_user_profile(g.current_user["id"], data)
        return success_response({"profile": profile}, message="Profile updated successfully.")
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@user_bp.get("/notifications")
@login_required
def api_list_notifications():
    data = list_notifications(g.current_user["id"])
    return success_response(data)


@user_bp.get("/notifications/unread-count")
@login_required
def api_unread_count():
    return success_response({"unread_count": get_unread_count(g.current_user["id"])})


@user_bp.patch("/notifications/<int:notif_id>/read")
@login_required
@csrf_protect
def api_mark_read(notif_id: int):
    updated = mark_notification_read(g.current_user["id"], notif_id)
    if not updated:
        return error_response("Notification not found.", 404)
    return success_response(
        {"unread_count": get_unread_count(g.current_user["id"])},
        message="Notification marked as read.",
    )


@user_bp.post("/notifications/read-all")
@login_required
@csrf_protect
def api_mark_all_read():
    count = mark_all_read(g.current_user["id"])
    return success_response({"marked_count": count, "unread_count": 0}, message="All notifications marked as read.")


@user_bp.post("/notifications/check-reminders")
@login_required
@csrf_protect
def api_check_reminders():
    created = generate_due_reminders_for_user(g.current_user["id"])
    return success_response(
        {"created_count": created, "unread_count": get_unread_count(g.current_user["id"])},
        message=f"Simulated reminder check complete ({created} new reminder(s)).",
    )


@user_bp.get("/complaints")
@login_required
def api_list_complaints():
    items = list_user_complaints(g.current_user["id"])
    return success_response({"complaints": items})


@user_bp.post("/complaints")
@login_required
@csrf_protect
def api_create_complaint():
    data = request.get_json(silent=True) or {}
    try:
        complaint = create_complaint(g.current_user["id"], data)
        return success_response({"complaint": complaint}, message="Complaint submitted to administrator.", status_code=201)
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)
