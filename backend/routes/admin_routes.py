"""Administrator management, analytics, moderation, and CSV export routes."""

from flask import Blueprint, Response, request

from backend.decorators import csrf_protect, error_response, role_required, success_response
from backend.services.admin_service import (
    delete_review_admin,
    generate_report,
    get_dashboard_overview,
    list_all_bookings,
    list_all_complaints,
    list_all_payments,
    list_all_reviews_admin,
    list_all_trainers,
    list_all_users,
    moderate_review,
    report_to_csv,
    toggle_user_active,
    update_booking_status_admin,
    update_complaint_admin,
    update_payment_status_admin,
    verify_trainer,
)
from backend.services.auth_service import ServiceError
from backend.services.notification_service import generate_all_due_reminders

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@admin_bp.get("/dashboard")
@role_required("admin")
def api_admin_dashboard():
    return success_response(get_dashboard_overview())


@admin_bp.get("/users")
@role_required("admin")
def api_admin_users():
    return success_response({"users": list_all_users()})


@admin_bp.patch("/users/<int:user_id>/status")
@role_required("admin")
@csrf_protect
def api_toggle_user(user_id: int):
    data = request.get_json(silent=True) or {}
    if "is_active" not in data:
        return error_response("Field 'is_active' is required.", 400)
    try:
        user = toggle_user_active(user_id, bool(data["is_active"]))
        return success_response({"user": user}, message="User status updated.")
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@admin_bp.get("/trainers")
@role_required("admin")
def api_admin_trainers():
    return success_response({"trainers": list_all_trainers()})


@admin_bp.patch("/trainers/<int:trainer_id>/verify")
@role_required("admin")
@csrf_protect
def api_verify_trainer(trainer_id: int):
    data = request.get_json(silent=True) or {}
    try:
        trainer = verify_trainer(trainer_id, data.get("verification_status", ""))
        return success_response(
            {"trainer": trainer},
            message=f"Trainer verification updated to {trainer['verification_status']}.",
        )
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@admin_bp.get("/bookings")
@role_required("admin")
def api_admin_bookings():
    return success_response({"bookings": list_all_bookings()})


@admin_bp.patch("/bookings/<int:booking_id>/status")
@role_required("admin")
@csrf_protect
def api_admin_booking_status(booking_id: int):
    data = request.get_json(silent=True) or {}
    try:
        booking = update_booking_status_admin(booking_id, data.get("status", ""))
        return success_response({"booking": booking}, message="Booking status updated.")
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@admin_bp.get("/payments")
@role_required("admin")
def api_admin_payments():
    return success_response({"payments": list_all_payments()})


@admin_bp.patch("/payments/<int:payment_id>/status")
@role_required("admin")
@csrf_protect
def api_admin_payment_status(payment_id: int):
    data = request.get_json(silent=True) or {}
    try:
        payment = update_payment_status_admin(payment_id, data.get("payment_status", ""))
        return success_response({"payment": payment}, message="Payment status updated.")
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@admin_bp.get("/reviews")
@role_required("admin")
def api_admin_reviews():
    return success_response({"reviews": list_all_reviews_admin()})


@admin_bp.patch("/reviews/<int:review_id>")
@role_required("admin")
@csrf_protect
def api_admin_moderate_review(review_id: int):
    data = request.get_json(silent=True) or {}
    try:
        review = moderate_review(review_id, data.get("status", ""), data.get("moderation_note", ""))
        return success_response({"review": review}, message="Review moderation updated.")
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@admin_bp.delete("/reviews/<int:review_id>")
@role_required("admin")
@csrf_protect
def api_admin_delete_review(review_id: int):
    try:
        delete_review_admin(review_id)
        return success_response(message="Review removed.")
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@admin_bp.get("/complaints")
@role_required("admin")
def api_admin_complaints():
    return success_response({"complaints": list_all_complaints()})


@admin_bp.patch("/complaints/<int:complaint_id>")
@role_required("admin")
@csrf_protect
def api_admin_update_complaint(complaint_id: int):
    data = request.get_json(silent=True) or {}
    try:
        complaint = update_complaint_admin(
            complaint_id,
            data.get("status", ""),
            data.get("admin_response", ""),
        )
        return success_response({"complaint": complaint}, message="Complaint updated.")
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@admin_bp.post("/reminders/send")
@role_required("admin")
@csrf_protect
def api_send_due_reminders():
    created = generate_all_due_reminders()
    return success_response(
        {"created_count": created},
        message=f"Simulated reminders dispatched: {created} reminder(s) created for sessions within 24 hours.",
    )


@admin_bp.get("/reports")
@role_required("admin")
def api_admin_reports():
    report_type = request.args.get("type", "bookings").strip()
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()
    try:
        report = generate_report(report_type, start_date, end_date)
        return success_response({"report": report})
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@admin_bp.get("/reports/export")
@role_required("admin")
def api_admin_reports_export():
    report_type = request.args.get("type", "bookings").strip()
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()
    try:
        report = generate_report(report_type, start_date, end_date)
        csv_text = report_to_csv(report)
        filename = f"ftbs_{report_type}_report.csv"
        return Response(
            csv_text,
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)
