"""Registration, credential checking and JWT issuing/verification."""
import re
import sqlite3
import hmac
import hashlib
import secrets
from datetime import timedelta
from typing import Any

import bcrypt
import jwt

from app.clock import Clock, to_iso
from app.db import transaction
from app.errors import bad_request, conflict, not_found, unauthorized

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
MIN_PASSWORD = 8
TOKEN_TTL = timedelta(hours=12)

AuthUser = dict  # {"id", "name", "email", "role"}


def _user(row: sqlite3.Row) -> AuthUser:
    return {"id": row["id"], "name": row["name"], "email": row["email"], "role": row["role"]}


class AuthService:
    def __init__(self, conn: sqlite3.Connection, jwt_secret: str, clock: Clock, notifier=None):
        self.conn, self.secret, self.clock, self.notifier = conn, jwt_secret, clock, notifier

    def _audit(self, actor_id: int | None, action: str, entity_type: str,
               entity_id: int | None = None, details: dict | None = None) -> None:
        import json
        self.conn.execute(
            "INSERT INTO audit_logs(actor_id,action,entity_type,entity_id,details,created_at)"
            " VALUES (?,?,?,?,?,?)",
            (actor_id, action, entity_type, entity_id, json.dumps(details or {}),
             to_iso(self.clock())),
        )

    def register(self, data: dict[str, Any]) -> dict:
        """Public self-registration: always creates a normal user (never an admin)."""
        name = data.get("name").strip() if isinstance(data.get("name"), str) else ""
        email = data.get("email").strip().lower() if isinstance(data.get("email"), str) else ""
        password = data.get("password") if isinstance(data.get("password"), str) else ""
        if not name:
            raise bad_request("Name is required")
        if not EMAIL_RE.match(email):
            raise bad_request("A valid email is required")
        if len(password) < MIN_PASSWORD:
            raise bad_request(f"Password must be at least {MIN_PASSWORD} characters")
        if len(password.encode()) > 72:  # bcrypt limit
            raise bad_request("Password must be at most 72 bytes")
        user = self.create_user(name, email, password, "user")
        return {"token": self._sign(user), "user": user}

    def create_user(self, name: str, email: str, password: str, role: str) -> AuthUser:
        if self.conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            raise conflict("An account with this email already exists")
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=10)).decode()
        cur = self.conn.execute(
            "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?,?,?,?,?)",
            (name, email, hashed, role, to_iso(self.clock())),
        )
        return {"id": cur.lastrowid, "name": name, "email": email, "role": role}

    def login(self, data: dict[str, Any]) -> dict:
        email = data.get("email").strip().lower() if isinstance(data.get("email"), str) else ""
        password = data.get("password") if isinstance(data.get("password"), str) else ""
        if not email or not password:
            raise bad_request("Email and password are required")
        row = self.conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        # One message for unknown email and wrong password: don't reveal which accounts exist.
        if not row or not bcrypt.checkpw(password.encode()[:72], row["password_hash"].encode()):
            raise unauthorized("Invalid email or password")
        user = _user(row)
        if user["role"] == "admin":
            raise unauthorized("Admin access requires the secure admin link")
        return {"token": self._sign(user), "user": user}

    def admin_login(
        self,
        supplied_secret: Any,
        configured_secret: str | None,
        email: Any,
        password: Any,
    ) -> dict:
        if not isinstance(supplied_secret, str) or not configured_secret:
            raise unauthorized("Invalid admin access link")
        if not hmac.compare_digest(supplied_secret, configured_secret):
            raise unauthorized("Invalid admin access link")
        email = email.strip().lower() if isinstance(email, str) else ""
        password = password if isinstance(password, str) else ""
        if not email or not password:
            raise unauthorized("Invalid admin credentials")
        row = self.conn.execute(
            "SELECT * FROM users WHERE email = ? AND role = 'admin'", (email,)
        ).fetchone()
        if not row or not bcrypt.checkpw(password.encode()[:72], row["password_hash"].encode()):
            raise unauthorized("Invalid admin credentials")
        user = _user(row)
        return {"token": self._sign(user), "user": user}

    def list_users(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT id, name, email, role, created_at FROM users ORDER BY created_at DESC, id DESC"
        ).fetchall()
        return [dict(row) for row in rows]

    def set_role(self, user_id: int, role: str, admin_id: int) -> dict:
        if role not in ("user", "admin"):
            raise bad_request("Role must be user or admin")
        if user_id == admin_id and role != "admin":
            raise bad_request("You cannot remove your own admin role")
        row = self.conn.execute(
            "SELECT id, name, email, role FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if row is None:
            raise not_found("User not found")
        self.conn.execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))
        self._audit(admin_id, "role_changed", "user", user_id, {"role": role})
        return {"id": row["id"], "name": row["name"], "email": row["email"], "role": role}

    def update_user(self, user_id: int, data: dict[str, Any], admin_id: int) -> dict:
        row = self.conn.execute(
            "SELECT id, name, email, role FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if row is None:
            raise not_found("User not found")

        name = data.get("name").strip() if isinstance(data.get("name"), str) else ""
        email = data.get("email").strip().lower() if isinstance(data.get("email"), str) else ""
        password = data.get("password")
        role = data.get("role")
        if not name:
            raise bad_request("Name is required")
        if not EMAIL_RE.match(email):
            raise bad_request("A valid email is required")
        if role not in ("user", "admin"):
            raise bad_request("Role must be user or admin")
        if user_id == admin_id and role != "admin":
            raise bad_request("You cannot remove your own admin role")
        if password not in (None, ""):
            if not isinstance(password, str):
                raise bad_request("Password must be a string")
            if len(password) < MIN_PASSWORD:
                raise bad_request(f"Password must be at least {MIN_PASSWORD} characters")
            if len(password.encode()) > 72:
                raise bad_request("Password must be at most 72 bytes")
        existing = self.conn.execute(
            "SELECT 1 FROM users WHERE email = ? AND id != ?", (email, user_id)
        ).fetchone()
        if existing:
            raise conflict("An account with this email already exists")

        values = [name, email, role]
        sql = "UPDATE users SET name = ?, email = ?, role = ?"
        if password not in (None, ""):
            sql += ", password_hash = ?"
            values.append(bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=10)).decode())
        sql += " WHERE id = ?"
        values.append(user_id)
        self.conn.execute(sql, values)
        self._audit(admin_id, "user_updated", "user", user_id, {"role": role})
        return {"id": user_id, "name": name, "email": email, "role": role}

    def delete_user(self, user_id: int, admin_id: int) -> None:
        if user_id == admin_id:
            raise bad_request("You cannot delete your own account")
        row = self.conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            raise not_found("User not found")
        with transaction(self.conn):
            self.conn.execute("DELETE FROM bookings WHERE user_id = ?", (user_id,))
            self.conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            self._audit(admin_id, "user_deleted", "user", user_id)

    def profile(self, user_id: int) -> dict:
        row = self.conn.execute(
            "SELECT id,name,email,role,created_at FROM users WHERE id=?", (user_id,)
        ).fetchone()
        if row is None:
            raise not_found("User not found")
        bookings = self.conn.execute(
            "SELECT COUNT(*) AS count, COALESCE(SUM(CASE WHEN status='confirmed' THEN 1 ELSE 0 END),0) AS active "
            "FROM bookings WHERE user_id=?", (user_id,)
        ).fetchone()
        return {
            "id": row["id"], "name": row["name"], "email": row["email"], "role": row["role"],
            "createdAt": row["created_at"],
            "activity": {"totalBookings": bookings["count"], "activeBookings": bookings["active"]},
        }

    def update_profile(self, user_id: int, data: dict[str, Any]) -> dict:
        current = self.profile(user_id)
        name = data.get("name", current["name"])
        email = data.get("email", current["email"])
        password = data.get("password")
        if not isinstance(name, str) or not name.strip():
            raise bad_request("Name is required")
        if not isinstance(email, str) or not EMAIL_RE.match(email.strip().lower()):
            raise bad_request("A valid email is required")
        email = email.strip().lower()
        if self.conn.execute(
            "SELECT 1 FROM users WHERE email=? AND id!=?", (email, user_id)
        ).fetchone():
            raise conflict("An account with this email already exists")
        values = [name.strip(), email]
        sql = "UPDATE users SET name=?, email=?"
        if password not in (None, ""):
            if not isinstance(password, str) or len(password) < MIN_PASSWORD:
                raise bad_request(f"Password must be at least {MIN_PASSWORD} characters")
            if len(password.encode()) > 72:
                raise bad_request("Password must be at most 72 bytes")
            sql += ", password_hash=?"
            values.append(bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=10)).decode())
        sql += " WHERE id=?"
        values.append(user_id)
        self.conn.execute(sql, values)
        return self.profile(user_id)

    def request_password_reset(self, email: Any, reset_base: str) -> None:
        email = email.strip().lower() if isinstance(email, str) else ""
        row = self.conn.execute("SELECT id,email FROM users WHERE email=?", (email,)).fetchone()
        if row and self.notifier:
            token = secrets.token_urlsafe(32)
            token_hash = hashlib.sha256(token.encode()).hexdigest()
            expires = self.clock().timestamp() + 1800
            from datetime import datetime, timezone
            expires_at = to_iso(datetime.fromtimestamp(expires, tz=timezone.utc))
            with transaction(self.conn):
                self.conn.execute(
                    "INSERT INTO password_reset_tokens(token_hash,user_id,expires_at) VALUES (?,?,?)",
                    (token_hash, row["id"], expires_at),
                )
            self.notifier.password_reset(row["email"], f"{reset_base}/{token}")

    def reset_password(self, token: Any, password: Any) -> None:
        if not isinstance(token, str) or not isinstance(password, str):
            raise bad_request("Reset token and password are required")
        if len(password) < MIN_PASSWORD:
            raise bad_request(f"Password must be at least {MIN_PASSWORD} characters")
        if len(password.encode()) > 72:
            raise bad_request("Password must be at most 72 bytes")
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        row = self.conn.execute(
            "SELECT user_id,expires_at,used_at FROM password_reset_tokens WHERE token_hash=?",
            (token_hash,),
        ).fetchone()
        if row is None or row["used_at"] is not None:
            raise bad_request("Reset link is invalid or has already been used")
        from app.clock import parse_iso
        if parse_iso(row["expires_at"]) <= self.clock():
            raise bad_request("Reset link has expired")
        with transaction(self.conn):
            self.conn.execute(
                "UPDATE password_reset_tokens SET used_at=? WHERE token_hash=?",
                (to_iso(self.clock()), token_hash),
            )
            self.conn.execute(
                "UPDATE users SET password_hash=? WHERE id=?",
                (bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=10)).decode(), row["user_id"]),
            )
            self._audit(row["user_id"], "password_reset", "user", row["user_id"])

    def verify(self, token: str) -> AuthUser:
        """Validates the token and reloads the user, so deleted accounts stop working."""
        try:
            # Time claims are checked against the injected clock, not the wall clock.
            payload = jwt.decode(token, self.secret, algorithms=["HS256"],
                                 options={"verify_exp": False, "verify_iat": False})
            if payload["exp"] <= self.clock().timestamp():
                raise ValueError("token expired")
            row = self.conn.execute("SELECT * FROM users WHERE id = ?", (int(payload["sub"]),)).fetchone()
            if row is None:
                raise ValueError("unknown user")
            return _user(row)
        except (jwt.PyJWTError, ValueError, KeyError):
            raise unauthorized("Invalid or expired token")

    def _sign(self, user: AuthUser) -> str:
        now = self.clock()
        return jwt.encode(
            {"sub": str(user["id"]), "role": user["role"], "iat": now, "exp": now + TOKEN_TTL},
            self.secret, algorithm="HS256",
        )
