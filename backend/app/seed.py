"""Creates a default admin and sample events (idempotent). Run: python -m app.seed"""
import os
from datetime import timedelta
from pathlib import Path

from app.clock import system_clock, to_iso
from app.db import connect, init_db
from app.services.auth import AuthService
from app.services.events import EventService

ADMIN = {"name": "Admin", "email": "admin@example.com", "password": "Admin@123"}


def _in_days(days: int, hour: int) -> str:
    return to_iso((system_clock() + timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0))


def seed(db_path: str, jwt_secret: str = "seed") -> None:
    init_db(db_path)
    conn = connect(db_path)
    try:
        if not conn.execute("SELECT 1 FROM users WHERE email = ?", (ADMIN["email"],)).fetchone():
            AuthService(conn, jwt_secret, system_clock).create_user(ADMIN["name"], ADMIN["email"], ADMIN["password"], "admin")
            print(f"Seeded admin: {ADMIN['email']} / {ADMIN['password']}")
        if conn.execute("SELECT COUNT(*) AS n FROM events").fetchone()["n"] > 0:
            return
        events = EventService(conn, system_clock)
        samples = [
            ("CON-001", "Neon Skyline Live", "Riverfront Arena", "concert", _in_days(7, 19), 59, 120),
            ("CNF-001", "DevSummit 2027", "Convention Center Hall A", "conference", _in_days(21, 9), 149.5, 300),
            ("SPT-001", "City Derby: Rovers vs United", "Harbour Stadium", "sports", _in_days(10, 15), 35, 800),
            ("THR-001", "The Glass Orchard", "Royal Playhouse", "theatre", _in_days(14, 20), 45, 6),
            ("CON-002", "Midnight Jazz Sessions", "Blue Door Club", "concert", _in_days(3, 21), 25, 40),
            ("CNF-002", "Design Systems Day", "Studio Loft", "conference", _in_days(30, 10), 89, 0),
        ]
        for code, name, venue, cat, when, price, seats in samples:
            events.create({"code": code, "name": name, "venue": venue, "category": cat,
                           "dateTime": when, "price": price, "seatsAvailable": seats})
        print(f"Seeded {len(samples)} sample events")
    finally:
        conn.close()


if __name__ == "__main__":
    path = os.environ.get("DB_PATH", str(Path(__file__).resolve().parent.parent / "data" / "tickets.db"))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    seed(path)
