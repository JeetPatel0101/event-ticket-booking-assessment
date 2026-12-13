"""SQLite access. A short-lived connection is opened per request."""
import sqlite3
import secrets
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user','admin')),
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  code TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  venue TEXT NOT NULL,
  venue_map_url TEXT,
  category TEXT NOT NULL,
  date_time TEXT NOT NULL,
  price REAL NOT NULL CHECK (price >= 0),
  seats_available INTEGER NOT NULL CHECK (seats_available >= 0),
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS bookings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id),
  event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  tickets INTEGER NOT NULL CHECK (tickets >= 1),
  total_price REAL NOT NULL,
  booked_at TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('confirmed','cancelled')),
  cancelled_at TEXT
);
CREATE TABLE IF NOT EXISTS event_seats (
  event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  seat_number INTEGER NOT NULL,
  seat_code TEXT NOT NULL UNIQUE,
  booking_id INTEGER REFERENCES bookings(id) ON DELETE SET NULL,
  PRIMARY KEY (event_id, seat_number)
);
DROP INDEX IF EXISTS idx_event_seats_booking;
CREATE TABLE IF NOT EXISTS booking_seats (
  booking_id INTEGER NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
  seat_code TEXT NOT NULL,
  PRIMARY KEY (booking_id, seat_code)
);
CREATE TABLE IF NOT EXISTS ticket_codes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ticket_code TEXT NOT NULL UNIQUE,
  booking_id INTEGER NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
  seat_code TEXT NOT NULL,
  ticket_number INTEGER NOT NULL,
  UNIQUE(booking_id, seat_code),
  UNIQUE(booking_id, ticket_number)
);
CREATE INDEX IF NOT EXISTS idx_events_date ON events(date_time);
CREATE INDEX IF NOT EXISTS idx_bookings_user ON bookings(user_id);

CREATE TABLE IF NOT EXISTS password_reset_tokens (
  token_hash TEXT PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at TEXT NOT NULL,
  used_at TEXT
);
CREATE TABLE IF NOT EXISTS audit_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  actor_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
  action TEXT NOT NULL,
  entity_type TEXT NOT NULL,
  entity_id INTEGER,
  details TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS promo_codes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  code TEXT NOT NULL UNIQUE,
  kind TEXT NOT NULL CHECK (kind IN ('percent','fixed')),
  value REAL NOT NULL CHECK (value >= 0),
  max_uses INTEGER NOT NULL CHECK (max_uses >= 0),
  used_count INTEGER NOT NULL DEFAULT 0,
  expires_at TEXT,
  active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0,1)),
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS promo_usage (
  promo_id INTEGER NOT NULL REFERENCES promo_codes(id) ON DELETE CASCADE,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  booking_id INTEGER NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
  used_at TEXT NOT NULL,
  PRIMARY KEY (promo_id, booking_id)
);
CREATE TABLE IF NOT EXISTS event_reviews (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
  comment TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL,
  UNIQUE (event_id, user_id)
);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_reviews_event ON event_reviews(event_id);
"""


def connect(path: str) -> sqlite3.Connection:
    # isolation_level=None -> autocommit; transactions are explicit (see `transaction`).
    conn = sqlite3.connect(path, isolation_level=None, timeout=10, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path: str) -> None:
    conn = connect(path)
    try:
        conn.executescript(SCHEMA)
        _ensure_booking_columns(conn)
        _backfill_seats(conn)
        _ensure_event_columns(conn)
        _ensure_ticket_codes(conn)
    finally:
        conn.close()


def _ensure_booking_columns(conn: sqlite3.Connection) -> None:
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(bookings)").fetchall()}
    additions = {
        "ticket_code": "TEXT",
        "discount": "REAL NOT NULL DEFAULT 0",
        "promo_code": "TEXT",
    }
    for name, definition in additions.items():
        if name not in columns:
            conn.execute(f"ALTER TABLE bookings ADD COLUMN {name} {definition}")
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_booking_ticket_code "
        "ON bookings(ticket_code) WHERE ticket_code IS NOT NULL"
    )


def _ensure_event_columns(conn: sqlite3.Connection) -> None:
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(events)").fetchall()}
    if "venue_map_url" not in columns:
        conn.execute("ALTER TABLE events ADD COLUMN venue_map_url TEXT")


def _backfill_seats(conn: sqlite3.Connection) -> None:
    """Create seat records for databases created before seat-level tracking existed."""
    with transaction(conn):
        events = conn.execute("SELECT id, seats_available FROM events").fetchall()
        for event in events:
            confirmed = conn.execute(
                "SELECT id, tickets FROM bookings WHERE event_id=? AND status='confirmed' ORDER BY id",
                (event["id"],),
            ).fetchall()
            capacity = event["seats_available"] + sum(b["tickets"] for b in confirmed)
            for number in range(1, capacity + 1):
                conn.execute(
                    "INSERT OR IGNORE INTO event_seats (event_id, seat_number, seat_code)"
                    " VALUES (?,?,?)",
                    (event["id"], number, f"E{event['id']}-S{number}"),
                )
            for booking in confirmed:
                assigned = conn.execute(
                    "SELECT COUNT(*) AS n FROM event_seats WHERE booking_id=?",
                    (booking["id"],),
                ).fetchone()["n"]
                if assigned >= booking["tickets"]:
                    continue
                available = conn.execute(
                    "SELECT seat_code FROM event_seats WHERE event_id=? AND booking_id IS NULL "
                    "ORDER BY seat_number LIMIT ?",
                    (event["id"], booking["tickets"] - assigned),
                ).fetchall()
                for seat in available:
                    conn.execute(
                        "UPDATE event_seats SET booking_id=? WHERE seat_code=?",
                        (booking["id"], seat["seat_code"]),
                    )
                    conn.execute(
                        "INSERT OR IGNORE INTO booking_seats (booking_id, seat_code)"
                        " VALUES (?,?)",
                        (booking["id"], seat["seat_code"]),
                    )


def _new_ticket_code(conn: sqlite3.Connection) -> str:
    while True:
        code = f"B-{secrets.token_urlsafe(12)}"
        if conn.execute("SELECT 1 FROM ticket_codes WHERE ticket_code=?", (code,)).fetchone() is None:
            return code


def create_ticket_codes(
    conn: sqlite3.Connection,
    booking_id: int,
    booking_ticket_code: str,
    seat_codes: list[str],
) -> list[dict]:
    result = []
    for number, seat_code in enumerate(seat_codes, start=1):
        code = booking_ticket_code if number == 1 else _new_ticket_code(conn)
        conn.execute(
            "INSERT INTO ticket_codes(ticket_code,booking_id,seat_code,ticket_number)"
            " VALUES (?,?,?,?)",
            (code, booking_id, seat_code, number),
        )
        result.append({"code": code, "seatCode": seat_code, "ticketNumber": number})
    return result


def _ensure_ticket_codes(conn: sqlite3.Connection) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS ticket_codes ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "ticket_code TEXT NOT NULL UNIQUE,"
        "booking_id INTEGER NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,"
        "seat_code TEXT NOT NULL,"
        "ticket_number INTEGER NOT NULL,"
        "UNIQUE(booking_id, seat_code),"
        "UNIQUE(booking_id, ticket_number)"
        ")"
    )
    bookings = conn.execute(
        "SELECT id,ticket_code,tickets FROM bookings ORDER BY id"
    ).fetchall()
    for booking in bookings:
        code = booking["ticket_code"]
        if not code:
            code = _new_ticket_code(conn)
            conn.execute(
                "UPDATE bookings SET ticket_code=? WHERE id=?",
                (code, booking["id"]),
            )
        existing = conn.execute(
            "SELECT seat_code,ticket_number FROM ticket_codes "
            "WHERE booking_id=? ORDER BY ticket_number",
            (booking["id"],),
        ).fetchall()
        if len(existing) >= booking["tickets"]:
            continue
        seats = conn.execute(
            "SELECT seat_code FROM booking_seats WHERE booking_id=? ORDER BY rowid",
            (booking["id"],),
        ).fetchall()
        seat_codes = [row["seat_code"] for row in seats]
        while len(seat_codes) < booking["tickets"]:
            seat_codes.append(f"B{booking['id']}-T{len(seat_codes) + 1}")
        used_seats = {row["seat_code"] for row in existing}
        next_number = len(existing) + 1
        for seat_code in seat_codes:
            if seat_code in used_seats:
                continue
            ticket_code = code if next_number == 1 else _new_ticket_code(conn)
            conn.execute(
                "INSERT INTO ticket_codes(ticket_code,booking_id,seat_code,ticket_number)"
                " VALUES (?,?,?,?)",
                (ticket_code, booking["id"], seat_code, next_number),
            )
            next_number += 1


def create_event_seats(conn: sqlite3.Connection, event_id: int, count: int) -> None:
    max_row = conn.execute(
        "SELECT COALESCE(MAX(seat_number), 0) AS n FROM event_seats WHERE event_id=?",
        (event_id,),
    ).fetchone()
    start = max_row["n"] + 1
    for number in range(start, start + count):
        conn.execute(
            "INSERT INTO event_seats (event_id, seat_number, seat_code) VALUES (?,?,?)",
            (event_id, number, f"E{event_id}-S{number}"),
        )


def sync_event_seats(conn: sqlite3.Connection, event_id: int, target_available: int) -> None:
    available = conn.execute(
        "SELECT COUNT(*) AS n FROM event_seats WHERE event_id=? AND booking_id IS NULL",
        (event_id,),
    ).fetchone()["n"]
    if target_available > available:
        create_event_seats(conn, event_id, target_available - available)
    elif target_available < available:
        excess = conn.execute(
            "SELECT seat_code FROM event_seats WHERE event_id=? AND booking_id IS NULL "
            "ORDER BY seat_number DESC LIMIT ?",
            (event_id, available - target_available),
        ).fetchall()
        conn.executemany(
            "DELETE FROM event_seats WHERE seat_code=?",
            [(seat["seat_code"],) for seat in excess],
        )


@contextmanager
def transaction(conn: sqlite3.Connection):
    """BEGIN IMMEDIATE takes the write lock up-front so check-then-update on seats is atomic."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")
