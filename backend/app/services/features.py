"""Promotions, reviews, audit history and admin analytics."""
import json
import math
import sqlite3
from typing import Any

from app.clock import parse_iso, to_iso
from app.errors import bad_request, conflict, not_found


class FeatureService:
    def __init__(self, conn: sqlite3.Connection, clock):
        self.conn, self.clock = conn, clock

    def audit(self, actor_id: int | None, action: str, entity_type: str,
              entity_id: int | None = None, details: dict | None = None) -> None:
        self.conn.execute(
            "INSERT INTO audit_logs(actor_id,action,entity_type,entity_id,details,created_at)"
            " VALUES (?,?,?,?,?,?)",
            (actor_id, action, entity_type, entity_id,
             json.dumps(details or {}, separators=(",", ":")), to_iso(self.clock())),
        )

    def audit_list(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT a.*,u.name AS actor_name FROM audit_logs a LEFT JOIN users u ON u.id=a.actor_id "
            "ORDER BY a.id DESC LIMIT 200"
        ).fetchall()
        return [{
            "id": r["id"], "actorId": r["actor_id"], "actorName": r["actor_name"],
            "action": r["action"], "entityType": r["entity_type"], "entityId": r["entity_id"],
            "details": json.loads(r["details"] or "{}"), "createdAt": r["created_at"],
        } for r in rows]

    def create_promo(self, data: dict[str, Any]) -> dict:
        code = data.get("code")
        kind = data.get("kind")
        value = data.get("value")
        max_uses = data.get("maxUses")
        expires = data.get("expiresAt")
        if not isinstance(code, str) or not code.strip():
            raise bad_request("code is required")
        code = code.strip().upper()
        if kind not in ("percent", "fixed"):
            raise bad_request("kind must be percent or fixed")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            raise bad_request("value must be a number of 0 or more")
        if kind == "percent" and value > 100:
            raise bad_request("percent value cannot exceed 100")
        if isinstance(max_uses, bool) or not isinstance(max_uses, int) or max_uses < 1:
            raise bad_request("maxUses must be a whole number of at least 1")
        expires_at = None
        if expires:
            try:
                expires_at = to_iso(parse_iso(expires))
            except ValueError:
                raise bad_request("expiresAt must be a valid date and time")
        if self.conn.execute("SELECT 1 FROM promo_codes WHERE code=?", (code,)).fetchone():
            raise conflict("A promo code with this code already exists")
        cur = self.conn.execute(
            "INSERT INTO promo_codes(code,kind,value,max_uses,expires_at,created_at)"
            " VALUES (?,?,?,?,?,?)",
            (code, kind, float(value), max_uses, expires_at, to_iso(self.clock())),
        )
        return self._promo_dto(self.conn.execute(
            "SELECT * FROM promo_codes WHERE id=?", (cur.lastrowid,)
        ).fetchone())

    def list_promos(self) -> list[dict]:
        return [self._promo_dto(r) for r in self.conn.execute(
            "SELECT * FROM promo_codes ORDER BY id DESC"
        ).fetchall()]

    def _promo_dto(self, r: sqlite3.Row) -> dict:
        return {
            "id": r["id"], "code": r["code"], "kind": r["kind"], "value": r["value"],
            "maxUses": r["max_uses"], "usedCount": r["used_count"],
            "expiresAt": r["expires_at"], "active": bool(r["active"]),
            "createdAt": r["created_at"],
        }

    def validate_promo(self, code: Any, subtotal: float) -> dict:
        if not isinstance(code, str) or not code.strip():
            raise bad_request("Promo code is required")
        row = self.conn.execute(
            "SELECT * FROM promo_codes WHERE code=?", (code.strip().upper(),)
        ).fetchone()
        if row is None:
            raise not_found("Promo code not found")
        if not row["active"]:
            raise bad_request("Promo code is inactive")
        if row["expires_at"] and parse_iso(row["expires_at"]) <= self.clock():
            raise bad_request("Promo code has expired")
        if row["used_count"] >= row["max_uses"]:
            raise bad_request("Promo code usage limit has been reached")
        discount = subtotal * row["value"] / 100 if row["kind"] == "percent" else row["value"]
        discount = math.floor(min(subtotal, discount) * 100 + 0.5) / 100
        return {"code": row["code"], "discount": discount, "total": round(subtotal - discount, 2)}

    def review(self, event_id: int, user_id: int, data: dict[str, Any]) -> dict:
        rating = data.get("rating")
        comment = data.get("comment", "")
        if isinstance(rating, bool) or not isinstance(rating, int) or rating < 1 or rating > 5:
            raise bad_request("rating must be a whole number from 1 to 5")
        if not isinstance(comment, str):
            raise bad_request("comment must be a string")
        booking = self.conn.execute(
            "SELECT b.id,e.date_time FROM bookings b JOIN events e ON e.id=b.event_id "
            "WHERE b.user_id=? AND b.event_id=? AND b.status='confirmed'",
            (user_id, event_id),
        ).fetchone()
        if booking is None:
            raise bad_request("Only users with a confirmed booking can review this event")
        if parse_iso(booking["date_time"]) > self.clock():
            raise bad_request("Reviews can only be added after the event")
        if self.conn.execute(
            "SELECT 1 FROM event_reviews WHERE event_id=? AND user_id=?", (event_id, user_id)
        ).fetchone():
            raise conflict("You have already reviewed this event")
        cur = self.conn.execute(
            "INSERT INTO event_reviews(event_id,user_id,rating,comment,created_at)"
            " VALUES (?,?,?,?,?)",
            (event_id, user_id, rating, comment.strip(), to_iso(self.clock())),
        )
        return self._review_dto(self.conn.execute(
            "SELECT r.*,u.name FROM event_reviews r JOIN users u ON u.id=r.user_id WHERE r.id=?",
            (cur.lastrowid,),
        ).fetchone())

    def reviews(self, event_id: int) -> dict:
        rows = self.conn.execute(
            "SELECT r.*,u.name FROM event_reviews r JOIN users u ON u.id=r.user_id "
            "WHERE r.event_id=? ORDER BY r.id DESC", (event_id,)
        ).fetchall()
        average = sum(r["rating"] for r in rows) / len(rows) if rows else 0
        return {"average": round(average, 1), "count": len(rows),
                "reviews": [self._review_dto(r) for r in rows]}

    def _review_dto(self, r: sqlite3.Row) -> dict:
        return {"id": r["id"], "eventId": r["event_id"], "userId": r["user_id"],
                "name": r["name"], "rating": r["rating"], "comment": r["comment"],
                "createdAt": r["created_at"]}

    def analytics(self) -> dict:
        totals = self.conn.execute(
            "SELECT COALESCE(SUM(CASE WHEN status='confirmed' THEN total_price ELSE 0 END),0) revenue,"
            "COALESCE(SUM(CASE WHEN status='confirmed' THEN tickets ELSE 0 END),0) tickets,"
            "COUNT(*) bookings FROM bookings"
        ).fetchone()
        upcoming = self.conn.execute(
            "SELECT COUNT(*) count FROM events WHERE date_time>?", (to_iso(self.clock()),)
        ).fetchone()["count"]
        occupancy = self.conn.execute(
            "SELECT COALESCE(SUM(seats_available),0) available,"
            "COALESCE(SUM((SELECT COUNT(*) FROM event_seats s WHERE s.event_id=e.id)),0) capacity "
            "FROM events e"
        ).fetchone()
        categories = self.conn.execute(
            "SELECT category,COUNT(*) count FROM events GROUP BY category ORDER BY count DESC"
        ).fetchall()
        popular = self.conn.execute(
            "SELECT e.name,COALESCE(SUM(CASE WHEN b.status='confirmed' THEN b.tickets ELSE 0 END),0) tickets "
            "FROM events e LEFT JOIN bookings b ON b.event_id=e.id GROUP BY e.id,e.name "
            "ORDER BY tickets DESC,e.name LIMIT 5"
        ).fetchall()
        capacity = occupancy["capacity"]
        available = occupancy["available"]
        return {
            "revenue": round(totals["revenue"], 2), "ticketsSold": totals["tickets"],
            "bookings": totals["bookings"], "upcomingEvents": upcoming,
            "occupancy": round((1 - available / capacity) * 100, 1) if capacity else 0,
            "popularCategories": [{"category": r["category"], "count": r["count"]} for r in categories],
            "popularEvents": [{"name": r["name"], "tickets": r["tickets"]} for r in popular],
        }
