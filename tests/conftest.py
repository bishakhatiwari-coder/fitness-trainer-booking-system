"""
Shared pytest fixtures for FTBS tests.
Uses an isolated temporary SQLite database file so connections share state reliably.
"""

import os
import sqlite3
import sys
import tempfile
from pathlib import Path

import pytest

# Ensure the project root is on the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


@pytest.fixture(scope="session")
def app():
    """Create the Flask app wired to a fresh temporary SQLite database."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = str(Path(tmp_dir) / "ftbs_test.db")
        upload_dir = str(Path(tmp_dir) / "uploads")

        # Set env vars before importing app so Config picks them up
        os.environ["DB_ENGINE"] = "sqlite"
        os.environ["SQLITE_PATH"] = db_path
        os.environ["SECRET_KEY"] = "test-secret-key"
        os.environ["DEBUG"] = "false"
        os.environ["AUTO_SEED"] = "false"       # We seed per-test for isolation
        os.environ["CSRF_ENABLED"] = "false"    # Disable CSRF for test client requests
        os.environ["UPLOAD_FOLDER"] = upload_dir

        from backend.app import create_app

        test_app = create_app(
            {
                "TESTING": True,
                "DB_ENGINE": "sqlite",
                "SQLITE_PATH": db_path,
                "SECRET_KEY": "test-secret-key",
                "AUTO_SEED": False,
                "CSRF_ENABLED": False,
                "UPLOAD_FOLDER": upload_dir,
            }
        )
        yield test_app


@pytest.fixture(scope="function")
def client(app):
    """A test client for the Flask app with a fresh database per test."""
    with app.app_context():
        from backend.db import SQLITE_SCHEMA_SQL, _get_cfg

        sqlite_path = _get_cfg("SQLITE_PATH")
        raw = sqlite3.connect(sqlite_path, timeout=15.0)
        raw.execute("PRAGMA foreign_keys = OFF;")
        tables = [
            row[0]
            for row in raw.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
        ]
        for table in tables:
            raw.execute(f"DROP TABLE IF EXISTS {table};")
        raw.execute("PRAGMA foreign_keys = ON;")
        raw.executescript(SQLITE_SCHEMA_SQL)
        raw.commit()
        raw.close()

    with app.test_client() as c:
        yield c


@pytest.fixture
def registered_user(client):
    """Register and return a plain user; also returns the response payload."""
    resp = client.post(
        "/api/auth/register",
        json={
            "name": "Test User",
            "email": "test.user@ftbs.test",
            "phone": "9000000001",
            "password": "Password1",
        },
        content_type="application/json",
    )
    assert resp.status_code == 201, resp.get_data(as_text=True)
    return resp.get_json()


@pytest.fixture
def verified_trainer(app, registered_trainer):
    """Approve the registered trainer so they appear in search and can accept bookings."""
    trainer_id = registered_trainer["user"]["trainer_id"]
    with app.app_context():
        from backend.db import get_db, now_str

        with get_db(write=True) as db:
            db.execute(
                "UPDATE trainers SET verification_status = 'Verified', updated_at = ? WHERE id = ?",
                (now_str(), trainer_id),
            )
    return registered_trainer


@pytest.fixture
def logged_in_user(client, registered_user):
    """Log in as the registered user and return user payload."""
    resp = client.post(
        "/api/auth/login",
        json={"email": "test.user@ftbs.test", "password": "Password1"},
        content_type="application/json",
    )
    assert resp.status_code == 200
    return resp.get_json()["user"]


@pytest.fixture
def registered_trainer(client):
    """Register a trainer account (Pending verification)."""
    resp = client.post(
        "/api/auth/trainer-register",
        json={
            "name": "Test Trainer",
            "email": "test.trainer@ftbs.test",
            "phone": "9000000002",
            "password": "Password1",
            "specialization": "Yoga",
            "qualifications": "B.Sc. Yoga Science",
            "certifications": "RYT-200",
            "experience_years": 3,
            "session_fee": 500,
            "training_mode": "Both",
            "location": "Bengaluru",
            "bio": "Experienced yoga teacher.",
        },
        content_type="application/json",
    )
    assert resp.status_code == 201, resp.get_data(as_text=True)
    return resp.get_json()


@pytest.fixture
def verified_trainer(app, registered_trainer):
    """Approve the registered trainer so they appear in search and can accept bookings."""
    trainer_id = registered_trainer["user"]["trainer_id"]
    with app.app_context():
        from backend.db import get_db, now_str

        with get_db(write=True) as db:
            db.execute(
                "UPDATE trainers SET verification_status = 'Verified', updated_at = ? WHERE id = ?",
                (now_str(), trainer_id),
            )
    return registered_trainer
