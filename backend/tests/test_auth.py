import sqlite3

import pytest

from tests.conftest import ADMIN_SECRET, bearer


class TestRegister:
    def test_registers_user_and_hides_password(self, t):
        res = t.client.post("/api/auth/register", json={"name": "Ann", "email": "ann@example.com", "password": "password123"})
        assert res.status_code == 201
        assert isinstance(res.json()["token"], str)
        assert res.json()["user"] == {"id": 1, "name": "Ann", "email": "ann@example.com", "role": "user"}
        assert "password" not in res.text.lower()

    def test_password_is_stored_hashed(self, t):
        t.register()
        row = sqlite3.connect(t.db_path).execute("SELECT password_hash FROM users").fetchone()
        assert row[0] != "password123" and row[0].startswith("$2")

    def test_role_in_payload_is_ignored(self, t):
        res = t.client.post("/api/auth/register", json={"name": "Eve", "email": "eve@example.com", "password": "password123", "role": "admin"})
        assert res.json()["user"]["role"] == "user"

    def test_duplicate_email_case_insensitive_409(self, t):
        t.register("dup@example.com")
        res = t.client.post("/api/auth/register", json={"name": "X", "email": "DUP@example.com", "password": "password123"})
        assert res.status_code == 409
        assert "already exists" in res.json()["error"].lower()

    @pytest.mark.parametrize("body,message", [
        ({"email": "a@b.com", "password": "password123"}, "name"),
        ({"name": "A", "email": "not-an-email", "password": "password123"}, "email"),
        ({"name": "A", "email": "a@b.com", "password": "short"}, "password"),
        ({"name": "A", "email": "a@b.com", "password": "x" * 73}, "password"),
        ({"name": 5, "email": ["x"], "password": None}, "name"),
    ])
    def test_invalid_input_400(self, t, body, message):
        res = t.client.post("/api/auth/register", json=body)
        assert res.status_code == 400
        assert message in res.json()["error"].lower()


class TestLogin:
    @pytest.fixture(autouse=True)
    def _user(self, t):
        t.register("login@example.com")

    def test_valid_credentials(self, t):
        res = t.client.post("/api/auth/login", json={"email": "login@example.com", "password": "password123"})
        assert res.status_code == 200 and isinstance(res.json()["token"], str)

    def test_wrong_password_401(self, t):
        assert t.client.post("/api/auth/login", json={"email": "login@example.com", "password": "nope-nope"}).status_code == 401

    def test_unknown_email_same_message(self, t):
        res = t.client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "password123"})
        assert res.status_code == 401 and res.json()["error"] == "Invalid email or password"

    def test_missing_fields_400(self, t):
        assert t.client.post("/api/auth/login", json={}).status_code == 400


class TestAdminLink:
    def test_admin_secret_link_logs_in_admin(self, t):
        t.admin()
        res = t.client.post("/api/auth/admin-link", json={
            "secret": ADMIN_SECRET,
            "email": "admin@example.com",
            "password": "password123",
        })
        assert res.status_code == 200
        assert res.json()["user"]["role"] == "admin"

    def test_wrong_secret_is_rejected(self, t):
        t.admin()
        res = t.client.post("/api/auth/admin-link", json={
            "secret": "wrong",
            "email": "admin@example.com",
            "password": "password123",
        })
        assert res.status_code == 401

    def test_normal_user_credentials_are_rejected(self, t):
        t.register("user@example.com")
        t.admin()
        res = t.client.post("/api/auth/admin-link", json={
            "secret": ADMIN_SECRET,
            "email": "user@example.com",
            "password": "password123",
        })
        assert res.status_code == 401
        assert "admin credentials" in res.json()["error"].lower()

    def test_admin_password_login_is_disabled(self, t):
        t.admin()
        res = t.client.post(
            "/api/auth/login",
            json={"email": "admin@example.com", "password": "password123"},
        )
        assert res.status_code == 401
        assert "secure admin link" in res.json()["error"].lower()


class TestTokenProtection:
    def test_requires_token(self, t):
        assert t.client.get("/api/events").status_code == 401
        assert t.client.get("/api/bookings/me").status_code == 401

    def test_rejects_garbage_token(self, t):
        assert t.client.get("/api/events", headers=bearer("garbage")).status_code == 401

    def test_rejects_expired_token(self, t):
        token = t.register()
        from datetime import timedelta
        t.now = t.now + timedelta(hours=13)
        assert t.client.get("/api/events", headers=bearer(token)).status_code == 401

    def test_rejects_token_for_deleted_user(self, t):
        token = t.register()
        conn = sqlite3.connect(t.db_path)
        conn.execute("DELETE FROM users")
        conn.commit()
        assert t.client.get("/api/events", headers=bearer(token)).status_code == 401

    def test_accepts_valid_token(self, t):
        assert t.client.get("/api/events", headers=bearer(t.register())).status_code == 200


def test_unknown_route_404_and_malformed_json_400(t):
    assert t.client.get("/api/nope").status_code == 404
    assert t.client.get("/api/nope").json() == {"error": "Route not found"}
    res = t.client.post("/api/auth/login", content="{bad", headers={"Content-Type": "application/json"})
    assert res.status_code == 400 and res.json()["error"] == "Malformed JSON body"


def test_health(t):
    assert t.client.get("/api/health").json() == {"status": "ok"}
