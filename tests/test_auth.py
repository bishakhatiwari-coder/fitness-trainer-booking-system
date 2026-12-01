"""
Tests for user registration, login, duplicate email prevention, and unauthorized access.
"""


def test_user_registration_success(client):
    resp = client.post(
        "/api/auth/register",
        json={
            "name": "Alice Demo",
            "email": "alice@ftbs.test",
            "phone": "9100000001",
            "password": "Secret123",
        },
        content_type="application/json",
    )
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["success"] is True
    assert data["user"]["role"] == "user"
    assert data["user"]["email"] == "alice@ftbs.test"


def test_registration_duplicate_email(client, registered_user):
    """Second registration with the same email must fail with 409."""
    resp = client.post(
        "/api/auth/register",
        json={
            "name": "Duplicate",
            "email": "test.user@ftbs.test",
            "phone": "9000000099",
            "password": "Password1",
        },
        content_type="application/json",
    )
    assert resp.status_code == 409
    data = resp.get_json()
    assert data["success"] is False
    assert "already exists" in data["message"].lower()


def test_registration_missing_fields(client):
    """Registration without password must fail."""
    resp = client.post(
        "/api/auth/register",
        json={"name": "No Pass", "email": "nopass@ftbs.test", "phone": "9000000003"},
        content_type="application/json",
    )
    assert resp.status_code == 400
    assert resp.get_json()["success"] is False


def test_registration_invalid_email(client):
    resp = client.post(
        "/api/auth/register",
        json={
            "name": "Bad Email",
            "email": "not-an-email",
            "phone": "9100000002",
            "password": "Secret123",
        },
        content_type="application/json",
    )
    assert resp.status_code == 400


def test_login_success(client, registered_user):
    resp = client.post(
        "/api/auth/login",
        json={"email": "test.user@ftbs.test", "password": "Password1"},
        content_type="application/json",
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["success"] is True
    assert data["user"]["email"] == "test.user@ftbs.test"


def test_login_wrong_password(client, registered_user):
    resp = client.post(
        "/api/auth/login",
        json={"email": "test.user@ftbs.test", "password": "WrongPass"},
        content_type="application/json",
    )
    assert resp.status_code == 401
    assert resp.get_json()["success"] is False


def test_login_unknown_email(client):
    resp = client.post(
        "/api/auth/login",
        json={"email": "nobody@ftbs.test", "password": "Password1"},
        content_type="application/json",
    )
    assert resp.status_code == 401


def test_unauthorized_access_bookings(client):
    """Accessing bookings without login must return 401."""
    resp = client.get("/api/bookings/my")
    assert resp.status_code == 401


def test_unauthorized_access_admin_dashboard(client):
    """Non-admin must not access admin endpoints."""
    resp = client.get("/api/admin/dashboard")
    assert resp.status_code == 401


def test_logout(client, registered_user):
    client.post(
        "/api/auth/login",
        json={"email": "test.user@ftbs.test", "password": "Password1"},
        content_type="application/json",
    )
    resp = client.post("/api/auth/logout", json={}, content_type="application/json")
    assert resp.status_code == 200
    # After logout, /api/bookings/my should be 401 again
    resp2 = client.get("/api/bookings/my")
    assert resp2.status_code == 401


def test_password_reset_simulated(client, registered_user):
    resp = client.post(
        "/api/auth/reset-password",
        json={
            "email": "test.user@ftbs.test",
            "phone": "9000000001",
            "new_password": "NewPass99",
        },
        content_type="application/json",
    )
    assert resp.status_code == 200
    assert resp.get_json()["success"] is True
    # Verify new password works
    resp2 = client.post(
        "/api/auth/login",
        json={"email": "test.user@ftbs.test", "password": "NewPass99"},
        content_type="application/json",
    )
    assert resp2.status_code == 200


def test_password_reset_wrong_phone(client, registered_user):
    resp = client.post(
        "/api/auth/reset-password",
        json={
            "email": "test.user@ftbs.test",
            "phone": "0000000000",
            "new_password": "NewPass99",
        },
        content_type="application/json",
    )
    assert resp.status_code == 400
    assert resp.get_json()["success"] is False
