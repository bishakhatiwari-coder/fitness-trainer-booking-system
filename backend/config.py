"""Application configuration loader supporting root and backend/.env execution."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = Path(__file__).resolve().parent

# Load .env from project root first, then backend/.env as fallback
for env_candidate in (BASE_DIR / ".env", BACKEND_DIR / ".env"):
    if env_candidate.exists():
        load_dotenv(env_candidate, override=False)


def _resolve_path(raw_path: str, default_rel: str) -> str:
    value = (raw_path or default_rel).strip()
    if value == ":memory:":
        return ":memory:"
    path = Path(value)
    if not path.is_absolute():
        path = BASE_DIR / path
    return str(path.resolve())


def _as_bool(val: str, default: bool = False) -> bool:
    if val is None:
        return default
    return str(val).strip().lower() in ("1", "true", "yes", "on")


class Config:
    """Central Flask and database configuration."""

    BASE_DIR = BASE_DIR
    FRONTEND_DIR = BASE_DIR / "frontend"

    SECRET_KEY = os.environ.get("SECRET_KEY", "ftbs-dev-secret-key-change-in-prod")
    DEBUG = _as_bool(os.environ.get("DEBUG"), default=False)
    PORT = int(os.environ.get("PORT", "5000"))

    DB_ENGINE = os.environ.get("DB_ENGINE", "sqlite").strip().lower()
    SQLITE_PATH = _resolve_path(os.environ.get("SQLITE_PATH"), "database/ftbs.db")

    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "ftbs_db")

    UPLOAD_FOLDER = _resolve_path(os.environ.get("UPLOAD_FOLDER"), "uploads")
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH_MB", "5")) * 1024 * 1024
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

    AUTO_SEED = _as_bool(os.environ.get("AUTO_SEED"), default=True)
    CSRF_ENABLED = _as_bool(os.environ.get("CSRF_ENABLED"), default=True)

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 7  # 7 days
