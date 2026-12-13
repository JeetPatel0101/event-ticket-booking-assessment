from datetime import datetime, timedelta, timezone

from tests.conftest import bearer


def test_profile_update_and_activity(t):
    token = t.register()
    res = t.client.put("/api/users/me", json={"name": "Updated", "email": "updated@example.com"},
                        headers=bearer(token))
    assert res.status_code == 200
    assert res.json()["name"] == "Updated"
    assert res.json()["activity"]["totalBookings"] == 0


def test_promo_discount_qr_and_verify(t):
    admin, user = t.admin(), t.register()
    event = t.create_event(admin, price=100, seatsAvailable=5)
    promo = t.client.post("/api/admin/promos", json={
        "code": "SAVE20", "kind": "percent", "value": 20, "maxUses": 2,
    }, headers=bearer(admin))
    assert promo.status_code == 201
    booking = t.client.post(
        f"/api/events/{event['id']}/book",
        json={"tickets": 2, "promoCode": "SAVE20"},
        headers=bearer(user),
    )
    assert booking.status_code == 201
    assert booking.json()["totalPrice"] == 160
    assert booking.json()["discount"] == 40
    assert booking.json()["ticketCode"].startswith("B-")
    ticket_codes = booking.json()["ticketCodes"]
    assert len(ticket_codes) == 2
    assert len({item["code"] for item in ticket_codes}) == 2
    assert [item["ticketNumber"] for item in ticket_codes] == [1, 2]
    verify = t.client.post("/api/tickets/verify", json={"code": booking.json()["ticketCode"]},
                           headers=bearer(admin))
    assert verify.status_code == 200
    assert verify.json()["valid"] is True
    for item in ticket_codes:
        verify = t.client.post(
            "/api/tickets/verify",
            json={"code": item["code"]},
            headers=bearer(admin),
        )
        assert verify.status_code == 200
        assert verify.json()["valid"] is True
        assert verify.json()["ticketNumber"] == item["ticketNumber"]


def test_review_requires_attended_confirmed_booking(t):
    admin, user = t.admin(), t.register()
    event = t.create_event(admin)
    assert t.client.post(
        f"/api/events/{event['id']}/reviews",
        json={"rating": 5, "comment": "Great"},
        headers=bearer(user),
    ).status_code == 400
    t.client.post(f"/api/events/{event['id']}/book", json={"tickets": 1},
                  headers=bearer(user))
    other = t.register("other@example.com")
    t.client.post(f"/api/events/{event['id']}/book", json={"tickets": 1},
                  headers=bearer(other))
    t.now = datetime(2030, 1, 9, tzinfo=timezone.utc)
    user = t.login()
    review = t.client.post(
        f"/api/events/{event['id']}/reviews",
        json={"rating": 5, "comment": "Great"},
        headers=bearer(user),
    )
    assert review.status_code == 200
    other = t.login("other@example.com")
    second = t.client.post(
        f"/api/events/{event['id']}/reviews",
        json={"rating": 4, "comment": "Good"},
        headers=bearer(other),
    )
    assert second.status_code == 200
    duplicate = t.client.post(
        f"/api/events/{event['id']}/reviews",
        json={"rating": 3, "comment": "Changed mind"},
        headers=bearer(user),
    )
    assert duplicate.status_code == 409
    stats = t.client.get(f"/api/events/{event['id']}/reviews", headers=bearer(user)).json()
    assert stats["average"] == 4.5 and stats["count"] == 2


def test_admin_analytics(t):
    admin, user = t.admin(), t.register()
    event = t.create_event(admin, price=25, seatsAvailable=4)
    t.client.post(f"/api/events/{event['id']}/book", json={"tickets": 2},
                  headers=bearer(user))
    analytics = t.client.get("/api/admin/analytics", headers=bearer(admin))
    assert analytics.status_code == 200
    assert analytics.json()["revenue"] == 50
    assert analytics.json()["ticketsSold"] == 2
