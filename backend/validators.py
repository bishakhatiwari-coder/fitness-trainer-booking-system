"""Input validation and sanitization helpers."""

import re
from datetime import datetime
from typing import Optional

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^[0-9+\-\s()]{7,20}$")
DATE_REGEX = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_REGEX = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")

SPECIALIZATIONS = {"Yoga", "Weight Loss", "Cardio", "Muscle Building", "Other"}
TRAINING_MODES = {"Online", "In-person", "Both"}
BOOKING_MODES = {"Online", "In-person"}
PAYMENT_METHODS = {"UPI", "Credit/Debit Card", "Net Banking", "Cash", "Pay After Session"}
SIMULATED_OUTCOMES = {"Success", "Pending", "Failed"}
COMPLAINT_STATUSES = {"Open", "In Progress", "Resolved", "Dismissed"}


def validate_required_fields(data: dict, required: list[str]) -> Optional[str]:
    """Return error message if any required field is missing or blank."""
    for field in required:
        val = data.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            return f"Field '{field}' is required."
    return None


def validate_email(email: str) -> Optional[str]:
    if not email or not EMAIL_REGEX.match(email.strip()):
        return "Please enter a valid email address."
    return None


def validate_phone(phone: str) -> Optional[str]:
    if not phone or not PHONE_REGEX.match(phone.strip()):
        return "Please enter a valid phone number (7-20 digits)."
    digits = re.sub(r"\D", "", phone)
    if len(digits) < 7 or len(digits) > 15:
        return "Phone number must contain between 7 and 15 digits."
    return None


def validate_password(password: str) -> Optional[str]:
    if not password or len(password) < 6:
        return "Password must be at least 6 characters long."
    return None


def validate_date_str(date_str: str, label: str = "date") -> Optional[str]:
    if not date_str or not DATE_REGEX.match(date_str.strip()):
        return f"Invalid {label} format. Expected YYYY-MM-DD."
    try:
        datetime.strptime(date_str.strip(), "%Y-%m-%d")
    except ValueError:
        return f"Invalid calendar {label}."
    return None


def validate_time_range(slot_date: str, start_time: str, end_time: str, allow_past: bool = False) -> Optional[str]:
    err = validate_date_str(slot_date, "slot date")
    if err:
        return err
    if not start_time or not TIME_REGEX.match(start_time.strip()):
        return "Invalid start_time format. Expected HH:MM (24-hour)."
    if not end_time or not TIME_REGEX.match(end_time.strip()):
        return "Invalid end_time format. Expected HH:MM (24-hour)."
    if start_time >= end_time:
        return "End time must be strictly after start time."
    if not allow_past:
        slot_dt = datetime.strptime(f"{slot_date.strip()} {start_time.strip()}", "%Y-%m-%d %H:%M")
        if slot_dt <= datetime.now():
            return "Availability slot cannot be in the past."
    return None


def validate_url_or_empty(url: Optional[str]) -> Optional[str]:
    if not url or not url.strip():
        return None
    cleaned = url.strip()
    if cleaned.startswith("/uploads/") or cleaned.startswith("http://") or cleaned.startswith("https://"):
        return None
    return "Photo URL must start with http://, https://, or /uploads/."


def allowed_image_file(filename: str, allowed_exts: set[str]) -> bool:
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in allowed_exts
