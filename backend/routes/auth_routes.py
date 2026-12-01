"""Authentication and session routes."""

import secrets
from flask import Blueprint, request, session

from backend.decorators import _load_current_user, csrf_protect, error_response, success_response
from backend.services.auth_service import (
    ServiceError,
    authenticate_user,
    register_trainer,
    register_user,
    reset_password_simulated,
)
from backend.services.notification_service import get_unread_count

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _ensure_csrf_token() -> str:
    if not session.get("csrf_token"):
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


@auth_bp.get("/csrf")
def get_csrf():
    return success_response({"csrf_token": _ensure_csrf_token()})


@auth_bp.get("/me")
def get_me():
    csrf_token = _ensure_csrf_token()
    user = _load_current_user()
    if not user:
        return success_response({"user": None, "csrf_token": csrf_token, "unread_notifications": 0})
    extra = {}
    if user["role"] == "trainer":
        from backend.services.trainer_service import get_trainer_by_user_id

        try:
            tr = get_trainer_by_user_id(user["id"])
            extra["trainer_id"] = tr["id"]
            extra["verification_status"] = tr["verification_status"]
        except ServiceError:
            pass
    user_payload = dict(user)
    user_payload.update(extra)
    unread = get_unread_count(user["id"])
    return success_response({"user": user_payload, "csrf_token": csrf_token, "unread_notifications": unread})


@auth_bp.post("/register")
@csrf_protect
def api_register_user():
    data = request.get_json(silent=True) or {}
    try:
        user = register_user(data)
        session["user_id"] = user["id"]
        session["role"] = user["role"]
        session["csrf_token"] = secrets.token_hex(32)
        return success_response(
            {"user": user, "csrf_token": session["csrf_token"]},
            message="Registration successful.",
            status_code=201,
        )
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@auth_bp.post("/trainer-register")
@csrf_protect
def api_register_trainer():
    data = request.get_json(silent=True) or {}
    try:
        user = register_trainer(data)
        session["user_id"] = user["id"]
        session["role"] = user["role"]
        session["csrf_token"] = secrets.token_hex(32)
        return success_response(
            {"user": user, "csrf_token": session["csrf_token"]},
            message="Trainer registration submitted. Verification status is Pending.",
            status_code=201,
        )
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@auth_bp.post("/login")
@csrf_protect
def api_login():
    data = request.get_json(silent=True) or {}
    try:
        user = authenticate_user(data.get("email", ""), data.get("password", ""))
        session.clear()
        session["user_id"] = user["id"]
        session["role"] = user["role"]
        session["csrf_token"] = secrets.token_hex(32)
        session.permanent = True
        return success_response(
            {"user": user, "csrf_token": session["csrf_token"]},
            message="Login successful.",
        )
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)


@auth_bp.post("/logout")
@csrf_protect
def api_logout():
    session.clear()
    new_token = _ensure_csrf_token()
    return success_response({"csrf_token": new_token}, message="Logged out successfully.")


@auth_bp.post("/reset-password")
@csrf_protect
def api_reset_password():
    data = request.get_json(silent=True) or {}
    try:
        reset_password_simulated(
            data.get("email", ""),
            data.get("phone", ""),
            data.get("new_password", ""),
        )
        return success_response(
            message="Password reset successful (college-demo simulated verification). You may now log in."
        )
    except ServiceError as exc:
        return error_response(exc.message, exc.status_code)
