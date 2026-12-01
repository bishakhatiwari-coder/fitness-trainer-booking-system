"""Authentication, role-based access control, and CSRF decorators."""

from functools import wraps
from typing import Callable

from flask import current_app, g, jsonify, request, session

from backend.db import get_db


def error_response(message: str, status_code: int = 400):
    """Consistent JSON error payload across all API endpoints."""
    return jsonify({"success": False, "message": message}), status_code


def success_response(data: dict = None, message: str = None, status_code: int = 200):
    payload = {"success": True}
    if message:
        payload["message"] = message
    if data:
        payload.update(data)
    return jsonify(payload), status_code


def _load_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    with get_db() as db:
        user = db.fetchone(
            "SELECT id, name, email, phone, role, is_active, profile_bio, fitness_goal, created_at FROM users WHERE id = ?",
            (user_id,),
        )
    if not user or not user["is_active"]:
        session.clear()
        return None
    return user


def login_required(fn: Callable) -> Callable:
    """Require an active authenticated user session."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = _load_current_user()
        if not user:
            return error_response("Authentication required. Please log in.", 401)
        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper


def role_required(*roles: str) -> Callable:
    """Restrict access to users whose role is in `roles`."""

    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = _load_current_user()
            if not user:
                return error_response("Authentication required. Please log in.", 401)
            if user["role"] not in roles:
                return error_response("Forbidden: you do not have permission to access this resource.", 403)
            g.current_user = user
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def csrf_protect(fn: Callable) -> Callable:
    """Validate X-CSRF-Token header against session token for mutating requests."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        if current_app.config.get("CSRF_ENABLED", True) and request.method in ("POST", "PUT", "PATCH", "DELETE"):
            expected = session.get("csrf_token")
            provided = request.headers.get("X-CSRF-Token")
            if not expected or not provided or expected != provided:
                return error_response("Invalid or missing CSRF token. Please refresh and try again.", 403)
        return fn(*args, **kwargs)

    return wrapper
