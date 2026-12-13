"""Event CRUD, search and seat management."""
import math
import re
import sqlite3
from datetime import datetime
from typing import Any
from urllib.parse import urlparse

from app.clock import Clock, parse_iso, to_iso
from app.db import create_event_seats, sync_event_seats, transaction
from app.errors import bad_request, conflict, not_found

CATEGORIES = ("concert", "conference", "sports", "theatre")


def to_dto(r: sqlite3.Row) -> dict:
    return {
        "id": r["id"], "code": r["code"], "name": r["name"], "venue": r["venue"],
        "venueMapUrl": r["venue_map_url"],
        "category": r["category"], "dateTime": r["date_time"], "price": r["price"],
        "seatsAvailable": r["seats_available"],
    }


def _is_number(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _text(v: Any, field: str) -> str:
    if not isinstance(v, str) or not v.strip():
        raise bad_request(f"{field} is required")
    return v.strip()


def _optional_url(v: Any, field: str) -> str | None:
    if v is None or v == "":
        return None
    if not isinstance(v, str):
        raise bad_request(f"{field} must be a valid URL")
    value = v.strip()
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise bad_request(f"{field} must be a valid URL")
    return value


def _iso(v: Any, field: str) -> str:
    try:
        if not isinstance(v, str):
            raise ValueError
        return to_iso(parse_iso(v))
    except ValueError:
        raise bad_request(f"{field} must be a valid date and time")


def _price(v: Any) -> float:
    if not _is_number(v) or v < 0:
        raise bad_request("price must be a number of 0 or more")
    return math.floor(v * 100 + 0.5) / 100


def _whole(v: Any, field: str, minimum: int) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or v < minimum:
        raise bad_request(f"{field} must be a whole number of at least {minimum}")
    return v


def _category(v: Any) -> str:
    c = v.strip().lower() if isinstance(v, str) else ""
    if c not in CATEGORIES:
        raise bad_request(f"category must be one of: {', '.join(CATEGORIES)}")
    return c


def _filter_date(v: str, edge: str, field: str) -> str:
    """Date-only filters ('2030-05-01') cover the whole day (UTC)."""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        v += "T00:00:00.000Z" if edge == "start" else "T23:59:59.999Z"
    return _iso(v, field)


def _num(v: str, field: str) -> float:
    try:
        n = float(v)
        if not math.isfinite(n):
            raise ValueError
        return n
    except ValueError:
        raise bad_request(f"{field} must be a number")


class EventService:
    def __init__(self, conn: sqlite3.Connection, clock: Clock):
        self.conn, self.clock = conn, clock

    def create(self, data: dict[str, Any]) -> dict:
        code = _text(data.get("code"), "code").upper()
        v = {
            "name": _text(data.get("name"), "name"),
            "venue": _text(data.get("venue"), "venue"),
            "venue_map_url": _optional_url(data.get("venueMapUrl"), "venueMapUrl"),
            "category": _category(data.get("category")),
            "date_time": _iso(data.get("dateTime"), "dateTime"),
            "price": _price(data.get("price")),
            "seats": _whole(data.get("seatsAvailable"), "seatsAvailable", 0),
        }
        self._assert_code_free(code)
        with transaction(self.conn):
            cur = self.conn.execute(
                "INSERT INTO events "
                "(code,name,venue,venue_map_url,category,date_time,price,seats_available,created_at)"
                " VALUES (?,?,?,?,?,?,?,?,?)",
                (code, v["name"], v["venue"], v["venue_map_url"], v["category"], v["date_time"],
                 v["price"], v["seats"],
                 to_iso(self.clock())),
            )
            create_event_seats(self.conn, cur.lastrowid, v["seats"])
            event_id = cur.lastrowid
        return self.get(event_id)

    def get(self, event_id: int) -> dict:
        row = self.conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        if row is None:
            raise not_found("Event not found")
        return to_dto(row)

    def list_upcoming(self) -> "list[dict]":
        """Upcoming events, soonest first."""
        return self.search({})

    def search(self, f: dict[str, str]) -> list[dict]:
        """Filter by name, venue, category, date range, price range. Past events hidden unless includePast=true."""
        where: list[str] = []
        params: list[Any] = []
        if f.get("includePast") != "true":
            where.append("date_time > ?")
            params.append(to_iso(self.clock()))
        for key, col in (("name", "name"), ("venue", "venue")):
            if f.get(key, "").strip():
                where.append(f"{col} LIKE ?")
                params.append(f"%{f[key].strip()}%")
        if f.get("category", "").strip():
            where.append("category = ?")
            params.append(f["category"].strip().lower())
        if f.get("dateFrom"):
            where.append("date_time >= ?")
            params.append(_filter_date(f["dateFrom"], "start", "dateFrom"))
        if f.get("dateTo"):
            where.append("date_time <= ?")
            params.append(_filter_date(f["dateTo"], "end", "dateTo"))
        if f.get("minPrice"):
            where.append("price >= ?")
            params.append(_num(f["minPrice"], "minPrice"))
        if f.get("maxPrice"):
            where.append("price <= ?")
            params.append(_num(f["maxPrice"], "maxPrice"))
        sql = "SELECT * FROM events"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY date_time ASC, id ASC"
        return [to_dto(r) for r in self.conn.execute(sql, params).fetchall()]

    def update(self, event_id: int, data: dict[str, Any]) -> dict:
        cur = self.get(event_id)
        code = _text(data["code"], "code").upper() if "code" in data else cur["code"]
        if code != cur["code"]:
            self._assert_code_free(code, event_id)
        nxt = {
            "name": _text(data["name"], "name") if "name" in data else cur["name"],
            "venue": _text(data["venue"], "venue") if "venue" in data else cur["venue"],
            "venue_map_url": _optional_url(data["venueMapUrl"], "venueMapUrl")
            if "venueMapUrl" in data else cur["venueMapUrl"],
            "category": _category(data["category"]) if "category" in data else cur["category"],
            "date_time": _iso(data["dateTime"], "dateTime") if "dateTime" in data else cur["dateTime"],
            "price": _price(data["price"]) if "price" in data else cur["price"],
            "seats": _whole(data["seatsAvailable"], "seatsAvailable", 0) if "seatsAvailable" in data else cur["seatsAvailable"],
        }
        with transaction(self.conn):
            self.conn.execute(
                "UPDATE events SET code=?, name=?, venue=?, venue_map_url=?, category=?, "
                "date_time=?, price=?, seats_available=? WHERE id=?",
                (code, nxt["name"], nxt["venue"], nxt["venue_map_url"], nxt["category"],
                 nxt["date_time"], nxt["price"], nxt["seats"], event_id),
            )
            sync_event_seats(self.conn, event_id, nxt["seats"])
        return self.get(event_id)

    def remove(self, event_id: int) -> None:
        """Deletes an event; its bookings go with it (ON DELETE CASCADE)."""
        self.get(event_id)
        self.conn.execute("DELETE FROM events WHERE id = ?", (event_id,))

    def add_seats(self, event_id: int, count: Any) -> dict:
        n = _whole(count, "seats", 1)
        self.get(event_id)
        with transaction(self.conn):
            self.conn.execute("UPDATE events SET seats_available = seats_available + ? WHERE id = ?", (n, event_id))
            create_event_seats(self.conn, event_id, n)
        return self.get(event_id)

    def _assert_code_free(self, code: str, except_id: int | None = None) -> None:
        row = self.conn.execute("SELECT id FROM events WHERE code = ?", (code,)).fetchone()
        if row and row["id"] != except_id:
            raise conflict(f'Event code "{code}" is already in use')
