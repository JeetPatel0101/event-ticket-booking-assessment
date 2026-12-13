import bcrypt
import sqlite3

from tests.conftest import ADMIN_SECRET, bearer


def test_admin_lists_users(t):
    t.register("one@example.com", "One")
    t.register("two@example.com", "Two")
    res = t.client.get("/api/users", headers=bearer(t.admin()))

    assert res.status_code == 200
    assert [u["email"] for u in res.json()] == [
        "admin@example.com", "two@example.com", "one@example.com"
    ]
    assert "password_hash" not in res.text


def test_non_admin_cannot_manage_users(t):
    token = t.register()
    assert t.client.get("/api/users", headers=bearer(token)).status_code == 403


def test_admin_changes_user_role(t):
    t.register("member@example.com", "Member")
    member = t.client.post(
        "/api/auth/login",
        json={"email": "member@example.com", "password": "password123"},
    ).json()["user"]
    admin = t.admin()

    res = t.client.put(
        f"/api/users/{member['id']}/role",
        json={"role": "admin"},
        headers=bearer(admin),
    )

    assert res.status_code == 200
    assert res.json()["role"] == "admin"
    users = t.client.get("/api/users", headers=bearer(admin)).json()
    assert next(u for u in users if u["id"] == member["id"])["role"] == "admin"


def test_admin_cannot_remove_own_admin_role(t):
    admin = t.admin()
    admin_id = t.client.post(
        "/api/auth/admin-link",
        json={
            "secret": ADMIN_SECRET,
            "email": "admin@example.com",
            "password": "password123",
        },
    ).json()["user"]["id"]

    res = t.client.put(
        f"/api/users/{admin_id}/role",
        json={"role": "user"},
        headers=bearer(admin),
    )

    assert res.status_code == 400
    assert "own admin role" in res.json()["error"]


def test_admin_updates_user_and_resets_password(t):
    t.register("edit@example.com", "Before")
    user = t.client.post(
        "/api/auth/login",
        json={"email": "edit@example.com", "password": "password123"},
    ).json()["user"]
    admin = t.admin()

    res = t.client.put(
        f"/api/users/{user['id']}",
        json={
            "name": "After",
            "email": "edited@example.com",
            "role": "admin",
            "password": "new-password-123",
        },
        headers=bearer(admin),
    )

    assert res.status_code == 200
    assert res.json() == {
        "id": user["id"], "name": "After", "email": "edited@example.com", "role": "admin"
    }
    with sqlite3.connect(t.db_path) as conn:
        hash_value = conn.execute(
            "SELECT password_hash FROM users WHERE id = ?", (user["id"],)
        ).fetchone()[0]
    assert bcrypt.checkpw(b"new-password-123", hash_value.encode())


def test_admin_deletes_user(t):
    t.register("delete@example.com", "Delete Me")
    user = t.client.post(
        "/api/auth/login",
        json={"email": "delete@example.com", "password": "password123"},
    ).json()["user"]
    admin = t.admin()

    res = t.client.delete(f"/api/users/{user['id']}", headers=bearer(admin))

    assert res.status_code == 204
    users = t.client.get("/api/users", headers=bearer(admin)).json()
    assert user["id"] not in [u["id"] for u in users]
