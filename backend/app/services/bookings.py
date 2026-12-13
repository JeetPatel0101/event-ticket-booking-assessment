"""Booking and cancellation. Seat changes and booking writes share one transaction."""
import math
import secrets
import sqlite3
from typing import Any

from app.clock import Clock, parse_iso, to_iso
from app.db import create_ticket_codes, transaction
from app.errors import bad_request, conflict, forbidden, not_found

SELECT = """SELECT b.*, e.code, e.name, e.venue, e.venue_map_url, e.category, e.date_time
            FROM bookings b JOIN events e ON e.id = b.event_id"""


class BookingService:
    def __init__(self, conn: sqlite3.Connection, clock: Clock, notifier=None):
        self.conn, self.clock, self.notifier = conn, clock, notifier

    def _started(self, date_time: str) -> bool:
        return parse_iso(date_time) <= self.clock()

    def book(self, user_id: int, event_id: int, tickets: Any, promo_code: Any = None) -> dict:
        with transaction(self.conn):
            ev = self.conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
            if ev is None:
                raise not_found("Event not found")
            if self._started(ev["date_time"]):
                raise bad_request("This event has already started and cannot be booked")
            if isinstance(tickets, bool) or not isinstance(tickets, int) or tickets < 1:
                raise bad_request("tickets must be a whole number of at least 1")
            if ev["seats_available"] == 0:
                raise bad_request("This event is sold out")
            if tickets > ev["seats_available"]:
                raise bad_request(f"Only {ev['seats_available']} seat(s) available")
            self.conn.execute(
                "UPDATE events SET seats_available = seats_available - ? WHERE id = ?", (tickets, event_id))
            # Price is captured now, so later price changes never alter an existing booking.
            subtotal = math.floor(ev["price"] * tickets * 100 + 0.5) / 100
            discount = 0.0
            promo = None
            if promo_code not in (None, ""):
                if not isinstance(promo_code, str):
                    raise bad_request("promoCode must be a string")
                promo = self.conn.execute(
                    "SELECT * FROM promo_codes WHERE code=?", (promo_code.strip().upper(),)
                ).fetchone()
                if promo is None:
                    raise not_found("Promo code not found")
                if not promo["active"]:
                    raise bad_request("Promo code is inactive")
                if promo["expires_at"] and parse_iso(promo["expires_at"]) <= self.clock():
                    raise bad_request("Promo code has expired")
                if promo["used_count"] >= promo["max_uses"]:
                    raise bad_request("Promo code usage limit has been reached")
                raw = subtotal * promo["value"] / 100 if promo["kind"] == "percent" else promo["value"]
                discount = math.floor(min(subtotal, raw) * 100 + 0.5) / 100
            total = round(subtotal - discount, 2)
            ticket_code = f"B-{secrets.token_urlsafe(12)}"
            cur = self.conn.execute(
                "INSERT INTO bookings "
                "(user_id,event_id,tickets,total_price,booked_at,status,ticket_code,discount,promo_code)"
                " VALUES (?,?,?,?,?,'confirmed',?,?,?)",
                (user_id, event_id, tickets, total, to_iso(self.clock()), ticket_code,
                 discount, promo["code"] if promo else None),
            )
            booking_id = cur.lastrowid
            seats = self.conn.execute(
                "SELECT seat_code FROM event_seats WHERE event_id=? AND booking_id IS NULL "
                "ORDER BY seat_number LIMIT ?",
                (event_id, tickets),
            ).fetchall()
            if len(seats) != tickets:
                raise conflict("Seat inventory is inconsistent")
            for seat in seats:
                self.conn.execute(
                    "UPDATE event_seats SET booking_id=? WHERE seat_code=?",
                    (booking_id, seat["seat_code"]),
                )
                self.conn.execute(
                    "INSERT INTO booking_seats (booking_id, seat_code) VALUES (?,?)",
                    (booking_id, seat["seat_code"]),
                )
            create_ticket_codes(
                self.conn,
                booking_id,
                ticket_code,
                [seat["seat_code"] for seat in seats],
            )
            if promo:
                self.conn.execute(
                    "UPDATE promo_codes SET used_count=used_count+1 WHERE id=?",
                    (promo["id"],),
                )
                self.conn.execute(
                    "INSERT INTO promo_usage(promo_id,user_id,booking_id,used_at) VALUES (?,?,?,?)",
                    (promo["id"], user_id, booking_id, to_iso(self.clock())),
                )
        result = self._get(booking_id)
        if self.notifier:
            email = self.conn.execute("SELECT email FROM users WHERE id=?", (user_id,)).fetchone()["email"]
            self.notifier.booking_confirmation(email, result)
        return result

    def list_for_user(self, user_id: int) -> list[dict]:
        rows = self.conn.execute(
            f"{SELECT} WHERE b.user_id = ? ORDER BY b.booked_at DESC, b.id DESC", (user_id,)).fetchall()
        return [self._dto(r) for r in rows]

    def cancel(self, user_id: int, booking_id: int) -> dict:
        with transaction(self.conn):
            row = self.conn.execute(f"{SELECT} WHERE b.id = ?", (booking_id,)).fetchone()
            if row is None:
                raise not_found("Booking not found")
            if row["user_id"] != user_id:
                raise forbidden("You can only cancel your own bookings")
            if row["status"] == "cancelled":
                raise conflict("This booking is already cancelled")
            if self._started(row["date_time"]):
                raise bad_request("The event has already started; this booking can no longer be cancelled")
            self.conn.execute(
                "UPDATE bookings SET status='cancelled', cancelled_at=? WHERE id=?",
                (to_iso(self.clock()), booking_id))
            self.conn.execute(
                "UPDATE events SET seats_available = seats_available + ? WHERE id = ?",
                (row["tickets"], row["event_id"]))
            self.conn.execute(
                "UPDATE event_seats SET booking_id=NULL WHERE booking_id=?",
                (booking_id,),
            )
        result = self._get(booking_id)
        if self.notifier:
            email = self.conn.execute("SELECT email FROM users WHERE id=?", (user_id,)).fetchone()["email"]
            self.notifier.cancellation_confirmation(email, result)
        return result

    def _get(self, booking_id: int) -> dict:
        return self._dto(self.conn.execute(f"{SELECT} WHERE b.id = ?", (booking_id,)).fetchone())

    def _dto(self, r: sqlite3.Row) -> dict:
        seat_numbers = [
            seat["seat_code"]
            for seat in self.conn.execute(
                "SELECT seat_code FROM booking_seats WHERE booking_id=? ORDER BY seat_code",
                (r["id"],),
            ).fetchall()
        ]
        ticket_codes = [
            {
                "code": code["ticket_code"],
                "seatCode": code["seat_code"],
                "ticketNumber": code["ticket_number"],
            }
            for code in self.conn.execute(
                "SELECT ticket_code,seat_code,ticket_number FROM ticket_codes "
                "WHERE booking_id=? ORDER BY ticket_number",
                (r["id"],),
            ).fetchall()
        ]
        return {
            "id": r["id"], "userId": r["user_id"], "eventId": r["event_id"], "tickets": r["tickets"],
            "totalPrice": r["total_price"], "bookedAt": r["booked_at"], "status": r["status"],
            "cancelledAt": r["cancelled_at"],
            "ticketCode": r["ticket_code"], "discount": r["discount"], "promoCode": r["promo_code"],
            "seatNumbers": seat_numbers, "ticketCodes": ticket_codes,
            "canCancel": r["status"] == "confirmed" and not self._started(r["date_time"]),
            "event": {"id": r["event_id"], "code": r["code"], "name": r["name"], "venue": r["venue"],
                      "venueMapUrl": r["venue_map_url"], "category": r["category"],
                      "dateTime": r["date_time"]},
        }
