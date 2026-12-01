"""Simulated payment and receipt routes."""

from flask import Blueprint, g, request

from backend.decorators import csrf_protect, error_response, login_required, role_required, success_response
from backend.services.auth_service import ServiceError
from backend.services.payment_service import get_receipt, process_simulated_payment

payment_bp = Blueprint("payments", __name__, url_prefix="/api/payments")


@payment_bp.post("/simulate")
@role_required("user")
@csrf_protect
def api_simulate_payment():
    data = request.get_json(silent=True) or {}
    try:
        payment = process_simulated_payment(g.current_user["id"], data)
        return success_response(
            {"payment": payment},
            message=f"Simulated payment recorded with status: {payment['payment_status']}.",
        )
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@payment_bp.get("/receipt/<int:booking_id>")
@login_required
def api_get_receipt(booking_id: int):
    try:
        receipt = get_receipt(booking_id, g.current_user)
        return success_response({"receipt": receipt})
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)
