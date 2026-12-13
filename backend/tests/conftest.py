from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.db import connect
from app.main import create_app
from app.services.auth import AuthService

NOW = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)
SECRET = "test-secret-that-is-long-enough-for-hs256"
ADMIN_SECRET = "test-admin-secret-link"


class Ctx:
    """A running app on a throw-away SQLite file with a controllable clock."""

    def __init__(self, tmp_path):
        self.now = NOW
        self.db_path = str(tmp_path / "test.db")
        self.client = TestClient(create_app(
            self.db_path, SECRET, clock=lambda: self.now, admin_secret=ADMIN_SECRET
        ))
        self._n = 0

    def auth_service(self):
        conn = connect(self.db_path)
        return conn, AuthService(conn, SECRET, lambda: self.now)

    def register(self, email="user@example.com", name="Test User") -> str:
        res = self.client.post("/api/auth/register", json={"name": name, "email": email, "password": "password123"})
        return res.json()["token"]

    def login(self, email="user@example.com") -> str:
        """Fresh token; needed after moving the clock, since tokens expire after 12 hours."""
        return self.client.post("/api/auth/login", json={"email": email, "password": "password123"}).json()["token"]

    def admin(self) -> str:
        conn, auth = self.auth_service()
        try:
            auth.create_user("Admin", "admin@example.com", "password123", "admin")
            return auth.admin_login(
                ADMIN_SECRET, ADMIN_SECRET, "admin@example.com", "password123"
            )["token"]
        finally:
            conn.close()

    def create_event(self, token, **over) -> dict:
        return self.client.post("/api/events", json=event_payload(**over), headers=bearer(token)).json()


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def event_payload(**over) -> dict:
    """A valid event one week after NOW unless overridden. Pass key=None to drop a field."""
    data = {"code": "EVT-1", "name": "Rock Night", "venue": "Main Arena", "category": "concert",
            "dateTime": "2030-01-08T19:00:00.000Z", "price": 50, "seatsAvailable": 10}
    data.update(over)
    return {k: v for k, v in data.items() if v is not None}


@pytest.fixture
def t(tmp_path):
    return Ctx(tmp_path)
