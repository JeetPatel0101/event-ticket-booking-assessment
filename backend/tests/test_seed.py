from app.db import connect
from app.main import create_app
from app.seed import ADMIN, seed
from tests.conftest import ADMIN_SECRET


def test_seed_creates_admin_and_events_once(tmp_path):
    path = str(tmp_path / "seed.db")
    seed(path)
    seed(path)  # idempotent
    conn = connect(path)
    assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 6


def test_seeded_admin_uses_secret_link(tmp_path):
    from fastapi.testclient import TestClient
    path = str(tmp_path / "seed.db")
    seed(path, "x" * 40)
    client = TestClient(create_app(path, "x" * 40, admin_secret=ADMIN_SECRET))
    res = client.post("/api/auth/admin-link", json={
        "secret": ADMIN_SECRET,
        "email": ADMIN["email"],
        "password": ADMIN["password"],
    })
    assert res.status_code == 200 and res.json()["user"]["role"] == "admin"
