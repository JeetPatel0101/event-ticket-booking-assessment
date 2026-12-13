from datetime import datetime, timezone

import pytest

from tests.conftest import bearer

MISSING = object()


@pytest.fixture
def setup(t):
    admin, user = t.admin(), t.register()
    event_id = t.create_event(admin, price=50, seatsAvailable=10)["id"]
    return admin, user, event_id


def book(t, token, event_id, tickets=MISSING):
    body = {} if tickets is MISSING else {"tickets": tickets}
    return t.client.post(f"/api/events/{event_id}/book", json=body, headers=bearer(token))


def seats(t, token):
    res = t.client.get("/api/events", headers=bearer(token)).json()
    return res[0]["seatsAvailable"] if res else None


class TestBook:
    def test_creates_confirmed_booking_and_decreases_seats(self, t, setup):
        _, user, eid = setup
        res = book(t, user, eid, 3)
        assert res.status_code == 201
        b = res.json()
        assert (b["eventId"], b["tickets"], b["totalPrice"], b["status"], b["bookedAt"]) == \
               (eid, 3, 150, "confirmed", "2030-01-01T12:00:00.000Z")
        assert b["seatNumbers"] == [f"E{eid}-S1", f"E{eid}-S2", f"E{eid}-S3"]
        assert seats(t, user) == 7

    def test_seat_numbers_are_unique_across_users(self, t, setup):
        _, user, eid = setup
        other = t.register("other@example.com")
        first = book(t, user, eid, 2).json()["seatNumbers"]
        second = book(t, other, eid, 2).json()["seatNumbers"]
        assert len(first + second) == len(set(first + second))
        assert first == [f"E{eid}-S1", f"E{eid}-S2"]
        assert second == [f"E{eid}-S3", f"E{eid}-S4"]

    def test_links_user_and_event(self, t, setup):
        _, user, eid = setup
        other = t.register("other@example.com")
        mine, theirs = book(t, user, eid, 1).json(), book(t, other, eid, 1).json()
        assert mine["userId"] != theirs["userId"]
        assert mine["event"]["name"] == "Rock Night"

    def test_book_all_seats_then_sold_out(self, t, setup):
        _, user, eid = setup
        assert book(t, user, eid, 10).status_code == 201
        assert seats(t, user) == 0
        res = book(t, user, eid, 1)
        assert res.status_code == 400 and "sold out" in res.json()["error"].lower()

    @pytest.mark.parametrize("n", [0, -1, 1.5, "2", None, True, MISSING])
    def test_invalid_ticket_count_leaves_seats_unchanged(self, t, setup, n):
        _, user, eid = setup
        res = book(t, user, eid, n)
        assert res.status_code == 400
        assert "whole number of at least 1" in res.json()["error"]
        assert seats(t, user) == 10

    def test_more_than_available_rejected(self, t, setup):
        _, user, eid = setup
        res = book(t, user, eid, 11)
        assert res.status_code == 400 and "only 10 seat" in res.json()["error"].lower()
        assert seats(t, user) == 10

    def test_started_event_rejected(self, t, setup):
        _, user, eid = setup
        t.now = datetime(2030, 1, 8, 19, 0, tzinfo=timezone.utc)
        res = book(t, t.login(), eid, 1)
        assert res.status_code == 400 and "already started" in res.json()["error"].lower()

    def test_unknown_event_404_and_auth_required(self, t, setup):
        _, user, eid = setup
        assert book(t, user, 999, 1).status_code == 404
        assert t.client.post(f"/api/events/{eid}/book", json={"tickets": 1}).status_code == 401

    def test_price_snapshot_survives_price_change(self, t, setup):
        admin, user, eid = setup
        book(t, user, eid, 2)
        t.client.put(f"/api/events/{eid}", json={"price": 200}, headers=bearer(admin))
        assert t.client.get("/api/bookings/me", headers=bearer(user)).json()[0]["totalPrice"] == 100

    def test_total_rounded_to_cents(self, t, setup):
        admin, user, _ = setup
        ev = t.create_event(admin, code="CENTS", price=19.99, seatsAvailable=5)
        assert book(t, user, ev["id"], 3).json()["totalPrice"] == 59.97


class TestMyBookings:
    def test_only_own_newest_first(self, t, setup):
        _, user, eid = setup
        other = t.register("other@example.com")
        book(t, user, eid, 1)
        book(t, other, eid, 2)
        t.now = datetime(2030, 1, 2, tzinfo=timezone.utc)
        user = t.login()
        book(t, user, eid, 3)
        res = t.client.get("/api/bookings/me", headers=bearer(user)).json()
        assert [b["tickets"] for b in res] == [3, 1]
        assert res[0]["canCancel"] is True

    def test_empty(self, t, setup):
        assert t.client.get("/api/bookings/me", headers=bearer(setup[1])).json() == []


class TestCancel:
    def cancel(self, t, token, bid):
        return t.client.post(f"/api/bookings/{bid}/cancel", headers=bearer(token))

    def test_cancel_returns_seats(self, t, setup):
        _, user, eid = setup
        bid = book(t, user, eid, 4).json()["id"]
        assert seats(t, user) == 6
        res = self.cancel(t, user, bid)
        assert res.status_code == 200
        assert res.json()["status"] == "cancelled" and res.json()["canCancel"] is False
        assert isinstance(res.json()["cancelledAt"], str)
        assert seats(t, user) == 10
        assert res.json()["seatNumbers"] == [f"E{eid}-S1", f"E{eid}-S2", f"E{eid}-S3", f"E{eid}-S4"]

    def test_cannot_cancel_twice(self, t, setup):
        _, user, eid = setup
        bid = book(t, user, eid, 4).json()["id"]
        self.cancel(t, user, bid)
        res = self.cancel(t, user, bid)
        assert res.status_code == 409 and "already cancelled" in res.json()["error"].lower()
        assert seats(t, user) == 10

    def test_cancelled_seat_can_be_reassigned(self, t, setup):
        _, user, eid = setup
        other = t.register("other@example.com")
        first = book(t, user, eid, 1).json()
        self.cancel(t, user, first["id"])
        second = book(t, other, eid, 1).json()
        assert second["seatNumbers"] == first["seatNumbers"]

    def test_only_owner_can_cancel(self, t, setup):
        admin, user, eid = setup
        bid = book(t, user, eid, 2).json()["id"]
        other = t.register("other@example.com")
        assert self.cancel(t, other, bid).status_code == 403
        assert self.cancel(t, admin, bid).status_code == 403
        assert seats(t, user) == 8

    def test_cannot_cancel_after_start(self, t, setup):
        _, user, eid = setup
        bid = book(t, user, eid, 2).json()["id"]
        t.now = datetime(2030, 1, 8, 19, 0, tzinfo=timezone.utc)
        user = t.login()
        res = self.cancel(t, user, bid)
        assert res.status_code == 400 and "already started" in res.json()["error"].lower()
        mine = t.client.get("/api/bookings/me", headers=bearer(user)).json()[0]
        assert mine["status"] == "confirmed" and mine["canCancel"] is False

    def test_unknown_booking_404(self, t, setup):
        assert self.cancel(t, setup[1], 999).status_code == 404


def test_deleting_event_removes_its_bookings(t, setup):
    admin, user, eid = setup
    book(t, user, eid, 1)
    t.client.delete(f"/api/events/{eid}", headers=bearer(admin))
    assert t.client.get("/api/bookings/me", headers=bearer(user)).json() == []
